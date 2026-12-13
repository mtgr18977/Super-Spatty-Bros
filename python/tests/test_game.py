import os
import unittest

from tests.helpers import C, Game, InputState, LevelScene, make_game, run

from ssb.game import EndScene
from ssb.level import Level
from ssb.state import GameState


class DadosDoUnity(unittest.TestCase):
    """O que foi extraído do projeto Unity bate com o que existe nas cenas."""

    def test_fase_1(self):
        lv = Level("Level 1")
        d = lv.data
        self.assertEqual(len(d["tiles"]), 9)
        self.assertEqual(len(d["platforms"]) + len(d["moving_platforms"]), 11)
        self.assertEqual(len(d["enemies"]), 3)
        self.assertEqual(len(d["coins"]), 10)
        self.assertEqual(len(d["kill_zones"]), 1)
        self.assertEqual(d["moving_platforms"][0]["speed"], 9.0)

    def test_fase_2(self):
        d = Level("Level 2").data
        self.assertEqual(len(d["tiles"]), 103)     # 73 + 26 + 4 espinhos
        self.assertEqual(len(d["enemies"]), 3)
        self.assertEqual(len(d["coins"]), 0)
        self.assertEqual(len(d["kill_zones"]), 5)


class Movimento(unittest.TestCase):
    def setUp(self):
        self.g = make_game()
        self.s = LevelScene(self.g, "Level 2")
        self.s.enemies = []                         # estes testes são só de movimento
        run(self.s, 3)                              # cai e pousa

    def test_pousa_no_chao(self):
        self.assertTrue(self.s.player.grounded)
        self.assertEqual(self.s.player.state, "alive")

    def test_anda_na_velocidade_do_unity(self):
        self.s.player.body.x, self.s.player.body.y = 0.0, -3.0      # trecho plano, longe de espinhos
        run(self.s, 1.0)
        x0 = self.s.player.x
        run(self.s, 1.0, axis=1.0)
        self.assertAlmostEqual(self.s.player.x - x0, C.MOVE_SPEED * 1.0, delta=0.2)

    def _apex(self, presses):
        """Maior altura atingida; `presses` = instantes (s) em que o botão de pulo é apertado."""
        y0, apex = self.s.player.y, 0.0
        for i in range(round(2.5 / C.STEP)):
            t = i * C.STEP
            pressed = any(abs(t - p) < C.STEP / 2 for p in presses)
            self.s.update(C.STEP, InputState(jump_pressed=pressed))
            apex = max(apex, self.s.player.y - y0)
        return apex

    def test_altura_do_pulo(self):
        # v0 = 12 u/s, g = 19,62 u/s²  ->  v0²/2g ≈ 3,67 unidades
        self.assertAlmostEqual(self._apex([0.0]), 3.67, delta=0.25)

    def test_pulo_duplo_vai_mais_alto_e_o_terceiro_nao_conta(self):
        simples = self._apex([0.0])
        self.setUp()
        duplo = self._apex([0.0, 0.5])
        self.setUp()
        triplo = self._apex([0.0, 0.5, 0.8])
        self.assertGreater(duplo, simples + 1.0)
        self.assertAlmostEqual(triplo, duplo, delta=0.3)

    def test_soltar_o_botao_corta_o_pulo(self):
        y0, apex = self.s.player.y, 0.0
        for i in range(120):
            self.s.update(C.STEP, InputState(jump_pressed=(i == 0), jump_released=(i == 6)))
            apex = max(apex, self.s.player.y - y0)
        self.assertLess(apex, 1.5)

    def test_nao_ha_pulo_no_ar_sem_pulo_duplo_disponivel(self):
        run(self.s, 0.05)
        self.s.player.can_double_jump = False
        self.s.player.body.vy = 0.0
        self.s.player.body.on_ground = False
        self.s.player.grounded = False
        self.s.player.body.y += 2        # no ar
        vy_before = self.s.player.body.vy
        self.s.update(C.STEP, InputState(jump_pressed=True))
        self.assertLessEqual(self.s.player.body.vy, vy_before)


class Regras(unittest.TestCase):
    def setUp(self):
        self.g = make_game()
        self.s = LevelScene(self.g, "Level 1")

    def test_moeda_soma_ponto(self):
        c = self.s.coins[0]
        self.s.player.body.x, self.s.player.body.y = c.x, c.y + 0.3
        self.s.update(C.STEP)
        self.assertEqual(self.g.state.score, 1)
        self.assertEqual(len(self.s.coins), 9)

    def test_recorde_acompanha_pontos(self):
        for c in list(self.s.coins):
            self.s.player.body.x, self.s.player.body.y = c.x, c.y + 0.3
            self.s.update(C.STEP)
        self.assertEqual(self.g.state.score, 10)
        self.assertEqual(self.g.state.highscore, 10)

    def test_tocar_no_inimigo_mata_e_acaba_o_jogo_com_uma_vida(self):
        e = self.s.enemies[0]
        self.s.player.body.x, self.s.player.body.y = e.body.x, e.body.y
        self.s.update(C.STEP)
        self.assertEqual(self.s.player.state, "dying")
        run(self.s, C.DEATH_DELAY + 0.1)
        self.assertIsInstance(self.g.scene, EndScene)       # START_LIVES = 1
        self.assertEqual(self.g.state.lives, 0)

    def test_com_tres_vidas_reaparece(self):
        self.g.state.lives = 3
        e = self.s.enemies[0]
        self.s.player.body.x, self.s.player.body.y = e.body.x, e.body.y
        self.s.update(C.STEP)
        run(self.s, C.DEATH_DELAY + 0.1)
        self.assertEqual(self.s.player.state, "alive")
        self.assertEqual(self.g.state.lives, 2)
        self.assertAlmostEqual(self.s.player.x, self.s.level.player_start[0], delta=0.5)

    def test_cair_do_mundo_mata(self):
        self.s.player.body.x, self.s.player.body.y = -8.0, -3.0     # fora das ilhas, vai para o abismo
        run(self.s, 2.0)
        self.assertEqual(self.s.player.state, "dying")

    def test_flor_leva_para_proxima_fase_e_libera_a_fase_2(self):
        g = self.g
        self.s.player.body.x, self.s.player.body.y = self.s.goal.x, self.s.goal.y
        self.s.update(C.STEP)
        self.assertEqual(self.s.player.state, "victory")
        run(self.s, C.VICTORY_DELAY + 0.1)
        self.assertIsInstance(g.scene, LevelScene)
        self.assertEqual(g.scene.name, "Level 2")
        self.assertIn("Level 2", g.state.unlocked)

    def test_flor_da_ultima_fase_leva_a_tela_de_vitoria(self):
        s2 = LevelScene(self.g, "Level 2")
        s2.player.body.x, s2.player.body.y = s2.goal.x, s2.goal.y
        s2.update(C.STEP)
        run(s2, C.VICTORY_DELAY + 0.1)
        self.assertIsInstance(self.g.scene, EndScene)
        self.assertIn("Ganhou", self.g.scene.title)

    def test_plataforma_movel_carrega_quem_esta_em_cima(self):
        self.s.enemies = []                                          # (o inimigo parado vive em cima dela)
        mp = next(p for p in self.s.level.platforms if p.moving)
        pl = self.s.player
        pl.body.x, pl.body.y = mp.x, mp.rect()[3] + 0.5
        run(self.s, 0.1)
        self.assertTrue(pl.grounded)
        x0, px0 = pl.x, mp.x
        run(self.s, 0.3)
        self.assertGreater(abs(mp.x - px0), 1.0)                    # a plataforma andou...
        self.assertAlmostEqual(pl.x - x0, mp.x - px0, delta=0.3)    # ...e levou o jogador junto

    def test_inimigo_comeca_apoiado_na_plataforma_movel(self):
        parado = self.s.enemies[1] if not self.s.enemies[1].waypoints else \
            next(e for e in self.s.enemies if not e.waypoints)
        self.assertTrue(parado.body.on_ground)
        self.assertIsNotNone(parado.body.platform)

    def test_inimigo_patrulha_entre_waypoints(self):
        e = next(e for e in self.s.enemies if e.waypoints)
        xs = []
        for _ in range(round(6 / C.STEP)):
            e.update(C.STEP)
            xs.append(e.body.x)
        lo, hi = min(e.waypoints), max(e.waypoints)
        self.assertLess(min(xs), lo + 0.3)
        self.assertGreater(max(xs), hi - 0.3)


class Persistencia(unittest.TestCase):
    def test_salvar_e_carregar(self):
        path = os.path.join(os.environ["SSB_SAVE"] + ".t")
        a = GameState(path)
        a.add_points(7)
        a.unlock("Level 2")
        a.save()
        b = GameState(path)
        self.assertEqual(b.highscore, 7)
        self.assertIn("Level 2", b.unlocked)

    def test_arquivo_corrompido_nao_derruba_o_jogo(self):
        path = os.environ["SSB_SAVE"] + ".bad"
        with open(path, "w") as f:
            f.write("{ isso nao e json")
        self.assertEqual(GameState(path).highscore, 0)

    def test_fase_1_sempre_liberada_e_fase_2_bloqueada_no_inicio(self):
        s = GameState(os.environ["SSB_SAVE"] + ".new")
        self.assertIn("Level 1", s.unlocked)
        self.assertNotIn("Level 2", s.unlocked)


class Fumaca(unittest.TestCase):
    def test_desenha_todas_as_cenas(self):
        g = make_game()
        for scene in (g.scene, LevelScene(g, "Level 1"), LevelScene(g, "Level 2"),
                      EndScene(g, True), EndScene(g, False)):
            scene.update(C.STEP)
            scene.draw(g.screen)


class Menus(unittest.TestCase):
    def _key(self, k):
        import pygame
        return pygame.event.Event(pygame.KEYDOWN, key=k)

    def test_inicio_abre_a_fase_1(self):
        import pygame
        from ssb.game import MainMenuScene
        g = make_game()
        g.goto(MainMenuScene(g))
        g.scene.handle(self._key(pygame.K_RETURN))           # "Início" já vem selecionado
        self.assertIsInstance(g.scene, LevelScene)
        self.assertEqual(g.scene.name, "Level 1")

    def test_fase_2_so_aparece_liberada_depois_de_jogar_a_1(self):
        import pygame
        from ssb.game import MainMenuScene
        g = make_game()
        g.state.unlocked = {"Level 1"}
        m = MainMenuScene(g)
        m.mode = "levels"
        m._build()
        self.assertEqual([ok for _, _, ok in m.menu.items], [True, False, True])
        g.state.unlock("Level 2")
        m._build()
        self.assertTrue(m.menu.items[1][2])

    def test_laco_principal_roda_e_fecha(self):
        import pygame
        g = make_game()
        g.running = True
        pygame.time.set_timer(pygame.QUIT, 300, loops=1)
        g.run()                                                # volta ao receber QUIT
        self.assertFalse(g.running)


class Web(unittest.TestCase):
    """Caminhos usados só no navegador (pygbag), exercitados no desktop."""

    def test_laco_assincrono_roda_e_fecha(self):
        import asyncio
        import pygame
        g = make_game()
        g.running = True
        pygame.time.set_timer(pygame.QUIT, 300, loops=1)
        asyncio.run(g.run_async())
        self.assertFalse(g.running)

    def test_audio_vira_ogg_e_fonte_embutida_no_navegador(self):
        from ssb import assets
        old = assets.WEB
        assets.WEB = True
        try:
            self.assertEqual(assets._audio_name("Music_GameLose.mp3"), "Music_GameLose.ogg")
            self.assertEqual(assets._audio_name("PlayerJump.wav"), "PlayerJump.ogg")
            a = assets.Assets()
            self.assertGreater(a.font(24).render("Início ção", True, (255, 255, 255)).get_width(), 10)
        finally:
            assets.WEB = old


if __name__ == "__main__":
    unittest.main()
