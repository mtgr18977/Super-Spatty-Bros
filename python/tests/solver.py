"""
Solver de alcançabilidade: procura uma sequência de teclas que leve o Sparty até a rosa.

Usa a MESMA física do jogo (Player/Body/Mover). Inimigos são ignorados (dependem de timing e
mudam a cada tentativa); zonas de morte (queda, lava, espinhos) são respeitadas.
Se o solver acha um caminho, a geometria da fase (alturas, vãos, plataforma móvel) é completável
com os parâmetros de física portados do Unity.
"""
import heapq
import math

from ssb import constants as C
from ssb.entities import Player
from ssb.inputs import InputState
from ssb.level import Level
from ssb.physics import circle_hits_rect, overlap

K = 6                                   # quadros por "macro-passo" (0,1 s)
ACTIONS = [(a, j) for a in (-1, 0, 1) for j in (0, 1, 2)]    # j: 0 nada, 1 aperta pulo, 2 solta pulo


class Sim:
    def __init__(self, name):
        self.level = Level(name)
        self.player = Player(*self.level.player_start, self.level, lambda *_: None)
        self.goal = self.level.data["goal"]

    # ---- estado completo <-> tupla
    def snapshot(self):
        p, b = self.player, self.player.body
        plats = tuple((q.x, q.y, q.mover.index, q.mover.wait_left, q.mover.moving, q.dx, q.dy)
                      for q in self.level.platforms if q.moving)
        pidx = next((i for i, q in enumerate(self.level.platforms) if q is b.platform), -1)
        return (b.x, b.y, b.vx, b.vy, b.on_ground, pidx, p.can_double_jump, p.grounded, plats)

    def restore(self, s):
        b, p = self.player.body, self.player
        b.x, b.y, b.vx, b.vy, b.on_ground, pidx, p.can_double_jump, p.grounded, plats = s
        b.platform = self.level.platforms[pidx] if pidx >= 0 else None
        movers = [q for q in self.level.platforms if q.moving]
        for q, (x, y, idx, wl, mv, dx, dy) in zip(movers, plats):
            q.x, q.y, q.mover.x, q.mover.y = x, y, x, y
            q.mover.index, q.mover.wait_left, q.mover.moving, q.dx, q.dy = idx, wl, mv, dx, dy

    def macro(self, s, action):
        """Aplica uma ação por K quadros. Devolve (novo estado, 'goal' | 'dead' | None)."""
        self.restore(s)
        axis, j = action
        for i in range(K):
            for q in self.level.platforms:
                q.update(C.STEP)
            self.player.update(C.STEP, InputState(float(axis), j == 1 and i == 0, j == 2 and i == 0))
            if any(overlap(self.player.body.foot_rect(), z) for z in self.level.kill_zones):
                return None, "dead"
            if circle_hits_rect(self.goal["x"], self.goal["y"], self.goal["radius"], self.player.hurt_rect()):
                return self.snapshot(), "goal"
        return self.snapshot(), None


def key(s):
    x, y, vx, vy, og, pidx, dj, gr, plats = s
    pk = tuple((round(q[0] * 2), round(q[1])) for q in plats)
    return (round(x * 4), round(y * 4), round(vy), og, dj, pk)


def solve(name, max_nodes=600000):
    sim = Sim(name)
    # deixa o Sparty cair e pousar
    sim.player.can_move = True
    s0 = sim.snapshot()
    gx, gy = sim.goal["x"], sim.goal["y"]
    h = lambda s: abs(s[0] - gx) + 1.5 * abs(s[1] - gy)
    heap = [(h(s0), 0, 0, s0)]
    parent = {key(s0): (None, None)}
    states = {key(s0): s0}
    n = 0
    counter = 0
    while heap and n < max_nodes:
        _, depth, _, s = heapq.heappop(heap)
        n += 1
        for a in ACTIONS:
            ns, res = sim.macro(s, a)
            if res == "dead":
                continue
            if res == "goal":
                path = [a]
                k = key(s)
                while parent[k][0] is not None:
                    pk, pa = parent[k]
                    path.append(pa)
                    k = pk
                return list(reversed(path)), n
            k2 = key(ns)
            if k2 in parent:
                continue
            parent[k2] = (key(s), a)
            states[k2] = ns
            counter += 1
            heapq.heappush(heap, (h(ns) + 0.02 * (depth + 1), depth + 1, counter, ns))
    return None, n


if __name__ == "__main__":
    import sys
    import time
    for lv in (sys.argv[1:] or C.LEVELS):
        t = time.time()
        path, n = solve(lv)
        if path:
            print(f"{lv}: SOLUCAO com {len(path)} macro-passos ({len(path) * K * C.STEP:.1f} s de jogo), "
                  f"{n} estados expandidos, {time.time() - t:.1f}s de busca")
        else:
            print(f"{lv}: sem solucao em {n} estados ({time.time() - t:.1f}s)")
