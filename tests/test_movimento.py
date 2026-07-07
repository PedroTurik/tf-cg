"""Testes de estado, movimento, velocidade e suavidade (T5).

Derivados das ACs VEHI-01 (start/stop + 100 m/s) e VEHI-04 (movimento suave)
e do "Done when" da T5:
- espaco alterna em_movimento; velocidade = 100 m/s (deslocamento = 100*dt)
- movimento continuo (posicao fracionaria, sem snap de celula)

Fixture: mapa 3x3 todo-rua (nunca colide), para isolar o movimento puro.
"""
import textwrap

import pytest

from mapa import carregar_mapa
from jogo import Jogo, VEL


# 3x3, cell_size 25, todas as celulas sao rua; start no centro (1,1).
FIXTURE_TODO_RUA = textwrap.dedent(
    """\
    3 3 25
    1 1 1
    1 2 1
    1 1 1
    """
)


@pytest.fixture
def jogo(tmp_path):
    caminho = tmp_path / "todo_rua.txt"
    caminho.write_text(FIXTURE_TODO_RUA)
    return Jogo(carregar_mapa(str(caminho)))


def test_estado_inicial(jogo):
    # Posicao no centro-mundo do player_start (1,1) => ((1+.5)*25, (1+.5)*25)
    assert (jogo.pos.x, jogo.pos.z) == (37.5, 37.5)
    assert jogo.pos.y == 0.0
    assert jogo.em_movimento is False


def test_alterna_movimento(jogo):
    assert jogo.em_movimento is False
    jogo.alterna_movimento()
    assert jogo.em_movimento is True
    jogo.alterna_movimento()
    assert jogo.em_movimento is False


def test_deslocamento_igual_vel_vezes_dt(jogo):
    # heading 90 => direcao +X; dt=0.1 => deslocamento exatamente VEL*0.1 = 10 m
    jogo.heading_graus = 90.0
    jogo.em_movimento = True
    x0 = jogo.pos.x
    jogo.atualizar(0.1)
    assert jogo.pos.x == pytest.approx(x0 + VEL * 0.1)  # +10.0
    assert jogo.pos.x == pytest.approx(x0 + 10.0)
    assert jogo.pos.z == pytest.approx(37.5)            # sem deslocamento em Z


def test_heading_zero_desloca_em_z(jogo):
    # heading 0 => direcao +Z; move em Z, nao em X
    jogo.heading_graus = 0.0
    jogo.em_movimento = True
    jogo.atualizar(0.1)
    assert jogo.pos.z == pytest.approx(37.5 + 10.0)
    assert jogo.pos.x == pytest.approx(37.5)


def test_parado_nao_move(jogo):
    jogo.heading_graus = 90.0
    assert jogo.em_movimento is False
    jogo.atualizar(0.1)
    assert (jogo.pos.x, jogo.pos.z) == (37.5, 37.5)


def test_movimento_continuo_sem_snap(jogo):
    # Dois passos pequenos somam a distancia proporcional e a posicao e
    # fracionaria (nao "salta" para o centro de uma celula).
    jogo.heading_graus = 90.0
    jogo.em_movimento = True
    jogo.atualizar(0.05)   # +5 m
    assert jogo.pos.x == pytest.approx(37.5 + 5.0)  # 42.5: fracionario, sem snap
    jogo.atualizar(0.05)   # +5 m
    assert jogo.pos.x == pytest.approx(37.5 + 10.0)  # soma proporcional = 47.5
