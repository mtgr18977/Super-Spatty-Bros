"""Jogador, inimigos, moedas, flor de vitória e partículas (portados dos scripts C# do Unity)."""
import math
import random

from . import constants as C
from .physics import Body, circle_hits_rect, overlap, rect_at, vline_hits


def frame(frames, fps, t):
    """Escolhe o quadro de uma animação em loop: frames = lista de nomes de sprite."""
    return frames[int(t * fps) % len(frames)]


# =============================================================================== jogador
class Player:
    """Port de CharacterController2D.cs (movimento, pulo duplo, morte, vitória)."""

    IDLE = ["Sparty_Idle1", "Sparty_Idle1", "Sparty_Idle2", "Sparty_Idle2"]    # Idle.anim: 5 fps
    RUN = ["Sparty_Walk2", "Sparty_Walk2", "Sparty_Walk3", "Sparty_Walk1"]      # Run.anim: 22 fps

    def __init__(self, x, y, level, sfx):
        self.level, self.sfx = level, sfx
        self.body = Body(x, y, C.PLAYER_FOOT, C.GRAVITY_PLAYER)
        self.facing_right = True
        self.can_move = True          # playerCanMove
        self.can_double_jump = False
        self.health = 1
        self.anim_t = 0.0
        self.state = "alive"          # alive | dying | victory
        self.state_t = 0.0
        self.grounded = False
        self.coins_collected = 0
        self.vx_input = 0.0

    # ---- propriedades úteis
    @property
    def x(self):
        return self.body.x

    @property
    def y(self):
        return self.body.y

    def hurt_rect(self):
        w, h, ox, oy = C.PLAYER_HURT
        return rect_at(self.x, self.y, w, h, ox, oy)

    # ---- laço principal (equivale ao Update())
    def update(self, dt, inp):
        self.anim_t += dt
        self.state_t += dt
        if not self.can_move:
            return
        self.vx_input = inp.axis
        self.body.vx = inp.axis * C.MOVE_SPEED
        if inp.axis > 0:
            self.facing_right = True
        elif inp.axis < 0:
            self.facing_right = False

        # groundCheck: linecast do centro até 0,5 abaixo, contra tiles e plataformas
        y_top, y_bot = self.y, self.y - C.GROUND_CHECK
        self.grounded = any(vline_hits(self.x, y_top, y_bot, s) for s in self.level.solids) or \
            any(vline_hits(self.x, y_top, y_bot, p.rect()) for p in self.level.platforms)
        if self.grounded:
            self.can_double_jump = True

        if inp.jump_pressed:
            if self.grounded:
                self._jump()
            elif self.can_double_jump:
                self._jump()
                self.can_double_jump = False
        # soltou o botão no meio do pulo: corta a subida (pulo de altura variável)
        if inp.jump_released and self.body.vy > 0:
            self.body.vy = 0.0

        self.body.step(dt, self.level.solids, self.level.platforms)

    def _jump(self):
        self.body.vy = C.JUMP_SPEED
        self.sfx("PlayerJump.wav")

    # ---- eventos
    def apply_damage(self, damage):
        if self.can_move:
            self.health -= damage
            if self.health <= 0:
                self.sfx("PlayerDie.wav")
                self._die()

    def fall_death(self):
        if self.can_move:
            self.health = 0
            self.sfx("PlayerFall.wav")
            self._die()

    def _die(self):
        self.can_move = False
        self.state, self.state_t = "dying", 0.0
        self.body.vx = self.body.vy = 0.0

    def victory(self):
        self.sfx("PlayerVictory.wav")
        self.can_move = False
        self.state, self.state_t = "victory", 0.0
        self.body.vx = self.body.vy = 0.0

    def respawn(self, x, y):
        self.body = Body(x, y, C.PLAYER_FOOT, C.GRAVITY_PLAYER)
        self.can_move, self.health, self.state, self.state_t = True, 1, "alive", 0.0

    # ---- desenho
    def sprite_and_scale(self):
        """Devolve (nome do sprite, fator de escala) conforme o estado (Sparty.controller)."""
        if self.state == "dying":
            t = self.state_t
            return ("Sparty_Jump" if t < 0.057 else ("Skull_2" if t < 0.286 else "Skull_1")), 1.0
        if self.state == "victory":                 # Victory.anim: escala 1 -> 3 -> 1 -> 2 -> 0
            keys = [(0, 1), (0.417, 3), (0.833, 1), (1.25, 2), (1.667, 0)]
            t = min(self.state_t, C.VICTORY_ANIM)
            for (t0, v0), (t1, v1) in zip(keys, keys[1:]):
                if t <= t1:
                    return "Sparty_Jump", v0 + (v1 - v0) * (t - t0) / (t1 - t0)
            return "Sparty_Jump", 0.0
        if not self.grounded:
            return "Sparty_Jump", 1.0
        if self.vx_input != 0:
            return frame(self.RUN, 22, self.anim_t), 1.0
        return frame(self.IDLE, 5, self.anim_t), 1.0


# =============================================================================== inimigo
class Enemy:
    """Port de Enemy.cs: patrulha entre waypoints (só no eixo X) e mata o jogador ao tocar."""

    WALK = ["Enemy_Walk_2", "Enemy_Walk_1"]     # 12 fps
    IDLE = ["Enemy_Idle_1", "Enemy_Idle_1", "Enemy_Idle_2", "Enemy_Idle_2", "Enemy_Idle_1"]  # 6 fps

    def __init__(self, d, level, sfx):
        self.level, self.sfx = level, sfx
        self.body = Body(d["x"], d["y"], C.ENEMY_FOOT, C.GRAVITY_ENEMY)
        self.waypoints = [w[0] for w in d["waypoints"]]       # só o X importa
        self.speed, self.wait, self.loop, self.stun_time = d["speed"], d["wait"], d["loop"], d["stun_time"]
        self.index, self.move_time, self.moving = 0, 0.0, True
        self.t = 0.0
        self.walking = False
        self.facing = 1                                        # localScale.x = +1 / -1

    def hurt_rect(self):
        w, h, ox, oy = C.ENEMY_HURT
        return rect_at(self.body.x, self.body.y, w, h, ox * self.facing, oy)

    def update(self, dt):
        self.t += dt
        self.body.sign = self.facing
        self.body.vx = 0.0
        self.walking = False
        if self.t >= self.move_time and self.waypoints and self.moving:
            dx = self.waypoints[self.index] - self.body.x
            if dx > 0:
                self.facing = 1
            elif dx < 0:
                self.facing = -1
            if abs(dx) <= C.WAYPOINT_EPS:                      # chegou: espera e vai para o próximo
                self.index += 1
                if self.index >= len(self.waypoints):
                    if self.loop:
                        self.index = 0
                    else:
                        self.moving = False
                self.move_time = self.t + self.wait
            else:
                self.walking = True
                self.body.vx = self.facing * self.speed
        self.body.sign = self.facing
        self.body.step(dt, self.level.solids, self.level.platforms)

    def check_player(self, player):
        if player.can_move and overlap(self.hurt_rect(), player.hurt_rect()):
            self.sfx("EnemyAttack.wav")
            self.move_time = self.t + self.stun_time          # "pára para apreciar a morte do jogador"
            player.apply_damage(C.ENEMY_DAMAGE)

    def sprite(self):
        return frame(self.WALK, 12, self.t) if self.walking else frame(self.IDLE, 6, self.t)


# =============================================================================== itens
class Coin:
    FRAMES = ["CoinIdle_1", "CoinIdle_2"]       # Coin.anim: 8 fps

    def __init__(self, d):
        self.x, self.y, self.value = d["x"], d["y"], d["value"]
        self.taken = False
        self.t = random.random()

    def touches(self, player):
        return circle_hits_rect(self.x, self.y, C.COIN_RADIUS, player.hurt_rect())


class Goal:
    """A rosa no fim da fase (Victory.cs)."""

    def __init__(self, d):
        self.x, self.y, self.radius = d["x"], d["y"], d["radius"]
        self.taken = False
        self.t = 0.0

    def touches(self, player):
        return circle_hits_rect(self.x, self.y, self.radius, player.hurt_rect())


class Particles:
    """Explosão simples de quadradinhos (substitui os prefabs Coin/Victory Explosion)."""

    def __init__(self):
        self.items = []

    def burst(self, x, y, color, n=14, speed=2.5, life=0.8):
        for _ in range(n):
            a = random.uniform(0, 2 * math.pi)
            s = random.uniform(0.3, 1.0) * speed
            self.items.append([x, y, math.cos(a) * s, math.sin(a) * s, life, life, color])

    def update(self, dt):
        for p in self.items:
            p[0] += p[2] * dt
            p[1] += p[3] * dt
            p[3] -= 6 * dt
            p[4] -= dt
        self.items = [p for p in self.items if p[4] > 0]
