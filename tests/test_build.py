"""Checks the pieces build.py draws: python3 -m unittest discover tests"""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import build  # noqa: E402

START = 'rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR'


class BoardSvgTest(unittest.TestCase):
    def test_every_piece_of_the_position(self):
        self.assertEqual(build.board_svg(START).count('<use '), 32)
        self.assertEqual(build.board_svg('1K1k4/1P6/8/8/8/8/r7/2R5').count('<use '), 5)

    def test_a_piece_stands_on_its_square(self):
        # a2 is the first file, seventh row from the top: x 0, y 300 in squares of 50
        self.assertIn('<use href="/images/pieces/staunty.svg#p-br" x="0" y="300" width="50" height="50"/>',
                      build.board_svg('1K1k4/1P6/8/8/8/8/r7/2R5'))

    def test_the_last_move_and_the_mistake_are_marked(self):
        svg = build.board_svg(START, 'e2,e4', 'd5')
        self.assertEqual(svg.count('class="last"'), 2)
        self.assertIn('<path class="wrong" d="M150 150h50v50h-50z"/>', svg)

    def test_a_broken_fen_is_an_error(self):
        for bad in ('8/8/8/8/8/8/8', START.replace('8/8', '7/8', 1), START.replace('rn', 'xn')):
            with self.assertRaises(ValueError, msg=bad):
                build.board_svg(bad)


if __name__ == '__main__':
    unittest.main()
