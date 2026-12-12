"""The rules of Tetris, kept apart from the drawing so they can be tested."""

from random import shuffle

COLS, ROWS = 10, 20
HIDDEN = 2  # rows above the top of the well where new pieces appear

# Each piece is four squares (column, row) in its spawn position.
SHAPES = {
    "I": ((0, 1), (1, 1), (2, 1), (3, 1)),
    "O": ((1, 0), (2, 0), (1, 1), (2, 1)),
    "T": ((1, 0), (0, 1), (1, 1), (2, 1)),
    "S": ((1, 0), (2, 0), (0, 1), (1, 1)),
    "Z": ((0, 0), (1, 0), (1, 1), (2, 1)),
    "J": ((0, 0), (0, 1), (1, 1), (2, 1)),
    "L": ((2, 0), (0, 1), (1, 1), (2, 1)),
}
BOX = {"I": 4, "O": 4}  # size of the square each piece turns inside; others 3

# Where to try a turned piece if its own spot is blocked.
KICKS = ((0, 0), (-1, 0), (1, 0), (0, -1), (-2, 0), (2, 0), (-1, -1), (1, -1))

LINE_POINTS = (0, 100, 300, 500, 800)


def turned(cells, size, way):
    """Rotate cells a quarter turn inside a size x size box (way 1 = clockwise)."""
    if way == 1:
        return tuple((size - 1 - y, x) for x, y in cells)
    return tuple((y, size - 1 - x) for x, y in cells)


class Piece:
    def __init__(self, kind):
        self.kind = kind
        self.size = BOX.get(kind, 3)
        self.shape = SHAPES[kind]
        self.x = (COLS - self.size) // 2
        self.y = 0 if kind == "I" else 1  # in the hidden rows

    def cells(self, dx=0, dy=0, shape=None):
        return [(self.x + x + dx, self.y + y + dy) for x, y in (shape or self.shape)]


class Well:
    def __init__(self):
        self.reset()

    def reset(self):
        self.grid = [[None] * COLS for _ in range(ROWS + HIDDEN)]
        self.bag = []
        self.queue = [self.draw_kind()]
        self.score = self.lines = 0
        self.over = False
        self.piece = None
        self.spawn()

    @property
    def level(self):
        return self.lines // 10 + 1

    def delay(self):
        """Milliseconds between steps down: quicker every level."""
        return max(70, 800 * 0.84 ** (self.level - 1))

    def draw_kind(self):
        # The "bag": every piece once, in a shuffled order, then a new bag.
        if not self.bag:
            self.bag = list(SHAPES)
            shuffle(self.bag)
        return self.bag.pop()

    @property
    def next(self):
        return self.queue[0]

    def spawn(self):
        self.piece = Piece(self.queue.pop(0))
        self.queue.append(self.draw_kind())
        if not self.fits(self.piece.cells()):
            self.over = True

    def fits(self, cells):
        for x, y in cells:
            if not (0 <= x < COLS and 0 <= y < ROWS + HIDDEN):
                return False
            if self.grid[y][x]:
                return False
        return True

    def move(self, dx, dy=0):
        if self.fits(self.piece.cells(dx, dy)):
            self.piece.x += dx
            self.piece.y += dy
            return True
        return False

    def rotate(self, way=1):
        p = self.piece
        if p.kind == "O":
            return False
        shape = turned(p.shape, p.size, way)
        for kx, ky in KICKS:
            if self.fits(p.cells(kx, ky, shape)):
                p.shape, p.x, p.y = shape, p.x + kx, p.y + ky
                return True
        return False

    def landed(self):
        return not self.fits(self.piece.cells(0, 1))

    def ghost_drop(self):
        """How many rows the piece can still fall."""
        n = 0
        while self.fits(self.piece.cells(0, n + 1)):
            n += 1
        return n

    def hard_drop(self):
        n = self.ghost_drop()
        self.piece.y += n
        self.score += 2 * n
        return n

    def lock(self):
        """Fix the piece in place. Returns the full rows (not yet removed)."""
        above = True
        for x, y in self.piece.cells():
            self.grid[y][x] = self.piece.kind
            if y >= HIDDEN:
                above = False
        full = [y for y in range(len(self.grid)) if all(self.grid[y])]
        if above and not full:
            self.over = True  # locked entirely out of sight
        return full

    def clear(self, full):
        """Remove full rows, score them and bring the next piece in."""
        before = self.level
        for y in full:
            del self.grid[y]
            self.grid.insert(0, [None] * COLS)
        self.lines += len(full)
        self.score += LINE_POINTS[len(full)] * before
        if not self.over:
            self.spawn()
        return self.level > before
