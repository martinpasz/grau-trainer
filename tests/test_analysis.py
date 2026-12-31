import os
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import chess
import app


class AnalysisTests(unittest.TestCase):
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
