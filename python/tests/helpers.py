"""Ambiente de testes: tudo sem janela e sem placa de som."""
import os
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import tempfile  # noqa: E402

from ssb import constants as C  # noqa: E402,F401
from ssb.game import Game, LevelScene  # noqa: E402,F401
from ssb.inputs import InputState  # noqa: E402,F401

_game = None


def make_game():
    """Um único Game por processo (pygame.init é caro e global)."""
    global _game
    import pygame
    if _game is None or not pygame.get_init():      # run() encerra o pygame ao fechar o jogo
        os.environ["SSB_SAVE"] = os.path.join(tempfile.mkdtemp(), "save.json")
        _game = Game()
    _game.state.new_game()
    _game.state.score = 0
    return _game


def run(scene, seconds, **input_kwargs):
    """Avança a fase `seconds` segundos com a mesma entrada em todos os passos."""
    for _ in range(round(seconds / C.STEP)):
        scene.update(C.STEP, InputState(**input_kwargs))
