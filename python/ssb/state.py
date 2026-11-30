"""Estado do jogo entre fases + persistência (equivale ao GameManager + PlayerPrefManager do Unity)."""
import json
import os

from . import constants as C


def default_save_path():
    return os.environ.get("SSB_SAVE") or os.path.join(os.path.expanduser("~"), ".super_spatty_bros.json")


class GameState:
    def __init__(self, path=None):
        self.path = path or default_save_path()
        self.lives = C.START_LIVES
        self.score = 0
        self.highscore = 0
        self.unlocked = {C.LEVELS[0]}          # a fase 1 sempre está liberada
        self.load()

    # ---- partida
    def new_game(self):
        """MainMenuManager.loadLevel: ResetPlayerState(startLives, resetHighscore=False)."""
        self.lives, self.score = C.START_LIVES, 0

    def add_points(self, n):
        self.score += n
        self.highscore = max(self.highscore, self.score)

    def unlock(self, level):
        self.unlocked.add(level)

    def next_level(self, level):
        i = C.LEVELS.index(level)
        return C.LEVELS[i + 1] if i + 1 < len(C.LEVELS) else None

    # ---- disco
    def load(self):
        try:
            with open(self.path, encoding="utf-8") as f:
                d = json.load(f)
            self.highscore = int(d.get("highscore", 0))
            self.unlocked |= {n for n in d.get("unlocked", []) if n in C.LEVELS}
        except (OSError, ValueError):
            pass                                  # sem arquivo (primeira execução) ou arquivo corrompido

    def save(self):
        try:
            with open(self.path, "w", encoding="utf-8") as f:
                json.dump({"highscore": self.highscore, "unlocked": sorted(self.unlocked)}, f)
        except OSError:
            pass                                  # sem permissão de escrita: o jogo continua normalmente
