"""Testes de giro, troca de camera, olhar e alvo da 3a pessoa (T8).

Derivados das ACs VEHI-02 (giro), CAM-02 (3a pessoa + alvo) e CAM-03 (olhar
sem alterar a direcao) e do "Done when" da T8.
"""
import textwrap

import pytest

from mapa import carregar_mapa
from jogo import Jogo, PRIMEIRA, TERCEIRA, CENTRO, VEICULO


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
