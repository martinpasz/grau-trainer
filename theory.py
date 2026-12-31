"""Local, resumable OCR index for user-provided chess books."""
import concurrent.futures
from contextlib import closing
import os
import shutil
import sqlite3
import subprocess
import sys
from pathlib import Path

import chess
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parent
BOOKS = ROOT / 'teoria'
DB = ROOT / '.runtime' / 'theory.sqlite3'
TESSERACT = ROOT / '.runtime' / 'tesseract' / 'tesseract.exe'
TOPICS = {
    'bishop pair': '"bishop pair" OR "two bishops"',
    'isolated pawn': '"isolated pawn" OR "isolated pawns"',
    'doubled pawns': '"doubled pawns" OR "doubled pawn"',
    'open file': '"open file" OR "open files"',
    'material imbalance': '"material imbalance" OR "material advantage"',
}


def database(path=DB):
    path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path)
    db.execute('CREATE TABLE IF NOT EXISTS books (name TEXT PRIMARY KEY, size INTEGER, mtime INTEGER, pages INTEGER)')
    db.execute('CREATE VIRTUAL TABLE IF NOT EXISTS pages USING fts5(book UNINDEXED, page UNINDEXED, text)')
    return db


def ocr_page(path, number, poppler, tesseract):
    env = dict(os.environ, OMP_THREAD_LIMIT='1')
    rendered = subprocess.run([poppler, '-f', str(number), '-l', str(number), '-r', '180', '-singlefile', '-png', str(path)],
                              check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=90, env=env)
    result = subprocess.run([str(tesseract), 'stdin', 'stdout', '-l', 'eng', '--psm', '3'], input=rendered.stdout,
                            check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=120, env=env)
    return result.stdout.decode('utf-8', errors='replace')


def index_books():
    bundled_poppler = Path.home() / '.cache/codex-runtimes/codex-primary-runtime/dependencies/native/poppler/Library/bin/pdftoppm.exe'
    poppler = shutil.which('pdftoppm') or (str(bundled_poppler) if bundled_poppler.exists() else None)
    tesseract = TESSERACT if TESSERACT.exists() else shutil.which('tesseract')
    if not poppler or not tesseract:
        raise RuntimeError('Faltan pdftoppm o Tesseract. Consultá el README para instalarlos.')
    files = sorted(BOOKS.glob('*.pdf'))
    if not files:
        print('No hay PDF en la carpeta teoria.', flush=True)
        return
    with closing(database()) as db, db:
        for path in files:
            stat = path.stat()
            reader = PdfReader(path)
            previous = db.execute('SELECT size, mtime, pages FROM books WHERE name=?', (path.name,)).fetchone()
            current = (stat.st_size, stat.st_mtime_ns, len(reader.pages))
            if previous != current:
                db.execute('DELETE FROM pages WHERE book=?', (path.name,))
                db.execute('INSERT OR REPLACE INTO books VALUES (?, ?, ?, ?)', (path.name, *current))
                db.commit()
            done = {int(row[0]) for row in db.execute('SELECT page FROM pages WHERE book=?', (path.name,))}
            print(f'{path.name}: {len(done)}/{len(reader.pages)} páginas indexadas', flush=True)
            pending = []
            for i, page in enumerate(reader.pages, 1):
                if i in done:
                    continue
                text = page.extract_text() or ''
                if len(text.strip()) >= 100:
                    db.execute('INSERT INTO pages (book,page,text) VALUES (?,?,?)', (path.name, i, text))
                else:
                    pending.append(i)
            db.commit()
            failures = 0
            with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
                futures = {pool.submit(ocr_page, path, i, poppler, tesseract): i for i in pending}
                for n, future in enumerate(concurrent.futures.as_completed(futures), 1):
                    page = futures[future]
                    try:
                        text = future.result()
                    except (subprocess.SubprocessError, OSError) as exc:
                        failures += 1
                        print(f'No se pudo leer la página {page}: {exc}', file=sys.stderr, flush=True)
                        continue
                    db.execute('INSERT INTO pages (book,page,text) VALUES (?,?,?)', (path.name, page, text))
                    if n % 10 == 0:
                        db.commit()
                        print(f'  OCR: {n}/{len(pending)}', flush=True)
                db.commit()
            print(f'Terminado: {path.name}; páginas pendientes por error: {failures}', flush=True)


def position_topics(fen):
    board = chess.Board(fen)
    topics = set()
    for color in (chess.WHITE, chess.BLACK):
        if len(board.pieces(chess.BISHOP, color)) >= 2 and len(board.pieces(chess.BISHOP, not color)) < 2:
            topics.add('bishop pair')
        counts = [len(board.pieces(chess.PAWN, color) & chess.BB_FILES[f]) for f in range(8)]
        if any(count >= 2 for count in counts):
            topics.add('doubled pawns')
        if any(count and not (counts[f-1] if f else 0) and not (counts[f+1] if f < 7 else 0)
               for f, count in enumerate(counts)):
            topics.add('isolated pawn')
    if any(not ((board.pieces(chess.PAWN, chess.WHITE) | board.pieces(chess.PAWN, chess.BLACK)) & chess.BB_FILES[f]) for f in range(8)):
        topics.add('open file')
    values = {chess.PAWN: 1, chess.KNIGHT: 3, chess.BISHOP: 3, chess.ROOK: 5, chess.QUEEN: 9}
    material = [sum(len(board.pieces(piece, color))*value for piece, value in values.items()) for color in (chess.WHITE, chess.BLACK)]
    if material[0] != material[1]:
        topics.add('material imbalance')
    return sorted(topics)


def references(fen, limit=3, db_path=DB):
    if not db_path.exists():
        return []
    found = []
    seen = set()
    with closing(sqlite3.connect(db_path)) as db:
        for topic in position_topics(fen):
            rows = db.execute("SELECT book, page, snippet(pages, 2, '', '', '…', 35) FROM pages WHERE pages MATCH ? ORDER BY rank LIMIT 8", (TOPICS[topic],)).fetchall()
            for book, page, excerpt in rows:
                book_path = BOOKS / book
                if not book_path.is_file():
                    continue
                stat = book_path.stat()
                meta = db.execute('SELECT size, mtime FROM books WHERE name=?', (book,)).fetchone()
                if meta != (stat.st_size, stat.st_mtime_ns):
                    continue
                if (book, topic) in seen:
                    continue
                seen.add((book, topic))
                found.append({'topic': topic, 'book': book, 'pdf_page': int(page), 'excerpt': excerpt})
                if len(found) >= limit:
                    return found
    return found


if __name__ == '__main__':
    index_books()
