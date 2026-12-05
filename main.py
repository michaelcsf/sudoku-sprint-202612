import os


# Each exact-cover column has nine option bits and one active bit.
# The four views are row/digit, column/digit, box/digit, and cell.
UNIT = ((1 << 3240) - 1) // 1023
ACTIVE = UNIT << 9
FULL = (1 << 3240) - 1


def make_tables():
    repeat = ((1 << 90) - 1) // 1023
    unit_places = [0] * 27
    unit_cells = [0] * 27
    geometry = []
    for cell in range(81):
        row, col = divmod(cell, 9)
        box = row // 3 * 3 + col // 3
        pos = row % 3 * 3 + col % 3
        cell_bit = 1 << (2430 + 10 * cell)
        places = ((1 << (90 * row + col)) | (1 << (810 + 90 * col + row))
                  | (1 << (1620 + 90 * box + pos)))
        groups = (row, 9 + col, 18 + box)
        for group in groups:
            unit_places[group] |= places
            unit_cells[group] |= cell_bit
        geometry.append((groups, pos, cell_bit, places))

    # All nine digits share the same geometry at different bit offsets.
    domains = []
    for group in range(27):
        places = unit_places[group] | (512 << (90 * group))
        cells = unit_cells[group]
        domains.append([(places << (10 * d)) | (cells << d) for d in range(9)])

    picks = [0] * 3240
    given_masks = []
    for cell, (groups, pos, cell_bit, places) in enumerate(geometry):
        row, col = divmod(cell, 9)
        row_group, col_group, box_group = groups
        row_masks, col_masks, box_masks = (domains[g] for g in groups)
        free = FULL ^ (places * repeat | cell_bit * 1023)
        for d in range(9):
            shift = 10 * d
            # Remove all conflicting placements, preserving the chosen one
            # in each of its four newly covered columns.
            remove = free & ~(row_masks[d] | col_masks[d] | box_masks[d])
            keep = remove | (places << shift) | (cell_bit << d)
            entry = keep, remove
            picks[90 * row_group + shift + col + 1] = entry
            picks[90 * col_group + shift + row + 1] = entry
            picks[90 * box_group + shift + pos + 1] = entry
            picks[2430 + 10 * cell + d + 1] = entry
            given_masks.append(keep)
    return picks, given_masks


def search(state, picks):
    while True:
        active = state & ACTIVE
        fewer = state - UNIT
        if fewer & ACTIVE != active:
            return 0
        extra = state & fewer
        fewer = extra - UNIT
        forced = active & ~fewer
        if forced:
            # Expand lane flags to their nine option bits. Each forced
            # column contributes a single bit indexing a placement.
            forced = state & (forced - (forced >> 9))
            while forced:
                keep, remove = picks[forced.bit_length()]
                state &= keep
                forced &= remove
            continue
        if not active:
            return state
        third = extra & fewer
        two = active & ~(third - UNIT)
        narrowest = two
        while not narrowest:
            third &= third - UNIT
            narrowest = active & ~(third - UNIT)
        offset = narrowest.bit_length() - 10
        options = (state >> offset) & 511
        if two:
            low = options & -options
            high = options ^ low
            left = state & picks[offset + low.bit_length()][0]
            right = state & picks[offset + high.bit_length()][0]
            if left.bit_count() < right.bit_count():
                left, right = right, left
            solved = search(left, picks)
            if solved:
                return solved
            state = right
            continue
        while options:
            bit = options & -options
            options ^= bit
            child = state & picks[offset + bit.bit_length()][0]
            if not options:
                state = child
                break
            solved = search(child, picks)
            if solved:
                return solved


# Lanes in each of nine bitboards hold the same position in every box.
# A 16-bit lane can be packed/unpacked using byte slices.
LOW = bytes(255 if d == 48 else 1 << (d - 49) if 49 <= d <= 56 else 0
            for d in range(256))
HIGH = bytes(int(d in (48, 57)) for d in range(256))
FORMAT = bytes(48 if d & (d - 1) else 48 + (d.bit_length() or 9)
               for d in range(256))
ORDER = [27 * band + 3 * stack + 9 * row + col for row in range(3)
         for col in range(3) for band in range(3) for stack in range(3)]


def support(a, b, c, left, right):
    # A digit visits the three boxes in one of six orders. Each rotation
    # evaluates three permutations, one for each possible starting box.
    even = a & left(b) & right(c)
    odd = a & right(b) & left(c)
    return even | odd, right(even) | left(odd), left(even) | right(odd)


def propagate(lines):
    n = len(lines)
    raw = b''.join(lines)
    digits = b''.join(raw[i::81] for i in ORDER)
    packed = bytearray(162 * n)
    packed[::2] = digits.translate(LOW)
    packed[1::2] = digits.translate(HIGH)
    width = 18 * n
    slots = [int.from_bytes(packed[i:i + width], 'little')
             for i in range(0, len(packed), width)]

    step = 16 * n
    band = 3 * step
    mask = (1 << (9 * step)) - 1
    strip = (1 << step) - 1
    first = strip | (strip << band) | (strip << (2 * band))
    pair = first | (first << step)
    top = (1 << band) - 1
    unit = mask // 65535
    guard = unit << 9
    bias = guard - unit

    def west(x):
        return ((x >> step) & pair) | ((x & first) << (2 * step))

    def east(x):
        return ((x & pair) << step) | ((x >> (2 * step)) & first)

    def north(x):
        return (x >> band) | ((x & top) << (2 * band))

    def south(x):
        return ((x << band) & mask) | (x >> (2 * band))

    while True:
        a, b, c, d, e, f, g, h, i = slots
        r, s, t = support(a | b | c, d | e | f, g | h | i, west, east)
        u, v, w = support(a | d | g, b | e | h, c | f | i, north, south)
        rows = (r, r, r, s, s, s, t, t, t)
        cols = (u, v, w) * 3
        possible = [p & row & col for p, row, col in zip(slots, rows, cols)]
        # If both coordinates of a digit in a box are determined, its
        # intersection is forced even when the cell has other candidates.
        only_rows = (r & ~(s | t),) * 3 + (s & ~(r | t),) * 3 + (t & ~(r | s),) * 3
        only_cols = (u & ~(v | w), v & ~(u | w), w & ~(u | v)) * 3
        fixed = []
        multiple = []
        for p, row, col in zip(possible, only_rows, only_cols):
            extra = p & (p - unit)
            many = (extra + bias) & guard
            multiple.append(many)
            fixed.append((row & col) | (p & ~(many - (many >> 9))))
        if not any(multiple):
            slots = possible
            break
        a, b, c, d, e, f, g, h, i = fixed
        taken = a | b | c | d | e | f | g | h | i
        updated = []
        for p, value in zip(possible, fixed):
            used = (value + bias) & guard
            updated.append(value | (p & ~(taken | (used - (used >> 9)))))
        if updated == slots:
            break
        slots = updated

    # Mark ambiguous lanes with two low bits before translating back to
    # ASCII. A singleton nine has a zero low byte and decodes as '9'.
    values = b''.join((p | ((m >> 9) * 3)).to_bytes(width, 'little')[::2]
                      for p, m in zip(slots, multiple)).translate(FORMAT)
    result = bytearray(len(raw))
    for j, cell in enumerate(ORDER):
        result[cell::81] = values[n * j:n * (j + 1)]
    return [bytes(result[i:i + 81]) for i in range(0, len(result), 81)]


def solve_batch(lines):
    answers = propagate(lines)
    tables = None
    for i, grid in enumerate(answers):
        if b'0' in grid:
            if tables is None:
                tables = make_tables()
            picks, givens = tables
            state = FULL
            for cell, digit in enumerate(grid):
                if digit != 48:
                    state &= givens[cell * 9 + digit - 49]
            solution = search(state, picks) >> 2430
            answers[i] = bytes(48 + ((solution >> shift) & 511).bit_length()
                               for shift in range(0, 810, 10))
    return answers


def main():
    input_dir = os.environ.get('MAKEFUN_INPUT_DIR', '/input')
    output_dir = os.environ.get('MAKEFUN_OUTPUT_DIR', '/output')
    name = os.listdir(input_dir)[0]
    with open(input_dir + '/' + name, 'rb') as source:
        grids = source.read().splitlines()[1:]
    with open(output_dir + '/' + name[:-3] + '.out', 'wb') as target:
        target.write(b'\n'.join(solve_batch(grids)) + b'\n')


if __name__ == '__main__':
    main()
