"""Testes de combustivel e capsulas (T7).

Derivados das ACs FUEL-01 (consumo proporcional), FUEL-02 (capsula reabastece
e some), FUEL-03 (zero impede mover) e do edge case de capsulas adjacentes, e
do "Done when" da T7. CONSUMO=1.0 por metro; TANQUE_MAX=1000.0; VEL=100.
"""
import textwrap

import pytest

from mapa import carregar_mapa
from jogo import Jogo, VEL, CONSUMO, TANQUE_MAX


def _jogo(tmp_path, texto, nome="m.txt"):
    caminho = tmp_path / nome
    caminho.write_text(textwrap.dedent(texto))
    return Jogo(carregar_mapa(str(caminho)))


TODO_RUA = """\
    3 3 25
    1 1 1
    1 2 1
    1 1 1
    """


def test_consumo_proporcional_a_distancia(tmp_path):
    jogo = _jogo(tmp_path, TODO_RUA)
    jogo.heading_graus = 90.0
    jogo.em_movimento = True
    jogo.combustivel = 1000.0
    jogo.atualizar(0.1)                    # dist=10 => consome CONSUMO*10 = 10
    assert jogo.combustivel == pytest.approx(1000.0 - CONSUMO * VEL * 0.1)
    assert jogo.combustivel == pytest.approx(990.0)


def test_consumo_escala_com_o_dt(tmp_path):
    # Metade do dt consome metade do combustivel (proporcionalidade).
    j1 = _jogo(tmp_path, TODO_RUA, "a.txt")
    j2 = _jogo(tmp_path, TODO_RUA, "b.txt")
    for j in (j1, j2):
        j.heading_graus = 90.0
        j.em_movimento = True
        j.combustivel = 1000.0
    j1.atualizar(0.1)   # consome 10
    j2.atualizar(0.05)  # consome 5
    consumo1 = 1000.0 - j1.combustivel
    consumo2 = 1000.0 - j2.combustivel
    assert consumo1 == pytest.approx(10.0)
    assert consumo2 == pytest.approx(5.0)
    assert consumo1 == pytest.approx(2 * consumo2)


def test_combustivel_zero_impede_avanco(tmp_path):
    jogo = _jogo(tmp_path, TODO_RUA)
    jogo.heading_graus = 90.0
    jogo.em_movimento = True
    jogo.combustivel = 0.0
    x0, z0 = jogo.pos.x, jogo.pos.z
    jogo.atualizar(0.1)
    assert (jogo.pos.x, jogo.pos.z) == (x0, z0)  # nao deslocou
    assert jogo.combustivel == 0.0


def test_depleta_a_zero_e_bloqueia_proximo_passo(tmp_path):
    jogo = _jogo(tmp_path, TODO_RUA)
    jogo.heading_graus = 90.0
    jogo.em_movimento = True
    jogo.combustivel = 10.0                # exatamente 1 passo de 10 m
    jogo.atualizar(0.1)                    # move e zera o combustivel
    assert jogo.combustivel == 0.0
    x_apos = jogo.pos.x
    jogo.em_movimento = True               # tenta seguir
    jogo.atualizar(0.1)                    # bloqueado por falta de combustivel
    assert jogo.pos.x == x_apos            # nao avancou de novo


def test_capsula_reabastece_e_some(tmp_path):
    # col0=start, col1=capsula, col2=rua
    jogo = _jogo(
        tmp_path,
        """\
        1 3 25
        2 3 1
        """,
    )
    jogo.heading_graus = 90.0
    jogo.pos.x = 12.5                       # centro col0
    jogo.combustivel = 500.0
    jogo.em_movimento = True
    assert (0, 1) in jogo.capsulas
    jogo.atualizar(0.25)                   # dist=25 => entra em col1 (capsula)
    assert jogo.combustivel == TANQUE_MAX  # reabasteceu (tanque cheio)
    assert (0, 1) not in jogo.capsulas     # capsula removida


def test_capsulas_adjacentes_so_a_pisada_some(tmp_path):
    # col1 e col2 sao capsulas adjacentes; pisar na col1 remove so a col1.
    jogo = _jogo(
        tmp_path,
        """\
        1 4 25
        2 3 3 1
        """,
    )
    jogo.heading_graus = 90.0
    jogo.pos.x = 12.5                       # col0
    jogo.em_movimento = True
    jogo.atualizar(0.25)                   # entra em col1
    assert (0, 1) not in jogo.capsulas     # pisada removida
    assert (0, 2) in jogo.capsulas         # adjacente preservada


def test_coleta_nao_muta_capsulas_do_mapa(tmp_path):
    jogo = _jogo(
        tmp_path,
        """\
        1 3 25
        2 3 1
        """,
    )
    jogo.heading_graus = 90.0
    jogo.pos.x = 12.5
    jogo.em_movimento = True
    jogo.atualizar(0.25)                   # coleta (0,1) no estado do jogo
    assert (0, 1) not in jogo.capsulas
    assert (0, 1) in jogo.mapa.capsulas    # mapa global permanece intacto
