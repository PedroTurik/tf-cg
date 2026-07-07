# Project State

Persistent project memory for `tlc-spec-driven`. Decisions are durable constraints; Handoff is the resume snapshot.

## Decisions

| ID | Decision | Status | Rationale |
| -- | -------- | ------ | --------- |
| AD-001 | Stack: PyOpenGL + GLUT, pipeline fixo (fixed-function), Python 3. | active | É o material base da disciplina (`OpenGL-PY/`). |
| AD-002 | Arquitetura em duas camadas: lógica pura (`mapa.py`, `jogo.py`, `camera.py`) sem OpenGL + casca de render/GLUT (`CidadeVirtual.py`). Bootstrap GLUT sob `if __name__ == "__main__":`. | active | Torna a lógica testável por `pytest` sem display; isola erros. |
| AD-003 | Mapa marca apenas rua/quadra/prédio(altura)/início; a textura de conectividade da rua é **derivada** da vizinhança 4-conexa. | active | Mapa mais simples e correto por construção que codificar índices de textura à mão. |
| AD-004 | Escala: 1 unidade OpenGL = 1 metro; grade 40×40 × célula 25 m = 1000 m (maior dimensão); VEL veículo = 100 m/s. | active | Consistente com o PDF (travessia da maior dimensão em 10 s). |
| AD-005 | Escopo: apenas requisitos obrigatórios; tarefa opcional de objetos 3D (FBX/OBJ/TRI) fora de escopo por decisão do usuário (FBX não carrega offline). | superseded by AD-007 (parte OBJ) | AskUserQuestion em 2026-07-07. |
| AD-006 | Testes: `pytest` sobre módulos puros + smoke import do main; renderização verificada rodando o app (usuário tem display). | active | Único caminho de gate viável para app gráfico. |
| AD-007 | Modelos `.obj` (v/vn/f) criados à mão e committed em `src/modelos/` estão **em escopo**; carregados por `carregador_obj.py` e instanciados via display lists. `.fbx`/`.tri`/`.mtl`/`vt` seguem fora de escopo. | active | Feature `melhorias-controles-modelos`; AskUserQuestion em 2026-07-07 reverte a parte OBJ da AD-005 (`.obj` carrega offline). |
| AD-008 | Iluminação habilitada: `GL_LIGHTING` + `GL_LIGHT0` (direcional, quase zenital, ambiente forte) para dar volume aos modelos 3D; malhas fornecem normais (usadas/computadas). | active | Feature `melhorias-controles-modelos`; confirmado pelo usuário no design 2026-07-07. |

## Handoff

**Feature ativa:** `melhorias-controles-modelos` — ✅ CONCLUÍDA (código); pendente só a confirmação visual do usuário.
**Fase:** Execute concluído; Verifier PASS (9/9 ACs, 5/5 mutantes mortos, gate 103 passed). GL sanity em display `:1`: 6 modelos compilam, 1 frame de `display()` com `glGetError()==0`.
**Artefatos:** `.specs/features/melhorias-controles-modelos/{spec.md,design.md,tasks.md,context.md,validation.md}`.
**O que mudou:**
- Setas ←/→ giram 8°/toque no sentido correto (`jogo.gira_esquerda/gira_direita`); olhar migrou p/ o mouse (FPS: `jogo.olhar_mouse` + `glutPassiveMotionFunc`/`glutWarpPointer`/cursor oculto), pitch clampado ±89.
- Loader `.obj` puro (`src/carregador_obj.py`) + acervo `src/modelos/*.obj` (predio/carro/arvore/poste/banco/monumento).
- Povoamento determinístico (`src/decoracao.py`); prédios/veículo/decoração renderizados via display lists de `.obj`; `GL_LIGHTING`/`GL_LIGHT0` habilitados (AD-008).
- Mapa: `gerar_mapa.py` ganhou 10 praças 3×3 (quadras verdes) p/ a decoração aparecer (o mapa real não tinha quadras); `mapa_cidade.txt` regenerado (810 prédios + 90 quadras; 50 objetos de decoração, monumento na praça central).
**Como rodar:** `PYOPENGL_PLATFORM=glx .venv/bin/python src/CidadeVirtual.py` (ESC sai; espaço anda/para; ←/→ giram; **mouse** olha; c troca 1ª/3ª pessoa; t alterna alvo da 3ª).
**Commits:** branch `feat/cidade-virtual`, `b470c60..1ebb5ad` (T1,T2,T4,T5,T6,praças,T3,T7,T8,T9) — 10 commits atômicos.
**Execução:** paralela — lanes A/B/C (jogo, loader+acervo, decoracao) em worktrees isolados + cherry-pick; lane D (casca GL) sequencial; Verifier em worktree.
**Pendências:** confirmação visual do usuário dos 4 comportamentos. Fora de escopo: `.fbx`/`.tri`/`.mtl`/`vt`, colisão com modelos.
