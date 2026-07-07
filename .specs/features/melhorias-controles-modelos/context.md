# Context — decisões dos gray areas (Discuss)

Resolvido via `AskUserQuestion` em 2026-07-07.

| Gray area | Decisão do usuário | Impacto no design |
| --------- | ------------------ | ----------------- |
| Origem dos modelos 3D | **Eu crio modelos simples** (.obj à mão, committed); loader carrega qualquer `.obj`. | Preciso authorar `.obj` mínimos + um `carregador_obj.py`. |
| Formatos | **`.obj` com/sem normais** (só `v`/`vn`/`f`), cor por modelo. | Parser só de geometria; sem `.mtl`/`.tri`/`vt`. |
| Modo do mouse | **Trava no centro (estilo FPS)** — `glutWarpPointer`, recentraliza a cada evento. | Preciso descartar o evento de recentralização (delta calculado vs. centro). |
| Teclas de olhar antigas | **Remover WASD e setas ↑/↓** do olhar; olhar é exclusivo do mouse. | `keyboard`/`special_keys` deixam de chamar `olhar`; setas ←/→ seguem girando o carro. |

## Supersede de decisão anterior

- **AD-005** (STATE.md) declarava objetos 3D FBX/OBJ/TRI **fora de escopo**. Esta feature
  **reverte parcialmente** essa decisão: `.obj` (offline, criado à mão) passa a estar **em escopo**.
  Registrar nova decisão (AD-007) mantendo `.fbx`/`.tri`/`.mtl` fora de escopo.

## Lição relevante já registrada

- **L-001** (candidate): em Wayland forçar `PYOPENGL_PLATFORM=glx` antes de importar OpenGL —
  já aplicado em `CidadeVirtual.py:20`. Nenhuma ação nova; só não regredir.
