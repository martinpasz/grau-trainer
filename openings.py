"""Position-based opening names from Lichess's CC0 chess-openings dataset."""
import csv
import io
from functools import lru_cache
from pathlib import Path

import chess.pgn

DATA = Path(__file__).resolve().parent / 'assets' / 'openings'


@lru_cache(maxsize=1)
def positions():
    result = {}
    for path in sorted(DATA.glob('?.tsv')):
        with path.open(encoding='utf-8', newline='') as source:
            for row in csv.DictReader(source, delimiter='\t'):
                game = chess.pgn.read_game(io.StringIO(row['pgn']))
                if not game or game.errors:
                    continue
                board = game.end().board()
                result.setdefault(board.epd(), {'eco': row['eco'], 'name': row['name']})
    return result


def identify(board):
    return positions().get(board.epd())
