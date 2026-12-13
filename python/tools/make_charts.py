#!/usr/bin/env python3
"""Gera os gráficos de docs/analise/ (usa a física real do port). Requer matplotlib."""
import os
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from ssb import constants as C
from ssb.game import Game, LevelScene
from ssb.inputs import InputState

OUT = os.path.join(os.path.dirname(ROOT), "docs", "analise")
BLUE, ORANGE, RED, INK, GRID = "#257de0", "#f47230", "#ec4647", "#191919", "#dddddd"
plt.rcParams.update({"font.family": "DejaVu Sans", "axes.edgecolor": GRID, "axes.labelcolor": "#666",
                     "xtick.color": "#666", "ytick.color": "#666", "axes.spines.top": False,
                     "axes.spines.right": False, "figure.dpi": 150})


def bars(path, labels, values, highlight, title, unit, fmt):
    fig, ax = plt.subplots(figsize=(8, 3.2))
    cols = [ORANGE if l in highlight else BLUE for l in labels]
    ax.barh(labels[::-1], values[::-1], color=cols[::-1], height=0.6)
    for y, v in enumerate(values[::-1]):
        ax.text(v + max(values) * 0.01, y, fmt(v), va="center", color=INK, fontsize=9)
    ax.set_title(title, loc="left", color=INK, fontsize=11)
    ax.set_xlabel(unit)
    ax.set_xlim(0, max(values) * 1.18)
    ax.xaxis.grid(True, color=GRID, lw=0.6)
    ax.set_axisbelow(True)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def trajectory(path):
    g = Game()
    def run(presses):
        s = LevelScene(g, "Level 1")
        s.enemies = []
        for _ in range(120):
            s.update(C.STEP)
        y0, t, ys = s.player.y, [], []
        for i in range(round(2.4 / C.STEP)):
            s.update(C.STEP, InputState(jump_pressed=i in presses))
            t.append(i * C.STEP)
            ys.append(s.player.y - y0 + 0.0)
        return t, ys, y0
    t, a, y0 = run({0})
    _, b, _ = run({0, round(0.6 / C.STEP)})
    fl = 4.61 - y0                       # altura da rosa acima do ponto de partida (centro do Sparty)
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.plot(t, b, color=ORANGE, lw=2, label="pulo duplo (2º toque aos 0,6 s, no ápice)")
    ax.plot(t, a, color=BLUE, lw=2, label="pulo simples")
    ax.axhline(fl, color=RED, lw=1.2, ls="--")
    ax.text(2.38, fl + 0.12, "centro da rosa  +%.1f (colisor da rosa: raio 0,31)" % fl, ha="right", color=INK, fontsize=9)
    ax.text(t[int(len(t) * .42)], max(a) + 0.15, "topo: %.1f" % max(a), color=BLUE, fontsize=9, ha="center")
    ax.text(1.0, max(b) - 0.55, "toca a rosa em ~0,95 s\n(o jogador congela: vitória)", color=ORANGE, fontsize=9, ha="left")
    ax.set_ylim(-0.2, max(b) + 1)
    ax.set_xlabel("tempo (s)")
    ax.set_ylabel("altura acima do ponto de partida (unidades)")
    ax.set_title("Fase 1: o pulo duplo alcança a rosa direto do ponto de partida", loc="left", color=INK, fontsize=11)
    ax.yaxis.grid(True, color=GRID, lw=0.6)
    ax.legend(frameon=False, loc="lower center", fontsize=9)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)
    return max(a), max(b), fl


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    bars(os.path.join(OUT, "01_arquivos_versionados.png"),
         ["Library/ (gerado pelo Unity)", "Assets/", "ProjectSettings/", "Outros (csproj, sln, .vs, README…)"],
         [2985, 260, 17, 9], {"Library/ (gerado pelo Unity)"},
         "Arquivos versionados no Git: 91% é lixo gerado", "arquivos", lambda v: f"{v:,}".replace(",", "."))
    bars(os.path.join(OUT, "02_audio_kb.png"),
         ["Music_MainMenu.wav", "PlayerVictory.wav", "Music_Background.ogg", "Music_GameLose.mp3", "EnemyAttack.wav",
          "PlayerDie.wav", "EnemyHit.wav", "PlayerFall.wav", "Music_GameWin.ogg", "PlayerCoin.wav", "PlayerJump.wav"],
         [2754, 739, 638, 417, 322, 276, 214, 71, 54, 52, 28], {"Music_MainMenu.wav", "PlayerVictory.wav",
                                                               "EnemyAttack.wav", "PlayerDie.wav", "EnemyHit.wav"},
         "Áudio: 80% dos bytes estão em .wav sem compressão (laranja)", "KB", lambda v: f"{v:,} KB".replace(",", "."))
    print(trajectory(os.path.join(OUT, "03_pulo_vs_rosa.png")))
