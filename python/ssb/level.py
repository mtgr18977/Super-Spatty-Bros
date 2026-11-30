"""Carrega um nível exportado do Unity (assets/levels/*.json) e cria os objetos do mundo."""
import json
import math
import os

from .constants import ASSETS
from .physics import rect_at


def level_path(name):
    return os.path.join(ASSETS, "levels", name.lower().replace(" ", "_") + ".json")


def load_level_data(name):
    with open(level_path(name), encoding="utf-8") as f:
        return json.load(f)


class Mover:
    """Anda por uma lista de waypoints (PlatformMover.cs). Reaproveitado pela plataforma móvel."""

    def __init__(self, x, y, waypoints, speed, wait, loop):
        self.x, self.y = x, y
        self.waypoints, self.speed, self.wait, self.loop = waypoints, speed, wait, loop
        self.index, self.wait_left, self.moving = 0, 0.0, bool(waypoints)
        self.dx = self.dy = 0.0

    def update(self, dt):
        self.dx = self.dy = 0.0
        if self.wait_left > 0:
            self.wait_left -= dt
            return
        if not (self.waypoints and self.moving):
            return
        tx, ty = self.waypoints[self.index]
        dist = math.hypot(tx - self.x, ty - self.y)
        step = self.speed * dt
        if dist <= step:                         # MoveTowards chega exatamente no alvo
            self.dx, self.dy = tx - self.x, ty - self.y
            self.x, self.y = tx, ty
            self.index += 1
            self.wait_left = self.wait
        else:
            self.dx, self.dy = (tx - self.x) / dist * step, (ty - self.y) / dist * step
            self.x += self.dx
            self.y += self.dy
        if self.index >= len(self.waypoints):
            if self.loop:
                self.index = 0
            else:
                self.moving = False


class Platform:
    """Plataforma "one-way" (layer Platform): dá para atravessar subindo e pousar descendo."""

    def __init__(self, d):
        self.data = d
        self.x, self.y = d["x"], d["y"]
        self.dx = self.dy = 0.0
        self.moving = "waypoints" in d
        self.mover = Mover(d["x"], d["y"], d["waypoints"], d["speed"], d["wait"], d["loop"]) if self.moving else None
        # O Unity começa a mover a plataforma na posição do 1º waypoint? Não: ela parte de onde está
        # na cena e segue para o waypoint 0.

    def rect(self):
        b = self.data["box"]
        return rect_at(self.x, self.y, b["w"], b["h"], b["ox"], b["oy"])

    def update(self, dt):
        if self.mover:
            self.mover.update(dt)
            self.x, self.y, self.dx, self.dy = self.mover.x, self.mover.y, self.mover.dx, self.mover.dy


class Level:
    def __init__(self, name):
        self.name = name
        self.data = load_level_data(name)
        d = self.data
        self.solids = [rect_at(t["x"], t["y"], 1, 1) for t in d["tiles"]]
        self.platforms = [Platform(p) for p in d["platforms"] + d["moving_platforms"]]
        self.kill_zones = [(k["x"] - k["w"] / 2, k["y"] - k["h"] / 2, k["x"] + k["w"] / 2, k["y"] + k["h"] / 2)
                           for k in d["kill_zones"]]
        self.player_start = (d["player"]["x"], d["player"]["y"])
        self.sky = tuple(d["camera"]["color"])
