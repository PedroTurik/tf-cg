# Project State

Persistent project memory for `tlc-spec-driven`. Decisions are durable constraints; Handoff is the resume snapshot.

## Decisions

| ID | Decision | Status | Rationale |
| -- | -------- | ------ | --------- |
| AD-001 | Stack: PyOpenGL + GLUT, pipeline fixo (fixed-function), Python 3. | active | É o material base da disciplina (`OpenGL-PY/`). |
| AD-002 | Arquitetura em duas camadas: lógica pura (`mapa.py`, `jogo.py`, `camera.py`) sem OpenGL + casca de render/GLUT (`CidadeVirtual.py`). Bootstrap GLUT sob `if __name__ == "__main__":`. | active | Torna a lógica testável por `pytest` sem display; isola erros. |
| AD-003 | Mapa marca apenas rua/quadra/prédio(altura)/início; a textura de conectividade da rua é **derivada** da vizinhança 4-conexa. | active | Mapa mais simples e correto por construção que codificar índices de textura à mão. |
| AD-004 | Escala: 1 unidade OpenGL = 1 metro; grade 40×40 × célula 25 m = 1000 m (maior dimensão); VEL veículo = 100 m/s. | active | Consistente com o PDF (travessia da maior dimensão em 10 s). |
| AD-005 | Escopo: apenas requisitos obrigatórios; tarefa opcional de objetos 3D (FBX/OBJ/TRI) fora de escopo por decisão do usuário (FBX não carrega offline). | active | AskUserQuestion em 2026-07-07. |
| AD-006 | Testes: `pytest` sobre módulos puros + smoke import do main; renderização verificada rodando o app (usuário tem display). | active | Único caminho de gate viável para app gráfico. |

## Handoff

**Feature ativa:** `cidade-virtual` — ✅ CONCLUÍDA.
**Fase:** Execute concluído; Verifier PASS (17/17 ACs, 5/5 mutantes mortos, gate 70 passed); verificação visual OK (1ª e 3ª pessoa) rodando em display.
**Artefatos:** `.specs/features/cidade-virtual/{spec.md,design.md,tasks.md,validation.md}`.
**Como rodar:** `.venv/bin/python src/CidadeVirtual.py` (ESC sai; espaço anda/para; setas giram; w/s/a/d olham; c troca 1ª/3ª pessoa; t alterna alvo da 3ª).
**Commits:** T1..T16 (65b3bcb..0703554) + fix Wayland/GLX (541296d), branch `feat/cidade-virtual`.
**Pendências:** nenhuma no código. (Fora do escopo por decisão do usuário: relatório, vídeo, .zip, tarefa opcional de modelos 3D.)
