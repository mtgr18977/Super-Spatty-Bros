Primeira versão do port de **Super Spatty Bros.** (Unity → Python/pygame).

## O que tem
| Item | Detalhe |
|---|---|
| Jogo | 2 fases, menus, HUD, vidas, recorde salvo, pausa, pulo duplo e música |
| Windows | `SuperSpattyBros.exe` dentro do `.zip` abaixo (sem instalação) |
| Código | `python/` (rode com `pip install -r requirements.txt && python run.py`) |
| Web | pasta `web/` (pygbag/WebAssembly) pronta para o Netlify |
| Análise | `ANALISE.md` com os problemas do projeto Unity e como melhorar |

## Controles
Setas ou WASD para andar, **Espaço** para pular (dois pulos no ar), **Esc** para pausar.

## Avisos
- O `.exe` **não é assinado**: o Windows SmartScreen pode avisar "editor desconhecido". Use *Mais informações → Executar assim mesmo*.
- O build é testado no GitHub apenas até a abertura do programa (sem tela real); jogue uma fase para confirmar.
- A versão web ainda não foi validada em navegador.
- Licença: o repositório está sob GPL v3, mas código e arte vêm do material do curso da MSU; confira os termos antes de redistribuir.
