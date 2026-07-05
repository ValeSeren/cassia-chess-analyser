import sys

# Step 1: Safe Import Diagnostic Guard
try:
    import chess
    import chess.engine
    CHESS_LIB_AVAILABLE = True
except ImportError:
    CHESS_LIB_AVAILABLE = False

try:
    from kivy.app import App
    from kivy.uix.gridlayout import GridLayout
    from kivy.uix.boxlayout import BoxLayout
    from kivy.uix.button import Button
    from kivy.uix.label import Label
    from kivy.uix.textinput import TextInput
    from kivy.core.window import Window
    from kivy.clock import Clock
    from kivy.graphics import Color, RoundedRectangle
    KIVY_AVAILABLE = True
except ImportError:
    KIVY_AVAILABLE = False

# --- Piece Configurations ---
# Guarantee compatibility with minimalist text labels, but allow Unicode graphics as an option
TEXT_PIECES = {
    'K': 'wK', 'Q': 'wQ', 'R': 'wR', 'B': 'wB', 'N': 'wN', 'P': 'wP',
    'k': 'bK', 'q': 'bQ', 'r': 'bR', 'b': 'bB', 'n': 'bN', 'p': 'bP'
}

UNICODE_PIECES = {
    'K': '♔', 'Q': '♕', 'R': '♖', 'B': '♗', 'N': '♘', 'P': '♙',
    'k': '♚', 'q': '♛', 'r': '♜', 'b': '♝', 'n': '♞', 'p': '♟'
}

# --- Engine Evaluations (Heuristics) ---
PAWN_PST = [
    0,  0,  0,  0,  0,  0,  0,  0,
    50, 50, 50, 50, 50, 50, 50, 50,
    10, 10, 20, 30, 30, 20, 10, 10,
     5,  5, 10, 25, 25, 10,  5,  5,
     0,  0,  0, 20, 20,  0,  0,  0,
     5, -5,-10,  0,  0,-10, -5,  5,
     5, 10, 10,-20,-20, 10, 10,  5,
     0,  0,  0,  0,  0,  0,  0,  0
]
KNIGHT_PST = [
    -50,-40,-30,-30,-30,-30,-40,-50,
    -40,-20,  0,  0,  0,  0,-20,-40,
    -30,  0, 10, 15, 15, 10,  0,-30,
    -30,  5, 15, 20, 20, 15,  5,-30,
    -30,  0, 15, 20, 20, 15,  0,-30,
    -30,  5, 10, 15, 15, 10,  5,-30,
    -40,-20,  0,  5,  5,  0,-20,-40,
    -50,-40,-30,-30,-30,-30,-40,-50
]
BISHOP_PST = [
    -20,-10,-10,-10,-10,-10,-10,-20,
    -10,  0,  0,  0,  0,  0,  0,-10,
    -10,  0,  5, 10, 10,  5,  0,-10,
    -10,  5,  5, 10, 10,  5,  5,-10,
    -10,  0, 10, 10, 10, 10,  0,-10,
    -10, 10, 10, 10, 10, 10, 10,-10,
    -10,  5,  0,  0,  0,  0,  5,-10,
    -20,-10,-10,-10,-10,-10,-10,-20
]
ROOK_PST = [
      0,  0,  0,  0,  0,  0,  0,  0,
      5, 10, 10, 10, 10, 10, 10,  5,
     -5,  0,  0,  0,  0,  0,  0, -5,
     -5,  0,  0,  0,  0,  0,  0, -5,
     -5,  0,  0,  0,  0,  0,  0, -5,
     -5,  0,  0,  0,  0,  0,  0, -5,
     -5,  0,  0,  0,  0,  0,  0, -5,
      0,  0,  0,  5,  5,  0,  0,  0
]
QUEEN_PST = [
    -20,-10,-10, -5, -5,-10,-10,-20,
    -10,  0,  0,  0,  0,  0,  0,-10,
    -10,  0,  5,  5,  5,  5,  0,-10,
     -5,  0,  5,  5,  5,  5,  0, -5,
      0,  0,  5,  5,  5,  5,  0, -5,
    -10,  5,  5,  5,  5,  5,  0,-10,
    -10,  0,  5,  0,  0,  5,  0,-10,
    -20,-10,-10, -5, -5,-10,-10,-20
]
KING_PST = [
    -30,-40,-40,-50,-50,-40,-40,-30,
    -30,-40,-40,-50,-50,-40,-40,-30,
    -30,-40,-40,-50,-50,-40,-40,-30,
    -30,-40,-40,-50,-50,-40,-40,-30,
    -20,-30,-30,-40,-40,-30,-30,-20,
    -10,-20,-20,-20,-20,-20,-20,-10,
     20, 20,  0,  0,  0,  0, 20, 20,
     20, 30, 10,  0,  0, 10, 30, 20
]

PIECE_VALUES = {
    chess.PAWN: 100, chess.KNIGHT: 320, chess.BISHOP: 330,
    chess.ROOK: 500, chess.QUEEN: 900, chess.KING: 20000
} if CHESS_LIB_AVAILABLE else {}

def evaluate_board(board):
    if not CHESS_LIB_AVAILABLE:
        return 0
    if board.is_checkmate():
        return -19000 if board.turn == chess.WHITE else 19000
    if board.is_stalemate() or board.is_insufficient_material():
        return 0

    score = 0
    for square in chess.SQUARES:
        piece = board.piece_at(square)
        if piece is None:
            continue
        piece_type = piece.piece_type
        color = piece.color
        val_idx = square if color == chess.WHITE else chess.square_mirror(square)
        val = PIECE_VALUES[piece_type]

        if piece_type == chess.PAWN: val += PAWN_PST[val_idx]
        elif piece_type == chess.KNIGHT: val += KNIGHT_PST[val_idx]
        elif piece_type == chess.BISHOP: val += BISHOP_PST[val_idx]
        elif piece_type == chess.ROOK: val += ROOK_PST[val_idx]
        elif piece_type == chess.QUEEN: val += QUEEN_PST[val_idx]
        elif piece_type == chess.KING: val += KING_PST[val_idx]

        if color == chess.WHITE:
            score += val
        else:
            score -= val
    return score

def minimax(board, depth, alpha, beta, maximizing_player):
    if not CHESS_LIB_AVAILABLE:
        return 0, None
    if depth == 0 or board.is_game_over():
        return evaluate_board(board), None

    best_move = None
    moves = list(board.legal_moves)
    # Sort to optimize alpha-beta pruning speed
    moves.sort(key=lambda m: (board.is_capture(m), board.gives_check(m)), reverse=True)

    if maximizing_player:
        max_eval = -float('inf')
        for move in moves:
            board.push(move)
            evaluation, _ = minimax(board, depth - 1, alpha, beta, False)
            board.pop()
            if evaluation > max_eval:
                max_eval = evaluation
                best_move = move
            alpha = max(alpha, evaluation)
            if beta <= alpha:
                break
        return max_eval, best_move
    else:
        min_eval = float('inf')
        for move in moves:
            board.push(move)
            evaluation, _ = minimax(board, depth - 1, alpha, beta, True)
            board.pop()
            if evaluation < min_eval:
                min_eval = evaluation
                best_move = move
            beta = min(beta, evaluation)
            if beta <= alpha:
                break
        return min_eval, best_move


# --- UI Widgets ---

class ChessBoardWidget(GridLayout):
    def __init__(self, app_instance, **kwargs):
        super().__init__(**kwargs)
        self.app = app_instance
        self.cols = 8
        self.rows = 8
        self.spacing = 1
        self.squares = {}
        self.selected_square = None
        self.board_flipped = False
        self.build_board()

    def build_board(self):
        self.clear_widgets()
        self.squares.clear()
        
        ranks = range(8) if self.board_flipped else range(7, -1, -1)
        files = range(7, -1, -1) if self.board_flipped else range(8)
        
        for rank in ranks:
            for file in files:
                square = chess.square(file, rank)
                is_light = (rank + file) % 2 != 0
                bg_color = (0.92, 0.90, 0.85, 1) if is_light else (0.45, 0.55, 0.35, 1)
                
                btn = Button(
                    text="",
                    font_size='22sp',  # Scaled down to prevent text clipping on smaller Androids
                    background_normal='',
                    background_color=bg_color,
                    halign='center',
                    valign='middle',
                    bold=True
                )
                btn.org_bg = bg_color
                btn.square_index = square
                btn.bind(on_release=self.on_square_tap)
                
                self.squares[square] = btn
                self.add_widget(btn)
                
        self.update_board_draw()

    def update_board_draw(self):
        if not CHESS_LIB_AVAILABLE:
            return
        for square, btn in self.squares.items():
            piece = self.app.board.piece_at(square)
            if piece:
                symbol = piece.symbol()
                if self.app.use_unicode_graphics:
                    btn.text = UNICODE_PIECES.get(symbol, '')
                    btn.font_size = '32sp'
                else:
                    btn.text = TEXT_PIECES.get(symbol, '')
                    btn.font_size = '18sp'
                
                if piece.color == chess.WHITE:
                    btn.color = (1.0, 0.95, 0.4, 1) if not self.app.use_unicode_graphics else (1.0, 0.98, 0.92, 1)
                else:
                    btn.color = (0.9, 0.2, 0.2, 1) if not self.app.use_unicode_graphics else (0.1, 0.1, 0.1, 1)
            else:
                btn.text = ""
            btn.background_color = btn.org_bg

    def on_square_tap(self, instance):
        square = instance.square_index
        board = self.app.board
        
        if self.selected_square is not None:
            if self.selected_square == square:
                self.clear_highlights()
                self.selected_square = None
                return
                
            move = chess.Move(self.selected_square, square)
            piece = board.piece_at(self.selected_square)
            if piece and piece.piece_type == chess.PAWN and chess.square_rank(square) in [0, 7]:
                move = chess.Move(self.selected_square, square, promotion=chess.QUEEN)

            if move in board.legal_moves:
                self.app.execute_move(move)
                self.selected_square = None
                self.clear_highlights()
            else:
                target_piece = board.piece_at(square)
                if target_piece and target_piece.color == board.turn:
                    self.clear_highlights()
                    self.selected_square = square
                    self.highlight_square(square)
                    self.highlight_legal_moves(square)
                else:
                    self.selected_square = None
                    self.clear_highlights()
        else:
            piece = board.piece_at(square)
            if piece and piece.color == board.turn:
                self.selected_square = square
                self.highlight_square(square)
                self.highlight_legal_moves(square)

    def highlight_square(self, square):
        is_light = (chess.square_rank(square) + chess.square_file(square)) % 2 != 0
        self.squares[square].background_color = (0.8, 0.8, 0.4, 1) if is_light else (0.6, 0.7, 0.3, 1)

    def highlight_legal_moves(self, from_square):
        for move in self.app.board.legal_moves:
            if move.from_square == from_square:
                to_sq = move.to_square
                is_light = (chess.square_rank(to_sq) + chess.square_file(to_sq)) % 2 != 0
                self.squares[to_sq].background_color = (0.65, 0.8, 0.9, 1) if is_light else (0.45, 0.65, 0.8, 1)

    def clear_highlights(self):
        for btn in self.squares.values():
            btn.background_color = btn.org_bg


class ChessAnalysisApp(App):
    def build(self):
        self.title = "Android Chess Analyzer"
        
        # --- DIAGNOSTIC SCREEN (IF LIBRARIES ARE MISSING) ---
        if not CHESS_LIB_AVAILABLE or not KIVY_AVAILABLE:
            error_layout = BoxLayout(orientation='vertical', padding=30, spacing=15)
            error_title = Label(
                text="[b]Pydroid 3 Setup Needed[/b]", 
                markup=True, font_size='24sp', size_hint_y=0.2, color=(1, 0.3, 0.3, 1)
            )
            
            error_details = Label(
                text=(
                    "To run this Chess App, you must install the required backend chess library.\n\n"
                    "Step 1: Click the Menu icon (3 lines, top-left of Pydroid).\n"
                    "Step 2: Tap on 'Pip'.\n"
                    "Step 3: Go to 'QUICK INSTALL'.\n"
                    "Step 4: Find and tap 'Kivy' to install GUI elements.\n"
                    "Step 5: Go to 'LIBRARY NAME' tab, type 'chess' and click Install.\n"
                    "Step 6: Re-run this script!"
                ),
                font_size='15sp', size_hint_y=0.6, halign='center'
            )
            error_details.bind(size=error_details.setter('text_size'))
            
            exit_btn = Button(
                text="Close App", size_hint_y=0.2, 
                background_color=(0.7, 0.2, 0.2, 1), background_normal=''
            )
            exit_btn.bind(on_release=lambda x: sys.exit(0))
            
            error_layout.add_widget(error_title)
            error_layout.add_widget(error_details)
            error_layout.add_widget(exit_btn)
            return error_layout

        # --- NORMAL APPLICATION SETUP ---
        self.board = chess.Board()
        self.history = []
        self.redo_stack = []
        self.use_unicode_graphics = False  # Start in text-mode to guarantee it works immediately!

        main_layout = BoxLayout(orientation='vertical', padding=10, spacing=8)
        
        # 1. Top Panel (Dynamic Evaluator HUD)
        top_panel = BoxLayout(orientation='horizontal', size_hint_y=0.15, spacing=10)
        
        self.eval_bar = Label(
            text="0.0",
            size_hint_x=0.25,
            bold=True,
            font_size='20sp',
            color=(1, 1, 1, 1)
        )
        
        # Guarded canvas background coloring (100% Android GPU safe)
        with self.eval_bar.canvas.before:
            self.eval_bg_color = Color(0.18, 0.20, 0.25, 1)
            self.eval_rect = RoundedRectangle(size=self.eval_bar.size, pos=self.eval_bar.pos, radius=[8])
        self.eval_bar.bind(size=self._update_rect, pos=self._update_rect)
        
        self.analysis_label = Label(
            text="Analysis: Equal position\nBest Move: --",
            size_hint_x=0.75,
            font_size='13sp',
            halign='left',
            valign='middle'
        )
        self.analysis_label.bind(size=self.analysis_label.setter('text_size'))
        
        top_panel.add_widget(self.eval_bar)
        top_panel.add_widget(self.analysis_label)
        main_layout.add_widget(top_panel)
        
        # 2. Board Grid
        self.board_container = BoxLayout(size_hint_y=0.55)
        self.board_widget = ChessBoardWidget(self)
        self.board_container.add_widget(self.board_widget)
        main_layout.add_widget(self.board_container)
        
        # 3. Quick Load / Action Panel
        action_panel = BoxLayout(orientation='horizontal', size_hint_y=0.08, spacing=5)
        self.fen_input = TextInput(
            text="",
            hint_text="Paste position FEN...",
            multiline=False,
            font_size='12sp',
            size_hint_x=0.5
        )
        load_fen_btn = Button(
            text="Load Position",
            size_hint_x=0.25,
            background_color=(0.2, 0.4, 0.7, 1),
            background_normal='',
            font_size='12sp'
        )
        load_fen_btn.bind(on_release=self.load_custom_fen)
        
        toggle_style_btn = Button(
            text="Toggle Pieces",
            size_hint_x=0.25,
            background_color=(0.4, 0.3, 0.6, 1),
            background_normal='',
            font_size='11sp'
        )
        toggle_style_btn.bind(on_release=self.toggle_piece_style)

        action_panel.add_widget(self.fen_input)
        action_panel.add_widget(load_fen_btn)
        action_panel.add_widget(toggle_style_btn)
        main_layout.add_widget(action_panel)
        
        # 4. Controller Toolbar
        controls = BoxLayout(orientation='horizontal', size_hint_y=0.12, spacing=4)
        
        btn_prev = Button(text="◀ Back", background_color=(0.25, 0.28, 0.33, 1), background_normal='', font_size='12sp')
        btn_prev.bind(on_release=self.step_backward)
        
        btn_next = Button(text="Next ▶", background_color=(0.25, 0.28, 0.33, 1), background_normal='', font_size='12sp')
        btn_next.bind(on_release=self.step_forward)
        
        btn_flip = Button(text="Flip ↺", background_color=(0.25, 0.28, 0.33, 1), background_normal='', font_size='12sp')
        btn_flip.bind(on_release=self.flip_board)
        
        btn_suggest = Button(text="Suggest 💡", background_color=(0.15, 0.55, 0.3, 1), background_normal='', font_size='12sp')
        btn_suggest.bind(on_release=self.trigger_suggest)
        
        btn_reset = Button(text="Reset", background_color=(0.65, 0.2, 0.2, 1), background_normal='', font_size='12sp')
        btn_reset.bind(on_release=self.reset_board)
        
        controls.add_widget(btn_prev)
        controls.add_widget(btn_next)
        controls.add_widget(btn_flip)
        controls.add_widget(btn_suggest)
        controls.add_widget(btn_reset)
        main_layout.add_widget(controls)
        
        self.run_engine_analysis()
        return main_layout

    def _update_rect(self, instance, value):
        self.eval_rect.pos = instance.pos
        self.eval_rect.size = instance.size

    def execute_move(self, move):
        self.board.push(move)
        self.history.append(move)
        self.redo_stack.clear()
        self.board_widget.update_board_draw()
        self.run_engine_analysis()

    def step_backward(self, instance):
        if self.history:
            move = self.history.pop()
            self.board.pop()
            self.redo_stack.append(move)
            self.board_widget.update_board_draw()
            self.run_engine_analysis()

    def step_forward(self, instance):
        if self.redo_stack:
            move = self.redo_stack.pop()
            self.board.push(move)
            self.history.append(move)
            self.board_widget.update_board_draw()
            self.run_engine_analysis()

    def flip_board(self, instance):
        self.board_widget.board_flipped = not self.board_widget.board_flipped
        self.board_widget.build_board()

    def reset_board(self, instance):
        self.board.reset()
        self.history.clear()
        self.redo_stack.clear()
        self.board_widget.update_board_draw()
        self.run_engine_analysis()

    def toggle_piece_style(self, instance):
        self.use_unicode_graphics = not self.use_unicode_graphics
        self.board_widget.update_board_draw()

    def load_custom_fen(self, instance):
        fen_str = self.fen_input.text.strip()
        if not fen_str:
            return
        try:
            self.board.set_fen(fen_str)
            self.history.clear()
            self.redo_stack.clear()
            self.board_widget.update_board_draw()
            self.run_engine_analysis()
        except ValueError:
            self.analysis_label.text = "Error: Invalid FEN entered."

    def trigger_suggest(self, instance):
        self.analysis_label.text = "Thinking..."
        Clock.schedule_once(self.run_deep_analysis, 0.05)

    def run_deep_analysis(self, dt):
        score, best_move = minimax(self.board, 4, -float('inf'), float('inf'), self.board.turn == chess.WHITE)
        self.display_analysis_results(score, best_move)

    def run_engine_analysis(self):
        score, best_move = minimax(self.board, 3, -float('inf'), float('inf'), self.board.turn == chess.WHITE)
        self.display_analysis_results(score, best_move)

    def display_analysis_results(self, score, best_move):
        formatted_score = score / 100.0
        if abs(score) >= 15000:
            eval_text = "M" if score > 0 else "-M"
        else:
            eval_text = f"+{formatted_score:.1f}" if formatted_score > 0 else f"{formatted_score:.1f}"
            
        self.eval_bar.text = eval_text
        
        if score > 50:
            self.eval_bar.color = (0.1, 0.1, 0.1, 1)
            self.eval_bg_color.rgba = (0.9, 0.9, 0.9, 1)
        elif score < -50:
            self.eval_bar.color = (1, 1, 1, 1)
            self.eval_bg_color.rgba = (0.1, 0.1, 0.1, 1)
        else:
            self.eval_bar.color = (1, 1, 1, 1)
            self.eval_bg_color.rgba = (0.2, 0.22, 0.26, 1)

        best_move_str = self.board.san(best_move) if best_move else "--"
        whos_turn = "White" if self.board.turn == chess.WHITE else "Black"
        
        status_text = f"Turn: {whos_turn}\n"
        if score > 150:
            status_text += "White is winning"
        elif score < -150:
            status_text += "Black is winning"
        else:
            status_text += "Equal position"
            
        status_text += f"\nBest Suggestion: {best_move_str}"
        self.analysis_label.text = status_text


if __name__ == '__main__':
    # Force mobile viewport aspect ratio if testing on desktop
    try:
        from kivy.config import Config
        Config.set('graphics', 'width', '360')
        Config.set('graphics', 'height', '640')
    except Exception:
        pass
    
    ChessAnalysisApp().run()
