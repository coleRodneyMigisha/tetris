import random

COLUMNS, ROWS = 10, 20
shapes = {
    'I': ['....', 'XXXX', '....', '....'],
    'O': ['XX', 'XX'],
    'T': ['.X.', 'XXX', '...'],
    'S': ['.XX', 'XX.', '...'],
    'Z': ['XX.', '.XX', '...'],
    'J': ['X..', 'XXX', '...'],
    'L': ['..X', 'XXX', '...'],
}
points = [0, 100, 300, 500, 800]  # for clearing 0 to 4 lines at once


def turn(shape):
    """Rotate a shape clockwise."""
    return [''.join(row) for row in zip(*shape[::-1])]


class Game:
    """The whole game without any drawing."""

    def __init__(self):
        self.board = [[None] * COLUMNS for _ in range(ROWS)]
        self.bag = []
        self.score = self.lines = 0
        self.over = False
        self.next = self.draw_piece()
        self.new_piece()

    @property
    def level(self):
        return 1 + self.lines // 10

    @property
    def fall_time(self):
        """Seconds between drops. Shorter at every level."""
        return max(0.08, 0.8 * 0.82 ** (self.level - 1))

    def draw_piece(self):
        """Take from a shuffled bag of all seven, so no piece stays away for long."""
        if not self.bag:
            self.bag = random.sample(list(shapes), len(shapes))
        return self.bag.pop()

    def new_piece(self):
        self.piece, self.next = self.next, self.draw_piece()
        self.shape = shapes[self.piece]
        self.x, self.y = (COLUMNS - len(self.shape)) // 2, 0
        self.over = not self.fits(self.shape, self.x, self.y)

    def cells(self, shape=None, x=None, y=None):
        shape = shape or self.shape
        x = self.x if x is None else x
        y = self.y if y is None else y
        return [(x + c, y + r) for r, row in enumerate(shape) for c, cell in enumerate(row) if cell == 'X']

    def fits(self, shape, x, y):
        return all(0 <= cx < COLUMNS and 0 <= cy < ROWS and self.board[cy][cx] is None for cx, cy in self.cells(shape, x, y))

    def move(self, step):
        if not self.over and self.fits(self.shape, self.x + step, self.y):
            self.x += step

    def rotate(self):
        turned = turn(self.shape)
        for step in (0, -1, 1, -2, 2):  # nudge away from a wall if needed
            if not self.over and self.fits(turned, self.x + step, self.y):
                self.shape, self.x = turned, self.x + step
                return

    def drop(self):
        """Fall one row, or land. Returns True while still falling."""
        if self.over:
            return False
        if self.fits(self.shape, self.x, self.y + 1):
            self.y += 1
            return True
        self.land()
        return False

    def hard_drop(self):
        while self.drop():
            self.score += 2

    def landing_row(self):
        y = self.y
        while self.fits(self.shape, self.x, y + 1):
            y += 1
        return y

    def land(self):
        for x, y in self.cells():
            self.board[y][x] = self.piece
        left = [row for row in self.board if None in row]
        cleared = ROWS - len(left)
        self.score += points[cleared] * self.level
        self.lines += cleared
        self.board = [[None] * COLUMNS for _ in range(cleared)] + left
        self.new_piece()
