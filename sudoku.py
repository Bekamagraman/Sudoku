#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# Sudoku – Egérrel irányítható, hibajelzős, megoldás gombos magyar kiadás.

import random as _sudoku_random
import tkinter as _tk
from tkinter import messagebox as _messagebox

# --- Szabályos Sudoku generáló háttér ---

DIFFICULTIES = {
    "Könnyű": {"min_clues": 48, "max_clues": 52},
    "Közepes": {"min_clues": 32, "max_clues": 36},
}

_SDK_ALL = (1 << 9) - 1
_SDK_ROWS = tuple(tuple(row * 9 + col for col in range(9)) for row in range(9))
_SDK_COLS = tuple(tuple(row * 9 + col for row in range(9)) for col in range(9))
_SDK_BOXES = tuple(
    tuple((box_row * 3 + row) * 9 + box_col * 3 + col for row in range(3) for col in range(3))
    for box_row in range(3) for box_col in range(3)
)
_SDK_UNITS = _SDK_ROWS + _SDK_COLS + _SDK_BOXES
_SDK_ROW_OF = tuple(index // 9 for index in range(81))
_SDK_COL_OF = tuple(index % 9 for index in range(81))
_SDK_BOX_OF = tuple(index // 27 * 3 + index % 9 // 3 for index in range(81))
_SDK_BITS = tuple(tuple(1 << bit for bit in range(9) if mask & (1 << bit)) for mask in range(512))
_SDK_SIZES = tuple(len(bits) for bits in _SDK_BITS)

def _sdk_masks(values):
    rows, cols, boxes = [0] * 9, [0] * 9, [0] * 9
    for index, value in enumerate(values):
        if not value:
            continue
        bit = 1 << (value - 1)
        row, col, box = _SDK_ROW_OF[index], _SDK_COL_OF[index], _SDK_BOX_OF[index]
        if (rows[row] | cols[col] | boxes[box]) & bit:
            return None
        rows[row] |= bit
        cols[col] |= bit
        boxes[box] |= bit
    return rows, cols, boxes

def _sdk_search(board, limit=2, rng=None):
    values = list(board)
    occupied = _sdk_masks(values)
    if occupied is None or limit <= 0:
        return 0, None
    rows, cols, boxes = occupied
    empty = [index for index, value in enumerate(values) if not value]
    if rng is not None:
        rng.shuffle(empty)
    total = len(empty)
    solution_count = 0
    first_solution = None

    def visit(depth):
        nonlocal solution_count, first_solution
        if depth == total:
            solution_count += 1
            if first_solution is None:
                first_solution = values.copy()
            return solution_count >= limit

        best_position, best_mask, best_size = depth, 0, 10
        for position in range(depth, total):
            index = empty[position]
            mask = _SDK_ALL & ~(rows[_SDK_ROW_OF[index]] | cols[_SDK_COL_OF[index]] | boxes[_SDK_BOX_OF[index]])
            size = _SDK_SIZES[mask]
            if not size:
                return False
            if size < best_size:
                best_position, best_mask, best_size = position, mask, size
                if size == 1:
                    break

        empty[depth], empty[best_position] = empty[best_position], empty[depth]
        index = empty[depth]
        row, col, box = _SDK_ROW_OF[index], _SDK_COL_OF[index], _SDK_BOX_OF[index]
        choices = _SDK_BITS[best_mask]
        if rng is not None and len(choices) > 1:
            choices = list(choices)
            rng.shuffle(choices)
        stopped = False
        for bit in choices:
            values[index] = bit.bit_length()
            rows[row] |= bit
            cols[col] |= bit
            boxes[box] |= bit
            stopped = visit(depth + 1)
            rows[row] ^= bit
            cols[col] ^= bit
            boxes[box] ^= bit
            values[index] = 0
            if stopped:
                break
        empty[depth], empty[best_position] = empty[best_position], empty[depth]
        return stopped

    visit(0)
    return solution_count, first_solution

def generate_valid_puzzle(difficulty, seed=None):
    rng = _sudoku_random.Random(seed)
    settings = DIFFICULTIES[difficulty]
    _, solution = _sdk_search([0] * 81, limit=1, rng=rng)
    puzzle = solution.copy()
    target = rng.randint(settings["min_clues"], settings["max_clues"])
    positions = list(range(81))
    rng.shuffle(positions)
    clues = 81

    for index in positions:
        if clues <= target:
            break
        saved = puzzle[index]
        puzzle[index] = 0
        if _sdk_search(puzzle, limit=2)[0] != 1:
            puzzle[index] = saved
            continue
        clues -= 1
    return puzzle, solution

def get_conflicts(board):
    bad = set()
    for unit in _SDK_UNITS:
        seen = {}
        for index in unit:
            val = board[index]
            if not val:
                continue
            if val in seen:
                bad.add(seen[val])
                bad.add(index)
            else:
                seen[val] = index
    return bad


# --- Grafikus Felület ---

class SudokuGame:
    def __init__(self, puzzle, solution, difficulty):
        self.puzzle = list(puzzle)
        self.solution = list(solution)
        self.board = self.puzzle.copy()
        self.difficulty = difficulty

    def make_move(self, index, value):
        if self.puzzle[index] != 0:
            return False  # Kezdő számot nem módosítunk
        self.board[index] = value
        return True

    def reveal(self):
        self.board = self.solution.copy()

    @property
    def completed(self):
        return self.board == self.solution


class SudokuApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Sudoku - Magyar Kiadás")
        self.root.geometry("520x720")
        self.root.minsize(520, 720)
        self.root.configure(bg="#edf2f7")

        self.difficulty_var = _tk.StringVar(value="Könnyű")
        self.game = None
        self.selected = None
        self.num_buttons = []
        self.remaining_labels = []

        self.create_widgets()
        self.new_game()

    def create_widgets(self):
        main_frame = _tk.Frame(self.root, bg="#edf2f7")
        main_frame.pack(fill=_tk.BOTH, expand=True, padx=15, pady=15)

        # Felső sáv
        top_frame = _tk.Frame(main_frame, bg="#edf2f7")
        top_frame.pack(fill=_tk.X, pady=(0, 8))

        _tk.Label(top_frame, text="Nehézség:", font=("Segoe UI", 10, "bold"), bg="#edf2f7", fg="#182941").pack(side=_tk.LEFT, padx=2)
        
        for diff in ["Könnyű", "Közepes"]:
            _tk.Radiobutton(
                top_frame, text=diff, variable=self.difficulty_var, value=diff, 
                font=("Segoe UI", 9), bg="#edf2f7", selectcolor="#c6dcff"
            ).pack(side=_tk.LEFT, padx=2)

        _tk.Button(
            top_frame, text="Új Játék", command=self.new_game, 
            font=("Segoe UI", 9, "bold"), bg="#285fce", fg="white", padx=8, pady=2, relief="flat"
        ).pack(side=_tk.RIGHT, padx=2)

        # Státusz
        self.status_var = _tk.StringVar(value="Kattints egy mezőre, majd alul a számra!")
        _tk.Label(main_frame, textvariable=self.status_var, font=("Segoe UI", 10), bg="#edf2f7", fg="#5d7189", anchor="w").pack(fill=_tk.X, pady=(0, 5))

        # Tábla
        board_card = _tk.Frame(main_frame, bg="#ffffff", padx=6, pady=6)
        board_card.pack()

        self.canvas = _tk.Canvas(board_card, width=450, height=450, highlightthickness=0, bg="#ffffff", cursor="hand2")
        self.canvas.pack()
        self.canvas.bind("<Button-1>", self._board_click)

        # Alsó számok panel (1-9)
        bottom_panel = _tk.Frame(main_frame, bg="#edf2f7", pady=10)
        bottom_panel.pack(fill=_tk.X)

        numbers_frame = _tk.Frame(bottom_panel, bg="#edf2f7")
        numbers_frame.pack(anchor="center")

        for i in range(1, 10):
            col_f = _tk.Frame(numbers_frame, bg="#edf2f7", padx=2)
            col_f.pack(side=_tk.LEFT)

            btn = _tk.Button(
                col_f, text=str(i), font=("Segoe UI", 11, "bold"), width=3,
                bg="#e8eef8", fg="#182941", activebackground="#c6dcff",
                command=lambda val=i: self.input_number(val), relief="flat"
            )
            btn.pack(anchor="center")
            self.num_buttons.append(btn)

            lbl_rem = _tk.Label(col_f, text="9 db", font=("Segoe UI", 8), bg="#edf2f7", fg="#5d7189")
            lbl_rem.pack(anchor="center", pady=(2, 0))
            self.remaining_labels.append(lbl_rem)

        # Műveleti gombok alul
        action_frame = _tk.Frame(main_frame, bg="#edf2f7", pady=5)
        action_frame.pack(fill=_tk.X)

        _tk.Button(
            action_frame, text="Mező Törlése", command=self.erase_cell,
            font=("Segoe UI", 9, "bold"), bg="#d9534f", fg="white", relief="flat", padx=8, pady=5
        ).pack(side=_tk.LEFT)

        _tk.Button(
            action_frame, text="Megoldás", command=self.reveal_solution,
            font=("Segoe UI", 9, "bold"), bg="#f0ad4e", fg="white", relief="flat", padx=8, pady=5
        ).pack(side=_tk.LEFT, padx=5)

        _tk.Button(
            action_frame, text="Ellenőrzés", command=self.check_solution, 
            font=("Segoe UI", 9, "bold"), bg="#167557", fg="white", relief="flat", padx=8, pady=5
        ).pack(side=_tk.RIGHT)

    def new_game(self):
        diff = self.difficulty_var.get()
        puz, sol = generate_valid_puzzle(diff)
        self.game = SudokuGame(puz, sol, diff)
        self.selected = next((i for i, n in enumerate(self.game.board) if n == 0), 0)
        self.status_var.set(f"Új {diff.lower()} játék elindítva. Jó szórakozást!")
        self._render()

    def _render(self):
        if not self.game:
            return
        canvas = self.canvas
        canvas.delete("all")
        size = 450
        step = size / 9
        game = self.game

        selected_val = game.board[self.selected] if self.selected is not None else 0
        conflicts = get_conflicts(game.board)

        for index, value in enumerate(game.board):
            r, col = divmod(index, 9)
            left, top = col * step, r * step
            
            bg = "#ffffff"
            if selected_val and value == selected_val:
                bg = "#dce9ff"
            if index == self.selected:
                bg = "#c6dcff"

            canvas.create_rectangle(left, top, left + step, top + step, fill=bg, outline="#c6d2e2")

            if value:
                if index in conflicts:
                    color = "#c33245"
                else:
                    color = "#182941" if game.puzzle[index] != 0 else "#285fce"
                
                weight = "bold" if game.puzzle[index] != 0 else "normal"
                canvas.create_text(left + step / 2, top + step / 2, text=str(value), fill=color, font=("Segoe UI", 18, weight))

        for line in range(10):
            thick = 3 if line % 3 == 0 else 1
            color = "#516785" if line % 3 == 0 else "#c6d2e2"
            canvas.create_line(line * step, 0, line * step, size, fill=color, width=thick)
            canvas.create_line(0, line * step, size, line * step, fill=color, width=thick)

        for num in range(1, 10):
            count = 9 - game.board.count(num)
            lbl = self.remaining_labels[num - 1]
            if count == 0:
                lbl.config(text="Kész", fg="#167557")
            else:
                lbl.config(text=f"{count} db", fg="#5d7189")

    def _board_click(self, event):
        size = 450
        if 0 <= event.x < size and 0 <= event.y < size:
            c = int(event.x * 9 / size)
            r = int(event.y * 9 / size)
            self.selected = r * 9 + c
            if self.game.puzzle[self.selected] != 0:
                self.status_var.set(f"Kezdő szám (nem módosítható).")
            else:
                self.status_var.set(f"Kijelölve: {r+1}. sor, {c+1}. oszlop. Kattints alul a számra!")
            self._render()

    def input_number(self, val):
        if not self.game or self.game.completed:
            return
        if self.selected is None:
            self.status_var.set("Előbb kattints rá egy mezőre a táblán!")
            return
        if self.game.puzzle[self.selected] != 0:
            self.status_var.set("Ez egy kezdő szám, nem írhatod felül!")
            return
        
        if self.game.make_move(self.selected, val):
            self.status_var.set(f"Sikeresen beírva: {val}")
            self._render()

    def erase_cell(self):
        if not self.game or self.game.completed:
            return
        if self.selected is None:
            return
        if self.game.puzzle[self.selected] != 0:
            self.status_var.set("Kezdő számot nem törölhetsz!")
            return
        
        if self.game.make_move(self.selected, 0):
            self.status_var.set("Mező törölve.")
            self._render()

    def reveal_solution(self):
        if not self.game:
            return
        if _messagebox.askyesno("Megoldás", "Biztosan meg akarod mutatni a teljes megoldást?"):
            self.game.reveal()
            self.status_var.set("A teljes megoldás felfedve.")
            self._render()

    def check_solution(self):
        if self.game.completed:
            _messagebox.showinfo("Gratulálok!", "Sikeresen kitöltötted a Sudokut!")
        else:
            conflicts = get_conflicts(self.game.board)
            if conflicts:
                _messagebox.showwarning("Hibák", f"Hiba található a táblán ({len(conflicts)} hibás mező pirossal jelölve).")
            else:
                correct = sum(1 for i in range(81) if self.game.board[i] == self.game.solution[i] and self.game.board[i] != 0)
                _messagebox.showinfo("Állapot", f"Helyes elemek száma: {correct}/81. Még nincsen kész.")


if __name__ == "__main__":
    root = _tk.Tk()
    app = SudokuApp(root)
    root.mainloop()