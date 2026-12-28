import sys
import time
from pathlib import Path

import pygame

from tetrisLogic import COLUMNS, ROWS, Game, shapes

CELL = 30
BOARD_WIDTH, HEIGHT = COLUMNS * CELL, ROWS * CELL
WIDTH = BOARD_WIDTH + 170
BLACK, WHITE, GREY, LINE = (15, 15, 15), (240, 240, 240), (120, 120, 120), (35, 35, 35)
colours = {
    'I': (92, 200, 200), 'O': (218, 188, 66), 'T': (170, 110, 200), 'S': (106, 191, 105),
    'Z': (224, 112, 112), 'J': (100, 130, 220), 'L': (226, 150, 80),
}


ON_PHONE = hasattr(sys, 'getandroidapilevel')
touch_help = ('drag: move', 'tap: turn', 'pull: faster', 'flick down: drop', 'tap here: pause')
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


def draw_cell(screen, colour, x, y, outline=0):
    pygame.draw.rect(screen, colour, (x + 1, y + 1, CELL - 2, CELL - 2), outline, border_radius=4)


def draw(screen, fonts, game, paused):
    big, small = fonts
    screen.fill(BLACK)
    for column in range(COLUMNS + 1):
        pygame.draw.line(screen, LINE, (column * CELL, 0), (column * CELL, HEIGHT))
    for row in range(ROWS):
        pygame.draw.line(screen, LINE, (0, row * CELL), (BOARD_WIDTH, row * CELL))
        for column, piece in enumerate(game.board[row]):
            if piece:
                draw_cell(screen, colours[piece], column * CELL, row * CELL)
    if not game.over:
        for x, y in game.cells(y=game.landing_row()):
            draw_cell(screen, GREY, x * CELL, y * CELL, 1)
        for x, y in game.cells():
            draw_cell(screen, colours[game.piece], x * CELL, y * CELL)

    left = BOARD_WIDTH + 20
    for index, text in enumerate((f'score {game.score}', f'level {game.level}', f'lines {game.lines}', '', 'next')):
        screen.blit(small.render(text, True, WHITE), (left, 20 + index * 28))
    for x, y in game.cells(shapes[game.next], 0, 0):
        draw_cell(screen, colours[game.next], left + x * CELL, 165 + y * CELL)
    for index, text in enumerate(touch_help if ON_PHONE else key_help):
        screen.blit(small.render(text, True, GREY), (left, HEIGHT - 170 + index * 26))

    if game.over or paused:
        image = big.render('GAME OVER' if game.over else 'PAUSED', True, WHITE)
        hint = small.render('tap to play again' if game.over else 'tap to carry on', True, WHITE)
        place = image.get_rect(center=(BOARD_WIDTH / 2, HEIGHT / 2))
        pygame.draw.rect(screen, BLACK, place.inflate(24, 70))
        screen.blit(image, place)
        screen.blit(hint, hint.get_rect(center=(BOARD_WIDTH / 2, HEIGHT / 2 + 32)))


def main():
    pygame.init()
    pygame.display.set_icon(pygame.image.load(Path(__file__).with_name('tetris_logo.png')))
    pygame.display.set_caption('tetris')
    screen = pygame.display.set_mode((WIDTH, HEIGHT), pygame.SCALED | pygame.RESIZABLE)
    fonts = pygame.font.Font(None, 56), pygame.font.Font(None, 24)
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
                elif paused or event.pos[0] > BOARD_WIDTH:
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
