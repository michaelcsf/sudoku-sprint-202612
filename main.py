import os


# The high bit of each ten-bit field marks an uncovered constraint. The
# lower nine bits are digits in a cell, or positions for a digit in a line.
SPAN = 180
CELL_START = 9 * SPAN
UNIT = ((1 << 2430) - 1) // 1023
ACTIVE = UNIT << 9
FULL = UNIT * 1023
REPEAT = ((1 << CELL_START) - 1) // ((1 << SPAN) - 1)
CELL_UNITS = ((1 << 810) - 1) // 1023
LINE_BITS = (1 << SPAN) - 1
DIGIT_MASKS = [(LINE_BITS << (SPAN * digit)) | (CELL_UNITS << (CELL_START + digit))
               for digit in range(9)]
ROW = ((1 << 90) - 1) // 1023
COLUMN = ((1 << 810) - 1) // ((1 << 90) - 1)
TRIPLE = 1 + (1 << 10) + (1 << 20)
BOX = TRIPLE * (1 + (1 << 90) + (1 << 180))


def footprint(rows, columns, cells):
    return ((rows | (columns << 90)) * REPEAT) | ((cells * 511) << CELL_START)


def search_tables():
    # The same 27 houses supply the peer geometry for every digit.
    rows = [footprint(1023 << (10 * r), ROW << r, ROW << (90 * r)) for r in range(9)]
    cols = [footprint(ROW << c, 1023 << (10 * c), COLUMN << (10 * c)) for c in range(9)]
    boxes = [footprint(7 * TRIPLE << (30 * band + 3 * stack),
                       7 * TRIPLE << (30 * stack + 3 * band),
                       BOX << (270 * band + 30 * stack))
             for band in range(3) for stack in range(3)]
    picks = [None] * 2431
    givens = []
    for cell in range(81):
        row, col = divmod(cell, 9)
        r, c = 10 * row + col, 90 + 10 * col + row
        sites = (1 << r) | (1 << c)
        shape = rows[row] | cols[col] | boxes[3 * (row // 3) + col // 3]
        start = CELL_START + 10 * cell
        clear = FULL ^ (sites * REPEAT | (1023 << start))
        masks = [clear ^ (shape & digit) for digit in DIGIT_MASKS]
        entries = [(mask, clear) for mask in masks]
        picks[1 + r:CELL_START:SPAN] = picks[1 + c:CELL_START:SPAN] = entries
        picks[1 + start:10 + start] = entries
        givens.append(masks)
    return picks, givens


def search(state, picks):
    pending = []
    while True:
        active = state & ACTIVE
        fewer = state - UNIT
        if fewer & ACTIVE != active:
            if not pending:
                return 0
            state = pending.pop()
            continue
        if not active:
            return state
        extra = state & fewer
        fewer = extra - UNIT
        forced = active & ~fewer
        if forced:
            # Remove duplicate reports of the same placement across views.
            moves = state & (forced - (forced >> 9))
            while moves:
                keep, cell = picks[moves.bit_length()]
                state &= keep
                moves &= cell
            continue

        extra &= fewer
        while not (group := active & ~(extra - UNIT)):
            extra &= extra - UNIT
        offset = group.bit_length() - 10
        options = (state >> offset) & 511
        # Defer all but the two lowest digits for wider domains.
        while options.bit_count() > 2:
            k = options.bit_length()
            pending.append(state & picks[offset + k][0])
            options ^= 1 << (k - 1)
        first = state & picks[offset + (options & -options).bit_length()][0]
        second = state & picks[offset + options.bit_length()][0]
        if first.bit_count() < second.bit_count():
            first, second = second, first
        pending.append(second)
        state = first


ASCII = bytes.maketrans(bytes((0, 1, 2, 4, 8, 16, 32, 64, 128)), b'912345678')
BLOCKS = ((1 << 840) - 1) // ((1 << 40) - 1)
EVEN_BYTES = BLOCKS * (255 | (255 << 20))
ODD_BYTES = EVEN_BYTES << 10
FIRST_PAIR = BLOCKS * 65535
SECOND_PAIR = FIRST_PAIR << 20
PADDING = (BLOCKS * (255 << 32)) & ((1 << 800) - 1)


def format_grid(cells):
    # Compact each four-cell group into four bytes. A singleton's low byte
    # is zero only for nine, so 0xff can mark the spare fifth byte for removal.
    pairs = (cells & EVEN_BYTES) | ((cells & ODD_BYTES) >> 2)
    packed = (pairs & FIRST_PAIR) | ((pairs & SECOND_PAIR) >> 4) | PADDING
    return packed.to_bytes(101, 'little').translate(ASCII, b'\xff')


def solve_batch(lines):
    answers = []
    picks = None
    for grid in lines:
        if 48 not in grid and 46 not in grid:
            answers.append(grid)
            continue
        if picks is None:
            picks, givens = search_tables()
        state = FULL
        for digit, masks in zip(grid, givens):
            if digit >= 49:
                state &= masks[digit - 49]
        answers.append(format_grid(search(state, picks) >> CELL_START))
    return answers


def main():
    src = os.environ.get('MAKEFUN_INPUT_DIR', '/input')
    dst = os.environ.get('MAKEFUN_OUTPUT_DIR', '/output')
    name = os.listdir(src)[0]
    with open(src + '/' + name, 'rb', buffering=0) as stream:
        answers = solve_batch(stream.read().split()[1:])
    with open(dst + '/' + name[:-3] + '.out', 'wb', buffering=0) as stream:
        stream.write(b'\n'.join(answers) + (b'\n' if answers else b''))


if __name__ == '__main__':
    main()
