"""Testes de olhar via mouse (LOOK-01/LOOK-02).

Derivados das ACs LOOK-01 (conversao mouse->olhar) e LOOK-02 (clamp de pitch)
e do "Done when" da T2. jogo.olhar_mouse(dx, dy) converte deslocamento do
mouse em pixels para offsets de yaw/pitch, com clamp de pitch e sem afetar o
carro.
"""
import textwrap

import pytest

from mapa import carregar_mapa
from jogo import Jogo, SENS_MOUSE, PITCH_MAX, PRIMEIRA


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


def test_constantes():
    assert SENS_MOUSE == pytest.approx(0.15)
    assert PITCH_MAX == pytest.approx(89.0)


def test_yaw_acumula_livremente(jogo):
    jogo.olhar_mouse(10.0, 0.0)
    assert jogo.yaw_olhar == pytest.approx(10.0 * SENS_MOUSE)
    jogo.olhar_mouse(20.0, 0.0)
    assert jogo.yaw_olhar == pytest.approx(30.0 * SENS_MOUSE)
    # yaw nao tem clamp: acumula muito alem de 360
    for _ in range(1000):
        jogo.olhar_mouse(100.0, 0.0)
    assert jogo.yaw_olhar > 360.0


def test_pitch_up_com_dy_negativo(jogo):
    # mouse para cima (dy negativo) => olhar para cima (pitch aumenta)
    jogo.olhar_mouse(0.0, -10.0)
    assert jogo.pitch_olhar == pytest.approx(10.0 * SENS_MOUSE)
    assert jogo.pitch_olhar > 0.0


def test_pitch_down_com_dy_positivo(jogo):
    jogo.olhar_mouse(0.0, 10.0)
    assert jogo.pitch_olhar == pytest.approx(-10.0 * SENS_MOUSE)
    assert jogo.pitch_olhar < 0.0


def test_pitch_satura_no_limite_superior(jogo):
    # empurra muito para cima
    for _ in range(1000):
        jogo.olhar_mouse(0.0, -100.0)
    assert jogo.pitch_olhar == pytest.approx(PITCH_MAX)
    # continua empurrando: nao ultrapassa
    jogo.olhar_mouse(0.0, -100.0)
    assert jogo.pitch_olhar == pytest.approx(PITCH_MAX)


def test_pitch_satura_no_limite_inferior(jogo):
    for _ in range(1000):
        jogo.olhar_mouse(0.0, 100.0)
    assert jogo.pitch_olhar == pytest.approx(-PITCH_MAX)
    jogo.olhar_mouse(0.0, 100.0)
    assert jogo.pitch_olhar == pytest.approx(-PITCH_MAX)


def test_olhar_mouse_zero_zero_no_op(jogo):
    jogo.olhar_mouse(37.0, -21.0)
    yaw0 = jogo.yaw_olhar
    pitch0 = jogo.pitch_olhar
    jogo.olhar_mouse(0, 0)
    assert jogo.yaw_olhar == pytest.approx(yaw0)
    assert jogo.pitch_olhar == pytest.approx(pitch0)


def test_nao_afeta_carro(jogo):
    heading0 = jogo.heading_graus
    pos0 = (jogo.pos.x, jogo.pos.y, jogo.pos.z)
    mov0 = jogo.em_movimento
    jogo.olhar_mouse(50.0, -50.0)
    jogo.olhar_mouse(-30.0, 80.0)
    assert jogo.heading_graus == pytest.approx(heading0)
    assert (jogo.pos.x, jogo.pos.y, jogo.pos.z) == pos0
    assert jogo.em_movimento is mov0
    assert jogo.modo_camera == PRIMEIRA
