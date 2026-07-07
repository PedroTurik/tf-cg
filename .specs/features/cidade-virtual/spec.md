# Cidade Virtual (Trabalho II – FCG) Specification

## Problem Statement

O Trabalho II de Fundamentos de Computação Gráfica pede um cenário 3D em OpenGL que
simula uma cidade, na qual o usuário dirige um veículo terrestre pelas ruas com o
objetivo de encontrar "cápsulas de combustível". A entrega avaliada é o **código-fonte
completo** que atende a todos os requisitos obrigatórios da especificação (relatório e
vídeo estão fora de escopo desta tarefa).

## Goals

- [ ] Renderizar em OpenGL (PyOpenGL + GLUT) uma cidade lida de um arquivo de mapa texto: ruas texturizadas, quadras e ≥ 50 prédios (paralelepípedos) com alturas do arquivo e cores variadas.
- [ ] Dirigir um veículo pelas ruas com física descrita (velocidade constante 100 m/s, movimento suave, preso às ruas e aos limites do mapa) e duas câmeras (1ª e 3ª pessoa).
- [ ] Implementar o objetivo de jogo: consumo de combustível e coleta de cápsulas que reabastecem e desaparecem.
- [ ] Sair a qualquer momento com ESC.

## Out of Scope

Explicitamente excluído. Documentado para evitar scope creep.

| Feature | Reason |
| ------- | ------ |
| Tarefa opcional "Objetos do Cenário" (carregar prédios/aviões/veículo de arquivos 3D FBX/OBJ/TRI) | **Decisão do usuário (2026-07-07):** após constatar que os 321 FBX fornecidos não carregam no PyOpenGL sem toolchain externo (FBX→OBJ→TRI) indisponível offline, o usuário optou por atender **apenas o obrigatório**. Objetos serão desenhados proceduralmente (paralelepípedos/primitivas). |
| Relatório de entrega e vídeo de funcionamento | Pedido do usuário: implementar só o código-fonte. |
| Empacotamento .zip para o Moodle | Fora do escopo de implementação de código. |
| Iluminação/sombras avançadas, texturas nos prédios | Não exigido; prédios pedem apenas cores variadas. PDF só exige textura nas ruas. |

---

## Assumptions & Open Questions

Toda ambiguidade está resolvida ou registrada aqui — nada fica silenciosamente indefinido.

| Assumption / decision | Chosen default | Rationale | Confirmed? |
| --------------------- | -------------- | --------- | ---------- |
| Escopo: apenas requisitos obrigatórios | Sem loader OBJ/FBX; objetos procedurais | Escolha explícita do usuário via AskUserQuestion | y |
| Formato do mapa | Formato texto estendido próprio (linha de dimensões + matriz de códigos + seção de posição inicial/altura), reaproveitando a codificação de conectividade das texturas do professor (1-indexado no enum `[CROSS,DL,DLR,DR,LR,None,UD,UDL,UDR,UL,ULR,UR]`, `0`=quadra) | Mapa1.txt do professor não codifica alturas nem posição inicial; usuário pediu "gerar mapa novo dedicado" | y |
| Escala do mundo | 1 unidade OpenGL = 1 metro; maior dimensão do mapa = 1000 m; célula = 1000/N metros para N células na maior dimensão | PDF: maior dimensão 1000 m e travessia em 10 s a 100 m/s são consistentes | y |
| Instalar PyOpenGL | `pip install PyOpenGL PyOpenGL_accelerate` | Usuário autorizou instalar dependências | y |
| Texturas RGBA | Converter para RGB no carregamento (`Image.convert("RGB")`) | PNGs das texturas são RGBA; caminho GL_RGB do código base quebraria | y |
| Combustível ao chegar a 0 | Veículo para de se mover (não anda sem combustível); sem tela de game-over | PDF descreve consumo mas não define game-over; manter jogável e coerente com o objetivo (achar cápsulas) | y |
| Quantidade e posição de cápsulas | Colocadas em células de rua; quantidade fixa configurável (default ≥ 8) | Vehículo só anda em ruas e reabastece "ao passar por uma célula que tem cápsula"; cápsulas ficam em ruas | y |
| "Colisão com final de rua" | Veículo em movimento para quando a próxima célula à frente não é rua (quadra/prédio) ou está fora dos limites do mapa | Interpretação direta de "andar somente nas ruas" + "não para a não ser que colida com o final de uma rua" | y |
| Giro do veículo | Setas esq./dir. giram o veículo continuamente por um passo angular; movimento à frente é bloqueado (para) se a próxima posição não for rua | PDF: setas controlam esq./dir.; movimento restrito às ruas | y |
| "Olhar" ao redor | Teclas dedicadas (ex.: W/S/A/D ou teclas de olhar) ajustam o pitch/yaw da câmera sem alterar a direção do veículo | PDF: "olhar para cima/baixo/esquerda/direita para explorar enquanto o veículo se move" (link Navega) | y |
| Alvo da 3ª pessoa | Centro do cenário por padrão, alternável para o veículo | PDF permite ambos | y |

**Open questions:** none — todas resolvidas ou registradas acima.

---

## User Stories

### P1: Cidade renderizada a partir do mapa ⭐ MVP

**User Story**: Como jogador, quero ver a cidade 3D (ruas texturizadas, quadras e prédios) construída a partir de um arquivo de mapa, para ter o ambiente onde vou dirigir.

**Why P1**: É o ambiente base; sem ele nada mais é demonstrável.

**Acceptance Criteria**:

1. WHEN o programa inicia THEN o sistema SHALL ler um arquivo de mapa texto contendo as dimensões, o tipo de cada célula (rua / quadra / prédio-com-altura) e a posição inicial do veículo.
2. WHEN uma célula é do tipo rua THEN o sistema SHALL desenhar um polígono no plano XZ com a textura de rua correspondente à conectividade da célula (dentre CROSS/DL/DLR/DR/LR/None/UD/UDL/UDR/UL/ULR/UR).
3. WHEN uma célula é do tipo quadra com prédio THEN o sistema SHALL instanciar um paralelepípedo com a altura informada no arquivo e uma cor variada.
4. WHEN a cidade é construída THEN o sistema SHALL conter no mínimo 50 prédios.
5. WHEN a cidade é construída THEN a maior dimensão do cenário SHALL corresponder a 1000 metros no espaço do mundo.

**Independent Test**: Rodar o programa com o mapa e observar ruas texturizadas, quadras e ≥ 50 prédios coloridos de alturas variadas; contar prédios via log/asserção sobre a estrutura carregada.

---

### P2: Veículo dirigível preso às ruas ⭐ MVP

**User Story**: Como jogador, quero dirigir o veículo pelas ruas com as setas e a barra de espaço, para navegar pela cidade.

**Why P2**: Interação central do trabalho.

**Acceptance Criteria**:

1. WHEN o usuário pressiona a barra de espaço THEN o sistema SHALL alternar entre iniciar e parar o movimento do veículo.
2. WHEN o veículo está em movimento THEN o sistema SHALL deslocá-lo à frente a uma velocidade constante de 100 m/s (travessia da maior dimensão em 10 s).
3. WHEN o usuário pressiona seta esquerda ou direita THEN o sistema SHALL girar a direção do veículo para o respectivo lado.
4. WHEN o veículo em movimento tem à frente uma célula que não é rua OU um limite do mapa THEN o sistema SHALL parar o veículo (colisão com final de rua) sem ultrapassar o limite.
5. WHEN o veículo se desloca THEN o movimento SHALL ser suave e contínuo (sem "saltar" de uma célula para outra).
6. WHEN o veículo é desenhado THEN suas dimensões SHALL ser realistas e proporcionais à largura das ruas.

**Independent Test**: Dirigir com espaço/setas; verificar velocidade (tempo de travessia ≈ 10 s), parada ao encontrar quadra/limite, e que o veículo nunca ocupa célula não-rua.

---

### P3: Duas câmeras (1ª e 3ª pessoa) + olhar ao redor ⭐ MVP

**User Story**: Como jogador, quero alternar entre visão em primeira pessoa (dentro do veículo) e terceira pessoa (fora), e olhar ao redor, para explorar o cenário.

**Why P3 (obrigatório)**: Requisito explícito de duas visualizações; agrupado à parte por ser ortogonal ao movimento.

**Acceptance Criteria**:

1. WHEN o usuário aciona a troca de câmera THEN o sistema SHALL alternar entre visão em 1ª pessoa (de dentro do veículo) e 3ª pessoa (posição externa observando todo o cenário).
2. WHEN em 3ª pessoa THEN o alvo da câmera SHALL ser o centro do cenário ou o veículo do jogador.
3. WHEN o usuário aciona as teclas de olhar (cima/baixo/esquerda/direita) THEN o sistema SHALL ajustar a orientação da câmera para explorar, sem alterar a direção de deslocamento do veículo.

**Independent Test**: Alternar câmeras e ver o ponto de vista mudar de dentro/fora; usar teclas de olhar e ver a orientação mudar independentemente do movimento.

---

### P4: Combustível e cápsulas ⭐ MVP

**User Story**: Como jogador, quero que o veículo consuma combustível e reabasteça ao passar por cápsulas, para cumprir o objetivo do jogo.

**Why P4 (obrigatório)**: É o objetivo declarado do jogo.

**Acceptance Criteria**:

1. WHEN o veículo se desloca THEN o sistema SHALL reduzir o combustível proporcionalmente à distância percorrida.
2. WHEN o veículo passa por uma célula que contém uma cápsula de combustível THEN o sistema SHALL reabastecer o veículo e remover (fazer desaparecer) aquela cápsula.
3. WHEN o combustível chega a zero THEN o sistema SHALL impedir novo deslocamento até que o veículo seja reabastecido.

**Independent Test**: Dirigir e observar o nível de combustível caindo; passar por uma cápsula e ver o nível subir e a cápsula sumir.

---

### P5: Controles de sistema e HUD

**User Story**: Como jogador, quero sair com ESC e ver informações de estado na tela.

**Why P5**: ESC é obrigatório; HUD é polimento útil.

**Acceptance Criteria**:

1. WHEN o usuário pressiona ESC THEN o sistema SHALL encerrar o programa imediatamente, em qualquer momento.
2. WHEN o jogo está rodando THEN o sistema SHOULD exibir uma área 2D com informações (ex.: nível de combustível, câmera atual, estado em movimento/parado). *(nice-to-have)*

**Independent Test**: Pressionar ESC e o programa fecha; observar o HUD com combustível/estado.

---

## Edge Cases

- WHEN o arquivo de mapa não existe ou é malformado THEN o sistema SHALL falhar com mensagem clara em vez de crash silencioso.
- WHEN o veículo está parado em um beco sem saída (rua terminando à frente e atrás bloqueado) THEN girar SHALL permitir escolher outra direção válida; sem direção válida o veículo permanece parado.
- WHEN o combustível é exatamente zero e o usuário aperta espaço THEN o sistema SHALL não deslocar o veículo (permanece parado).
- WHEN o veículo tenta ir além da borda do mapa THEN o sistema SHALL tratar como colisão (parada), nunca renderizando fora dos limites.
- WHEN duas cápsulas estão em células adjacentes THEN passar por uma SHALL remover apenas aquela, preservando a outra.

---

## Requirement Traceability

| Requirement ID | Story | Phase | Status |
| -------------- | ----- | ----- | ------ |
| CITY-01 (parse mapa) | P1 | Design | Pending |
| CITY-02 (ruas texturizadas) | P1 | Design | Pending |
| CITY-03 (prédios ≥50, altura+cor) | P1 | Design | Pending |
| CITY-04 (escala 1000 m) | P1 | Design | Pending |
| VEHI-01 (start/stop + 100 m/s) | P2 | Design | Pending |
| VEHI-02 (giro setas) | P2 | Design | Pending |
| VEHI-03 (preso às ruas / colisão / limites) | P2 | Design | Pending |
| VEHI-04 (movimento suave) | P2 | Design | Pending |
| VEHI-05 (dimensões realistas) | P2 | Design | Pending |
| CAM-01 (1ª pessoa) | P3 | Design | Pending |
| CAM-02 (3ª pessoa + alvo) | P3 | Design | Pending |
| CAM-03 (olhar ao redor) | P3 | Design | Pending |
| FUEL-01 (consumo) | P4 | Design | Pending |
| FUEL-02 (cápsula reabastece + some) | P4 | Design | Pending |
| FUEL-03 (zero impede mover) | P4 | Design | Pending |
| SYS-01 (ESC sai) | P5 | Design | Pending |
| HUD-01 (área 2D de status) | P5 | Design | Pending |

**ID format:** `[CATEGORY]-[NUMBER]`
**Status values:** Pending → In Design → In Tasks → Implementing → Verified
**Coverage:** 17 total, 0 mapped to tasks yet (será feito em tasks.md).

---

## Success Criteria

- [ ] O programa roda (`python3 <main>.py`) e abre a janela com a cidade.
- [ ] Mapa lido de arquivo texto; ≥ 50 prédios com alturas variadas e cores variadas; ruas com textura de asfalto por conectividade.
- [ ] Veículo dirige preso às ruas a 100 m/s, para em colisão, não sai do mapa, movimento suave.
- [ ] Duas câmeras funcionais (1ª/3ª pessoa) + olhar ao redor.
- [ ] Combustível cai ao andar; cápsula reabastece e some.
- [ ] ESC encerra a qualquer momento.
