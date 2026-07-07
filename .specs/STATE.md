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

**Feature ativa:** `cidade-virtual`
**Fase:** Planejamento concluído (spec + design + tasks). Próximo passo: Execute.
**Artefatos:** `.specs/features/cidade-virtual/{spec.md,design.md,tasks.md}`
**Pendências:** instalar PyOpenGL/pytest; implementar T1..T16.
