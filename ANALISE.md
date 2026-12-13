# Análise do repositório Super Sparty Bros.

Análise do projeto Unity (2018.1.1f1) feito no curso MOOC do Coursera (Michigan State University), com diagnóstico, plano de melhoria e a versão portada para Python.

> **Como ler os níveis de certeza.** *Verificado* = li o código/cena/arquivo e conferi. *Simulado* = resultado da minha simulação com a física portada do Unity (não rodei o Unity neste ambiente). *Hipótese* = vale confirmar abrindo o jogo no Unity.

## 1. Resumo

| | |
|---|---|
| O que é | Plataforma 2D: chegar à rosa em cada fase sem tocar em inimigos. 2 fases + menu, Game Over e vitória |
| Código próprio | 15 scripts C#, 1.347 linhas; a maior parte é do material do curso |
| Seus acréscimos | pulo duplo (`CharacterController2D.cs`, linhas 113-129 e 191-200) e `simulated = false` no congelamento (linha 207) — dá para ver pela indentação com espaços e pelos comentários em português |
| Arte | 47 PSDs de 16×16 px (pixel art), 11 arquivos de áudio |
| Histórico Git | 5 commits (2019-10 e 2024-10) |
| **Principal problema** | **o `GameManager` não está em nenhuma cena**: o jogo roda, mas sem pontos, vidas, pausa, troca de fase e a Fase 2 fica inalcançável |

## 2. Onde melhorar (por prioridade)

### 🔴 Crítico — o jogo não faz o que o design promete

| # | Problema | Evidência (verificado) | Consequência |
|---|---|---|---|
| 1 | `GameManager` ausente das cenas | o GUID de `GameManager.cs` não aparece em nenhum `.unity` nem `.prefab`; `Level 1` e `Level 2` não têm Canvas/HUD | Sem placar/recorde/vidas na tela; Esc não pausa; ao pegar a rosa o jogador só congela (nada carrega a próxima fase); morrer só recarrega a fase |
| 2 | Fase 2 inalcançável numa instalação nova | `PlayerPrefManager.UnlockLevel()` só é chamado por `GameManager.refreshPlayerState()` (item 1); o menu "Fases" habilita um botão só se a chave existe | O botão "Level 2" fica desabilitado; o botão "Início" só carrega a Fase 1. A README promete "dois níveis" |
| 3 | `FreezeMotion()` desliga `_rigidbody.simulated`, `UnFreezeMotion()` nunca religa (linhas 204-214) | leitura do código | Quando o item 1 for corrigido, `Respawn` deixa o Sparty congelado: sem gravidade, sem mover |

### 🟠 Alto — bugs e armadilhas

| # | Problema | Onde | Detalhe |
|---|---|---|---|
| 4 | Plataforma móvel não carrega ninguém | `CharacterController2D.cs:174-189`, `Enemy.cs:180-195` | O código usa a tag `MovingPlatform`, mas **nenhum objeto das duas fases tem essa tag** (todas as `Platform` são `Platform`). Código morto. Na minha simulação, sem a carona o inimigo que nasce sobre a plataforma da Fase 1 cai do outro lado e mata o jogador no spawn em ~1 s *(simulado; hipótese para o Unity, onde a fricção do Box2D pode carregá-lo)* |
| 5 | `Camera2DFollow.Start()` usa `target.position` **antes** do teste de null | `Camera2DFollow.cs:24-36` | Se `target` for nulo estoura `NullReferenceException`; o teste de baixo é código inalcançável |
| 6 | `MenuPauseAndLoadLevel` chama `Invoke` dentro de `Update()` | `MenuPauseAndLoadLevel.cs:11-13` | Agenda ~120 `Invoke` em 2 s de tela de loading. Deve ser `Start()` |
| 7 | Moeda e rosa têm a tag `Player` | `Coin.prefab`, `Victory.prefab` | `Enemy.OnTriggerEnter2D` (`Enemy.cs:156-159`) faz `GetComponent<CharacterController2D>()` em qualquer coisa com tag `Player` e usa o resultado sem checar. Se um inimigo encostar numa moeda: `NullReferenceException`. Nos layouts atuais não acontece (simulei 60 s, nenhum contato), mas qualquer ajuste de fase pode disparar |
| 8 | Mecânica de pisar no inimigo está inerte | `EnemyStun.cs`, `Enemy.prefab` | `HeadCheck` tem colisor *trigger* e `Rigidbody2D` com `simulated = 0`, mas `EnemyStun` usa `OnCollisionEnter2D` (nunca dispara em trigger). `Enemy.Stunned()` e a corrotina `Stand()` nunca rodam. Decida: remover ou consertar |
| 9 | **Pulo duplo derruba o design da Fase 1** *(simulado; hipótese para o Unity)* | `CharacterController2D.cs`, física: `jumpForce` 600, `gravityScale` 2 | Pulo simples ≈ 3,6 u; duplo ≈ 7,2 u. A rosa fica 6,9 u acima do spawn. Pulo duplo reto vence a fase em ~1,5 s em ~75% dos tempos de largada (30 de 40 testados, contando inimigos). Moedas e plataformas viram opcionais. Veja o gráfico abaixo |
| 10 | API/plataformas obsoletas | `Coin.cs:29`, `Victory.cs:28`, `DeathZone.cs:15` (`DestroyObject`); `MainMenuManager.cs:110-111` (`OSXWebPlayer`, `WindowsWebPlayer`) | A README recomenda Unity 2021.3+, onde essas APIs estão obsoletas/removidas — pode quebrar a compilação ao atualizar *(hipótese; não compilei)*. Use `Destroy()` e apague os `case` de WebPlayer |

![pulo vs rosa](docs/analise/03_pulo_vs_rosa.png)

### 🟡 Médio — higiene do repositório

![arquivos versionados](docs/analise/01_arquivos_versionados.png)

| Problema | Dados | Como resolver |
|---|---|---|
| `Library/` versionada | 2.985 dos 3.271 arquivos rastreados (91%), 19 MB contra 9,9 MB de `Assets/` | Adicionar `.gitignore` do Unity e `git rm -r --cached Library .vs *.csproj *.sln` |
| Sem `.gitignore` | `.collabignore` existe, mas o Git ignora ele | `.gitignore` do template Unity (GitHub) |
| `.vs/.../.suo`, `*.csproj`, `*.sln` versionados | `.csproj` tem caminho absoluto `D:\Unity\2018.1.1f1\...` | Mesmo comando acima |
| `WSATestCertificate.pfx` versionado | certificado de teste da Windows Store gerado pelo Unity | Remover do Git e desativar no Player Settings se não publicar na Store |
| Versão do Unity diverge da README | `ProjectVersion.txt` = 2018.1.1f1; README = "2021.3 ou superior" | Corrigir a README ou migrar de verdade para uma LTS atual |
| `.gitattributes` só com `* text=auto` | arquivos de cena/prefab sem merge e binários sem LFS | `*.unity *.prefab *.asset merge=unityyamlmerge eol=lf`; LFS para `psd/wav/ogg` |
| Mensagens de commit | `01`, `Readme`, `Update README.md` ×2 | Convenção (`feat:`, `fix:`…); commits pequenos |
| Commits de 2024 usam e-mail pessoal | os de 2019 usam o `noreply` do GitHub | `git config user.email <id>+<user>@users.noreply.github.com` |

### 🟡 Médio — código e assets

| Tema | Dados | Sugestão |
|---|---|---|
| Strings mágicas | 9 comparações `.tag == "..."`; nomes de layer/tag espalhados | `CompareTag` + constantes (`static class Tags`/`Layers`) |
| Duplicação | `Awake()` de `CharacterController2D` e `Enemy` repetem o mesmo bloco de `GetComponent`+log; "carona" duplicada | `[RequireComponent]` + método utilitário; ou um componente `RidesPlatform` |
| Física na hora errada | `rigidbody.velocity` é setado em `Update()` (`CharacterController2D.cs:139`) | Ler input no `Update`, aplicar velocidade em `FixedUpdate` |
| `Physics2D.IgnoreLayerCollision` todo quadro | `CharacterController2D.cs:144`, altera a matriz **global** | `PlatformEffector2D` (plataforma one-way nativa) |
| Tiles fora da grade | Fase 2: 103 tiles com 36 offsets X e 36 offsets Y diferentes | `Tilemap` (Unity 2018.3+) + `CompositeCollider2D`; evita frestas/arestas "fantasma" |
| Filtro de textura inconsistente | 29 PSDs em *Point*, 17 no padrão (suavizado): inimigos e moedas ficam borrados ao lado do cenário nítido | `filterMode: Point` em todos; Sprite Atlas |
| Áudio sem compressão | 80% dos bytes em `.wav`; `Music_MainMenu.wav` sozinho = 2,7 MB (49%) | Converter para `.ogg` (tipicamente 5–10× menor) |
| Música da Fase 2 não repete | `AudioSource.loop = 0` (Fase 1: loop, volume 0,3; Fase 2: sem loop, volume 1) | Padronizar |
| Estado de jogo em `PlayerPrefs` | vidas e pontos da sessão passam pelo `PlayerPrefs` a cada troca de fase | Objeto estático/ScriptableObject para a sessão; `PlayerPrefs` só para recorde e progresso |
| Código morto | `ScreenshotUtility.cs` (nenhuma cena usa), `EnemyStun`, `Enemy.Stunned` | Remover ou ligar |
| Estilo misto | tabs (curso, inglês) vs. espaços (seu código, português) | `.editorconfig` + um idioma só nos comentários |
| `LevelCompete` | typo no nome do método público | Renomear para `LevelComplete` |
| Sem testes/CI | — | Unity Test Framework + GitHub Actions (GameCI) |
| Design de fases | Fase 2 não tem moedas (o placar fica sem sentido); só 1 vida e sem checkpoint | Decisão de design; ao menos documentar |

### 🔵 Documentação (README)

| Problema | Correção |
|---|---|
| Diz "setas direcionais"; o jogo mostra "WASD + barra de espaço" e aceita controle | Unificar e listar o **pulo duplo**, ausente em todo lugar |
| Instrução de instalar começa pelo Unity, mas não diz que precisa da versão 2018.1 | Corrigir versão; citar Unity Hub |
| Sem captura de tela, GIF, link de download/build | Adicionar (o `ScreenshotUtility`, hoje sem uso, tira capturas com a tecla S) |
| Sem créditos | O jogo credita Brian Winn e Greg Kozma/MSU; a README não |
| README em português, código misto | Escolher: README em PT-BR e comentários em inglês (ou o contrário) e manter |

### ⚖️ Licença — verificar

A `LICENSE` é GPL v3, mas o código-base (e provavelmente arte e áudio) vem do material do curso da MSU (cabeçalho do `ScreenshotUtility.cs`: "Michigan State University — GEL Lab"; `Camera2DFollow` é do Unity Standard Assets). Não sou advogado e não conferi os termos do curso: **leia os termos do Coursera/MSU e a licença dos Standard Assets antes de redistribuir ou publicar builds**. Se os assets não forem redistribuíveis, deixe só o seu código (acréscimos) sob GPL.

## 3. Plano sugerido

| Passo | Esforço | Ganho |
|---|---|---|
| 1. `.gitignore` + `git rm --cached` de `Library/.vs/*.csproj/*.sln/*.pfx` | 15 min | repo 91% menor em arquivos |
| 2. Colocar o `GameManager` + Canvas HUD de volta nas fases (prefab) | 1–2 h | itens 1, 2 resolvidos |
| 3. Corrigir `simulated`, `Camera2DFollow`, `Invoke`, tag `MovingPlatform` | 30 min | itens 3–6 |
| 4. Playtest da Fase 1 com pulo duplo e ajustar o design (subir a rosa, ou restringir o pulo duplo (ex.: só depois de pegar um item)) | 1 h | item 9 |
| 5. `CompareTag`, constantes, `FixedUpdate`, `PlatformEffector2D`, Tilemap | meio dia | qualidade e física |
| 6. README, licença, créditos | 1 h | |

## 4. O port para Python

Pedido: portar para uma linguagem mais simples. Escolhi **Python 3 + pygame-ce** (você já programa em Python). Código em [`python/`](python/README.md).

![menu](docs/analise/07_port_menu.png)

| | Unity | Python |
|---|---|---|
| Para rodar | Unity Hub + editor 2018.1 (~GB) | `pip install pygame-ce && python run.py` |
| Linhas de jogo | 1.347 C# + 6 cenas YAML + prefabs | ~1.000 Python + 2 JSON |
| Física | Box2D | AABB próprio (~90 linhas), com os mesmos números |
| Testes | nenhum | 27 (unitários + solver) |

**Como foi feito.** O `tools/extract_unity.py` lê o YAML das cenas e dos prefabs, resolve as instâncias de prefab e a hierarquia, e exporta cada fase (tiles, plataformas, inimigos com waypoints, moedas, zonas de morte, decoração) em JSON; converte os PSDs em PNG (fatiando o sprite sheet do Sparty) e copia o áudio. Os números de jogo (velocidade, gravidade, impulso do pulo, taxas de animação) vêm direto dos scripts e `.anim`.

**Validação.** (a) Os JSONs batem com as cenas (testes `DadosDoUnity`). (b) O pulo simples dá 3,6 u (teoria: v²/2g = 3,67). (c) Um **solver** de busca acha um caminho até a rosa nas duas fases com a física do jogo (Fase 1: 1,5 s; Fase 2: 8,3 s de jogo, ignorando inimigos). (d) Capturas renderizadas conferidas visualmente.

**O que o port *não* é.** Não rodei o Unity para comparar quadro a quadro; é uma reimplementação fiel pelos dados, não uma cópia exata do Box2D. As diferenças deliberadas (vidas/HUD/pausa ligados, plataforma carrega, Fase 2 alcançável, música com loop) estão na lista em [`python/README.md`](python/README.md#decisões-e-diferenças-em-relação-ao-build-do-unity).

### Mapas das fases (extraídos do Unity)

![fase 1](docs/analise/04_fase1_mapa.png)
![fase 2](docs/analise/05_fase2_mapa.png)

### Outras alternativas (se não for Python)

| Opção | Quando | Observação |
|---|---|---|
| **Godot 4 (GDScript)** | quer editor visual e exportar para web/mobile | sintaxe parecida com Python; o JSON das fases serve de base |
| **Pygame (feito)** | scripting puro, fácil de ler e ensinar | sem editor |
| **PICO-8 / Love2D (Lua)** | jogos minúsculos, retro | |
| **Phaser / JS** | rodar no navegador | |
