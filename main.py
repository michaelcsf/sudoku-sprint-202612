import os


# The high bit of each ten-bit field marks an uncovered constraint. The
# lower nine bits are digits in a cell, or positions for a digit in a line.
SPAN = 180
CELL_START = 9 * SPAN
UNIT = ((1 << 2430) - 1) // 1023
ACTIVE = UNIT << 9
FULL = UNIT * 1023
REPEAT = ((1 << CELL_START) - 1) // ((1 << SPAN) - 1)
LENGTH = b'\0' + b''.join([bytes([n]) * (1 << (n - 1)) for n in range(1, 10)])


def search_tables():
    # Store row and column positions in the low 180 bits, followed by one
    # bit per cell in ten-bit fields. A box contributes conflicts in both views.
    units = [512 << (10 * k) for k in range(18)] + [0] * 9
    records = []
    for cell in range(81):
        row, col = divmod(cell, 9)
        box = 18 + 3 * (row // 3) + col // 3
        r = 10 * row + col
        c = 90 + 10 * col + row
        sites = (1 << r) | (1 << c)
        membership = sites | (1 << (SPAN + 10 * cell))
        units[row] |= membership
        units[9 + col] |= membership
        units[box] |= membership
        records.append((r, c, sites, row, 9 + col, box))

    picks = [None] * 2431
    givens = []
    for cell, (r, c, sites, row, col, box) in enumerate(records):
        peers = units[row] | units[col] | units[box]
        positions = peers & ((1 << SPAN) - 1)
        cells = (peers >> SPAN) << CELL_START
        start = CELL_START + 10 * cell
        clear = FULL ^ (sites * REPEAT | (1023 << start))
        masks = [clear ^ ((positions << (SPAN * d)) | (cells << d)) for d in range(9)]
        entries = [(mask, clear) for mask in masks]
        picks[1 + r:CELL_START:SPAN] = picks[1 + c:CELL_START:SPAN] = entries
        picks[1 + start:10 + start] = entries
        givens.append(masks)
    return picks, givens


def search(state, picks, length=LENGTH):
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
            k = length[options]
            pending.append(state & picks[offset + k][0])
            options ^= 1 << (k - 1)
        first = state & picks[offset + length[options & -options]][0]
        second = state & picks[offset + length[options]][0]
        if first.bit_count() < second.bit_count():
            first, second = second, first
        pending.append(second)
        state = first


ASCII = bytes.maketrans(bytes((0, 1, 2, 4, 8, 16, 32, 64, 128)), b'912345678')


def format_grid(cells):
    # Four ten-bit cells span five bytes. The low byte identifies every
    # singleton, including digit nine whose low byte is zero.
    result = bytearray(81)
    result[::4] = cells.to_bytes(102, 'little')[::5].translate(ASCII)
    for phase in (1, 2, 3):
        result[phase::4] = (cells >> (10 * phase)).to_bytes(100, 'little')[::5].translate(ASCII)
    return result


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
