"""Testes de giro, troca de camera, olhar e alvo da 3a pessoa (T8).

Derivados das ACs VEHI-02 (giro), CAM-02 (3a pessoa + alvo) e CAM-03 (olhar
sem alterar a direcao) e do "Done when" da T8.
"""
import textwrap

import pytest

from mapa import carregar_mapa
from jogo import Jogo, PRIMEIRA, TERCEIRA, CENTRO, VEICULO, PASSO_GIRO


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


def test_gira_muda_heading(jogo):
    jogo.heading_graus = 90.0
    jogo.gira(15.0)
    assert jogo.heading_graus == pytest.approx(105.0)
    jogo.gira(-30.0)
    assert jogo.heading_graus == pytest.approx(75.0)  # acumula


def test_olhar_muda_yaw_pitch_sem_mudar_heading(jogo):
    jogo.heading_graus = 90.0
    jogo.yaw_olhar = 0.0
    jogo.pitch_olhar = 0.0
    jogo.olhar(10.0, -5.0)
    assert jogo.yaw_olhar == pytest.approx(10.0)
    assert jogo.pitch_olhar == pytest.approx(-5.0)
    assert jogo.heading_graus == pytest.approx(90.0)  # heading intacto
    jogo.olhar(2.0, 3.0)
    assert jogo.yaw_olhar == pytest.approx(12.0)       # acumula
    assert jogo.pitch_olhar == pytest.approx(-2.0)
    assert jogo.heading_graus == pytest.approx(90.0)


def test_alterna_camera(jogo):
    assert jogo.modo_camera == PRIMEIRA
    jogo.alterna_camera()
    assert jogo.modo_camera == TERCEIRA
    jogo.alterna_camera()
    assert jogo.modo_camera == PRIMEIRA


def test_alterna_alvo_terceira(jogo):
    assert jogo.alvo_terceira == CENTRO
    jogo.alterna_alvo_terceira()
    assert jogo.alvo_terceira == VEICULO
    jogo.alterna_alvo_terceira()
    assert jogo.alvo_terceira == CENTRO


def test_gira_nao_afeta_olhar_nem_camera(jogo):
    jogo.gira(45.0)
    assert jogo.yaw_olhar == 0.0
    assert jogo.pitch_olhar == 0.0
    assert jogo.modo_camera == PRIMEIRA


# --- DRIVE-01/DRIVE-02: inverter setas e dobrar o passo de giro (8 graus) ---


def test_passo_giro_vale_oito():
    assert PASSO_GIRO == pytest.approx(8.0)


def test_gira_esquerda_direita_sinais_opostos_magnitude_oito(jogo):
    jogo.heading_graus = 90.0
    jogo.gira_esquerda()
    delta_esq = jogo.heading_graus - 90.0

    jogo.heading_graus = 90.0
    jogo.gira_direita()
    delta_dir = jogo.heading_graus - 90.0

    # Sinais opostos
    assert delta_esq == pytest.approx(-delta_dir)
    assert delta_esq > 0 > delta_dir
    # Magnitude exata de 8.0 cada
    assert abs(delta_esq) == pytest.approx(8.0)
    assert abs(delta_dir) == pytest.approx(8.0)
    # Mapeamento explicito: esquerda = +8, direita = -8
    assert delta_esq == pytest.approx(8.0)
    assert delta_dir == pytest.approx(-8.0)


def test_gira_esquerda_nao_altera_outros_estados(jogo):
    heading0 = jogo.heading_graus
    pos0 = (jogo.pos.x, jogo.pos.y, jogo.pos.z)
    jogo.gira_esquerda()
    assert jogo.yaw_olhar == 0.0
    assert jogo.pitch_olhar == 0.0
    assert jogo.modo_camera == PRIMEIRA
    assert (jogo.pos.x, jogo.pos.y, jogo.pos.z) == pos0
    assert jogo.em_movimento is False
    assert jogo.heading_graus == pytest.approx(heading0 + 8.0)


def test_gira_direita_nao_altera_outros_estados(jogo):
    heading0 = jogo.heading_graus
    pos0 = (jogo.pos.x, jogo.pos.y, jogo.pos.z)
    jogo.gira_direita()
    assert jogo.yaw_olhar == 0.0
    assert jogo.pitch_olhar == 0.0
    assert jogo.modo_camera == PRIMEIRA
    assert (jogo.pos.x, jogo.pos.y, jogo.pos.z) == pos0
    assert jogo.em_movimento is False
    assert jogo.heading_graus == pytest.approx(heading0 - 8.0)
