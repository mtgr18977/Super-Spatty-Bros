"""
Constantes do jogo. Cada valor foi tirado do projeto Unity original; o comentário diz de onde.
Unidades: "unidades Unity" (1 unidade = 1 tile = 16 px de arte) e segundos.
"""
import os

# ---- janela / câmera -------------------------------------------------------------------------
SCREEN_W, SCREEN_H = 1024, 768          # PlayerSettings: defaultScreenWidth/Height
FPS = 60
STEP = 1.0 / FPS                         # passo fixo da simulação (determinístico, bom para testes)
CAMERA_ORTHO = 5.0                       # Main Camera: orthographic size = 5  -> 10 unidades na vertical
PX_PER_UNIT = SCREEN_H / (2 * CAMERA_ORTHO)   # 76.8 px por unidade

# ---- jogador (CharacterController2D + Sparty.prefab) ------------------------------------------
MOVE_SPEED = 3.0                         # moveSpeed
GRAVITY_PLAYER = 9.81 * 2                # Physics2D gravity (-9.81) x gravityScale 2 do Rigidbody2D
JUMP_SPEED = 600 * 0.02 / 1.0            # jumpForce 600 N x passo fixo 0.02 s / massa 1  = 12 u/s
GROUND_CHECK = 0.5                       # GroundCheck está 0,5 abaixo do centro
PLAYER_FOOT = (0.2, 0.2, 0.0, -0.4)      # CircleCollider2D r=0,1 em (0;-0,4): (largura, altura, off x, off y)
PLAYER_HURT = (0.36, 0.506, 0.0, -0.133) # BoxCollider2D (trigger) usado por inimigos, moedas e flor
START_LIVES = 1                          # MainMenuManager.startLives na cena MainMenu (muda para 3 p/ modo fácil)

# ---- inimigo (Enemy.cs + Enemy.prefab) --------------------------------------------------------
GRAVITY_ENEMY = 9.81
ENEMY_FOOT = (0.15, 0.15, -0.1, -0.4)
ENEMY_HURT = (0.454, 0.389, -0.073, -0.153)
ENEMY_DAMAGE = 10
WAYPOINT_EPS = 0.05                      # distância para considerar que chegou ao waypoint

# ---- itens e fases ----------------------------------------------------------------------------
COIN_RADIUS = 0.24                       # Coin.anim muda o raio do colisor p/ 0,03 x escala 8
DEATH_DELAY = 2.0                        # KillPlayer: WaitForSeconds(2)
VICTORY_ANIM = 1.667                     # Victory.anim
VICTORY_DELAY = 3.5                      # GameManager.LoadNextLevel: WaitForSeconds(3.5)
LEVELS = ["Level 1", "Level 2"]

# ---- caminhos ----------------------------------------------------------------------------------
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, "assets")
