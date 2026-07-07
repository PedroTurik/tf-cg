"""jogo.py -- logica pura do estado e regras do jogo (veiculo, movimento).

Sem dependencia de OpenGL (stdlib + Ponto + mapa), testavel com pytest.

Convencao de direcao (compartilhada com camera.py):
    direcao(heading) = Ponto(0, 0, 1).rotacionaY(heading) = (sin h, 0, cos h)
    heading =   0  -> +Z  (aumenta lin, "para baixo" na matriz)
    heading =  90  -> +X  (aumenta col, "para a direita")
    heading = 180  -> -Z
    heading = 270  -> -X
O mundo usa x = col, z = lin (ver Mapa.cell_to_world_center).
"""

from Ponto import Ponto

# Constantes de fisica / jogo
VEL = 100.0          # m/s (velocidade constante do veiculo)
TANQUE_MAX = 1000.0  # unidades de combustivel (tanque cheio)
CONSUMO = 1.0        # unidades de combustivel consumidas por metro percorrido
PASSO_GIRO = 3.0     # graus por passo de giro do veiculo (setas esq./dir.)
SENS_MOUSE = 0.15    # sensibilidade do mouse para olhar (graus por pixel)
PITCH_MAX = 89.0     # limite de pitch do olhar (evita gimbal/inversao)

# Modos de camera
PRIMEIRA = "PRIMEIRA"
TERCEIRA = "TERCEIRA"

# Alvos da camera de 3a pessoa
CENTRO = "CENTRO"
VEICULO = "VEICULO"

# Headings candidatos para cada deslocamento de celula (dlin, dcol).
# Usado para alinhar o heading inicial a uma rua adjacente.
_HEADINGS_VIZINHOS = (
    (90.0, (0, 1)),    # +X -> col+1
    (270.0, (0, -1)),  # -X -> col-1
    (0.0, (1, 0)),     # +Z -> lin+1
    (180.0, (-1, 0)),  # -Z -> lin-1
)


def direcao_heading(graus):
    """Vetor unitario de direcao no plano XZ para o heading dado (em graus)."""
    d = Ponto(0.0, 0.0, 1.0)
    d.rotacionaY(graus)
    return d


class Jogo:
    """Estado do jogo: posicao/direcao do veiculo, movimento e combustivel."""

    def __init__(self, mapa):
        self.mapa = mapa
        lin, col = mapa.player_start
        x, z = mapa.cell_to_world_center(lin, col)
        self.pos = Ponto(x, 0.0, z)
        self.heading_graus = self._heading_inicial(lin, col)
        self.em_movimento = False
        self.combustivel = TANQUE_MAX
        # Copia das capsulas para o estado do jogo: coletar NAO muta o mapa
        # global (o mesmo Mapa pode ser reutilizado entre testes/partidas).
        self.capsulas = set(mapa.capsulas)
        # Camera e "olhar ao redor"
        self.modo_camera = PRIMEIRA
        self.alvo_terceira = CENTRO
        self.yaw_olhar = 0.0    # offset horizontal de olhar (nao muda heading)
        self.pitch_olhar = 0.0  # offset vertical de olhar (nao muda heading)
        self.is_left_pressed = False
        self.is_right_pressed = False

    def _heading_inicial(self, lin, col):
        """Escolhe um heading que aponte para uma rua adjacente (alinha a rua)."""
        for graus, (dl, dc) in _HEADINGS_VIZINHOS:
            if self.mapa.eh_rua(lin + dl, col + dc):
                return graus
        return 90.0  # sem vizinho de rua: default arbitrario

    def alterna_movimento(self):
        """Alterna entre iniciar e parar o movimento do veiculo (barra de espaco)."""
        self.em_movimento = not self.em_movimento

    def gira(self, delta_graus):
        """Gira a direcao do veiculo (setas esq./dir.) somando delta ao heading."""
        self.heading_graus += delta_graus

    def gira_esquerda(self):
        """Gira o veiculo para a esquerda (seta <-) por +PASSO_GIRO graus."""
        self.gira(+PASSO_GIRO)

    def gira_direita(self):
        """Gira o veiculo para a direita (seta ->) por -PASSO_GIRO graus."""
        self.gira(-PASSO_GIRO)
    
    def setta_esquerda(self):
        """Gira o veiculo para a esquerda (seta <-) por +PASSO_GIRO graus."""
        self.is_left_pressed = True

    def setta_direita(self):
        """Gira o veiculo para a direita (seta ->) por -PASSO_GIRO graus."""
        self.is_right_pressed = True
    
    def tira_esquerda(self):
        """Gira o veiculo para a esquerda (seta <-) por +PASSO_GIRO graus."""
        self.is_left_pressed = False

    def tira_direita(self):
        """Gira o veiculo para a direita (seta ->) por -PASSO_GIRO graus."""
        self.is_right_pressed = False

    def alterna_camera(self):
        """Alterna a camera entre 1a pessoa (PRIMEIRA) e 3a pessoa (TERCEIRA)."""
        self.modo_camera = TERCEIRA if self.modo_camera == PRIMEIRA else PRIMEIRA

    def alterna_alvo_terceira(self):
        """Alterna o alvo da 3a pessoa entre o centro do cenario e o veiculo."""
        self.alvo_terceira = VEICULO if self.alvo_terceira == CENTRO else CENTRO

    def olhar(self, dyaw, dpitch):
        """Ajusta os offsets de olhar (yaw/pitch) SEM alterar o heading do veiculo."""
        self.yaw_olhar += dyaw
        self.pitch_olhar += dpitch

    def olhar_mouse(self, dx, dy):
        """Converte deslocamento do mouse (px) em olhar (yaw/pitch), com clamp.

        - yaw acumula livremente (sem clamp): yaw += dx * SENS_MOUSE.
        - pitch acumula com clamp em [-PITCH_MAX, +PITCH_MAX]; usa -dy para que
          mover o mouse para cima (dy negativo na tela) faca olhar para cima.
        - NAO altera heading/posicao/movimento do veiculo.
        - olhar_mouse(0, 0) e no-op (absorve o evento de recentragem).
        """
        self.yaw_olhar += -dx * SENS_MOUSE
        pitch = self.pitch_olhar - dy * SENS_MOUSE
        self.pitch_olhar = max(-PITCH_MAX, min(PITCH_MAX, pitch))

    def atualizar(self, dt):
        """Avanca o veiculo por VEL*dt metros na direcao do heading, se em movimento.

        Movimento continuo (posicao fracionaria em metros; sem snap de celula).
        Colisao/limites: antes de confirmar o avanco, amostra a celula-alvo; se
        ela nao for rua (quadra/predio) ou estiver fora dos limites do mapa, o
        veiculo NAO avanca (nao ultrapassa o limite) e para (em_movimento=False).
        Combustivel: consumido proporcionalmente a distancia percorrida; ao
        chegar a zero, impede novo deslocamento. Ao pisar numa celula com
        capsula, reabastece (tanque cheio) e remove apenas aquela capsula.
        """
        if self.is_left_pressed:
            self.gira_esquerda()
        
        if self.is_right_pressed:
            self.gira_direita()

        if not self.em_movimento:
            return
        if self.combustivel <= 0:  # sem combustivel: impede deslocamento
            self.em_movimento = False
            return

        dist = VEL * dt
        d = direcao_heading(self.heading_graus)
        alvo = self.pos + Ponto(d.x * dist, 0.0, d.z * dist)

        lin, col = self.mapa.world_to_cell(alvo.x, alvo.z)
        if not self.mapa.eh_rua(lin, col):  # fora dos limites -> eh_rua = False
            self.em_movimento = False
            return

        self.pos = alvo
        self.combustivel -= CONSUMO * dist
        if self.combustivel < 0:
            self.combustivel = 0.0

        # Coleta de capsula na celula atual: reabastece e remove so aquela.
        celula = self.mapa.world_to_cell(self.pos.x, self.pos.z)
        if celula in self.capsulas:
            self.combustivel = TANQUE_MAX
            self.capsulas.discard(celula)
