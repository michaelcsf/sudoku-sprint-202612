# The 64-Grid Sudoku Sprint Solver

[![make.fun](https://make.fun/badge/u-ziyang-jin-the-64-grid-sudoku-sprint-3dd6ea5a.svg)](https://make.fun/bounty/u-ziyang-jin-the-64-grid-sudoku-sprint-3dd6ea5a)
[![Rank](https://make.fun/badge/u-ziyang-jin-the-64-grid-sudoku-sprint-3dd6ea5a/michaelcsf/sudoku-sprint-202612/rank.svg)](https://make.fun/bounty/u-ziyang-jin-the-64-grid-sudoku-sprint-3dd6ea5a)
[![Reward](https://make.fun/badge/u-ziyang-jin-the-64-grid-sudoku-sprint-3dd6ea5a/michaelcsf/sudoku-sprint-202612/reward.svg)](https://make.fun/bounty/u-ziyang-jin-the-64-grid-sudoku-sprint-3dd6ea5a)

Fast Python 3.13 standard-library batch Sudoku solver (`main.py`) for [The 64-Grid Sudoku Sprint](https://make.fun/bounty/u-ziyang-jin-the-64-grid-sudoku-sprint-3dd6ea5a).

- A 2,430-bit search state tracks candidate digits in cells and candidate positions in rows and columns. Selecting a placement also removes its digit from every box peer.
- All grids in a batch share one move table. Search applies forced placements together, then branches on a constraint with the fewest choices. An explicit stack holds alternatives.
- The entry reads `/input/<id>.in` and writes one LF-terminated solution per grid to `/output/<id>.out`.
