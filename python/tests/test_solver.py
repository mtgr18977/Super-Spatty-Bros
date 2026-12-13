import unittest

from tests import helpers  # noqa: F401  (configura SDL "dummy")
from tests.solver import solve


class FasesCompletaveis(unittest.TestCase):
    """O solver usa a mesma física do jogo; achar um caminho prova que a geometria é completável."""

    def test_fase_1(self):
        path, _ = solve("Level 1")
        self.assertIsNotNone(path)

    def test_fase_2(self):
        path, _ = solve("Level 2")
        self.assertIsNotNone(path)


if __name__ == "__main__":
    unittest.main()
