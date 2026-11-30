"""Cenas do jogo (Loading, MainMenu, Level, GameWin/GameLose) e o laço principal."""
import os
import sys

import pygame

from . import constants as C
from .assets import Assets
from .entities import Coin, Enemy, Goal, Particles, Player, frame
from .inputs import InputReader, InputState
from .level import Level
from .state import GameState

WHITE, GOLD, GRAY = (255, 255, 255), (255, 214, 70), (140, 140, 150)
PANEL = (20, 30, 55)


# ============================================================================ utilitários de UI
def draw_text(surf, font, text, color, center=None, topleft=None, shadow=True):
    img = font.render(text, True, color)
    rect = img.get_rect()
    if center:
        rect.center = center
    elif topleft:
        rect.topleft = topleft
    if shadow:
        surf.blit(font.render(text, True, (0, 0, 0)), rect.move(2, 2))
    surf.blit(img, rect)
    return rect


class Menu:
    """Lista vertical de botões, navegável por teclado (↑ ↓ Enter) e mouse."""

    def __init__(self, items, top, assets, width=360, height=56, gap=14):
        self.items = items                    # [(rótulo, ação, habilitado)]
        self.sel = 0
        self.assets = assets
        self.rects = []
        for i in range(len(items)):
            self.rects.append(pygame.Rect((C.SCREEN_W - width) // 2, top + i * (height + gap), width, height))
        self._skip_disabled(1)

    def _skip_disabled(self, step):
        for _ in range(len(self.items)):
            if self.items[self.sel][2]:
                return
            self.sel = (self.sel + step) % len(self.items)

    def handle(self, event):
        """Devolve a ação escolhida (ou None)."""
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_DOWN, pygame.K_s):
                self.sel = (self.sel + 1) % len(self.items)
                self._skip_disabled(1)
            elif event.key in (pygame.K_UP, pygame.K_w):
                self.sel = (self.sel - 1) % len(self.items)
                self._skip_disabled(-1)
            elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                return self.items[self.sel][1]
        elif event.type == pygame.MOUSEMOTION:
            for i, r in enumerate(self.rects):
                if r.collidepoint(event.pos) and self.items[i][2]:
                    self.sel = i
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for i, r in enumerate(self.rects):
                if r.collidepoint(event.pos) and self.items[i][2]:
                    return self.items[i][1]
        elif event.type == pygame.JOYHATMOTION and event.value[1] != 0:
            self.sel = (self.sel - event.value[1]) % len(self.items)
            self._skip_disabled(-event.value[1])
        elif event.type == pygame.JOYBUTTONDOWN and event.button == 0:
            return self.items[self.sel][1]
        return None

    def draw(self, surf):
        font = self.assets.font(30)
        for i, ((label, _, enabled), r) in enumerate(zip(self.items, self.rects)):
            selected = i == self.sel
            color = (70, 110, 190) if selected else (40, 60, 105)
            if not enabled:
                color = (45, 50, 70)
            pygame.draw.rect(surf, color, r, border_radius=12)
            pygame.draw.rect(surf, GOLD if selected else (90, 110, 160), r, 3, border_radius=12)
            draw_text(surf, font, label, WHITE if enabled else GRAY, center=r.center, shadow=enabled)


class Scene:
    """Interface básica de uma cena."""

    def handle(self, event):
        pass

    def update(self, dt):
        pass

    def draw(self, surf):
        pass


def draw_backdrop(surf, assets, t, title_y=120):
    surf.fill((49, 77, 121))
    # nuvens à deriva, longe da área do título (y < 200) e dos botões (centro)
    for i, (x, y, name) in enumerate([(40, 330, "Clouds_1"), (760, 300, "Clouds_0"), (80, 560, "Clouds_2"),
                                      (800, 520, "Clouds_3"), (700, 660, "Clouds_1")]):
        img = assets.sprite(name, px_per_unit=C.PX_PER_UNIT * 1.4)
        surf.blit(img, (x + 18 * ((t * 0.5 + i * 1.7) % 6) - 54, y))


# ============================================================================ cenas de menu
class LoadingScene(Scene):
    """Loading.unity: mostra o título 2 segundos (MenuPauseAndLoadLevel) e vai para o menu."""

    def __init__(self, game):
        self.game, self.t = game, 0.0

    def update(self, dt):
        self.t += dt
        if self.t >= 2.0:
            self.game.goto(MainMenuScene(self.game))

    def handle(self, event):
        if event.type in (pygame.KEYDOWN, pygame.MOUSEBUTTONDOWN):
            self.t = 2.0

    def draw(self, surf):
        a = self.game.assets
        surf.fill((20, 30, 55))
        draw_text(surf, a.font(84, title=True), "Super Sparty Bros.", GOLD, center=(C.SCREEN_W // 2, 300))
        icon = a.fitted("SpartyIconNoBackground", 260)
        surf.blit(icon, icon.get_rect(center=(C.SCREEN_W // 2, 540)))


class MainMenuScene(Scene):
    """MainMenu.unity + MainMenuManager.cs: Início / Fases / Sobre / Sair."""

    ABOUT = ["Instruções:",
             "Não encoste em nenhum inimigo (morte certa).",
             "Pule por cima de tudo e pegue a rosa no final do jogo.",
             "",
             "Controles:",
             "Setas ou WASD + barra de espaço (pule duas vezes!)",
             "ou controle XBOX / PlayStation.  Esc = pausa",
             "",
             "Ideia original: Brian Winn and Greg Kozma"]

    def __init__(self, game):
        self.game, self.t = game, 0.0
        game.assets.music("Music_MainMenu.wav", 0.5)
        self.mode = "main"
        self._build()

    def _build(self):
        a, g = self.game.assets, self.game
        if self.mode == "main":
            self.menu = Menu([("Início", "start", True), ("Fases", "levels", True),
                              ("Sobre", "about", True), ("Sair", "quit", True)], 300, a)
        elif self.mode == "levels":
            items = [(n, ("play", n), n in g.state.unlocked) for n in C.LEVELS]
            items.append(("Início", "main", True))
            self.menu = Menu(items, 300, a)
        else:
            self.menu = Menu([("Fechar", "main", True)], 600, a)

    def handle(self, event):
        action = self.menu.handle(event)
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE and self.mode != "main":
            action = "main"
        if action is None:
            return
        if action == "start":
            self.game.start_level(C.LEVELS[0])
        elif isinstance(action, tuple):
            self.game.start_level(action[1])
        elif action == "quit":
            self.game.running = False
        else:
            self.mode = action
            self._build()

    def update(self, dt):
        self.t += dt

    def draw(self, surf):
        a = self.game.assets
        draw_backdrop(surf, a, self.t)
        title = {"main": "Super Sparty Bros.", "levels": "Fases", "about": "Sobre"}[self.mode]
        draw_text(surf, a.font(76, title=True), title, GOLD, center=(C.SCREEN_W // 2, 130))
        if self.mode == "about":
            pygame.draw.rect(surf, PANEL, (150, 210, C.SCREEN_W - 300, 360), border_radius=14)
            for i, line in enumerate(self.ABOUT):
                bold = line.endswith(":")
                draw_text(surf, a.font(26 if bold else 22), line, GOLD if bold else WHITE,
                          center=(C.SCREEN_W // 2, 245 + i * 36), shadow=False)
        self.menu.draw(surf)
        if self.mode == "main":
            draw_text(surf, a.font(18), "© 2016 Michigan State University  •  port Python/pygame",
                      GRAY, center=(C.SCREEN_W // 2, C.SCREEN_H - 24), shadow=False)
            if self.game.state.highscore:
                draw_text(surf, a.font(22), f"Recorde: {self.game.state.highscore}", GOLD,
                          center=(C.SCREEN_W // 2, 245))
        if self.mode == "levels":
            for r, (_, _, ok) in zip(self.menu.rects, self.menu.items):
                if not ok:
                    draw_text(surf, a.font(16), "bloqueada", GRAY, center=(r.centerx, r.bottom - 10), shadow=False)


class EndScene(Scene):
    """GameWin.unity / GameLose.unity."""

    def __init__(self, game, win):
        self.game = game
        self.title = "Ganhou da palmeira velha!" if win else "Game Over!"
        self.flavor = ("Agora vai começar tudo de novo e ver se faz melhor." if win
                       else "Vai ter que começar tudo de novo ...")
        game.assets.music("Music_GameWin.ogg" if win else "Music_GameLose.mp3")
        self.menu = Menu([("Início", "main", True)], 520, game.assets)
        self.t = 0.0

    def handle(self, event):
        if self.menu.handle(event):
            self.game.goto(MainMenuScene(self.game))

    def update(self, dt):
        self.t += dt

    def draw(self, surf):
        a = self.game.assets
        draw_backdrop(surf, a, self.t)
        draw_text(surf, a.font(70, title=True), self.title, GOLD, center=(C.SCREEN_W // 2, 200))
        draw_text(surf, a.font(28), self.flavor, WHITE, center=(C.SCREEN_W // 2, 330))
        draw_text(surf, a.font(26), f"Pontos: {self.game.state.score}   Recorde: {self.game.state.highscore}",
                  GOLD, center=(C.SCREEN_W // 2, 410))
        self.menu.draw(surf)


# ============================================================================ a fase
class LevelScene(Scene):
    """Uma fase jogável. Junta o que no Unity estava espalhado entre cena, prefabs e GameManager."""

    def __init__(self, game, name):
        self.game, self.name = game, name
        self.state = game.state
        self.assets = game.assets
        self.level = Level(name)
        d = self.level.data
        self.sfx = self.play_sfx
        self.player = Player(*self.level.player_start, self.level, self.sfx)
        self.enemies = [Enemy(e, self.level, self.sfx) for e in d["enemies"]]
        self.coins = [Coin(c) for c in d["coins"]]
        self.goal = Goal(d["goal"])
        self._settle_enemies()
        self.particles = Particles()
        self.paused = False
        self.t = 0.0
        self.cam = list(self.level.player_start)
        self.ppu = C.PX_PER_UNIT              # zoom (pixels por unidade); mudar só para depuração
        self.view = (C.SCREEN_W, C.SCREEN_H)
        self.finished = False
        self.state.unlock(name)               # GameManager.refreshPlayerState -> UnlockLevel()
        self.state.save()
        # música: Level 1 usa volume 0,3 e loop; no Level 2 o Unity esqueceu o loop (aqui repete nos dois)
        self.assets.music("Music_Background.ogg", 0.3)

    # ---- helpers
    def _settle_enemies(self):
        """Deixa os inimigos pousarem (com as plataformas paradas) antes de a fase começar.

        No Unity os inimigos são corpos dinâmicos "soltos" pelo editor perto do chão; aqui fazemos
        o mesmo assentamento de forma explícita, para quem nasce em cima da plataforma móvel já
        começar apoiado nela (e ser carregado por ela).
        """
        for e in self.enemies:
            for _ in range(180):
                e.body.vx = 0.0
                e.body.step(C.STEP, self.level.solids, self.level.platforms)
                if e.body.on_ground:
                    break

    def play_sfx(self, filename):
        self.assets.sound(filename).play()

    # ---- eventos
    def handle(self, event):
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self.paused = not self.paused
            if self.assets.audio_ok:
                (pygame.mixer.music.pause if self.paused else pygame.mixer.music.unpause)()
        elif self.paused and event.type == pygame.KEYDOWN and event.key == pygame.K_q:
            self.game.goto(MainMenuScene(self.game))

    # ---- simulação (um passo fixo)
    def update(self, dt, inp=None):
        if self.paused or self.finished:
            return
        inp = inp or InputState()
        self.t += dt
        for p in self.level.platforms:
            p.update(dt)
        self.player.update(dt, inp)
        for e in self.enemies:
            e.update(dt)
            e.check_player(self.player)
        pl = self.player
        # moedas
        if pl.can_move:
            for c in self.coins:
                if not c.taken and c.touches(pl):
                    c.taken = True
                    self.play_sfx("PlayerCoin.wav")
                    self.state.add_points(c.value)
                    self.particles.burst(c.x, c.y, GOLD)
            self.coins = [c for c in self.coins if not c.taken]
            # zonas de morte (queda, lava, espinhos)
            from .physics import overlap
            if any(overlap(pl.body.foot_rect(), z) for z in self.level.kill_zones):
                pl.fall_death()
            # flor de vitória
            if not self.goal.taken and self.goal.touches(pl):
                self.goal.taken = True
                self.particles.burst(self.goal.x, self.goal.y, (255, 110, 110), n=30, speed=4, life=1.2)
                pl.victory()
                self.state.save()
        self.particles.update(dt)
        # inimigos que caem do mundo somem (DeathZone.destroyNonPlayerObjects)
        self.enemies = [e for e in self.enemies if e.body.y > -30]
        # transições
        if pl.state == "dying" and pl.state_t >= C.DEATH_DELAY:
            self._player_died()
        elif pl.state == "victory" and pl.state_t >= C.VICTORY_DELAY:
            self._level_complete()
        # câmera: segue o jogador (Camera2DFollow com damping 0)
        self.cam = [pl.x, pl.y]

    def _player_died(self):
        """GameManager.ResetGame: perde uma vida; sem vidas -> Game Over."""
        self.state.lives -= 1
        if self.state.lives <= 0:
            self.state.save()
            self.finished = True
            self.game.goto(EndScene(self.game, win=False))
        else:
            self.player.respawn(*self.level.player_start)

    def _level_complete(self):
        self.finished = True
        self.state.save()
        nxt = self.state.next_level(self.name)
        if nxt:
            self.game.start_level(nxt, keep_state=True)
        else:
            self.game.goto(EndScene(self.game, win=True))

    # ---- desenho
    def to_screen(self, wx, wy, cam=None, ppu=None):
        cx, cy = cam or self.cam
        ppu = ppu or self.ppu
        return (self.view[0] / 2 + (wx - cx) * ppu, self.view[1] / 2 - (wy - cy) * ppu)

    def blit_world(self, surf, name, wx, wy, sx=1.0, sy=1.0, flip=False, cam=None, ppu=None):
        ppu = ppu or self.ppu
        img = self.assets.sprite(name, sx, sy, flip, ppu)
        px, py = self.to_screen(wx, wy, cam, ppu)
        surf.blit(img, img.get_rect(center=(round(px), round(py))))

    def draw(self, surf, cam=None):
        a, d = self.assets, self.level.data
        if cam is not None:
            self.cam = list(cam)
        self.view = surf.get_size()
        surf.fill(self.level.sky)
        bgcam = d.get("background_camera")
        items = []                                   # (camada, ordem, -z, prioridade, função de desenho)
        for dec in d["decor"]:
            static_bg = bgcam is not None and dec.get("layer") == 11
            if dec.get("anim") == "lava":
                name = "Dirt_Lava_%d" % (1, 2, 3, 5, 6, 7, 8, 1)[int(self.t * 12 / 1) % 8]
            else:
                name = dec["sprite"]
            sx, sy = dec.get("scale", [1, 1])
            if static_bg:
                f = (lambda n, x, y, sx, sy: lambda: self.blit_world(
                    surf, n, x, y, sx, sy, cam=(bgcam["x"], bgcam["y"]), ppu=self.view[1] / (2 * bgcam["ortho"]) * self.ppu / C.PX_PER_UNIT))
            else:
                f = (lambda n, x, y, sx, sy: lambda: self.blit_world(surf, n, x, y, sx, sy))
            items.append((dec["sort"], dec["order"], -dec["z"], 0, f(name, dec["x"], dec["y"], sx, sy)))
        for t in d["tiles"]:
            items.append((t["sort"], t["order"], -t["z"], 1,
                          (lambda t: lambda: self.blit_world(surf, t["sprite"], t["x"], t["y"]))(t)))
        for p in self.level.platforms:
            items.append((2, 0, 0, 1, (lambda p: lambda: self.blit_world(surf, p.data["sprite"], p.x, p.y))(p)))
        for c in self.coins:
            items.append((2, 0, 0, 2, (lambda c: lambda: self.blit_world(
                surf, frame(Coin.FRAMES, 8, self.t + c.t), c.x, c.y, 8, 8))(c)))
        if not self.goal.taken:
            gy = self.goal.y + 0.05 * __import__("math").sin(self.t * 5)
            items.append((2, 0, 0, 2, lambda: self.blit_world(surf, "Rose", self.goal.x, gy)))
        for e in self.enemies:
            items.append((2, 0, 0, 3, (lambda e: lambda: self.blit_world(surf, e.sprite(), e.body.x, e.body.y, flip=e.facing < 0))(e)))
        pl = self.player
        spr, k = pl.sprite_and_scale()
        if k > 0:
            items.append((2, 0, 0, 4, lambda: self.blit_world(surf, spr, pl.x, pl.y, k, k, flip=not pl.facing_right)))
        items.sort(key=lambda it: it[:4])
        for it in items:
            it[4]()
        for x, y, _, _, life, life0, col in self.particles.items:     # partículas
            px, py = self.to_screen(x, y)
            size = max(2, int(10 * life / life0))
            pygame.draw.rect(surf, col, (px - size / 2, py - size / 2, size, size))
        self._draw_hud(surf)

    def _draw_hud(self, surf):
        a, st = self.assets, self.state
        f = a.font(24)
        draw_text(surf, f, f"Score: {st.score}", WHITE, topleft=(16, 12))
        draw_text(surf, f, f"Highscore: {st.highscore}", WHITE, topleft=(16, 44))
        draw_text(surf, f, self.name, GOLD, center=(C.SCREEN_W // 2, 28))
        for i in range(max(0, st.lives - 1)):                 # vidas extras (UIExtraLives)
            img = a.sprite("Sparty_Idle1", px_per_unit=C.PX_PER_UNIT * 0.6)
            surf.blit(img, (C.SCREEN_W - 56 - i * 48, 8))
        if self.paused:
            ov = pygame.Surface((C.SCREEN_W, C.SCREEN_H), pygame.SRCALPHA)
            ov.fill((0, 0, 0, 150))
            surf.blit(ov, (0, 0))
            draw_text(surf, a.font(70, title=True), "Pausado", GOLD, center=(C.SCREEN_W // 2, 320))
            draw_text(surf, a.font(24), "Esc = continuar     Q = menu principal", WHITE,
                      center=(C.SCREEN_W // 2, 410))


# ============================================================================ laço principal
class Game:
    def __init__(self, headless=False):
        pygame.mixer.pre_init(44100, -16, 2, 512)
        pygame.init()
        try:
            pygame.mixer.init()
        except pygame.error:
            pass                                       # sem placa de som: segue mudo
        flags = pygame.SCALED | pygame.RESIZABLE
        self.screen = pygame.display.set_mode((C.SCREEN_W, C.SCREEN_H), flags)
        pygame.display.set_caption("Super Sparty Bros.")
        self.assets = Assets()
        try:
            pygame.display.set_icon(self.assets.raw("SpartyIconNoBackground"))
        except pygame.error:
            pass
        self.state = GameState()
        self.input = InputReader()
        self.running = True
        self.scene = LoadingScene(self)

    def goto(self, scene):
        self.scene = scene

    def start_level(self, name, keep_state=False):
        if not keep_state:
            self.state.new_game()
        self.goto(LevelScene(self, name))

    def frame(self, clock, state):
        """Um quadro: eventos, simulação em passo fixo e desenho. Compartilhado por desktop e web."""
        state["acc"] += min(clock.tick(C.FPS) / 1000.0, 0.25)
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            self.input.feed(event)
            self.scene.handle(event)
        while state["acc"] >= C.STEP:
            state["acc"] -= C.STEP
            if isinstance(self.scene, LevelScene):
                self.scene.update(C.STEP, self.input.poll())
            else:
                self.scene.update(C.STEP)
        self.scene.draw(self.screen)
        pygame.display.flip()

    def run(self):
        clock, state = pygame.time.Clock(), {"acc": 0.0}
        while self.running:
            self.frame(clock, state)
        pygame.quit()

    async def run_async(self):
        """Versão para o navegador (pygbag): cada quadro devolve o controle ao navegador."""
        import asyncio
        clock, state = pygame.time.Clock(), {"acc": 0.0}
        while self.running:
            self.frame(clock, state)
            await asyncio.sleep(0)
        pygame.quit()


def main():
    os.chdir(C.ROOT)
    Game().run()


if __name__ == "__main__":
    sys.exit(main())
