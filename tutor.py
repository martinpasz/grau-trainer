"""Factual observations computed from legal board positions."""
import chess

PIECES = {chess.PAWN: 'peón', chess.KNIGHT: 'caballo', chess.BISHOP: 'alfil',
          chess.ROOK: 'torre', chess.QUEEN: 'dama', chess.KING: 'rey'}


def describe(moment):
    board = chess.Board(moment['fen'])
    move = chess.Move.from_uci(moment['played_uci'])
    if move not in board.legal_moves:
        raise ValueError('La jugada no es legal en la posición indicada.')
    piece = board.piece_at(move.from_square)
    facts = []
    if board.is_castling(move):
        facts.append('Se produjo el enroque: el rey y una torre cambiaron de casilla.')
    elif board.is_capture(move):
        captured = board.piece_at(move.to_square)
        name = PIECES[captured.piece_type] if captured else 'peón'
        facts.append(f'El {PIECES[piece.piece_type]} captura un {name} en {chess.square_name(move.to_square)}.')
    else:
        facts.append(f'El {PIECES[piece.piece_type]} va de {chess.square_name(move.from_square)} a {chess.square_name(move.to_square)}.')
    board.push(move)
    if not board.is_castling(move):
        attacked = board.attacks(move.to_square)
        targets = []
        for square in attacked:
            target = board.piece_at(square)
            if target and target.color != piece.color and target.piece_type != chess.KING:
                targets.append(f'{PIECES[target.piece_type]} de {chess.square_name(square)}')
        if targets:
            facts.append('Desde esa casilla, la pieza ataca: ' + ', '.join(targets) + '. Es una observación geométrica; comprobá las defensas y las posibles clavadas.')
        center = [chess.square_name(square) for square in (chess.D4, chess.E4, chess.D5, chess.E5) if square in attacked]
        if center:
            facts.append('Desde su nueva casilla controla ' + ', '.join(center) + ' en el centro.')
    if board.is_checkmate():
        facts.append('La jugada da jaque mate.')
    elif board.is_check():
        facts.append('La jugada da jaque.')
    if moment.get('opening'):
        opening = moment['opening']
        prefix = 'Esta posición corresponde a' if opening.get('exact') else 'La última apertura identificada fue'
        facts.append(f"{prefix} {opening['name']} ({opening['eco']}).")
    if moment.get('best') == moment.get('played'):
        facts.append('Coincide con la primera elección de Stockfish a la profundidad analizada.')
    elif moment.get('best'):
        facts.append(f"Stockfish propone {moment['best']} como alternativa para comparar.")
    return facts
