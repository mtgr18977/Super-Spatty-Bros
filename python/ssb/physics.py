"""
Física 2D mínima (AABB) — substitui o Box2D do Unity.

Retângulos são tuplas (x0, y0, x1, y1) em coordenadas de mundo, com o eixo Y apontando para CIMA
(igual ao Unity). A conversão para pixels (Y para baixo) só acontece na hora de desenhar.
"""


def rect_at(cx, cy, w, h, ox=0.0, oy=0.0):
    """Retângulo de largura w e altura h centrado em (cx+ox, cy+oy)."""
    return (cx + ox - w / 2, cy + oy - h / 2, cx + ox + w / 2, cy + oy + h / 2)


def overlap(a, b):
    return a[0] < b[2] and a[2] > b[0] and a[1] < b[3] and a[3] > b[1]


def circle_hits_rect(cx, cy, r, rect):
    nx = min(max(cx, rect[0]), rect[2])
    ny = min(max(cy, rect[1]), rect[3])
    return (cx - nx) ** 2 + (cy - ny) ** 2 <= r * r


def vline_hits(x, y_top, y_bottom, rect):
    """Linecast vertical (usado no groundCheck): o segmento x, [y_bottom, y_top] toca o retângulo?"""
    return rect[0] <= x <= rect[2] and y_bottom <= rect[3] and y_top >= rect[1]


class Body:
    """Corpo com caixa de colisão sólida (os "pés") que cai e anda sobre tiles e plataformas."""

    def __init__(self, x, y, foot, gravity):
        self.x, self.y = x, y
        self.vx = self.vy = 0.0
        self.foot = foot            # (w, h, ox, oy)
        self.gravity = gravity
        self.on_ground = False
        self.platform = None        # plataforma móvel em que está em cima (para ser "carregado")
        self.sign = 1               # -1 espelha o offset em x (inimigo virado p/ esquerda)

    def foot_rect(self, x=None, y=None):
        w, h, ox, oy = self.foot
        return rect_at(self.x if x is None else x, self.y if y is None else y, w, h, ox * self.sign, oy)

    def step(self, dt, solids, platforms):
        """Integra um passo: eixo X, depois eixo Y; plataformas "one-way" só valem ao descer."""
        # --- carregado pela plataforma móvel
        if self.platform is not None:
            self.x += self.platform.dx
            self.y += self.platform.dy
        # --- eixo X
        self.x += self.vx * dt
        r = self.foot_rect()
        for s in solids:
            if overlap(r, s):
                if self.vx > 0:
                    self.x -= r[2] - s[0]
                elif self.vx < 0:
                    self.x += s[2] - r[0]
                r = self.foot_rect()
        # --- eixo Y
        prev_bottom = self.foot_rect()[1]
        self.vy -= self.gravity * dt
        self.y += self.vy * dt
        self.on_ground = False
        self.platform = None
        r = self.foot_rect()
        for s in solids:
            if overlap(r, s):
                if self.vy <= 0:
                    self.y += s[3] - r[1]
                    self.on_ground = True
                else:
                    self.y -= r[3] - s[1]
                self.vy = 0.0
                r = self.foot_rect()
        if self.vy <= 0:
            for p in platforms:
                top = p.rect()[3]
                pr = p.rect()
                if r[0] < pr[2] and r[2] > pr[0] and prev_bottom >= top - 0.06 and r[1] <= top:
                    self.y += top - r[1]
                    self.vy = 0.0
                    self.on_ground = True
                    self.platform = p if getattr(p, "moving", False) else None
                    break
