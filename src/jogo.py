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

    def _heading_inicial(self, lin, col):
        """Escolhe um heading que aponte para uma rua adjacente (alinha a rua)."""
        for graus, (dl, dc) in _HEADINGS_VIZINHOS:
            if self.mapa.eh_rua(lin + dl, col + dc):
                return graus
        return 90.0  # sem vizinho de rua: default arbitrario

    def alterna_movimento(self):
        """Alterna entre iniciar e parar o movimento do veiculo (barra de espaco)."""
        self.em_movimento = not self.em_movimento

    def atualizar(self, dt):
        """Avanca o veiculo por VEL*dt metros na direcao do heading, se em movimento.

        Movimento continuo (posicao fracionaria em metros; sem snap de celula).
        """
        if not self.em_movimento:
            return
        dist = VEL * dt
        d = direcao_heading(self.heading_graus)
        self.pos = self.pos + Ponto(d.x * dist, 0.0, d.z * dist)
