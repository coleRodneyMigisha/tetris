import os
import random
import unittest
from unittest import mock

import pygame

import tetrisUI
from tetrisUI import CELL, Finger
from tetrisLogic import COLUMNS, ROWS, Game, shapes, turn


class TestTetris(unittest.TestCase):
    def test_four_turns_come_back_round(self):
        for shape in shapes.values():
            turned = shape
            for _ in range(4):
                turned = turn(turned)
            self.assertEqual(turned, shape)

    def test_clearing_lines(self):
        for cleared, score in ((1, 100), (4, 800)):
            game = Game()
            for row in range(ROWS - cleared, ROWS):
                game.board[row] = [None] + ['O'] * (COLUMNS - 1)
            game.piece, game.shape = 'I', turn(shapes['I'])
            game.x, game.y = -2, 0
            self.assertTrue(game.fits(game.shape, game.x, game.y))
            while game.drop():
                pass
            self.assertEqual((game.lines, game.score), (cleared, score))
            self.assertEqual(sum(cell is not None for row in game.board for cell in row), 4 - cleared)

    def test_pieces_stay_inside_and_games_end(self):
        random.seed(1)
        for _ in range(50):
            game = Game()
            for _ in range(20_000):
                random.choice([game.rotate, game.drop, game.hard_drop, lambda: game.move(-1), lambda: game.move(1)])()
                if game.over:
                    break
                self.assertTrue(game.fits(game.shape, game.x, game.y))
                self.assertEqual((len(game.board), {len(row) for row in game.board}), (ROWS, {COLUMNS}))
            self.assertTrue(game.over)

    def test_every_bag_has_all_seven(self):
        game = Game()
        game.bag = []
        self.assertEqual({game.draw_piece() for _ in range(7)}, set(shapes))

    def test_speeds_up(self):
        game = Game()
        slow = game.fall_time
        game.lines = 50
        self.assertLess(game.fall_time, slow)

    def test_touch(self):
        game = Game()
        game.piece, game.shape, game.x, game.y = 'T', shapes['T'], 3, 0
        finger = Finger((100, 100))
        self.assertTrue(finger.drag(game, (100 + 2 * CELL, 100)))
        finger.lift(game, (100 + 2 * CELL, 100))
        self.assertEqual((game.x, game.y, game.shape), (5, 0, shapes['T']))
        Finger((100, 100)).lift(game, (103, 102))
        self.assertEqual(game.shape, turn(shapes['T']))
        Finger((100, 100)).lift(game, (105, 100 + 4 * CELL))
        self.assertEqual(sum(cell is not None for row in game.board for cell in row), 4)
        self.assertFalse(Finger((100, 0)).drag(game, (100, 40 * CELL)))
        self.assertEqual(sum(cell is not None for row in game.board for cell in row), 8)

    def play(self, *steps):
        """Run the real main() with no window. Each step looks at the current game and returns one frame of events."""
        games = []

        def new_game():
            games.append(Game())
            games[-1].piece, games[-1].shape, games[-1].x, games[-1].next = 'T', shapes['T'], 3, 'T'
            return games[-1]

        frames = iter(steps)
        quit_event = [pygame.event.Event(pygame.QUIT)]
        with mock.patch.dict(os.environ, SDL_VIDEODRIVER='dummy'), \
                mock.patch('tetrisUI.Game', new_game), \
                mock.patch('pygame.event.get', lambda: next(frames, lambda game: quit_event)(games[-1])):
            tetrisUI.main()

    def test_a_touch_does_not_outlive_its_piece(self):
        def event(kind, **details):
            return lambda game: [pygame.event.Event(kind, **details)]

        def key(code):
            return event(pygame.KEYDOWN, key=code), event(pygame.KEYUP, key=code)

        def land_with_down_key(game):
            while game.drop():
                pass
            return [pygame.event.Event(pygame.KEYDOWN, key=pygame.K_DOWN)]

        press = event(pygame.MOUSEBUTTONDOWN, button=1, pos=(150, 100))
        drag = event(pygame.MOUSEMOTION, pos=(150 + 3 * CELL, 100))
        tap_end = event(pygame.MOUSEBUTTONUP, button=1, pos=(150, 100))
        interruptions = {
            'pause': key(pygame.K_p),
            'space drop': key(pygame.K_SPACE),
            'down key landing': (land_with_down_key,),
            'restart': key(pygame.K_r),
        }
        for name, interruption in interruptions.items():
            for after in (drag, tap_end):
                with self.subTest(name, after=after is drag and 'drag' or 'lift'):
                    seen = []

                    def look(game):
                        seen.append((game, game.x, game.shape, sum(row.count(None) for row in game.board)))
                        return []

                    self.play(press, *interruption, look, after, look)
                    self.assertEqual(seen[0], seen[1])


if __name__ == '__main__':
    unittest.main()
