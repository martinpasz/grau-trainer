import os
import json
import sys
import unittest
import tempfile
from contextlib import closing
from unittest.mock import patch
from urllib.error import HTTPError
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import chess
import app
import theory
import openings
import tutor


class AnalysisTests(unittest.TestCase):
    def test_tutor_describes_legal_capture_and_rejects_illegal_move(self):
        board = chess.Board()
        for san in ('e4', 'd5'):
            board.push_san(san)
        facts = tutor.describe({'fen': board.fen(), 'played_uci': 'e4d5', 'played': 'exd5', 'best': 'exd5'})
        self.assertTrue(any('captura' in fact and 'd5' in fact for fact in facts))
        with self.assertRaises(ValueError):
            tutor.describe({'fen': board.fen(), 'played_uci': 'e4e7'})

    @patch.dict(os.environ, {'OPENAI_API_KEY': 'test-only-key'})
    @patch('app.urllib.request.urlopen')
    @patch('app.theory.references', return_value=[])
    def test_conversation_includes_question_and_history(self, references, urlopen):
        urlopen.return_value.__enter__.return_value.read.return_value = b'{"choices":[{"message":{"content":"Respuesta"}}]}'
        context = {'profile': '1000-1500', 'moments': [{'fen': chess.STARTING_FEN}], 'recent_moves': ['1. e4']}
        self.assertEqual(app.coach(context, 'Por qué?', [{'role': 'user', 'content': 'Hola'}]), 'Respuesta')
        payload = json.loads(urlopen.call_args.args[0].data)
        self.assertEqual(payload['messages'][-1]['content'], 'Por qué?')
        self.assertEqual(payload['messages'][-2]['content'], 'Hola')

    def test_opening_identification_and_transposition(self):
        one = chess.Board()
        for san in ('d4', 'd5', 'Nf3', 'Nf6', 'Bf4'):
            one.push_san(san)
        two = chess.Board()
        for san in ('Nf3', 'Nf6', 'd4', 'd5', 'Bf4'):
            two.push_san(san)
        name = openings.identify(one)
        self.assertIsNotNone(name)
        self.assertIn('London', name['name'])
        self.assertEqual(name, openings.identify(two))

    @patch.dict(os.environ, {'OPENAI_API_KEY': 'test-only-key'})
    @patch('app.urllib.request.urlopen')
    @patch('app.theory.references')
    def test_coach_receives_theory_without_placing_excerpts_in_response(self, references, urlopen):
        references.return_value = [{'topic': 'open file', 'book': 'test.pdf', 'pdf_page': 4, 'excerpt': 'A brief example.'}]
        urlopen.return_value.__enter__.return_value.read.return_value = b'{"choices":[{"message":{"content":"Explicacion de prueba"}}]}'
        analysis = {'profile': '1000-1500', 'moments': [{'fen': chess.STARTING_FEN, 'theory_refs': []}]}
        self.assertEqual(app.coach(analysis), 'Explicacion de prueba')
        payload = json.loads(urlopen.call_args.args[0].data)
        prompt_data = json.loads(payload['messages'][1]['content'])
        self.assertEqual(prompt_data['moments'][0]['theory_refs'][0]['pdf_page'], 4)
        self.assertEqual(analysis['moments'][0]['theory_refs'], [])

    def test_retrieves_only_current_book_with_related_topic(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            book = root / 'libro.pdf'
            book.write_bytes(b'placeholder')
            stat = book.stat()
            db_path = root / 'index.sqlite3'
            with closing(theory.database(db_path)) as db, db:
                db.execute('INSERT INTO books VALUES (?, ?, ?, ?)', (book.name, stat.st_size, stat.st_mtime_ns, 1))
                db.execute('INSERT INTO pages (book,page,text) VALUES (?,?,?)', (book.name, 12, 'The bishop pair can become more active in an open position.'))
            board = chess.Board()
            board.remove_piece_at(chess.C8)
            with patch.object(theory, 'BOOKS', root):
                refs = theory.references(board.fen(), db_path=db_path)
                self.assertEqual([(r['book'], r['pdf_page'], r['topic']) for r in refs], [('libro.pdf', 12, 'bishop pair')])
                book.write_bytes(b'changed book')
                self.assertEqual(theory.references(board.fen(), db_path=db_path), [])

    def test_lichess_url_and_id_validation(self):
        for value in ('aBc12345', 'https://lichess.org/aBc12345',
                      'https://lichess.org/game/aBc12345',
                      'https://lichess.org/aBc12345/black#24',
                      'https://lichess.org/aBc12345abcd'):
            self.assertEqual(app.lichess_game_id(value), 'aBc12345')
        for value in ('https://evil.example/aBc12345', 'http://lichess.org/aBc12345',
                      'https://lichess.org.evil.example/aBc12345',
                      'https://lichess.org:443/aBc12345', 'https://lichess.org/study/abcdefgh'):
            with self.subTest(value=value), self.assertRaises(ValueError):
                app.lichess_game_id(value)

    @patch('app.urllib.request.build_opener')
    def test_import_lichess_public_game(self, build_opener):
        stream = build_opener.return_value.open.return_value.__enter__.return_value
        stream.read.return_value = b'[Event "Test"]\n\n1. e4 e5 2. Nf3 Nc6 *\n'
        pgn = app.fetch_lichess_game('https://lichess.org/aBc12345/black#12')
        self.assertIn('1. e4 e5', pgn)
        request = build_opener.return_value.open.call_args.args[0]
        self.assertEqual(request.full_url, 'https://lichess.org/game/export/aBc12345?clocks=false&evals=false&opening=false')
        stream.read.assert_called_once_with(100_001)

    @patch('app.urllib.request.build_opener')
    def test_import_lichess_missing_game(self, build_opener):
        build_opener.return_value.open.side_effect = HTTPError('https://lichess.org/', 404, 'Not found', {}, None)
        with self.assertRaisesRegex(ValueError, 'partida pública'):
            app.fetch_lichess_game('aBc12345')

    def test_port_in_use_gets_distinct_server(self):
        first = app.create_server(0)
        self.addCleanup(first.server_close)
        second = app.create_server(first.server_port, allow_fallback=True)
        self.addCleanup(second.server_close)
        self.assertNotEqual(first.server_port, second.server_port)

    def test_analysis_returns_playable_positions(self):
        bundled = app.ROOT / '.runtime/engine/stockfish/stockfish-windows-x86-64-universal.exe'
        if not bundled.exists() and not os.environ.get('STOCKFISH_PATH'):
            self.skipTest('Stockfish no está configurado para esta prueba')
        result = app.analyze('1. f3 e5 2. g4 Qh4#', '100-1000', 'both', 6)
        self.assertEqual(result['api_version'], 2)
        self.assertEqual([m['move'] for m in result['moments']], ['1. f3', '1... e5', '2. g4', '2... Qh4#'])
        self.assertEqual(len(app.analyze('1. f3 e5', '100-1000', 'white', 6)['moments']), 2)
        mistake = next(m for m in result['moments'] if m['move'] == '2. g4')
        position = chess.Board(mistake['fen'])
        position.push_uci(mistake['played_uci'])
        self.assertEqual(position.fen(), mistake['played_fen'])
        position = chess.Board(mistake['fen'])
        for step in mistake['line']:
            position.push_uci(step['uci'])
            self.assertEqual(position.fen(), step['fen'])
        self.assertEqual(mistake['after']['mate'], -1)


if __name__ == '__main__':
    unittest.main()
