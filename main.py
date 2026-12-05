import os


# The search state has 324 exact-cover columns. Each ten-bit field holds
# nine choices and the flag for an uncovered column.
UNIT = ((1 << 3240) - 1) // 1023
ACTIVE = UNIT << 9
FULL = UNIT * 1023
REPEAT = ((1 << 2430) - 1) // ((1 << 270) - 1)


def make_tables():
    groups = [512 << (10 * g) for g in range(27)]
    geometry = []
    lookup = [0] * 270
    for cell in range(81):
        row, col = divmod(cell, 9)
        box = 18 + row // 3 * 3 + col // 3
        j = 10 * row + col
        k = 90 + 10 * col + row
        m = 10 * box + 3 * (row % 3) + col % 3
        lookup[j] = lookup[k] = lookup[m] = cell
        sites = (1 << j) | (1 << k) | (1 << m)
        signature = sites | (1 << (270 + 10 * cell))
        groups[row] |= signature
        groups[9 + col] |= signature
        groups[box] |= signature
        geometry.append((j, k, m, sites))
    return groups, geometry, lookup


def search_cache():
    groups, geometry, lookup = make_tables()
    picks = [None] * 3240
    # Expand 27 unit signatures once. Selecting a digit plane then takes
    # one intersection shared by all four views of a placement.
    low = (1 << 270) - 1
    units = [(g & low) * REPEAT | ((g >> 270) * 511 << 2430) for g in groups]
    shape = [(FULL ^ (sites * REPEAT | (1023 << (2430 + 10 * i))),
              units[j // 10] | units[k // 10] | units[m // 10], j, k, m)
             for i, (j, k, m, sites) in enumerate(geometry)]
    cell_bits = ((1 << 810) - 1) // 1023
    planes = [(low << (270 * d)) | (cell_bits << (2430 + d)) for d in range(9)]

    def load(key):
        if key > 2430:
            cell, digit = divmod(key - 2431, 10)
        else:
            digit, slot = divmod(key - 1, 270)
            cell = lookup[slot]
        base, peers, j, k, m = shape[cell]
        entry = base ^ (peers & planes[digit]), base
        shift = 1 + 270 * digit
        picks[shift + j] = picks[shift + k] = picks[shift + m] = entry
        picks[2431 + 10 * cell + digit] = entry
        return entry

    return picks, load


def search(state, picks, load):
    while True:
        active = state & ACTIVE
        less = state - UNIT
        if less & ACTIVE != active:
            return 0
        if not active:
            return state
        extra = state & less
        less = extra - UNIT
        forced = active & ~less
        if forced:
            forced = state & (forced - (forced >> 9))
            while forced:
                key = forced.bit_length()
                keep, cell = picks[key] or load(key)
                state &= keep
                forced &= cell
        else:
            extra &= less
            while not (group := active & ~(extra - UNIT)):
                extra &= extra - UNIT
            offset = group.bit_length() - 10
            options = (state >> offset) & 511
            while options:
                bit = options & -options
                options ^= bit
                key = offset + bit.bit_length()
                child = state & (picks[key] or load(key))[0]
                if not options:
                    state = child
                    break
                solved = search(child, picks, load)
                if solved:
                    return solved


# Three hex nibbles per cell give each candidate mask a separate guard bit.
INPUT = [bytes.maketrans(b'0123456789', column) for column in
         (b'1000000001', b'f000012480', b'f124800000')]
DIGIT = bytes.maketrans(b'0124936da5', b'0123456789')
ORDER = [27 * b + 3 * s + 9 * r + c for r in range(3) for c in range(3)
         for b in range(3) for s in range(3)]


def support(a, b, c, step, first):
    pair = first | (first << step)
    twice = step + step

    def left(x):
        return ((x >> step) & pair) | ((x & first) << twice)

    def right(x):
        return ((x & pair) << step) | ((x >> twice) & first)

    # A digit crosses three boxes in one of six orders. Each mask
    # evaluates three orders, one for each possible starting box.
    even = a & left(b) & right(c)
    odd = a & right(b) & left(c)
    return even | odd, right(even) | left(odd), left(even) | right(odd)


def propagate(lines):
    n = len(lines)
    raw = b''.join(lines)
    digits = b''.join(raw[i::81] for i in ORDER)
    packed = bytearray(243 * n)
    for j, table in enumerate(INPUT):
        packed[j::3] = digits.translate(table)
    width = 27 * n
    slots = [int(packed[i:i + width], 16) for i in range(0, len(packed), width)]
    step = 12 * n
    band = 3 * step
    strip = (1 << step) - 1
    first = strip | (strip << band) | (strip << (2 * band))
    top = (1 << band) - 1
    unit = ((1 << (9 * step)) - 1) // 4095
    guard = unit << 9
    bias = guard - unit

    while True:
        a, b, c, d, e, f, g, h, i = slots
        r, s, t = support(a | b | c, d | e | f, g | h | i, step, first)
        u, v, w = support(a | d | g, b | e | h, c | f | i, band, top)
        rows = (r, r, r, s, s, s, t, t, t)
        cols = (u, v, w) * 3
        only_r = (r & ~(s | t),) * 3 + (s & ~(r | t),) * 3 + (t & ~(r | s),) * 3
        only_c = (u & ~(v | w), v & ~(u | w), w & ~(u | v)) * 3
        possible = [p & row & col for p, row, col in zip(slots, rows, cols)]
        multiple = [((p & (p - unit)) + bias) & guard for p in possible]
        if not any(multiple):
            slots = possible
            break
        # A singleton cell or a digit pinned to both coordinates of its
        # box is forced. Remove that digit from the other eight positions.
        fixed = [(row & col) | (p & ~(m - (m >> 9)))
                 for p, m, row, col in zip(possible, multiple, only_r, only_c)]
        a, b, c, d, e, f, g, h, i = fixed
        taken = a | b | c | d | e | f | g | h | i
        used = [(value + bias) & guard for value in fixed]
        new = [f | (p & ~(taken | (u - (u >> 9)))) for f, p, u in zip(fixed, possible, used)]
        if new == slots:
            break
        slots = new

    # Multiplying a singleton by 309 gives a different high nibble for
    # each digit. Overflow from one lane ends below this nibble in the next.
    high = unit * 0xf00
    values = ''.join(format(((p & ~(m - (m >> 9))) * 309) & high, f'0{width}x')[::3]
                     for p,m in zip(slots, multiple)).encode().translate(DIGIT)
    result = bytearray(len(raw))
    for j, cell in enumerate(ORDER):
        result[cell::81] = values[n * j:n * (j + 1)]
    return [result[i:i + 81] for i in range(0, len(raw), 81)]


def solve_batch(lines):
    if not lines:
        return []
    answers = propagate(lines)
    picks = None
    for i, grid in enumerate(answers):
        if 48 in grid:
            if picks is None:
                picks, load = search_cache()
            state = FULL
            for cell, digit in enumerate(grid):
                if digit != 48:
                    key = 2431 + 10 * cell + digit - 49
                    state &= (picks[key] or load(key))[0]
            solved = search(state, picks, load) >> 2430
            answers[i] = bytes(48 + ((solved >> offset) & 511).bit_length()
                               for offset in range(0, 810, 10))
    return answers


def main():
    src = os.environ.get('MAKEFUN_INPUT_DIR', '/input')
    dst = os.environ.get('MAKEFUN_OUTPUT_DIR', '/output')
    name = os.listdir(src)[0]
    with open(src + '/' + name, 'rb', buffering=0) as stream:
        answers = solve_batch(stream.read().splitlines()[1:])
    with open(dst + '/' + name[:-3] + '.out', 'wb', buffering=0) as stream:
        stream.write(b'\n'.join(answers) + (b'\n' if answers else b''))


if __name__ == '__main__':
    main()
