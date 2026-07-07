"""Testes dos parametros de camera (T9).

Derivados das ACs CAM-01 (1a pessoa), CAM-02 (3a pessoa + alvo) e CAM-03
(olhar) e do "Done when" da T9. Convencao de direcao igual a de jogo.py:
heading 90 => +X.
"""
import textwrap

import pytest

from mapa import carregar_mapa
from jogo import Jogo, PRIMEIRA, TERCEIRA, CENTRO, VEICULO
from camera import parametros_camera, ALTURA_OLHOS


@pytest.fixture
def jogo(tmp_path):
    caminho = tmp_path / "m.txt"
    caminho.write_text(textwrap.dedent(
        """\
        3 3 25
        1 1 1
        1 2 1
        1 1 1
        """
    ))
    return Jogo(carregar_mapa(str(caminho)))


def test_primeira_pessoa_olho_na_posicao(jogo):
    jogo.modo_camera = PRIMEIRA
    olho, alvo, up = parametros_camera(jogo, jogo.mapa)
    assert olho.x == pytest.approx(jogo.pos.x)
    assert olho.z == pytest.approx(jogo.pos.z)
    assert olho.y == pytest.approx(ALTURA_OLHOS)   # pequena altura dos olhos
    assert (up.x, up.y, up.z) == (0.0, 1.0, 0.0)


def test_primeira_pessoa_alvo_a_frente_na_direcao(jogo):
    jogo.modo_camera = PRIMEIRA
    jogo.heading_graus = 90.0    # +X
    jogo.yaw_olhar = 0.0
    jogo.pitch_olhar = 0.0
    olho, alvo, up = parametros_camera(jogo, jogo.mapa)
    assert alvo.x > olho.x                       # alvo a frente em +X
    assert alvo.z == pytest.approx(olho.z)       # sem desvio lateral
    assert alvo.y == pytest.approx(olho.y)       # sem pitch


def test_olhar_desloca_alvo_sem_mover_olho(jogo):
    jogo.modo_camera = PRIMEIRA
    jogo.heading_graus = 90.0
    olho0, alvo0, _ = parametros_camera(jogo, jogo.mapa)
    jogo.olhar(90.0, 0.0)        # yaw +90 => direcao passa a -Z
    olho1, alvo1, _ = parametros_camera(jogo, jogo.mapa)
    # olho nao se move
    assert (olho1.x, olho1.y, olho1.z) == pytest.approx((olho0.x, olho0.y, olho0.z))
    # alvo muda de direcao (+X antes, -Z depois)
    assert alvo1.x != pytest.approx(alvo0.x)
    assert alvo1.z < olho1.z


def test_terceira_pessoa_olho_externo_elevado(jogo):
    jogo.modo_camera = TERCEIRA
    olho, alvo, up = parametros_camera(jogo, jogo.mapa)
    # olho externo: diferente da posicao do veiculo e elevado acima do chao
    assert (olho.x, olho.z) != (jogo.pos.x, jogo.pos.z)
    assert olho.y > jogo.pos.y


def test_terceira_pessoa_alvo_centro_default_e_veiculo_quando_alternado(jogo):
    jogo.modo_camera = TERCEIRA
    # default: alvo = centro do cenario (3x3 * 25 => 75x75 => centro 37.5,37.5)
    assert jogo.alvo_terceira == CENTRO
    _, alvo_centro, _ = parametros_camera(jogo, jogo.mapa)
    assert alvo_centro.x == pytest.approx(37.5)
    assert alvo_centro.z == pytest.approx(37.5)
    # alterna para o veiculo: alvo passa a ser a posicao do veiculo
    jogo.alterna_alvo_terceira()
    assert jogo.alvo_terceira == VEICULO
    # move o veiculo para diferenciar do centro
    jogo.pos.x = 12.5
    jogo.pos.z = 12.5
    _, alvo_veic, _ = parametros_camera(jogo, jogo.mapa)
    assert alvo_veic.x == pytest.approx(12.5)
    assert alvo_veic.z == pytest.approx(12.5)
