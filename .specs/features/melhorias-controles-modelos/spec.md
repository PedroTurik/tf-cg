# Melhorias de Controle e Modelos 3D — Specification

## Problem Statement

A cidade virtual dirigível (`src/`) já está funcional, mas a dirigibilidade e a
imersão têm três limitações e uma lacuna: (1) o giro das setas é lento e (2) está
com o sentido invertido para o jogador; (3) o controle de olhar por WASD é pouco
natural; e (4) o cenário é geométrico/pobre (só caixas de prédio). Este trabalho
melhora os controles e enriquece a cidade carregando modelos 3D de arquivos `.obj`.

## Goals

- [ ] Giro das setas mais rápido (maior variação de heading por toque).
- [ ] Sentido das setas correto: ← gira o veículo para a esquerda, → para a direita.
- [ ] Olhar (yaw/pitch) controlado exclusivamente pelo mouse, sem afetar o carro.
- [ ] Carregar modelos `.obj` de arquivos e povoar a cidade com eles.

## Out of Scope

Explicitly excluded. Documented to prevent scope creep.

| Feature | Reason |
| ------- | ------ |
| Giro contínuo por rate/dt enquanto a seta é segurada (glutSpecialUpFunc + key-tracking) | Fora de escopo; a velocidade é aumentada por passo (DRIVE-01). Auto-repeat do GLUT já dá continuidade. |
| Formatos `.tri`, `.mtl`, `.fbx`, texturas UV nos modelos | Usuário escolheu apenas `.obj` (v/vn/f), cor sólida por modelo. |
| Índices `.obj` negativos/relativos, linhas `l`, curvas, grupos `g`/`o` como sub-malhas separadas | Simplificação do parser; só geometria triangulável de `v`/`vn`/`f`. |
| Colisão do veículo com os modelos 3D | Modelos são decorativos; colocados sobre quadras/calçadas, não na rua dirigível. |
| Sensibilidade/inversão do mouse configurável em runtime (menu) | Constantes fixas no código; ajustáveis por edição. |

---

## Assumptions & Open Questions

Every ambiguity is resolved or recorded here — nothing is left silently unclear.

| Assumption / decision | Chosen default | Rationale | Confirmed? |
| --------------------- | -------------- | --------- | ---------- |
| Origem dos modelos 3D | Eu (agente) crio um acervo pequeno de `.obj` simples à mão e faço commit; loader carrega qualquer `.obj`. | Offline não baixa assets; garante algo visível de imediato. | y (AskUserQuestion 2026-07-07) |
| Formatos suportados | `.obj` com/sem normais (`v`, `vn`, `f`), cor por modelo. | Escolha do usuário; formato padrão e bem definido. | y |
| Modo do mouse | Trava/recentraliza cursor no centro a cada evento (estilo FPS, `glutWarpPointer`). | Escolha do usuário; melhor imersão. | y |
| Teclas de olhar antigas | Remover WASD **e** setas ↑/↓ do olhar; olhar passa a ser exclusivo do mouse. | Escolha do usuário. | y |
| Magnitude do giro (DRIVE-01) | `PASSO_GIRO` sobe de 4.0° para 8.0° por toque (dobro). | "Maior velocidade" sem depender de key-tracking; valor tunável. | n (default do agente) |
| Baseline a inverter (DRIVE-02) | Mapeamento atual é ← `gira(-PASSO)`, → `gira(+PASSO)`; o novo é o swap exato: ← `gira(+PASSO)`, → `gira(-PASSO)`. | Requisito é empírico (usuário percebe invertido); fixar a baseline torna a inversão testável e sem ambiguidade. | y |
| Sensibilidade do mouse | ~0.15°/pixel no yaw e no pitch; pitch **clampado** em ±89°; yaw livre (acumula). | Valor usável típico; clamp evita virar de cabeça para baixo. | n (default do agente) |
| Regra de povoamento (MODEL-04) | Colocação determinística por célula (hash de lin/col, como `_cor_predio`), apenas sobre quadras (não-rua); sem aleatoriedade (não há `random` no projeto e `Math.random` seria não-reprodutível). | Determinístico = testável e reproduzível entre execuções. | n (default do agente) |
| Local dos assets | `src/modelos/*.obj`, resolvido relativo a `__file__` (como `texturas/`). | Consistente com `DIR_TEXTURAS`. | n (default do agente) |

**Open questions:** none — all resolved or logged above.

---

## User Stories

### P1: Giro das setas mais rápido e no sentido correto ⭐ MVP

**User Story**: Como jogador dirigindo o veículo, quero que as setas girem o carro
mais rápido e no sentido intuitivo (← esquerda, → direita), para controlar melhor.

**Why P1**: É a queixa direta de dirigibilidade; muda a jogabilidade imediatamente.

**Acceptance Criteria**:

1. WHEN o jogador aciona a seta esquerda THEN o sistema SHALL aplicar `gira(+PASSO_GIRO)` (sentido invertido em relação à baseline documentada), girando o veículo para a esquerda do ponto de vista do motorista.
2. WHEN o jogador aciona a seta direita THEN o sistema SHALL aplicar `gira(-PASSO_GIRO)`, girando o veículo para a direita.
3. WHEN comparado à versão anterior THEN `PASSO_GIRO` SHALL ser 8.0° (dobro dos 4.0° anteriores), aumentando a variação de heading por toque.
4. WHEN o veículo gira por seta THEN o sistema SHALL NÃO alterar `yaw_olhar`, `pitch_olhar`, `modo_camera` nem a posição/movimento do veículo.

**Independent Test**: `gira_esquerda()`/`gira_direita()` a partir de um heading conhecido produzem deltas de sinal oposto ao baseline e de magnitude 8.0°; `olhar`/câmera intactos. Visual: setas giram na direção esperada rodando o app.

---

### P1: Olhar pela câmera com o mouse (estilo FPS) ⭐ MVP

**User Story**: Como jogador, quero olhar ao redor movendo o mouse, sem que isso
mude a direção nem a posição do carro, com o cursor preso no centro da janela.

**Why P1**: Substitui o controle de olhar por WASD por algo mais natural e imersivo.

**Acceptance Criteria**:

1. WHEN o mouse se move `dx` px na horizontal THEN o sistema SHALL somar `dx * SENS_MOUSE` a `yaw_olhar` (via `Jogo.olhar`), sem alterar o heading.
2. WHEN o mouse se move `dy` px na vertical THEN o sistema SHALL ajustar `pitch_olhar` por `-dy * SENS_MOUSE` (mouse para cima = olhar para cima) e SHALL clampar `pitch_olhar` em [−89°, +89°].
3. WHEN um evento de movimento do mouse é tratado THEN o sistema SHALL recentralizar o cursor no centro da janela (`glutWarpPointer`) e SHALL ignorar o evento gerado pela própria recentralização (não acumular delta espúrio).
4. WHEN o mouse controla o olhar THEN o sistema SHALL NÃO alterar `pos`, `heading_graus` nem `em_movimento` do veículo.
5. WHEN a tecla WASD ou as setas ↑/↓ são pressionadas THEN o sistema SHALL NÃO alterar o olhar (controles antigos de olhar removidos).

**Independent Test**: Função pura que, dados (dx, dy) e o estado, devolve novos (yaw, pitch) com pitch clampado e heading inalterado; o evento de recentralização (dx=dy=0 relativo ao centro) não muda nada. Visual: mover o mouse gira a vista, carro não se move.

---

### P2: Carregar modelos `.obj` e enriquecer a cidade

**User Story**: Como jogador, quero ver a cidade povoada com objetos 3D (árvores,
postes, etc.) carregados de arquivos `.obj`, deixando o cenário mais rico.

**Why P2**: Enriquecimento visual; depende de um loader novo, mas não bloqueia os
controles. É o item de maior superfície de código.

**Acceptance Criteria**:

1. WHEN um arquivo `.obj` válido é carregado THEN o parser SHALL devolver uma malha com lista de vértices e lista de faces trianguladas, com índices resolvidos para 0-based.
2. WHEN uma face `.obj` tem `n > 3` vértices THEN o parser SHALL triangular por leque (fan): `(v0,v1,v2), (v0,v2,v3), …`.
3. WHEN uma face usa a sintaxe `v/vt/vn` ou `v//vn` ou só `v` THEN o parser SHALL extrair o índice de vértice (e a normal quando presente), ignorando `vt`.
4. WHEN uma face não tem normais THEN o loader SHALL computar a normal da face por produto vetorial (para iluminação correta).
5. WHEN o arquivo não existe ou não tem geometria THEN o loader SHALL levantar um erro claro (não retornar malha vazia silenciosamente).
6. WHEN a cidade é desenhada THEN modelos `.obj` do acervo SHALL ser renderizados em posições determinísticas sobre quadras (células não-rua), sem sobrepor a rua dirigível.
7. WHEN o app roda THEN o smoke import de `CidadeVirtual` SHALL continuar passando sem display (nenhuma chamada GL no import).

**Independent Test**: `pytest` sobre o parser com `.obj` de fixture (triângulo, quad, sem-normais, arquivo faltando); teste puro da regra de povoamento; smoke import. Visual: objetos aparecem na cidade rodando o app.

---

## Edge Cases

- WHEN o `.obj` tem linhas de comentário (`#`), em branco ou tokens desconhecidos (`g`, `o`, `s`, `mtllib`, `usemtl`, `l`) THEN o parser SHALL ignorá-las sem erro.
- WHEN um índice de face é 1-based (padrão `.obj`) THEN o parser SHALL converter para 0-based; índices fora do intervalo SHALL levantar erro.
- WHEN `pitch_olhar` já está no limite e o mouse continua na mesma direção THEN o valor SHALL permanecer no clamp (±89°), sem estourar.
- WHEN a janela é redimensionada THEN o centro de recentralização do mouse SHALL usar as dimensões atuais da janela.
- WHEN não há célula de quadra livre para um modelo THEN o povoamento SHALL simplesmente não colocar (nunca colocar sobre rua).

---

## Requirement Traceability

| Requirement ID | Story | Phase | Status |
| -------------- | ----- | ----- | ------ |
| DRIVE-01 | P1: Giro rápido/correto | Execute | Verified |
| DRIVE-02 | P1: Giro rápido/correto | Execute | Verified |
| LOOK-01 | P1: Olhar pelo mouse | Execute | Verified |
| LOOK-02 | P1: Olhar pelo mouse | Execute | Verified |
| LOOK-03 | P1: Olhar pelo mouse | Execute | Verified |
| MODEL-01 | P2: Modelos .obj | Execute | Verified |
| MODEL-02 | P2: Modelos .obj | Execute | Verified |
| MODEL-03 | P2: Modelos .obj | Execute | Verified |
| MODEL-04 | P2: Modelos .obj | Execute | Verified |

**ID format:** `[CATEGORY]-[NUMBER]`

**Status values:** Pending → In Design → In Tasks → Implementing → Verified

**Coverage:** 9 total, 0 mapped to tasks (Tasks phase pending), 0 unmapped.

Mapa AC→ID: DRIVE-01 = P1-giro AC1,AC2,AC4 (inversão+isolamento); DRIVE-02 = P1-giro AC3 (magnitude);
LOOK-01 = olhar AC1,AC4; LOOK-02 = olhar AC2,AC3 (pitch/clamp/recenter); LOOK-03 = olhar AC5 (remover teclas);
MODEL-01 = obj AC1–AC5; MODEL-02 = acervo committed; MODEL-03 = obj AC4 render + iluminação; MODEL-04 = obj AC6,AC7.

---

## Success Criteria

- [ ] Setas giram o veículo a 8°/toque no sentido ← esquerda / → direita.
- [ ] Mover o mouse gira a vista (yaw/pitch com clamp) sem mover o carro; WASD/↑↓ não olham mais.
- [ ] Ao menos 2 tipos de modelo `.obj` carregados de arquivo aparecem na cidade.
- [ ] `pytest` verde (incluindo novos testes de parser, mouse-olhar, giro invertido) e smoke import ok.
- [ ] Verificação visual rodando o app confirma os quatro comportamentos.
