# Cidade Virtual Design

**Spec**: `.specs/features/cidade-virtual/spec.md`
**Status**: Draft

---

## Architecture Overview

Aplicação PyOpenGL + GLUT (pipeline fixo), organizada em **duas camadas**:

- **Camada de lógica pura** (sem OpenGL): parsing do mapa, estado do jogo (veículo, combustível, cápsulas), colisão, e cálculo de câmera. Importável e testável com `pytest` sem contexto gráfico.
- **Camada de renderização/GLUT** (arquivo principal): cria a janela, carrega texturas, registra callbacks (display/teclado/idle/reshape) e desenha o cenário chamando a camada pura. Verificada rodando o programa.

O bootstrap do GLUT fica sob `if __name__ == "__main__":` para que o módulo principal seja importável em testes (smoke) sem abrir janela.

```mermaid
graph TD
    MAIN[CidadeVirtual.py<br/>GLUT + render] --> MAPA[mapa.py<br/>parse + conectividade]
    MAIN --> ESTADO[jogo.py<br/>estado, colisao, combustivel]
    MAIN --> CAM[camera.py<br/>gluLookAt params]
    MAIN --> TEX[textura.py<br/>LoadTexture RGBA->RGB]
    MAIN --> CORES[ListaDeCoresRGB.py<br/>reuso]
    MAIN --> PONTO[Ponto.py<br/>reuso vetores]
    GEN[gerar_mapa.py] -->|escreve| MAPFILE[(mapa_cidade.txt)]
    MAPA -->|le| MAPFILE
    ESTADO --> MAPA
    CAM --> ESTADO
    TESTS[tests/*.py] --> MAPA
    TESTS --> ESTADO
    TESTS --> CAM
```

---

## Approaches Considered (Large — pick one)

**Approach A — Modular: lógica pura + casca GL (RECOMENDADO).**
Separa parsing/estado/colisão/câmera em módulos puros; renderização e GLUT no arquivo principal. Prós: lógica testável por `pytest` sem display (satisfaz o gate do skill), erros isolados, código limpo. Contras: mais arquivos que o exemplo base. **Escolhido.**

**Approach B — Arquivo único (como os exemplos base).**
Tudo em um `.py`. Prós: familiar ao material da disciplina. Contras: lógica acoplada ao GL, praticamente não testável automatizadamente (todo teste exigiria janela/contexto) — conflita com o contrato de execução do skill.

**Approach C — Conectividade de rua codificada no arquivo (formato do professor).**
Cada célula de rua guarda o índice da textura de conectividade (como Mapa1.txt). Contras: mapa frágil de escrever à mão, fácil de errar cantos/T; menos testável. **Rejeitado em favor de derivar a conectividade** (o autor do mapa só marca rua vs quadra; a textura correta é computada da vizinhança 4-conexa).

Decisão: **A + conectividade derivada**.

---

## Code Reuse Analysis

### Existing Components to Leverage

| Component | Location | How to Use |
| --------- | -------- | ---------- |
| `Ponto` (vetores 3D: `-`, `versor`, `rotacionaY`, `imprime`) | `OpenGL-PY/Ponto.py` | Importar para posição/direção do veículo e câmera |
| `defineCor` + constantes de cor | `OpenGL-PY/ListaDeCoresRGB.py` | Cores variadas dos prédios e HUD |
| Padrão `LoadTexture`/`UseTexture` | `OpenGL-PY/Texture.py` | Base do `textura.py` — **corrigir**: `image.convert("RGB")` (PNGs são RGBA) e `getdata()` (não `get_flattened_data`) |
| `DesenhaLadrilhoTEX` (quad texturizado no plano XZ) | `OpenGL-PY/OpenGLBasico3D-V5-NAV-TEX.py:269` | Base para desenhar ladrilho de rua |
| `DesenhaPredio` (cubo escalado) | `OpenGL-PY/SimuladorDeCidade-VersaoBasica2025.py:176` | Base para prédios paralelepípedos |
| Navegação por vetor ALVO/OBS + `rotacionaY` | `OpenGL-PY/OpenGLBasico3D-V5-NAV-TEX.py:434` | Base para giro do veículo e olhar ao redor |
| Boilerplate GLUT (init/display/reshape/idle/keyboard/special) + HUD 2D (`DesenhaEm2D`, `PrintString`) | `OpenGL-PY/SimuladorDeCidade-VersaoBasica2025.py` | Estrutura do arquivo principal e HUD |

### Integration Points

| System | Integration Method |
| ------ | ------------------ |
| Texturas de rua PNG | `texturas/*.png` (12 imagens indexadas pelo enum de conectividade) copiadas/ referenciadas pelo loader |
| Arquivo de mapa | `mapa_cidade.txt` gerado por `gerar_mapa.py`, lido por `mapa.py` |

---

## Components

### mapa.py (lógica pura)
- **Purpose**: Ler o arquivo de mapa e expor a cidade como estrutura consultável, derivando a textura de conectividade de cada rua.
- **Location**: `src/mapa.py`
- **Interfaces**:
  - `carregar_mapa(caminho: str) -> Mapa` — parse; erro claro se ausente/malformado.
  - `Mapa.n_lin, n_col, cell_size` — dimensões e tamanho da célula (m).
  - `Mapa.tipo(lin, col) -> {QUADRA, RUA, PREDIO}` e `Mapa.altura_predio(lin, col) -> float`.
  - `Mapa.eh_rua(lin, col) -> bool` (RUA/START/CAPSULE contam como rua).
  - `Mapa.conectividade(lin, col) -> IdxTextura` (CROSS/UD/LR/… derivado dos 4 vizinhos).
  - `Mapa.player_start -> (lin, col)`, `Mapa.capsulas -> set[(lin,col)]`, `Mapa.predios -> list`.
  - `Mapa.world_to_cell(x, z)` / `cell_to_world_center(lin, col)`.
- **Dependencies**: nenhuma (stdlib).
- **Reuses**: enum de nomes de textura do `texturas/Texturas.h` (ordem CROSS,DL,DLR,DR,LR,None,UD,UDL,UDR,UL,ULR,UR).

### jogo.py (lógica pura)
- **Purpose**: Estado do jogo e regras (movimento, colisão, combustível, cápsulas, modos de câmera).
- **Location**: `src/jogo.py`
- **Interfaces**:
  - `Jogo(mapa)` — inicializa posição no `player_start`, tanque cheio, parado.
  - `alterna_movimento()` (espaço), `gira(delta_graus)` (setas), `alterna_camera()`, `olhar(dyaw, dpitch)`.
  - `atualizar(dt)` — se em movimento e com combustível: avança `pos += dir*VEL*dt`, consome combustível; se a próxima célula não é rua ou fora dos limites → para (colisão); coleta cápsula da célula atual.
  - Estado exposto: `pos (Ponto)`, `heading_graus`, `em_movimento`, `combustivel`, `capsulas_restantes`, `modo_camera`, `yaw_olhar/pitch_olhar`.
  - Constantes: `VEL=100.0` m/s, `CONSUMO` por metro, `TANQUE_MAX`.
- **Dependencies**: `mapa.py`, `Ponto`.
- **Reuses**: `Ponto` para posição/direção.

### camera.py (lógica pura)
- **Purpose**: Dado o estado, calcular parâmetros de `gluLookAt` para 1ª e 3ª pessoa + olhar.
- **Location**: `src/camera.py`
- **Interfaces**:
  - `parametros_camera(jogo, mapa) -> (olho, alvo, up)` — 1ª pessoa (dentro do veículo, olhando na direção + offsets de olhar) ou 3ª pessoa (externa, alvo = centro do cenário ou veículo).
- **Dependencies**: `jogo.py`, `Ponto`, `mapa` (centro do cenário).

### textura.py (GL)
- **Purpose**: Carregar as 12 texturas de rua e habilitar por índice.
- **Location**: `src/textura.py`
- **Interfaces**: `carregar_texturas_rua(dir) -> None`, `usar_textura(idx)`, `NOMES_TEXTURAS` (puro, testável).
- **Reuses**: `Texture.py` corrigido (RGBA→RGB).

### CidadeVirtual.py (render + GLUT) — arquivo principal
- **Purpose**: Janela, callbacks e desenho do cenário/veículo/HUD.
- **Location**: `src/CidadeVirtual.py`
- **Interfaces (callbacks)**: `display`, `keyboard`, `special_keys`, `reshape`, `animate`, mais `desenhar_cidade`, `desenhar_veiculo`, `desenhar_hud`.
- **Dependencies**: todos os módulos acima + OpenGL/GLUT.

### gerar_mapa.py (utilitário)
- **Purpose**: Gerar `mapa_cidade.txt` (grade 40×40, célula 25 m ⇒ 1000 m; ruas em grade; ≥ 50 prédios com alturas variadas; posição inicial; cápsulas em ruas).
- **Location**: `src/gerar_mapa.py` → escreve `src/mapa_cidade.txt`.

---

## Data Models

### Formato do arquivo `mapa_cidade.txt`
```
<n_lin> <n_col> <cell_size_m>
<matriz n_lin × n_col de inteiros>
```
Códigos por célula:
| Código | Significado |
| ------ | ----------- |
| `0` | quadra vazia (sem prédio) |
| `1` | rua |
| `2` | posição inicial do veículo (tratada como rua) |
| `3` | célula de rua com cápsula de combustível |
| `>= 10` | prédio (célula de quadra); o valor é a **altura em metros** (10–80) |

A textura de conectividade da rua é **derivada** em runtime: para cada célula-rua, checa vizinhos N/S/L/O que também são rua e escolhe entre CROSS/UD/LR/UL/UR/DL/DR/UDL/UDR/ULR/DLR/None.

### Estado do jogo (jogo.py)
```
pos: Ponto (x,z contínuos em metros; y=0 no chão)
heading_graus: float           # direção do veículo
em_movimento: bool
combustivel: float             # 0..TANQUE_MAX
capsulas: set[(lin,col)]       # restantes
modo_camera: {PRIMEIRA, TERCEIRA}
alvo_terceira: {CENTRO, VEICULO}
yaw_olhar, pitch_olhar: float  # offsets de olhar (não mudam heading)
```

---

## Error Handling Strategy

| Error Scenario | Handling | User Impact |
| -------------- | -------- | ----------- |
| Arquivo de mapa ausente/malformado | `carregar_mapa` lança `ValueError`/`FileNotFoundError` com mensagem | Programa aborta com mensagem clara no console |
| Textura ausente | Loader imprime aviso e segue (rua sem textura) | Rua aparece sem asfalto, sem crash |
| Combustível zero | `atualizar` não avança o veículo | Veículo para; HUD indica sem combustível |
| Movimento além da borda / para quadra | Colisão → `em_movimento=False`, posição não passa do limite | Veículo para na "esquina/final de rua" |

---

## Risks & Concerns

| Concern | Location | Impact | Mitigation |
| ------- | -------- | ------ | ---------- |
| `Texture.py` usa `get_flattened_data()` (inexistente) e `GL_RGB` com PNG RGBA | `OpenGL-PY/Texture.py:48,79` | Crash/textura errada | `textura.py` novo usa `image.convert("RGB")` + `getdata()` |
| Movimento livre + "só nas ruas" pode deixar veículo sair da faixa | `jogo.py` colisão | Veículo em cima de prédio | Colisão por amostragem da célula-alvo antes de avançar; ruas largas (25 m) e veículo pequeno (~4 m) dão folga |
| App gráfico não é testável por CI/headless | `CidadeVirtual.py` | Renderização sem teste automatizado | Lógica pura isolada e testada; render verificada rodando (usuário tem display) |
| GLUT bootstrap ao importar quebraria testes | arquivo principal | Testes abririam janela | Bootstrap sob `if __name__ == "__main__":` |

---

## Tech Decisions (non-obvious)

| Decision | Choice | Rationale |
| -------- | ------ | --------- |
| Estrutura | Lógica pura + casca GL | Testabilidade e isolamento de erros |
| Conectividade de rua | Derivada da vizinhança, não codificada | Mapa mais simples e correto por construção |
| Escala | 1 unidade = 1 m; 40×40 células × 25 m = 1000 m; VEL=100 m/s | Consistente com PDF (travessia 10 s) |
| Combustível a zero | Impede mover (sem game-over) | Coerente com objetivo (achar cápsulas); PDF não define game-over |
| Testes | `pytest` sobre módulos puros + smoke import do main | Único caminho de gate viável para app OpenGL |

> Decisões de projeto (AD-NNN) serão registradas em `.specs/STATE.md`.
