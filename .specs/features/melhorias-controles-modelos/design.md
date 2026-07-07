# Melhorias de Controle e Modelos 3D — Design

**Spec**: `.specs/features/melhorias-controles-modelos/spec.md`
**Context**: `.specs/features/melhorias-controles-modelos/context.md`
**Status**: Draft

---

## Architecture Overview

Mantém a arquitetura de duas camadas (AD-002): **lógica pura testável** (sem
OpenGL) + **casca de render/GLUT** (`CidadeVirtual.py`). As quatro mudanças se
encaixam assim:

- **Controles das setas (DRIVE)** e **conversão mouse→olhar (LOOK)** viram lógica
  pura em `jogo.py` (métodos + constantes), chamada pela casca via callbacks GLUT.
- **Modelos 3D (MODEL)** ganham dois módulos puros novos — `carregador_obj.py`
  (parser `.obj` → `Malha`) e `decoracao.py` (regra determinística de povoamento)
  — e um conjunto de assets `.obj`. A casca compila cada malha em uma **display
  list** (AD-001, pipeline fixo) e as instancia por translate/scale/rotate.

```mermaid
graph TD
    subgraph Pura["Lógica pura (pytest, sem GL)"]
        J[jogo.py<br/>gira_esquerda/direita · olhar_mouse · PASSO_GIRO/SENS_MOUSE/PITCH_MAX]
        CO[carregador_obj.py<br/>carregar_obj → Malha]
        DE[decoracao.py<br/>plano_decoracao → Colocacao]
    end
    subgraph Casca["CidadeVirtual.py (GLUT + OpenGL)"]
        K[keyboard / special_keys]
        M[mouse_motion + glutWarpPointer]
        I[init: carrega .obj, compila display lists, luz]
        D[display: cidade · decoração · veículo · HUD]
    end
    K -->|setas ←/→| J
    M -->|dx,dy vs centro| J
    I --> CO
    D --> DE
    CO -->|Malha| I
    I -->|listas GL| D
    A[(src/modelos/*.obj)] --> CO
```

---

## Code Reuse Analysis

### Existing Components to Leverage

| Component | Location | How to Use |
| --------- | -------- | ---------- |
| `Jogo.olhar` / `yaw_olhar` / `pitch_olhar` | `src/jogo.py:89` | Base do `olhar_mouse`; já isola olhar do heading (CAM-03). |
| `Jogo.gira` | `src/jogo.py:77` | Primitivo somado por `gira_esquerda/direita`. |
| `direcao_heading` / convenção heading | `src/jogo.py:39` | Sem mudança; define o sentido testável de DRIVE-02. |
| `defineCor` / `colors` / `_cor_predio` | `src/ListaDeCoresRGB.py`, `CidadeVirtual.py:153` | Cor por instância antes do `glCallList` (mantém variedade dos prédios). |
| `desenhar_predio` / `desenhar_veiculo` | `CidadeVirtual.py:141,189` | Reescritos para instanciar malha `.obj` (mesma assinatura de altura/escala). |
| `Mapa.tipo` / `eh_rua` / `cell_to_world_center` / `altura_predio` | `src/mapa.py` | Base da regra de povoamento (só não-rua) e da escala dos prédios. |
| Padrão `DIR_TEXTURAS` (path relativo a `__file__`) | `CidadeVirtual.py:43` | Igual para `DIR_MODELOS = .../modelos`. |
| Bootstrap GLUT sob `__main__` (AD-002) | `CidadeVirtual.py:397` | `glutPassiveMotionFunc` + `glutSetCursor` registrados aqui; import continua sem GL. |
| Constante `PASSO_GIRO` | `CidadeVirtual.py:48` | **Move para `jogo.py`** (lógica pura) com novo valor 8.0. |

### Integration Points

| System | Integration Method |
| ------ | ------------------ |
| GLUT input | `glutSpecialFunc` (setas), novo `glutPassiveMotionFunc` (olhar), `glutKeyboardFunc` (sem WASD-olhar). |
| OpenGL fixo | Display lists (`glGenLists`/`glNewList`/`glCallList`) compiladas no `init`. |
| Iluminação | `GL_LIGHTING` + `GL_LIGHT0` habilitados no `init` (normais das malhas passam a importar). |

---

## Components

### `carregador_obj.py` (novo, puro)

- **Purpose**: Ler um arquivo Wavefront `.obj` e devolver uma malha triangulada pronta para render.
- **Location**: `src/carregador_obj.py`
- **Interfaces**:
  - `Malha = namedtuple("Malha", "vertices triangulos normais")` — `vertices: list[(x,y,z)]`; `triangulos: list[(i,j,k)]` (0-based); `normais: list[(nx,ny,nz)]` paralela a `triangulos` (uma por triângulo, unitária).
  - `carregar_obj(caminho: str) -> Malha` — parseia `v`/`vn`/`f`; triangula faces `n>3` por leque; converte índices 1-based→0-based; usa `vn` quando presente, senão computa normal de face por produto vetorial; ignora `#`,`vt`,`g`,`o`,`s`,`l`,`mtllib`,`usemtl`.
  - Erros: arquivo inexistente → `FileNotFoundError`; sem geometria ou índice fora do intervalo → `ValueError` com mensagem clara.
- **Dependencies**: stdlib apenas (`collections.namedtuple`, `os`, `math`).
- **Reuses**: nada de GL — espelha o estilo puro de `mapa.py`.

### `decoracao.py` (novo, puro)

- **Purpose**: Decidir, de forma determinística, quais modelos vão em quais células (sem tocar a rua dirigível).
- **Location**: `src/decoracao.py`
- **Interfaces**:
  - `Colocacao = namedtuple("Colocacao", "modelo x z escala rot_graus cor_idx")`
  - `plano_decoracao(mapa) -> list[Colocacao]` — percorre as células; para cada **não-rua** aplica regras por hash de `(lin,col)` (à la `_cor_predio`): árvore/banco em quadras verdes; poste em quadra adjacente a rua (offset p/ a borda); um único **monumento** na célula central não-rua. Prédios continuam vindo do mapa (desenhados à parte pela escala de altura), não deste plano.
- **Dependencies**: `mapa` (só leitura). Sem GL, sem aleatoriedade (determinístico → testável).
- **Reuses**: `Mapa.tipo`/`eh_rua`/`cell_to_world_center`.

### `jogo.py` (alterações, puro)

- **Novas constantes**: `PASSO_GIRO = 8.0` (era 4.0 na casca), `SENS_MOUSE = 0.15` (°/px), `PITCH_MAX = 89.0`.
- **Interfaces novas**:
  - `gira_esquerda()` → `self.gira(+PASSO_GIRO)` — sentido corrigido (esquerda).
  - `gira_direita()` → `self.gira(-PASSO_GIRO)` — sentido corrigido (direita).
  - `olhar_mouse(dx, dy)` → `yaw_olhar += dx*SENS_MOUSE`; `pitch_olhar = clamp(pitch_olhar - dy*SENS_MOUSE, -PITCH_MAX, +PITCH_MAX)`. Não toca `heading_graus`/`pos`/`em_movimento`. `dx=dy=0` ⇒ no-op (absorve o evento de recentralização).
- **Reuses**: `gira`, `olhar` (mantidos; testes existentes seguem válidos).

### `CidadeVirtual.py` (alterações, casca GL)

- **Purpose**: Wiring dos controles novos + carregar/compilar/instanciar as malhas.
- **Interfaces**:
  - `_carregar_modelos()` / `_compilar_listas()` — no `init` (há contexto GL): `carregar_obj` de cada asset e `glGenLists`/`glNewList(GL_COMPILE)`/`glEndList` → `MODELOS: dict[str,int]` (id de lista).
  - `desenhar_modelo(nome, x, z, escala, rot_graus, cor_idx)` — `glPushMatrix`; translate/rotate/scale; `defineCor`; `glCallList`; `glPopMatrix`. Cor aplicada **fora** da lista (variedade por instância).
  - `desenhar_predio(...)` → instancia malha `"predio"` escalada pela altura do mapa (mantém `_cor_predio`).
  - `desenhar_veiculo(j)` → instancia malha `"carro"` na `pos`/`heading` (substitui a caixa).
  - `desenhar_decoracao(plano)` — itera `plano_decoracao(mapa)` (computado 1× no `init`) e chama `desenhar_modelo`.
  - `mouse_motion(x, y)` — `cx,cy = janela/2`; `dx,dy = x-cx, y-cy`; se `dx==dy==0` retorna; `jogo.olhar_mouse(dx, dy)`; `glutWarpPointer(cx, cy)`; `glutPostRedisplay`.
  - `special_keys`: ←→ `gira_esquerda/gira_direita`; ↑/↓ **removidas** (não olham mais).
  - `keyboard`: remove w/s/a/d (não olham mais); mantém espaço/c/t/ESC.
  - Bootstrap: `glutPassiveMotionFunc(mouse_motion)`, `glutSetCursor(GLUT_CURSOR_NONE)`, warp inicial ao centro; `init` habilita `GL_LIGHTING`/`GL_LIGHT0`.
- **Dependencies**: `carregador_obj`, `decoracao`, `jogo`.

---

## Data Models

### `Malha` (carregador_obj)

```python
Malha = namedtuple("Malha", "vertices triangulos normais")
# vertices : list[tuple[float,float,float]]      # posições, 0-based
# triangulos: list[tuple[int,int,int]]           # índices em `vertices`
# normais  : list[tuple[float,float,float]]      # 1 normal unitária por triângulo (flat)
```

### `Colocacao` (decoracao)

```python
Colocacao = namedtuple("Colocacao", "modelo x z escala rot_graus cor_idx")
# modelo   : str   # "arvore" | "poste" | "banco" | "monumento"
# x, z     : float # centro no mundo (metros)
# escala   : float # fator uniforme
# rot_graus: float # rotação em Y
# cor_idx  : int   # índice em ListaDeCoresRGB.colors
```

### Assets `src/modelos/*.obj`

`predio.obj`, `carro.obj`, `arvore.obj`, `poste.obj`, `banco.obj`, `monumento.obj`
— criados à mão, low-poly, unidade ≈ 1 m, base em `y=0`, "frente" em `+Z`
(coerente com `desenhar_veiculo`). Prédio modelado em cubo unitário (escala Y = altura).

---

## Error Handling Strategy

| Error Scenario | Handling | User Impact |
| -------------- | -------- | ----------- |
| `.obj` inexistente | `carregar_obj` levanta `FileNotFoundError` | App falha no `init` com mensagem clara (asset ausente do repo). |
| `.obj` sem faces / índice inválido | `ValueError` explícito | Falha cedo; nunca malha vazia silenciosa. |
| Face com `vt` (`v/vt/vn`) | Extrai só `v` e `vn`, ignora `vt` | Modelo carrega normalmente. |
| Face sem `vn` | Normal de face computada (cross product) | Iluminação correta mesmo em `.obj` cru. |
| `pitch_olhar` no limite | `clamp` em ±89° | Vista não vira de cabeça para baixo. |
| Janela redimensionada durante olhar | `mouse_motion` lê `GLUT_WINDOW_WIDTH/HEIGHT` a cada evento | Recentralização usa o centro atual. |
| Sem célula não-rua livre p/ um modelo | `plano_decoracao` só emite em não-rua | Nunca há modelo sobre a rua dirigível. |

---

## Risks & Concerns

| Concern | Location | Impact | Mitigation |
| ------- | -------- | ------ | ---------- |
| Habilitar `GL_LIGHTING` muda o visual já aprovado (ruas texturizadas podem escurecer) | `CidadeVirtual.init` (`:59`) | Cena inteira re-sombreada | Luz direcional alta (quase zenital) + ambiente generoso; `GL_COLOR_MATERIAL` já ativo mapeia `glColor`→material. Revisar na confirmação do design; se piorar, cai para render sem luz (normais ficam prontas para uso futuro). |
| Muitas instâncias (grade 40×40) em modo imediato seriam lentas | `display` | FPS baixo | Display lists compiladas 1×/asset; instanciação só translate/scale + `glCallList`. |
| Parser `.obj` frágil a variações do formato | `carregador_obj` | Crash/geometria errada | Escopo restrito (v/vn/f), fan triangulation, testes de fixture cobrindo tri/quad/sem-normais/arquivo-faltando/índice inválido. |
| Recentralização do mouse pode gerar loop de eventos | `mouse_motion` | Jitter/rotação espúria | Descartar evento com `dx=dy=0` (o próprio warp cai no centro); testável em `olhar_mouse(0,0)`. |
| Smoke import não detecta erro de GL (lição L-001) | import de `CidadeVirtual` | Falha só aparece rodando | Manter todo GL sob `__main__`/`init`; verificação visual obrigatória rodando o app (respeita L-001, `PYOPENGL_PLATFORM=glx`). |
| `PASSO_GIRO` estava na casca; mover para `jogo.py` pode deixar referência órfã | `CidadeVirtual.py:48,385` | ImportError | Task de DRIVE atualiza import e remove a constante antiga na mesma mudança atômica. |

---

## Tech Decisions (only non-obvious ones)

| Decision | Choice | Rationale |
| -------- | ------ | --------- |
| Formato de malha | Índices 0-based + normal por triângulo (flat) | Simples, suficiente p/ low-poly; casa com `glBegin(GL_TRIANGLES)`. |
| Instanciação | Display lists | Pipeline fixo (AD-001); reusa geometria, evita reenvio por frame. |
| Cor da instância | Fora da display list (`defineCor` antes de `glCallList`) | Mantém variedade de cor dos prédios sem uma lista por cor. |
| Iluminação | `GL_LIGHT0` direcional habilitado | Dá volume aos modelos; normais passam a ter função. |
| Povoamento | Determinístico por hash de célula (sem `random`) | Reprodutível → testável; sem dependência nova. |
| Sentido das setas | Fixar baseline (←`-`,→`+`) e inverter para (←`+`,→`-`) | Torna a "inversão" empírica um outcome preciso e testável. |
| `.obj` in-scope | Reverte a parte OBJ da AD-005 | Registrar **AD-007**; `.fbx`/`.tri`/`.mtl` seguem fora. |

> **Project-level:** adicionar **AD-007** (`.obj` in-scope, criados à mão) marcando a AD-005 como parcialmente superseded, e **AD-008** (iluminação `GL_LIGHT0` habilitada) a `.specs/STATE.md`.

---

## Requirement Coverage (design → spec)

| ID | Atendido por |
| -- | ------------ |
| DRIVE-01 | `jogo.gira_esquerda/gira_direita` + wiring em `special_keys` |
| DRIVE-02 | `jogo.PASSO_GIRO = 8.0` |
| LOOK-01 | `jogo.olhar_mouse` (yaw) + `mouse_motion` |
| LOOK-02 | `jogo.olhar_mouse` (pitch clamp) + recenter/warp |
| LOOK-03 | `keyboard`/`special_keys` sem chamadas a `olhar` |
| MODEL-01 | `carregador_obj.carregar_obj` |
| MODEL-02 | assets `src/modelos/*.obj` |
| MODEL-03 | `_compilar_listas` + `desenhar_modelo` + luz |
| MODEL-04 | `decoracao.plano_decoracao` + `desenhar_decoracao` |
