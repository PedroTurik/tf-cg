# Cidade Virtual Tasks

## Execution Protocol (MANDATORY -- do not skip)

Implement these tasks with the `tlc-spec-driven` skill: **activate it by name and follow its Execute flow and Critical Rules.** Do not search for skill files by filesystem path. The skill is the source of truth for the full flow (per-task cycle, sub-agent delegation, adequacy review, Verifier, discrimination sensor).

**If the skill cannot be activated, STOP and tell the user — do not proceed without it.**

---

**Design**: `.specs/features/cidade-virtual/design.md`
**Status**: Draft

---

## Test Coverage Matrix

> Generated from codebase, project guidelines, and spec — confirm before Execute. Guidelines found: **none** (no test infra in repo) — strong defaults applied, adaptado a um app OpenGL: lógica pura é testada 1:1 com as ACs; a camada de render/GLUT precisa de contexto gráfico e é verificada rodando (usuário tem display) — AD-006.

| Code Layer | Required Test Type | Coverage Expectation | Location Pattern | Run Command |
| ---------- | ------------------ | -------------------- | ---------------- | ----------- |
| Lógica pura de domínio (`src/mapa.py`, `src/jogo.py`, `src/camera.py`) | unit | Todos os ramos; 1:1 com ACs (CITY-01/02/03/04, VEHI-*, CAM-*, FUEL-*); todo edge case listado | `tests/test_*.py` | `python3 -m pytest tests/ -q` |
| Utilitário de mapa (`src/gerar_mapa.py`) | unit | Arquivo gerado parseia; ≥ 50 prédios; maior dimensão = 1000 m | `tests/test_gerar_mapa.py` | `python3 -m pytest tests/ -q` |
| Loader de textura (`src/textura.py`) — mapeamento de nomes/enum | unit | Ordem do enum de conectividade == `Texturas.h` | `tests/test_textura.py` | `python3 -m pytest tests/ -q` |
| Render + GLUT (`src/CidadeVirtual.py`) | none (smoke) | Importa sem erro com GLUT sob `__main__`; verificação visual ao rodar | `tests/test_smoke_import.py` | `python3 -m pytest tests/ -q` |

## Gate Check Commands

> Generated from codebase — confirm before Execute.

| Gate Level | When to Use | Command |
| ---------- | ----------- | ------- |
| Quick | Após tasks com testes unitários (lógica pura) | `.venv/bin/python -m pytest tests/ -q` |
| Full | Igual ao Quick (sem e2e/integração num app gráfico) | `.venv/bin/python -m pytest tests/ -q` |
| Build | Após tasks de render/config | `.venv/bin/python -m pytest tests/ -q` (inclui smoke import) |

> **Ambiente:** deps já instaladas em `.venv` (PyOpenGL 3.1.10, pytest 9.1.1, numpy/Pillow via system-site-packages). Sempre rodar testes e o app com `.venv/bin/python` (o Arch é externally-managed; `python3 -m pip` global falha). Git: branch `feat/cidade-virtual`; commits com footer `Co-Authored-By: Claude Opus 4.8 <noreply@anthropic.com>`.

---

## Execution Plan

### Phase 1: Fundação + Mapa

```
T1 → T2 → T3 → T4
```

### Phase 2: Lógica de jogo

```
T5 → T6 → T7 → T8 → T9
```

### Phase 3: Renderização + GLUT

```
T10 → T11 → T12 → T13 → T14 → T15 → T16
```

---

## Task Breakdown

### T1: Estrutura do projeto + dependências + reuso
**Status**: ✅ Done
**What**: Criar `src/` e `tests/`, copiar `Ponto.py` e `ListaDeCoresRGB.py` para `src/`, copiar `texturas/*.png` para `src/texturas/`, criar `requirements.txt` (PyOpenGL, PyOpenGL_accelerate, numpy, Pillow, pytest) e instalar.
**Where**: `src/`, `tests/`, `requirements.txt`
**Depends on**: None
**Reuses**: `OpenGL-PY/Ponto.py`, `OpenGL-PY/ListaDeCoresRGB.py`, `texturas/*.png`
**Requirement**: infra (habilita CITY/VEHI/CAM/FUEL)
**Tools**: MCP: NONE · Skill: NONE
**Done when**:
- [ ] `src/Ponto.py` e `src/ListaDeCoresRGB.py` presentes e importáveis
- [ ] `src/texturas/` com as 12 PNGs de rua
- [ ] `pip install -r requirements.txt` conclui; `python3 -c "import OpenGL, pytest"` OK
- [ ] `python3 -m pytest tests/ -q` roda (0 testes ou coleta vazia OK)
**Tests**: none (infra) · **Gate**: build

### T2: `mapa.py` — parsing e tipos de célula
**Status**: ✅ Done
**What**: `carregar_mapa`, classe `Mapa` com dimensões/`cell_size`, `tipo/altura_predio/eh_rua`, `player_start`, `capsulas`, `predios`, `world_to_cell`, `cell_to_world_center`.
**Where**: `src/mapa.py`, `tests/test_mapa.py`
**Depends on**: T1
**Reuses**: enum de conectividade (ordem de `texturas/Texturas.h`)
**Requirement**: CITY-01, CITY-03, CITY-04
**Tools**: MCP: NONE · Skill: NONE
**Done when**:
- [ ] Parse de dims+matriz+cell_size; erro claro em arquivo ausente/malformado
- [ ] `tipo`/`altura_predio`/`eh_rua`/`player_start`/`capsulas`/`predios` corretos para um mapa fixture
- [ ] `world_to_cell`/`cell_to_world_center` inversos consistentes
- [ ] Gate `python3 -m pytest tests/ -q`; Test count: ≥ 8 testes passam
**Tests**: unit · **Gate**: quick

### T3: `mapa.py` — conectividade derivada
**Status**: ✅ Done
**What**: `Mapa.conectividade(lin,col)` retorna o índice de textura (CROSS/DL/DLR/DR/LR/None/UD/UDL/UDR/UL/ULR/UR) a partir dos vizinhos N/S/L/O que são rua.
**Where**: `src/mapa.py` (modify), `tests/test_conectividade.py`
**Depends on**: T2
**Reuses**: enum de conectividade
**Requirement**: CITY-02
**Tools**: MCP: NONE · Skill: NONE
**Done when**:
- [ ] Reta horizontal → LR; vertical → UD; cruzamento 4-vias → CROSS; cantos/T corretos; isolada → None
- [ ] Gate `python3 -m pytest tests/ -q`; Test count: ≥ 8 testes (um por padrão de conectividade)
**Tests**: unit · **Gate**: quick

### T4: `gerar_mapa.py` — gerar `mapa_cidade.txt`
**Status**: ✅ Done
**What**: Gerar deterministicamente um mapa 40×40, célula 25 m (⇒ 1000 m), ruas em grade atravessando toda a cidade, ≥ 50 prédios com alturas variadas (10–80 m), 1 posição inicial em rua, cápsulas em ruas; escrever `src/mapa_cidade.txt`.
**Where**: `src/gerar_mapa.py`, `src/mapa_cidade.txt` (gerado), `tests/test_gerar_mapa.py`
**Depends on**: T2, T3
**Reuses**: `mapa.py` para validar o arquivo gerado
**Requirement**: CITY-01, CITY-03, CITY-04
**Tools**: MCP: NONE · Skill: NONE
**Done when**:
- [ ] Rodar o gerador escreve `src/mapa_cidade.txt`
- [ ] `carregar_mapa("src/mapa_cidade.txt")`: ≥ 50 prédios; maior dimensão = 1000 m; ≥ 1 posição inicial; ≥ 8 cápsulas em ruas
- [ ] Gate `python3 -m pytest tests/ -q`; Test count: ≥ 4 testes
**Tests**: unit · **Gate**: quick

### T5: `jogo.py` — estado + movimento + velocidade + suavidade
**Status**: ✅ Done
**What**: Classe `Jogo(mapa)` (posição no `player_start`, tanque cheio, parado); `alterna_movimento()`; `atualizar(dt)` avança `pos += dir*100*dt` quando em movimento.
**Where**: `src/jogo.py`, `tests/test_movimento.py`
**Depends on**: T4
**Reuses**: `Ponto`, `mapa.py`
**Requirement**: VEHI-01, VEHI-04
**Tools**: MCP: NONE · Skill: NONE
**Done when**:
- [ ] Espaço alterna em_movimento; velocidade = 100 m/s (deslocamento = 100·dt)
- [ ] Movimento contínuo (posição fracionária, sem snap de célula)
- [ ] Gate quick; Test count: ≥ 5 testes
**Tests**: unit · **Gate**: quick

### T6: `jogo.py` — colisão e limites
**Status**: ✅ Done
**What**: Em `atualizar`, antes de avançar, checar célula-alvo; se não é rua ou fora dos limites → `em_movimento=False` e não ultrapassa o limite.
**Where**: `src/jogo.py` (modify), `tests/test_colisao.py`
**Depends on**: T5
**Reuses**: `mapa.eh_rua`, `world_to_cell`
**Requirement**: VEHI-03
**Tools**: MCP: NONE · Skill: NONE
**Done when**:
- [ ] Para ao encontrar quadra/prédio à frente; para na borda sem sair do mapa; segue em rua livre
- [ ] Gate quick; Test count: ≥ 5 testes (inclui edge cases de borda e beco)
**Tests**: unit · **Gate**: quick

### T7: `jogo.py` — combustível e cápsulas
**Status**: ✅ Done
**What**: Consumo proporcional à distância em `atualizar`; coletar cápsula da célula atual (reabastece + remove); combustível 0 impede avanço.
**Where**: `src/jogo.py` (modify), `tests/test_combustivel.py`
**Depends on**: T6
**Reuses**: `mapa.capsulas`
**Requirement**: FUEL-01, FUEL-02, FUEL-03
**Tools**: MCP: NONE · Skill: NONE
**Done when**:
- [ ] Combustível cai proporcional à distância; passar por cápsula reabastece e remove só aquela
- [ ] Combustível 0 ⇒ não avança
- [ ] Gate quick; Test count: ≥ 6 testes (inclui cápsulas adjacentes e zero)
**Tests**: unit · **Gate**: quick

### T8: `jogo.py` — giro, troca de câmera e olhar
**Status**: ✅ Done
**What**: `gira(delta_graus)` altera heading; `alterna_camera()` PRIMEIRA↔TERCEIRA; `olhar(dyaw,dpitch)` ajusta offsets sem mudar heading; alvo da 3ª pessoa centro↔veículo.
**Where**: `src/jogo.py` (modify), `tests/test_controles.py`
**Depends on**: T7
**Reuses**: `Ponto.rotacionaY`
**Requirement**: VEHI-02, CAM-02, CAM-03
**Tools**: MCP: NONE · Skill: NONE
**Done when**:
- [ ] `gira` muda direção; `olhar` muda yaw/pitch sem mudar heading; `alterna_camera` alterna modo
- [ ] Gate quick; Test count: ≥ 5 testes
**Tests**: unit · **Gate**: quick

### T9: `camera.py` — parâmetros de `gluLookAt`
**Status**: ✅ Done
**What**: `parametros_camera(jogo,mapa) -> (olho,alvo,up)` para 1ª pessoa (dentro do veículo, direção+olhar) e 3ª pessoa (externa; alvo = centro do cenário ou veículo).
**Where**: `src/camera.py`, `tests/test_camera.py`
**Depends on**: T8
**Reuses**: `Ponto`, `jogo.py`, `mapa`
**Requirement**: CAM-01, CAM-02, CAM-03
**Tools**: MCP: NONE · Skill: NONE
**Done when**:
- [ ] 1ª pessoa: olho ≈ posição do veículo; alvo à frente na direção+olhar
- [ ] 3ª pessoa: olho externo; alvo = centro do cenário (default) ou veículo
- [ ] Gate quick; Test count: ≥ 5 testes
**Tests**: unit · **Gate**: quick

### T10: `textura.py` — loader RGBA→RGB + enum
**Status**: ✅ Done
**What**: `LoadTexture` corrigido (`convert("RGB")`, `getdata()`), `carregar_texturas_rua`, `usar_textura`, `NOMES_TEXTURAS`.
**Where**: `src/textura.py`, `tests/test_textura.py`
**Depends on**: T1
**Reuses**: `OpenGL-PY/Texture.py`
**Requirement**: CITY-02
**Tools**: MCP: NONE · Skill: NONE
**Done when**:
- [ ] `NOMES_TEXTURAS` na ordem do enum de `Texturas.h` (testável sem GL)
- [ ] Loader trata PNG RGBA sem erro (verificado ao rodar o app)
- [ ] Gate quick; Test count: ≥ 2 testes (mapeamento de nomes)
**Tests**: unit · **Gate**: quick

### T11: `CidadeVirtual.py` — bootstrap GLUT + smoke import
**Status**: ✅ Done
**What**: Janela, `init`, `reshape`, `animate`, registro de callbacks e `glutMainLoop` sob `if __name__ == "__main__":`; importável sem abrir janela.
**Where**: `src/CidadeVirtual.py`, `tests/test_smoke_import.py`
**Depends on**: T9, T10
**Reuses**: boilerplate GLUT do `SimuladorDeCidade-VersaoBasica2025.py`
**Requirement**: SYS-01 (parcial), infra de render
**Tools**: MCP: NONE · Skill: NONE
**Done when**:
- [ ] `import CidadeVirtual` não abre janela nem erra
- [ ] Gate build; Test count: ≥ 1 teste (smoke import)
**Tests**: none (smoke) · **Gate**: build

### T12: `CidadeVirtual.py` — desenhar cidade (ruas + prédios)
**Status**: ✅ Done
**What**: `desenhar_cidade`: ladrilho texturizado por `mapa.conectividade` em cada rua; paralelepípedo por prédio com altura do mapa e cor variada.
**Where**: `src/CidadeVirtual.py` (modify)
**Depends on**: T11
**Reuses**: `DesenhaLadrilhoTEX`, `DesenhaPredio`, `defineCor`
**Requirement**: CITY-02, CITY-03
**Tools**: MCP: NONE · Skill: NONE
**Done when**:
- [ ] Ruas texturizadas por conectividade; ≥ 50 prédios coloridos de alturas variadas (verificação visual ao rodar)
- [ ] Gate build (smoke import continua OK)
**Tests**: none (visual/run) · **Gate**: build

### T13: `CidadeVirtual.py` — desenhar veículo + cápsulas
**Status**: ✅ Done
**What**: `desenhar_veiculo` (paralelepípedo proporcional às ruas, orientado por heading) e `desenhar_capsulas` (marcador nas células com cápsula restante).
**Where**: `src/CidadeVirtual.py` (modify)
**Depends on**: T12
**Reuses**: primitivas GLUT, `defineCor`
**Requirement**: VEHI-05, FUEL-02
**Tools**: MCP: NONE · Skill: NONE
**Done when**:
- [ ] Veículo desenhado na `jogo.pos`, proporcional (~4×2 m); cápsulas visíveis somem ao coletar (visual)
- [ ] Gate build
**Tests**: none (visual/run) · **Gate**: build

### T14: `CidadeVirtual.py` — câmeras (PosicUser via camera.py)
**Status**: ✅ Done
**What**: `PosicUser` usa `camera.parametros_camera` para 1ª/3ª pessoa e olhar.
**Where**: `src/CidadeVirtual.py` (modify)
**Depends on**: T13
**Reuses**: `camera.py`
**Requirement**: CAM-01, CAM-02, CAM-03
**Tools**: MCP: NONE · Skill: NONE
**Done when**:
- [ ] Alternar câmera muda ponto de vista (dentro/fora); olhar muda orientação (visual)
- [ ] Gate build
**Tests**: none (visual/run) · **Gate**: build

### T15: `CidadeVirtual.py` — entrada + loop de jogo
**Status**: ✅ Done
**What**: `keyboard`/`special_keys`: espaço (start/stop), setas (giro), teclas de olhar, troca de câmera, alvo 3ª pessoa, ESC (sair); `animate(dt)` chama `jogo.atualizar(dt)`.
**Where**: `src/CidadeVirtual.py` (modify)
**Depends on**: T14
**Reuses**: callbacks GLUT do exemplo base
**Requirement**: VEHI-01, VEHI-02, CAM-*, SYS-01
**Tools**: MCP: NONE · Skill: NONE
**Done when**:
- [ ] Espaço/setas/olhar/câmera/ESC funcionam; movimento avança via dt (visual/run)
- [ ] ESC encerra a qualquer momento
- [ ] Gate build
**Tests**: none (visual/run) · **Gate**: build

### T16: `CidadeVirtual.py` — HUD 2D
**Status**: ✅ Done
**What**: `desenhar_hud`: área 2D com combustível, câmera atual e estado (movimento/parado); linha divisória.
**Where**: `src/CidadeVirtual.py` (modify)
**Depends on**: T15
**Reuses**: `DesenhaEm2D`, `PrintString`
**Requirement**: HUD-01
**Tools**: MCP: NONE · Skill: NONE
**Done when**:
- [ ] HUD mostra combustível/câmera/estado (visual/run)
- [ ] Gate build
**Tests**: none (visual/run) · **Gate**: build

---

## Phase Execution Map
```
Phase 1 → Phase 2 → Phase 3
Phase 1:  T1 → T2 → T3 → T4
Phase 2:  T5 → T6 → T7 → T8 → T9
Phase 3:  T10 → T11 → T12 → T13 → T14 → T15 → T16
```

---

## Task Granularity Check
| Task | Scope | Status |
| ---- | ----- | ------ |
| T1 | setup/infra (1 unidade) | ✅ |
| T2 | 1 módulo (parsing) | ✅ |
| T3 | 1 função (conectividade) | ✅ |
| T4 | 1 script gerador | ✅ |
| T5 | movimento (1 concern) | ✅ |
| T6 | colisão (1 concern) | ✅ |
| T7 | combustível (1 concern) | ✅ |
| T8 | controles/câmera-estado (1 concern) | ✅ |
| T9 | 1 módulo (camera) | ✅ |
| T10 | 1 módulo (textura) | ✅ |
| T11 | bootstrap (1 concern) | ✅ |
| T12 | desenho cidade (1 concern) | ✅ |
| T13 | desenho veículo/cápsula (1 concern) | ✅ |
| T14 | câmera-render (1 concern) | ✅ |
| T15 | input/loop (1 concern) | ✅ |
| T16 | HUD (1 concern) | ✅ |

## Diagram-Definition Cross-Check
| Task | Depends On (body) | Diagram Shows | Status |
| ---- | ----------------- | ------------- | ------ |
| T1 | None | (início) | ✅ |
| T2 | T1 | T1→T2 | ✅ |
| T3 | T2 | T2→T3 | ✅ |
| T4 | T2,T3 | T3→T4 (T2 via T3) | ✅ |
| T5 | T4 | T4→T5 | ✅ |
| T6 | T5 | T5→T6 | ✅ |
| T7 | T6 | T6→T7 | ✅ |
| T8 | T7 | T7→T8 | ✅ |
| T9 | T8 | T8→T9 | ✅ |
| T10 | T1 | (Phase 3 início; dep T1 anterior) | ✅ |
| T11 | T9,T10 | T10→T11 (T9 fase anterior) | ✅ |
| T12 | T11 | T11→T12 | ✅ |
| T13 | T12 | T12→T13 | ✅ |
| T14 | T13 | T13→T14 | ✅ |
| T15 | T14 | T14→T15 | ✅ |
| T16 | T15 | T15→T16 | ✅ |

## Test Co-location Validation
| Task | Code Layer | Matrix Requires | Task Says | Status |
| ---- | ---------- | --------------- | --------- | ------ |
| T1 | infra | none | none | ✅ |
| T2 | lógica pura | unit | unit | ✅ |
| T3 | lógica pura | unit | unit | ✅ |
| T4 | utilitário mapa | unit | unit | ✅ |
| T5 | lógica pura | unit | unit | ✅ |
| T6 | lógica pura | unit | unit | ✅ |
| T7 | lógica pura | unit | unit | ✅ |
| T8 | lógica pura | unit | unit | ✅ |
| T9 | lógica pura | unit | unit | ✅ |
| T10 | textura (nomes) | unit | unit | ✅ |
| T11 | render/GLUT | none (smoke) | none (smoke) | ✅ |
| T12–T16 | render/GLUT | none (visual) | none (visual) | ✅ |

**Nota:** T12–T16 são a camada de render/GLUT que exige contexto gráfico (AD-006); o gate é o smoke import + verificação visual ao rodar (usuário tem display). Toda regra de negócio testável já está coberta 1:1 nas tasks de lógica pura (T2–T9).
