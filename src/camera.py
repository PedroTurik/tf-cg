"""camera.py -- logica pura de calculo dos parametros de gluLookAt.

Sem dependencia de OpenGL (Ponto + jogo). Dado o estado do jogo, devolve
(olho, alvo, up) como objetos Ponto para 1a e 3a pessoa.

Usa a MESMA convencao de direcao de jogo.py (direcao_heading):
    heading 0 -> +Z, 90 -> +X.  x = col, z = lin no mundo.
"""

import math

from Ponto import Ponto
from jogo import direcao_heading, PRIMEIRA, VEICULO

# 1a pessoa
ALTURA_OLHOS = 2.0     # altura dos olhos do motorista (m)
DIST_ALVO = 10.0       # distancia do ponto-alvo a frente do olho (m)

# 3a pessoa (alvo = veiculo)
ALTURA_VEIC = 20.0     # altura da camera acima do veiculo (m)
RECUO_VEIC = 30.0      # recuo atras do veiculo (m)


def _direcao_com_olhar(heading, yaw_olhar, pitch_olhar):
    """Vetor de direcao a frente considerando yaw e pitch de olhar (unitario)."""
    horiz = direcao_heading(heading + yaw_olhar)  # unitario no plano XZ
    p = math.radians(pitch_olhar)
    cp = math.cos(p)
    return Ponto(horiz.x * cp, math.sin(p), horiz.z * cp)


def parametros_camera(jogo, mapa):
    """Devolve (olho, alvo, up) como Ponto para o modo de camera atual.

    1a pessoa: olho ~ posicao do veiculo (com altura dos olhos); alvo a frente
    na direcao heading + offsets de olhar.
    3a pessoa: olho externo (acima/atras); alvo = centro do cenario (default)
    ou o veiculo (se alvo_terceira == VEICULO).
    """
    up = Ponto(0.0, 1.0, 0.0)

    if jogo.modo_camera == PRIMEIRA:
        olho = Ponto(jogo.pos.x, ALTURA_OLHOS, jogo.pos.z)
        fwd = _direcao_com_olhar(
            jogo.heading_graus, jogo.yaw_olhar, jogo.pitch_olhar
        )
        alvo = olho + Ponto(fwd.x * DIST_ALVO, fwd.y * DIST_ALVO, fwd.z * DIST_ALVO)
        return olho, alvo, up

    # 3a pessoa
    if jogo.alvo_terceira == VEICULO:
        alvo = Ponto(jogo.pos.x, 0.0, jogo.pos.z)
        tras = direcao_heading(jogo.heading_graus)  # direcao "a frente"
        olho = Ponto(
            jogo.pos.x - tras.x * RECUO_VEIC,
            ALTURA_VEIC,
            jogo.pos.z - tras.z * RECUO_VEIC,
        )
        return olho, alvo, up

    # alvo = centro do cenario (default): olho externo elevado, vendo tudo
    centro_x = mapa.n_col * mapa.cell_size / 2.0
    centro_z = mapa.n_lin * mapa.cell_size / 2.0
    maior = max(mapa.n_lin, mapa.n_col) * mapa.cell_size
    alvo = Ponto(centro_x, 0.0, centro_z)
    olho = Ponto(centro_x, maior, centro_z - maior * 0.5)
    return olho, alvo, up
