import sys
import time
from pathlib import Path

import pygame

from tetrisLogic import COLUMNS, ROWS, Game, shapes

ON_PHONE = hasattr(sys, 'getandroidapilevel')
CELL = 90 if ON_PHONE else 30  # bigger cells keep a phone's sharp screen sharp
BOARD_WIDTH = COLUMNS * CELL
# A phone is tall, so the score goes above the board. A computer has room beside it.
TOP = CELL * 5 // 3 if ON_PHONE else 0
WIDTH = BOARD_WIDTH if ON_PHONE else BOARD_WIDTH + 170
HEIGHT = TOP + ROWS * CELL
BLACK, WHITE, GREY, LINE = (15, 15, 15), (240, 240, 240), (120, 120, 120), (35, 35, 35)
colours = {
    'I': (92, 200, 200), 'O': (218, 188, 66), 'T': (170, 110, 200), 'S': (106, 191, 105),
    'Z': (224, 112, 112), 'J': (100, 130, 220), 'L': (226, 150, 80),
}


touch_help = ('drag: move', 'tap: turn', 'pull: faster', 'flick down: drop', 'tap the score: pause')
key_help = ('left, right: move', 'up: turn', 'down: faster', 'space: drop', 'P: pause', 'R: restart')


class Finger:
    """One touch, from finger down to finger up. A mouse works the same way."""

    def __init__(self, position):
        self.start = self.last = position
        self.began = time.monotonic()
        self.moved = False

    def drag(self, game, position):
        """Follow the finger one cell at a time. Returns False once the piece has landed."""
        x, y = self.last
        while abs(position[0] - x) >= CELL:
            step = 1 if position[0] > x else -1
            game.move(step)
            x += step * CELL
            self.moved = True
        while position[1] - y >= CELL:
            y += CELL
            self.moved = True
            if not game.drop():
                return False
        self.last = x, min(y, position[1])
        return True

    def lift(self, game, position):
        across, down = position[0] - self.start[0], position[1] - self.start[1]
        if down > 2 * CELL and down > 2 * abs(across) and time.monotonic() - self.began < 0.3:
            game.hard_drop()
        elif not self.moved:
            game.rotate()


def draw_cell(screen, colour, x, y, outline=0, size=CELL):
    pygame.draw.rect(screen, colour, (x + 1, y + 1, size - 2, size - 2), outline, border_radius=size // 7)


def draw_board(screen, game):
    for column in range(COLUMNS + 1):
        pygame.draw.line(screen, LINE, (column * CELL, TOP), (column * CELL, HEIGHT))
    for row in range(ROWS):
        pygame.draw.line(screen, LINE, (0, TOP + row * CELL), (BOARD_WIDTH, TOP + row * CELL))
        for column, piece in enumerate(game.board[row]):
            if piece:
                draw_cell(screen, colours[piece], column * CELL, TOP + row * CELL)
    if not game.over:
        for x, y in game.cells(y=game.landing_row()):
            draw_cell(screen, GREY, x * CELL, TOP + y * CELL, CELL // 30)
        for x, y in game.cells():
            draw_cell(screen, colours[game.piece], x * CELL, TOP + y * CELL)


def draw_side(screen, small, game):
    """The score beside the board, on a computer."""
    left = BOARD_WIDTH + 20
    for index, text in enumerate((f'score {game.score}', f'level {game.level}', f'lines {game.lines}', '', 'next')):
        screen.blit(small.render(text, True, WHITE), (left, 20 + index * 28))
    for x, y in game.cells(shapes[game.next], 0, 0):
        draw_cell(screen, colours[game.next], left + x * CELL, 165 + y * CELL)
    for index, text in enumerate(key_help):
        screen.blit(small.render(text, True, GREY), (left, HEIGHT - 170 + index * 26))


def draw_top(screen, small, game):
    """The score above the board, on a phone."""
    screen.blit(small.render(f'score {game.score}', True, WHITE), (CELL // 3, CELL // 4))
    screen.blit(small.render(f'level {game.level}   lines {game.lines}', True, GREY), (CELL // 3, CELL))
    size = CELL // 2
    for x, y in game.cells(shapes[game.next], 0, 0):
        draw_cell(screen, colours[game.next], WIDTH - 5 * size + x * size, CELL // 3 + y * size, size=size)


def draw(screen, fonts, game, paused):
    big, small = fonts
    screen.fill(BLACK)
    draw_board(screen, game)
    (draw_top if ON_PHONE else draw_side)(screen, small, game)
    if game.over or paused:
        lines = [(big, 'GAME OVER' if game.over else 'PAUSED'), (small, 'tap to play again' if game.over else 'tap to carry on')]
        if ON_PHONE and not game.over:
            lines += [(small, text) for text in touch_help]
        images = [font.render(text, True, WHITE) for font, text in lines]
        box = pygame.Rect(0, 0, max(i.get_width() for i in images) + CELL, sum(i.get_height() for i in images) + CELL)
        box.center = BOARD_WIDTH // 2, TOP + ROWS * CELL // 2
        pygame.draw.rect(screen, BLACK, box)
        y = box.top + CELL // 2
        for image in images:
            screen.blit(image, image.get_rect(midtop=(box.centerx, y)))
            y += image.get_height()


def main():
    pygame.init()
    pygame.display.set_icon(pygame.image.load(Path(__file__).with_name('tetris_logo.png')))
    pygame.display.set_caption('tetris')
    screen = pygame.display.set_mode((WIDTH, HEIGHT), pygame.SCALED | pygame.RESIZABLE)
    fonts = pygame.font.Font(None, CELL * 56 // 30), pygame.font.Font(None, CELL * 24 // 30)
    pygame.key.set_repeat(180, 50)
    clock, game, paused, waited = pygame.time.Clock(), Game(), False, 0
    finger = touched = None  # touched: the board as it was when the finger went down
    held = set()  # keys that must not repeat while held down

    while True:
        waited += min(clock.tick(60) / 1000, 0.1)
        for event in pygame.event.get():
            # landing or restarting makes a new board, and a touch must not carry over past that or a pause
            if paused or game.board is not touched:
                finger = None
            if event.type == pygame.QUIT:
                pygame.quit()
                return
            if event.type == pygame.WINDOWFOCUSLOST:
                paused, finger = True, None
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if game.over:
                    game, paused, waited = Game(), False, 0
                elif paused or event.pos[0] > BOARD_WIDTH or event.pos[1] < TOP:
                    paused = not paused
                else:
                    finger, touched = Finger(event.pos), game.board
            if event.type == pygame.MOUSEMOTION and finger and not finger.drag(game, event.pos):
                finger = None
            if event.type == pygame.MOUSEBUTTONUP and event.button == 1 and finger:
                finger.lift(game, event.pos)
                finger = None
            if event.type == pygame.KEYUP:
                held.discard(event.key)
            if event.type != pygame.KEYDOWN:
                continue
            if event.key == pygame.K_AC_BACK:  # the phone's back button
                pygame.quit()
                return
            repeat = event.key in held
            held.add(event.key)
            if event.key == pygame.K_r and not repeat:
                game, paused, waited = Game(), False, 0
            elif event.key == pygame.K_p and not repeat:
                paused = not paused
            elif paused:
                continue
            elif event.key == pygame.K_LEFT:
                game.move(-1)
            elif event.key == pygame.K_RIGHT:
                game.move(1)
            elif event.key == pygame.K_DOWN:
                game.drop()
                waited = 0
            elif event.key == pygame.K_UP and not repeat:
                game.rotate()
            elif event.key == pygame.K_SPACE and not repeat:
                game.hard_drop()
                waited = 0
        if paused:
            waited = 0
        elif waited >= game.fall_time:
            if not game.drop():
                finger = None  # a touch must not carry over to the next piece
            waited = 0
        draw(screen, fonts, game, paused)
        pygame.display.flip()


if __name__ == '__main__':
    main()
