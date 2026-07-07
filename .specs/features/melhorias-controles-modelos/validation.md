# Melhorias de Controle e Modelos 3D — Validation

**Date**: 2026-07-07
**Spec**: `.specs/features/melhorias-controles-modelos/spec.md`
**Diff range**: `e62433c..HEAD` (HEAD `1ebb5ad`)
**Verifier**: independent sub-agent (author ≠ verifier), isolated git worktree

---

## Task Completion

All feature commits present and coherent (`b470c60..1ebb5ad`, 10 commits incluindo a
task de praças). Pure-logic layers (jogo/carregador_obj/decoracao) fully unit-tested;
GL shell (`CidadeVirtual.py`) gated by smoke import + diff inspection per AD-006 /
lesson L-001 (verificação visual pelo usuário).

---

## Spec-Anchored Acceptance Criteria

| Requirement / AC | Spec-defined outcome | `file:line` + assertion | Result |
| ---------------- | -------------------- | ----------------------- | ------ |
| DRIVE-01 AC1 (seta ← → gira(+PASSO)) | esquerda = +8.0 (invertido vs baseline) | `src/jogo.py:86` `self.gira(+PASSO_GIRO)`; `tests/test_controles.py:96` `delta_esq == pytest.approx(8.0)`; `:91` `delta_esq > 0 > delta_dir` | ✅ PASS |
| DRIVE-01 AC2 (seta → → gira(−PASSO)) | direita = −8.0 | `src/jogo.py:90` `self.gira(-PASSO_GIRO)`; `tests/test_controles.py:97` `delta_dir == pytest.approx(-8.0)`; `:90` `delta_esq == pytest.approx(-delta_dir)` | ✅ PASS |
| DRIVE-01 AC4 (giro não toca olhar/câmera/pos/mov) | yaw/pitch/modo/pos/em_movimento inalterados | `tests/test_controles.py:100-109` (esq) e `:112-121` (dir) | ✅ PASS |
| DRIVE-02 AC3 (PASSO_GIRO = 8.0, dobro) | magnitude 8.0 | `tests/test_controles.py:77` `PASSO_GIRO == pytest.approx(8.0)`; `:93-94` `abs(delta) == pytest.approx(8.0)` | ✅ PASS |
| LOOK-01 AC1 (yaw += dx·SENS) | yaw acumula dx·0.15, heading intacto | `tests/test_mouse_olhar.py:37` `yaw_olhar == pytest.approx(10.0*SENS_MOUSE)`; `:39` acumula; `:43` >360 sem clamp | ✅ PASS |
| LOOK-01 AC4 (não altera pos/heading/mov) | heading/pos/em_movimento inalterados | `tests/test_mouse_olhar.py:86-95` | ✅ PASS |
| LOOK-02 AC2 (pitch = −dy·SENS, clamp ±89) | mouse ↑ (dy<0) → pitch>0; satura em ±89 | `tests/test_mouse_olhar.py:49`; `:63/:66` satura `PITCH_MAX`; `:72/:74` satura `-PITCH_MAX`; consts `:31-32` | ✅ PASS |
| LOOK-02 AC3 (recentraliza + ignora evento próprio) | dx=dy=0 é no-op (absorve warp) | `tests/test_mouse_olhar.py:77-83` no-op; shell `mouse_motion`: dx,dy vs centro, `if dx==0 and dy==0: return`, `glutWarpPointer(cx,cy)` | ✅ PASS (puro + diff) |
| LOOK-03 AC5 (WASD/↑↓ removidos do olhar) | teclado não muta olhar | Diff: `keyboard` só space/c/t/ESC; `special_keys` só LEFT/RIGHT→gira_esquerda/direita; sem `jogo.olhar` no teclado | ✅ PASS (diff) |
| MODEL-01 AC1 (malha 0-based) | índices 1→0-based | `tests/test_carregador_obj.py:33-35` `triangulos == [(0,1,2)]` | ✅ PASS |
| MODEL-01 AC2 (fan para n>3) | (v0,v1,v2),(v0,v2,v3) | `tests/test_carregador_obj.py:52` `triangulos == [(0,1,2),(0,2,3)]` | ✅ PASS |
| MODEL-01 AC3 (v/vt/vn, v//vn, ignora vt) | usa vn, ignora vt | `tests/test_carregador_obj.py:87`; `:91` `normal == pytest.approx((1,0,0))` (vn, não geométrica) | ✅ PASS |
| MODEL-01 AC4 (sem vn → normal por cross) | normal computada, unitária | `tests/test_carregador_obj.py:69` len 1.0; `:71` `normal == pytest.approx((0,0,1))` | ✅ PASS |
| MODEL-01 AC5 (arquivo ausente/sem geometria → erro) | FileNotFoundError / ValueError | `tests/test_carregador_obj.py:116-119`; `:122-126`; `:129-138` índice OOB | ✅ PASS |
| MODEL-02 (acervo committed carrega) | 6 assets malha não-vazia | `tests/test_modelos_assets.py:29-35` parametrizado ×6 | ✅ PASS |
| MODEL-03 (render .obj + iluminação) | display lists c/ normais; luz habilitada | Diff `CidadeVirtual.py`: `_compilar_malha`/`_carregar_modelos`/`desenhar_modelo`/`desenhar_predio`/`desenhar_veiculo`; `init` habilita `GL_LIGHTING`+`GL_LIGHT0` | ✅ PASS (diff) |
| MODEL-04 AC6 (colocação determinística, nunca na rua) | só não-rua; 1 monumento central | `tests/test_decoracao.py:64-75` determinismo; `:78-85` nunca sobre rua; `:88-97` 1 monumento central; `:113-122` mapa real | ✅ PASS |
| MODEL-04 AC7 (smoke import sem GL) | import sem contexto GL | `tests/test_smoke_import.py:9-15`, `:18-23` | ✅ PASS |

**Status**: ✅ Todos os ACs cobertos; valores asseridos = valores da spec.

---

## Discrimination Sensor

| # | File:line | Mutation | Relevant tests | Killed? |
| - | --------- | -------- | -------------- | ------- |
| 1 | `src/jogo.py:86` | `gira_esquerda` +PASSO → −PASSO | test_controles | ✅ Killed (2 failed) |
| 2 | `src/jogo.py:20` | `PASSO_GIRO` 8.0 → 4.0 | test_controles | ✅ Killed (4 failed) |
| 3 | `src/jogo.py:116` | remove clamp de pitch | test_mouse_olhar | ✅ Killed (2 failed) |
| 4 | `src/carregador_obj.py:149` | quebra 1→0-based (`iv = vi`) | test_carregador_obj, test_modelos_assets | ✅ Killed (11 failed) |
| 5 | `src/decoracao.py:102` | offset do poste 0.3 → 0.8·cell_size (empurra p/ rua) | test_decoracao | ✅ Killed (2 failed) |

**Result**: 5/5 killed — PASS ✅

---

## Gate Check

- **Command**: `.venv/bin/python -m pytest -q`
- **Result**: 103 passed, 0 failed, 0 skipped
- **Before feature (e62433c)**: 70 collected → **After**: 103 (+33; nenhuma remoção/enfraquecimento)
- Decoração no mapa real (`src/mapa_cidade.txt`): 50 colocações (23 poste, 17 banco, 9 árvore, 1 monumento na célula central (19,19)).
- GL sanity (display `:1`, um frame): `init` compila os 6 modelos, `display()` renderiza, `glGetError()==0`.

---

## Requirement Traceability

| Requirement | Status |
| ----------- | ------ |
| DRIVE-01 | ✅ Verified |
| DRIVE-02 | ✅ Verified |
| LOOK-01 | ✅ Verified |
| LOOK-02 | ✅ Verified |
| LOOK-03 | ✅ Verified (diff) |
| MODEL-01 | ✅ Verified |
| MODEL-02 | ✅ Verified |
| MODEL-03 | ✅ Verified (diff) |
| MODEL-04 | ✅ Verified |

---

## Summary

**Overall**: ✅ PASS — ready.
**Spec-anchored**: 9/9 requirements matched; 0 spec-precision gaps.
**Sensor**: 5/5 mutations killed.
**Gate**: 103 passed, 0 failed.
**Issues found**: none.

**Next steps**: verificação visual dos 4 comportamentos rodando o app
(`PYOPENGL_PLATFORM=glx .venv/bin/python src/CidadeVirtual.py`) permanece como
confirmação do usuário para a camada GL (por design, não coberta por unit test).
