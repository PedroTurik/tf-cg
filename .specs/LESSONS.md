# LESSONS — auto-maintained by scripts/lessons.py

> Machine-owned. Do NOT hand-edit. Changes are overwritten on the next `lessons.py` write.
> Canonical state lives in `.specs/lessons.json`. Edit lessons only via the script.
> promote_threshold=2 distinct features · window_days=45 · quarantine_threshold=2

## Confirmed (load these at Specify/Design)

Corroborated across multiple features. Safe to apply as guidance.

_none_

## Candidates (under observation — do NOT load as guidance yet)

Seen once or not yet corroborated. Tracked, not trusted.

### L-001 — PyOpenGL em Wayland escolhe EGL por padrao, mas freeglut cria contexto GLX (XWayland) e glutDisplayFunc falha com 'no valid context'. Fix: os.environ.setdefault('PYOPENGL_PLATFORM','glx') ANTES de importar OpenGL.*. Smoke import nao detecta (nao cria janela); so rodando o app com display.
- signal: `gate_fail` · recurrence: 1 feature(s) · scope: `opengl-glut` · harmful: 0
- features: cidade-virtual
- evidence: verificacao visual (rodar o app) (opengl-glut)
- last seen: 2026-07-07T16:54:15Z

## Quarantined (failed when applied — ignore)

A confirmed lesson that recurred alongside failure. Kept for the maintainer to review.

_none_
