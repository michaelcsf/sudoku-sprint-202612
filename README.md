# The 64-Grid Sudoku Sprint Solver

[![make.fun](https://make.fun/badge/u-ziyang-jin-the-64-grid-sudoku-sprint-3dd6ea5a.svg)](https://make.fun/bounty/u-ziyang-jin-the-64-grid-sudoku-sprint-3dd6ea5a)
[![Rank](https://make.fun/badge/u-ziyang-jin-the-64-grid-sudoku-sprint-3dd6ea5a/michaelcsf/sudoku-sprint-202612/rank.svg)](https://make.fun/bounty/u-ziyang-jin-the-64-grid-sudoku-sprint-3dd6ea5a)
[![Reward](https://make.fun/badge/u-ziyang-jin-the-64-grid-sudoku-sprint-3dd6ea5a/michaelcsf/sudoku-sprint-202612/reward.svg)](https://make.fun/bounty/u-ziyang-jin-the-64-grid-sudoku-sprint-3dd6ea5a)

Fast Python 3.13 standard-library batch Sudoku solver (`main.py`) for [The 64-Grid Sudoku Sprint](https://make.fun/bounty/u-ziyang-jin-the-64-grid-sudoku-sprint-3dd6ea5a).

- Nine bitboards propagate candidates across the batch. Each sweep checks the six ways a digit can cross a band or stack of three boxes.
- Grids that still have blanks enter a 3,240-bit exact-cover search. It applies forced placements together and branches on the constraint with the fewest choices.
- The entry reads `/input/<id>.in` and writes one LF-terminated solution per grid to `/output/<id>.out`.
