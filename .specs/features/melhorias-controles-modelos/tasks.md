# Melhorias de Controle e Modelos 3D — Tasks

## Execution Protocol (MANDATORY -- do not skip)

Implement these tasks with the `tlc-spec-driven` skill: **activate it by name and follow its Execute flow and Critical Rules.** Do not search for skill files by filesystem path. The skill is the source of truth for the full flow (per-task cycle, sub-agent delegation, adequacy review, Verifier, discrimination sensor).

**If the skill cannot be activated, STOP and tell the user — do not proceed without it.**

---

**Design**: `.specs/features/melhorias-controles-modelos/design.md`
**Status**: Draft

---

## Test Coverage Matrix

> Generated from codebase (`tests/`, `conftest.py`), project guidelines, and spec — confirm before Execute. Guidelines found: none (sem `pytest.ini`/`Makefile`/thresholds) — governa **AD-006** (STATE.md): módulos puros por `pytest`, casca GL por smoke import + verificação visual. Strong defaults aplicados às camadas puras.

| Code Layer | Required Test Type | Coverage Expectation | Location Pattern | Run Command |
| ---------- | ------------------ | -------------------- | ---------------- | ----------- |
| Lógica pura de jogo (`src/jogo.py`) | unit | 1:1 aos ACs de DRIVE/LOOK; todos os edge cases (clamp de pitch, no-op em `(0,0)`, heading intacto) | `tests/test_controles.py`, `tests/test_mouse_olhar.py` | `.venv/bin/python -m pytest -q` |
| Loader `.obj` (`src/carregador_obj.py`) | unit | Todos os ACs de MODEL-01 + edge cases (tri, quad→fan, sem-normais→computa, `v/vt/vn`, arquivo faltando, sem geometria, índice inválido, tokens ignorados) | `tests/test_carregador_obj.py` | `.venv/bin/python -m pytest -q` |
| Regra de decoração (`src/decoracao.py`) | unit | Determinismo (mesma saída 2×); só células **não-rua**; monumento único e central; nomes de modelo válidos | `tests/test_decoracao.py` | `.venv/bin/python -m pytest -q` |
| Assets `.obj` (`src/modelos/*.obj`) | unit (via loader) | Cada asset committed carrega em `Malha` não-vazia (vértices e triângulos > 0) | `tests/test_modelos_assets.py` | `.venv/bin/python -m pytest -q` |
| Casca render/GLUT (`src/CidadeVirtual.py`) | none (build gate) | Import **sem** contexto GL (nenhuma chamada GL no import) + suíte verde; render conferido rodando o app (AD-006, lição L-001) | `tests/test_smoke_import.py` | `.venv/bin/python -m pytest -q` |

## Gate Check Commands

> Generated from codebase — confirm before Execute. A suíte roda em ~0.1s, então cada task roda a suíte inteira (não há separação unit/e2e).

| Gate Level | When to Use | Command |
| ---------- | ----------- | ------- |
| Quick | Após tasks de módulo puro | `.venv/bin/python -m pytest -q` |
| Full | Idem (sem camada e2e/integration separada) | `.venv/bin/python -m pytest -q` |
| Build | Após tasks da casca GL / conclusão de fase | `.venv/bin/python -m pytest -q` (inclui `test_smoke_import`) |

---

## Execution Plan

Phases are ordered and run sequentially — each phase completes before the next begins, and tasks within a phase execute in order.

### Phase 1: Controles (setas + mouse)

Lógica pura de dirigibilidade/olhar e o wiring dos callbacks GLUT.

```
T1 → T2 → T3
```

### Phase 2: Loader .obj + acervo

Parser puro e os arquivos de modelo.

```
T4 → T5
```

### Phase 3: Regra de povoamento

Colocação determinística (pura).

```
T6
```

### Phase 4: Render dos modelos (casca GL)

Display lists, substituição de prédio/veículo, decoração e iluminação.

```
T7 → T8 → T9
```

---

## Task Breakdown

### T1: DRIVE — inverter setas e acelerar o giro (`jogo.py`)

**What**: Adicionar `PASSO_GIRO = 8.0` e os métodos `gira_esquerda()` (`+PASSO_GIRO`) / `gira_direita()` (`-PASSO_GIRO`) em `Jogo`.
**Where**: `src/jogo.py` (modify); `tests/test_controles.py` (add)
**Depends on**: None
**Reuses**: `Jogo.gira` (`src/jogo.py:77`)
**Requirement**: DRIVE-01, DRIVE-02

**Tools**: MCP: NONE · Skill: NONE

**Done when**:

- [ ] `PASSO_GIRO == 8.0` definido em `jogo.py`.
- [ ] `gira_esquerda()` soma `+8.0` ao heading; `gira_direita()` soma `-8.0` (swap exato da baseline ←`-`/→`+`).
- [ ] Testes provam: sinais opostos entre esquerda/direita, magnitude 8.0, e que girar **não** altera `yaw_olhar`/`pitch_olhar`/`modo_camera`/`pos`/`em_movimento`.
- [ ] Gate passa: `.venv/bin/python -m pytest -q` (~73 passam, +3; sem deleções).

**Tests**: unit
**Gate**: quick
**Commit**: `feat(cidade-virtual): DRIVE inverte setas e dobra passo de giro (8°)`

---

### T2: LOOK — conversão mouse→olhar com clamp (`jogo.py`)

**What**: Adicionar `SENS_MOUSE = 0.15`, `PITCH_MAX = 89.0` e `olhar_mouse(dx, dy)` (yaw acumula, pitch = clamp(pitch − dy·SENS, ±PITCH_MAX); `(0,0)` = no-op; não toca heading/pos/movimento).
**Where**: `src/jogo.py` (modify); `tests/test_mouse_olhar.py` (new)
**Depends on**: None
**Reuses**: `Jogo.olhar`/`yaw_olhar`/`pitch_olhar` (`src/jogo.py:63,89`)
**Requirement**: LOOK-01, LOOK-02

**Tools**: MCP: NONE · Skill: NONE

**Done when**:

- [ ] `olhar_mouse(dx, dy)`: `yaw_olhar += dx*SENS_MOUSE`; `pitch_olhar` clampado em [−89, +89]; sinal de pitch = `-dy` (mouse p/ cima → olhar p/ cima).
- [ ] Testes provam: yaw acumula; pitch satura em ambos os limites; `olhar_mouse(0,0)` não muda nada; `heading_graus`/`pos`/`em_movimento` inalterados.
- [ ] Gate passa: `.venv/bin/python -m pytest -q` (~77 passam, +4; sem deleções).

**Tests**: unit
**Gate**: quick
**Commit**: `feat(cidade-virtual): LOOK olhar_mouse (yaw/pitch clampado, sem afetar carro)`

---

### T3: Wiring dos controles no GLUT (`CidadeVirtual.py`)

**What**: Ligar setas ←/→ a `gira_esquerda/gira_direita`, remover ↑/↓ e WASD do olhar, adicionar `mouse_motion` (delta vs centro, `glutWarpPointer`, descarta `(0,0)`) + registrar `glutPassiveMotionFunc`, esconder cursor (`glutSetCursor(GLUT_CURSOR_NONE)`) e warp inicial; importar `PASSO_GIRO` de `jogo` e remover a constante antiga da casca.
**Where**: `src/CidadeVirtual.py` (modify)
**Depends on**: T1, T2
**Reuses**: `keyboard`/`special_keys` (`:353,380`), bootstrap GLUT (`:397`)
**Requirement**: LOOK-03 (+ wiring DRIVE-01/02, LOOK-01/02)

**Tools**: MCP: NONE · Skill: NONE

**Done when**:

- [ ] `special_keys`: ← `gira_esquerda()`, → `gira_direita()`; ↑/↓ não chamam `olhar`.
- [ ] `keyboard`: w/s/a/d não chamam `olhar` (espaço/c/t/ESC mantidos).
- [ ] `mouse_motion(x,y)` calcula `dx,dy` vs centro atual da janela, ignora `(0,0)`, chama `jogo.olhar_mouse`, recentraliza com `glutWarpPointer`.
- [ ] `glutPassiveMotionFunc`, `glutSetCursor(GLUT_CURSOR_NONE)` e warp inicial registrados sob `__main__`; nenhuma chamada GL fora de `init`/callbacks.
- [ ] `PASSO_GIRO`/`PASSO_OLHAR` órfãos removidos da casca; import de `jogo.PASSO_GIRO`.
- [ ] Gate passa: `.venv/bin/python -m pytest -q` (smoke import verde; ~77; sem deleções).

**Tests**: none (build gate — smoke import; render conferido rodando o app)
**Gate**: build
**Commit**: `feat(cidade-virtual): mouse controla olhar (FPS) e setas giram no sentido correto`

---

### T4: Loader Wavefront `.obj` (`carregador_obj.py`)

**What**: Criar `carregador_obj.py` com `Malha` (namedtuple) e `carregar_obj(caminho) -> Malha` (parse `v`/`vn`/`f`; fan-triangulate; índices 1→0-based; normal computada se ausente; erros claros; ignora `#`/`vt`/`g`/`o`/`s`/`l`/`mtllib`/`usemtl`).
**Where**: `src/carregador_obj.py` (new); `tests/test_carregador_obj.py` (new); fixtures `.obj` em `tests/` ou via `tmp_path`
**Depends on**: None
**Reuses**: estilo puro de `mapa.py`; `math`/`namedtuple`
**Requirement**: MODEL-01

**Tools**: MCP: NONE · Skill: NONE

**Done when**:

- [ ] `carregar_obj` devolve `Malha(vertices, triangulos, normais)` com índices 0-based e normal unitária por triângulo.
- [ ] Testes cobrem: triângulo simples; quad→2 triângulos (fan); `.obj` sem `vn`→normal computada por cross-product; sintaxe `v/vt/vn` e `v//vn`; tokens desconhecidos/comentários ignorados; arquivo faltando→`FileNotFoundError`; sem geometria→`ValueError`; índice fora do intervalo→`ValueError`.
- [ ] Gate passa: `.venv/bin/python -m pytest -q` (~86 passam, +~9; sem deleções).

**Tests**: unit
**Gate**: quick
**Commit**: `feat(cidade-virtual): carregador .obj (v/vn/f, fan-triangulation, normais)`

---

### T5: Acervo de modelos `.obj` (`src/modelos/`)

**What**: Criar à mão os assets low-poly `predio.obj`, `carro.obj`, `arvore.obj`, `poste.obj`, `banco.obj`, `monumento.obj` (unidade ≈ 1 m, base em `y=0`, frente `+Z`), e um teste que carrega cada um.
**Where**: `src/modelos/*.obj` (new); `tests/test_modelos_assets.py` (new)
**Depends on**: T4
**Reuses**: `carregador_obj.carregar_obj`; padrão `DIR_*` relativo a `__file__`
**Requirement**: MODEL-02

**Tools**: MCP: NONE · Skill: NONE

**Done when**:

- [ ] Os 6 arquivos `.obj` existem em `src/modelos/`.
- [ ] Teste parametrizado carrega cada asset e afirma `len(malha.vertices) > 0` e `len(malha.triangulos) > 0`.
- [ ] Gate passa: `.venv/bin/python -m pytest -q` (~87 passam, +1; sem deleções).

**Tests**: unit (via loader)
**Gate**: quick
**Commit**: `feat(cidade-virtual): acervo de modelos .obj (predio/carro/arvore/poste/banco/monumento)`

---

### T6: Regra de povoamento determinística (`decoracao.py`)

**What**: Criar `decoracao.py` com `Colocacao` (namedtuple) e `plano_decoracao(mapa) -> list[Colocacao]` (hash de célula à la `_cor_predio`; só células **não-rua**; árvore/banco em quadras; poste em quadra adjacente a rua; um monumento na célula central não-rua).
**Where**: `src/decoracao.py` (new); `tests/test_decoracao.py` (new)
**Depends on**: None
**Reuses**: `Mapa.tipo`/`eh_rua`/`cell_to_world_center` (`src/mapa.py`)
**Requirement**: MODEL-04 (regra)

**Tools**: MCP: NONE · Skill: NONE

**Done when**:

- [ ] `plano_decoracao(mapa)` é determinístico (duas chamadas → listas iguais).
- [ ] Nenhuma `Colocacao` cai sobre célula de rua (`mapa.eh_rua(lin,col)` False para todas).
- [ ] Exatamente **um** `modelo == "monumento"`, na célula não-rua mais central.
- [ ] Todos os `modelo` ∈ {`arvore`,`poste`,`banco`,`monumento`}.
- [ ] Gate passa: `.venv/bin/python -m pytest -q` (~91 passam, +~4; sem deleções).

**Tests**: unit
**Gate**: quick
**Commit**: `feat(cidade-virtual): regra determinística de povoamento (decoracao.py)`

---

### T7: Carregar/compilar display lists + `desenhar_modelo` (`CidadeVirtual.py`)

**What**: No `init`, carregar cada `.obj` de `DIR_MODELOS` e compilar em display list (`glGenLists`/`glNewList(GL_COMPILE)`/`glEndList`) num dict `MODELOS`; adicionar `desenhar_modelo(nome, x, z, escala, rot_graus, cor_idx)` (push/translate/rotate/scale/`defineCor`/`glCallList`/pop).
**Where**: `src/CidadeVirtual.py` (modify)
**Depends on**: T4, T5
**Reuses**: `carregador_obj`; `defineCor`; padrão `DIR_TEXTURAS`
**Requirement**: MODEL-03 (infra)

**Tools**: MCP: NONE · Skill: NONE

**Done when**:

- [ ] `DIR_MODELOS` resolvido relativo a `__file__`; `MODELOS: dict[str,int]` preenchido no `init` (não no import).
- [ ] `desenhar_modelo` aplica cor **fora** da display list (cor por instância).
- [ ] Nenhuma chamada GL no import (smoke import verde).
- [ ] Gate passa: `.venv/bin/python -m pytest -q` (~91; sem deleções).

**Tests**: none (build gate — smoke import; render conferido rodando o app)
**Gate**: build
**Commit**: `feat(cidade-virtual): compila modelos .obj em display lists + desenhar_modelo`

---

### T8: Prédios e veículo como malha `.obj` (`CidadeVirtual.py`)

**What**: Reescrever `desenhar_predio` para instanciar a malha `"predio"` escalada pela altura (mantendo `_cor_predio`) e `desenhar_veiculo` para instanciar a malha `"carro"` na `pos`/`heading`.
**Where**: `src/CidadeVirtual.py` (modify)
**Depends on**: T7
**Reuses**: `desenhar_modelo` (T7); `_cor_predio` (`:153`); `Mapa.altura_predio`
**Requirement**: MODEL-03

**Tools**: MCP: NONE · Skill: NONE

**Done when**:

- [ ] `desenhar_predio` usa `desenhar_modelo("predio", …, escala_y=altura)` com cor de `_cor_predio`.
- [ ] `desenhar_veiculo` usa `desenhar_modelo("carro", …)` orientado pelo heading; caixa antiga removida.
- [ ] Gate passa: `.venv/bin/python -m pytest -q` (~91; sem deleções).

**Tests**: none (build gate — smoke import; render conferido rodando o app)
**Gate**: build
**Commit**: `feat(cidade-virtual): prédios e veículo renderizados via modelos .obj`

---

### T9: Decoração na cena + iluminação (`CidadeVirtual.py`)

**What**: Computar `plano_decoracao(mapa)` no `init`, desenhá-lo em `display` via `desenhar_modelo`, e habilitar `GL_LIGHTING`/`GL_LIGHT0` (direcional, quase zenital, ambiente forte) no `init` (AD-008).
**Where**: `src/CidadeVirtual.py` (modify)
**Depends on**: T6, T7
**Reuses**: `decoracao.plano_decoracao`; `desenhar_modelo`; `init` (`:59`)
**Requirement**: MODEL-04 (render), AD-008

**Tools**: MCP: NONE · Skill: NONE

**Done when**:

- [ ] `init` habilita `GL_LIGHTING` + `GL_LIGHT0` com posição quase zenital e ambiente que não escurece demais as ruas.
- [ ] `display` desenha todas as `Colocacao` do plano (calculado 1× no `init`).
- [ ] Nenhuma chamada GL no import (smoke import verde).
- [ ] Gate passa: `.venv/bin/python -m pytest -q` (~91; sem deleções).
- [ ] Verificação visual (rodar o app): árvore/poste/banco/monumento aparecem sobre quadras; cena iluminada; ruas não escurecem demais.

**Tests**: none (build gate — smoke import; render conferido rodando o app)
**Gate**: build
**Commit**: `feat(cidade-virtual): povoa a cidade com decoração .obj e habilita iluminação`

---

## Phase Execution Map

```
Phase 1 → Phase 2 → Phase 3 → Phase 4

Phase 1:  T1 ──→ T2 ──→ T3
Phase 2:  T4 ──→ T5
Phase 3:  T6
Phase 4:  T7 ──→ T8 ──→ T9
```

Execução estritamente sequencial. Total: **9 tasks**. Packing (~7/lote, fases inteiras) → 2 lotes: **[P1+P2+P3 = 6]** e **[P4 = 3]** → oferta de sub-agents no Execute (>8 tasks).

---

## Task Granularity Check

| Task | Scope | Status |
| ---- | ----- | ------ |
| T1: DRIVE métodos+constante | 1 arquivo, 1 conceito | ✅ Granular |
| T2: olhar_mouse | 1 função | ✅ Granular |
| T3: wiring GLUT | 1 arquivo (callbacks) | ✅ Granular |
| T4: loader .obj | 1 módulo/1 função | ✅ Granular |
| T5: acervo .obj | 1 deliverable (set de assets) | ✅ Coeso |
| T6: decoracao | 1 módulo/1 função | ✅ Granular |
| T7: display lists + desenhar_modelo | 1 arquivo (infra de render) | ✅ Coeso |
| T8: predio+veiculo como malha | 1 arquivo (2 funções irmãs) | ✅ Coeso |
| T9: decoração+luz | 1 arquivo | ✅ Coeso |

---

## Diagram-Definition Cross-Check

| Task | Depends On (body) | Diagram Shows | Status |
| ---- | ----------------- | ------------- | ------ |
| T1 | None | — | ✅ Match |
| T2 | None | — | ✅ Match |
| T3 | T1, T2 | T1→T2→T3 (fase) | ✅ Match |
| T4 | None | — | ✅ Match |
| T5 | T4 | T4→T5 | ✅ Match |
| T6 | None | (isolada, fase 3) | ✅ Match |
| T7 | T4, T5 | (cross-fase: P2→P4) | ✅ Match |
| T8 | T7 | T7→T8 | ✅ Match |
| T9 | T6, T7 | T7→…→T9 + P3→P4 | ✅ Match |

Todas as dependências apontam para trás ou para a mesma fase. ✅

---

## Test Co-location Validation

| Task | Code Layer | Matrix Requires | Task Says | Status |
| ---- | ---------- | --------------- | --------- | ------ |
| T1 | Lógica pura jogo | unit | unit | ✅ OK |
| T2 | Lógica pura jogo | unit | unit | ✅ OK |
| T3 | Casca GL | none (build gate) | none | ✅ OK |
| T4 | Loader .obj | unit | unit | ✅ OK |
| T5 | Assets .obj (via loader) | unit | unit | ✅ OK |
| T6 | Regra decoração | unit | unit | ✅ OK |
| T7 | Casca GL | none (build gate) | none | ✅ OK |
| T8 | Casca GL | none (build gate) | none | ✅ OK |
| T9 | Casca GL | none (build gate) | none | ✅ OK |

Toda camada com teste exigido tem `Tests: unit`; `Tests: none` só na casca GL (matriz = none). ✅

---

## Requirement Coverage

| ID | Task(s) |
| -- | ------- |
| DRIVE-01 | T1, T3 |
| DRIVE-02 | T1 |
| LOOK-01 | T2, T3 |
| LOOK-02 | T2, T3 |
| LOOK-03 | T3 |
| MODEL-01 | T4 |
| MODEL-02 | T5 |
| MODEL-03 | T7, T8 |
| MODEL-04 | T6, T9 |

9 requisitos → todos mapeados a tasks. 0 sem cobertura.
