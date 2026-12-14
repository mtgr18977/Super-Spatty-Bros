# Super Sparty Bros. — versão Python (pygame)

Port do jogo de plataforma feito em Unity para **Python 3 + pygame-ce**. Roda sem o Unity,
em Windows, macOS e Linux, e o jogo (sem testes e ferramentas) tem ~1.000 linhas.

![gameplay](../docs/analise/06_port_gameplay.png)

## Como rodar

```bash
cd python
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python run.py
```

| Tecla | Ação |
|---|---|
| ← → ou A D | andar |
| Espaço | pular (aperte de novo no ar: **pulo duplo**; solte cedo: pulo mais baixo) |
| Esc | pausar (Q no pause volta ao menu) |
| ↑ ↓ Enter / mouse | menus |
| Controle (analógico + botão A) | também funciona |

Objetivo: chegar à rosa no fim de cada fase sem encostar em inimigo, lava ou espinhos.
O recorde e as fases liberadas ficam em `~/.super_spatty_bros.json` (variável `SSB_SAVE` muda o caminho).

## Testes

```bash
python -m unittest discover -s tests -t .
```

São 27 testes, sem janela e sem som (`SDL_*DRIVER=dummy`). Incluem um **solver** (`tests/solver.py`) que
procura uma sequência de teclas até a rosa usando a mesma física do jogo — se acha, a fase é completável.

## Estrutura

```
python/
├── run.py                 ponto de entrada
├── ssb/
│   ├── constants.py       todos os números do Unity (com a origem de cada um)
│   ├── physics.py         colisão AABB: tiles sólidos + plataformas "one-way" (substitui o Box2D)
│   ├── level.py           carrega o JSON da fase; plataforma móvel (PlatformMover.cs)
│   ├── entities.py        Player, Enemy, Coin, Goal, Particles
│   ├── game.py            cenas (Loading, Menu, Fase, Fim) e laço principal
│   ├── state.py           vidas, pontos, recorde, fases liberadas (GameManager + PlayerPrefs)
│   └── inputs.py          teclado/controle
├── assets/                sprites PNG, áudio, fonte e fases JSON (gerados do Unity)
├── tools/
│   ├── extract_unity.py   Unity → assets (PSD→PNG, cenas→JSON, áudio)
│   └── make_charts.py     gráficos usados em docs/analise
└── tests/
```

## Mapa Unity → Python

| Unity (C#) | Python | Observação |
|---|---|---|
| `CharacterController2D.cs` | `entities.Player` | mesma velocidade (3), gravidade (9,81×2), pulo (600 N × 0,02 s = 12 u/s), pulo duplo |
| `Enemy.cs` | `entities.Enemy` | patrulha por waypoints (só eixo X), espera, mata ao tocar |
| `PlatformMover.cs` | `level.Mover` / `Platform` | `MoveTowards` + espera + loop |
| `Coin.cs`, `Victory.cs` | `Coin`, `Goal` | |
| `DeathZone.cs` | `level.kill_zones` | queda, lava, espinhos |
| `GameManager.cs` + `PlayerPrefManager.cs` | `game.LevelScene` + `state.GameState` | vidas, HUD, pausa, próxima fase, Game Over |
| `MainMenuManager.cs` | `game.MainMenuScene` | Início / Fases (bloqueio por progresso) / Sobre / Sair |
| `Camera2DFollow.cs` | `LevelScene.update` | `damping = 0` nas cenas, então a câmera só segue o jogador |
| Animator + `.anim` | listas de quadros + fps | taxas copiadas dos clipes |
| Box2D | `physics.Body` | só o que o jogo usa: AABB, gravidade, plataformas one-way |

## Decisões e diferenças em relação ao build do Unity

O projeto Unity tem lacunas (detalhadas em `../ANALISE.md`). O port segue **a intenção do design**:

1. **Vidas, pontos, recorde e pausa funcionam.** No Unity o `GameManager` não está em nenhuma cena, então nada disso aparece. Aqui ele existe, com 1 vida (valor de `MainMenuManager.startLives`; mude `START_LIVES` em `constants.py` para 3 se quiser).
2. **A Fase 2 é alcançável**: vence-se a Fase 1 → Fase 2 → tela de vitória. "Fases" só libera a 2 depois de você chegar nela.
3. **A plataforma móvel carrega quem está em cima** (o código de "carona" do Unity depende de uma tag `MovingPlatform` que nenhum objeto tem). Os inimigos são assentados no chão antes da fase começar, para o que nasce sobre a plataforma ir junto com ela.
4. **A música repete nas duas fases** (no Unity a Fase 2 tinha `loop` desligado).
5. A mecânica de **pisar no inimigo para atordoá-lo** não foi portada: no Unity ela está desligada (HeadCheck com colisor *trigger* e `Rigidbody2D` desativado), e o jogo diz "não encoste em nenhum inimigo".
6. Colisão do jogador = só os "pés" (círculo de raio 0,1 do Unity virou caixa 0,2×0,2), como no original.

## Regenerar os assets a partir do Unity

Só necessário se você mudar o projeto Unity:

```bash
pip install -r requirements-dev.txt
python tools/extract_unity.py
```

## Créditos e licença

Ideia original: Brian Winn e Greg Kozma (Michigan State University, curso do Coursera). Arte e áudio vêm do
material do curso. Veja a seção de licenciamento em `../ANALISE.md` antes de redistribuir.

## Rodar no navegador (Netlify)

O jogo também roda no navegador via [pygbag](https://github.com/pygame-web/pygbag) (Python em WebAssembly).
O Netlify só serve arquivos estáticos, então basta publicar a pasta `web/` da raiz do repositório.

**Testar localmente**

```bash
cd web && python -m http.server 8000      # abra http://localhost:8000 e clique na tela para iniciar
```

**Publicar:** no Netlify use *Add new site → Import from Git*; o `netlify.toml` já aponta `publish = "web"` (sem build).
Ou arraste a pasta `web/` em *Deploys → drag and drop*.

**Regenerar `web/`** depois de mudar o jogo (precisa de `ffmpeg`):

```bash
pip install pygbag && python tools/build_web.py
```

Detalhes da versão web:
- O primeiro clique na página é obrigatório (o navegador só libera o áudio depois de um gesto do usuário).
- O runtime do Python (~7 MB) é baixado do CDN do pygbag na primeira visita; o jogo em si tem ~1,4 MB. Precisa de internet.
- O áudio é convertido para `.ogg` mono no build; a fonte do texto corrido é a embutida do pygame.
- Recorde e fases liberadas são salvos no armazenamento virtual do pygbag, que pode não persistir entre visitas.
- Funciona no teclado (setas/WASD + espaço). Não há controles de toque.

## Gerar o .exe (Windows) pelo GitHub Actions

O workflow `.github/workflows/build-exe.yml` roda os testes, empacota o jogo com PyInstaller
(arquivo único, sem janela de console, assets embutidos) e dá um teste rápido de abertura.

- **Baixar:** aba *Actions* > execução mais recente de *Build Windows .exe* > *Artifacts* >
  `SuperSpattyBros-windows` (contém o `.exe` e um `.zip`).
- **Rodar sob demanda:** *Actions* > *Build Windows .exe* > *Run workflow* (disponível depois que o
  workflow estiver na branch principal).
- **Release:** ao criar uma tag `v*` (ex.: `git tag v1.0 && git push origin v1.0`), o `.zip` também vai
  para a página de Releases.
- **Localmente (no Windows):**

```bash
pip install -r requirements.txt pyinstaller
pyinstaller --noconfirm --clean --onefile --windowed --name SuperSpattyBros --add-data "assets;assets" run.py
```

O executável não é assinado: o Windows SmartScreen pode avisar "editor desconhecido" na primeira
execução (*Mais informações > Executar assim mesmo*). O recorde fica em `%USERPROFILE%\.super_spatty_bros.json`.

### Lançar uma nova versão (Release automático)

A versão está em `python/VERSION`. A cada merge no `master`, o workflow confere se a tag
`v<versão>` já tem Release; se não tiver, ele cria um (marcado como pré-lançamento enquanto a versão
começar com `0.`) com o `SuperSpattyBros-windows.zip` anexado e as notas de `.github/release-notes.md`.
Para lançar a próxima: edite `python/VERSION` (ex.: `0.0.2`), atualize as notas se quiser e faça o merge.
