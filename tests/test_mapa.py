"""Testes de parsing e tipos do mapa (T2).

Derivados das ACs CITY-01/03/04 e do "Done when" da T2:
- parse de dims + matriz + cell_size; erro claro se ausente/malformado
- tipo / altura_predio / eh_rua / player_start / capsulas / predios corretos
- world_to_cell / cell_to_world_center inversos consistentes
"""
import textwrap

import pytest

import mapa as mapa_mod
from mapa import carregar_mapa, QUADRA, RUA, PREDIO


# Mapa fixture 4x5, cell_size 25:
#   row0: 0  1  0  3  0
#   row1: 10 2  20 1  30
#   row2: 0  1  0  1  0
#   row3: 40 1  3  1  50
FIXTURE = textwrap.dedent(
    """\
    4 5 25
    0 1 0 3 0
    10 2 20 1 30
    0 1 0 1 0
    40 1 3 1 50
    """
)


@pytest.fixture
def mapa_pequeno(tmp_path):
    caminho = tmp_path / "mapa_fixture.txt"
    caminho.write_text(FIXTURE)
    return carregar_mapa(str(caminho))


def test_dimensoes_e_cell_size(mapa_pequeno):
    assert mapa_pequeno.n_lin == 4
    assert mapa_pequeno.n_col == 5
    assert mapa_pequeno.cell_size == 25


def test_tipo_quadra_rua_predio(mapa_pequeno):
    assert mapa_pequeno.tipo(0, 0) == QUADRA   # codigo 0
    assert mapa_pequeno.tipo(0, 1) == RUA      # codigo 1
    assert mapa_pequeno.tipo(1, 0) == PREDIO   # codigo 10


def test_tipo_start_e_capsula_sao_rua(mapa_pequeno):
    assert mapa_pequeno.tipo(1, 1) == RUA      # codigo 2 (start)
    assert mapa_pequeno.tipo(0, 3) == RUA      # codigo 3 (capsula)


def test_altura_predio(mapa_pequeno):
    assert mapa_pequeno.altura_predio(1, 0) == 10
    assert mapa_pequeno.altura_predio(1, 2) == 20
    assert mapa_pequeno.altura_predio(3, 4) == 50


def test_altura_predio_em_nao_predio_erra(mapa_pequeno):
    with pytest.raises(ValueError):
        mapa_pequeno.altura_predio(0, 1)  # rua, nao predio


def test_eh_rua(mapa_pequeno):
    assert mapa_pequeno.eh_rua(0, 1) is True   # rua
    assert mapa_pequeno.eh_rua(1, 1) is True   # start
    assert mapa_pequeno.eh_rua(0, 3) is True   # capsula
    assert mapa_pequeno.eh_rua(0, 0) is False  # quadra
    assert mapa_pequeno.eh_rua(1, 0) is False  # predio


def test_eh_rua_fora_dos_limites(mapa_pequeno):
    assert mapa_pequeno.eh_rua(-1, 0) is False
    assert mapa_pequeno.eh_rua(0, 5) is False
    assert mapa_pequeno.eh_rua(4, 0) is False


def test_player_start(mapa_pequeno):
    assert mapa_pequeno.player_start == (1, 1)


def test_capsulas(mapa_pequeno):
    assert mapa_pequeno.capsulas == {(0, 3), (3, 2)}


def test_predios(mapa_pequeno):
    assert set(mapa_pequeno.predios) == {
        (1, 0, 10),
        (1, 2, 20),
        (1, 4, 30),
        (3, 0, 40),
        (3, 4, 50),
    }
    assert len(mapa_pequeno.predios) == 5


def test_cell_to_world_center(mapa_pequeno):
    # centro da celula (lin,col) = ((col+0.5)*cs, (lin+0.5)*cs)
    assert mapa_pequeno.cell_to_world_center(1, 1) == (37.5, 37.5)
    assert mapa_pequeno.cell_to_world_center(0, 0) == (12.5, 12.5)


def test_world_to_cell_inverso(mapa_pequeno):
    for lin in range(mapa_pequeno.n_lin):
        for col in range(mapa_pequeno.n_col):
            x, z = mapa_pequeno.cell_to_world_center(lin, col)
            assert mapa_pequeno.world_to_cell(x, z) == (lin, col)


def test_arquivo_ausente_erra():
    with pytest.raises(FileNotFoundError):
        carregar_mapa("/caminho/que/nao/existe_123.txt")


def test_codigo_invalido_erra(tmp_path):
    ruim = tmp_path / "ruim.txt"
    ruim.write_text("2 2 25\n0 5\n1 1\n")  # 5 nao e codigo valido
    with pytest.raises(ValueError):
        carregar_mapa(str(ruim))


def test_matriz_com_linhas_faltando_erra(tmp_path):
    ruim = tmp_path / "curto.txt"
    ruim.write_text("3 2 25\n0 1\n1 1\n")  # so 2 linhas para n_lin=3
    with pytest.raises(ValueError):
        carregar_mapa(str(ruim))


def test_header_malformado_erra(tmp_path):
    ruim = tmp_path / "header.txt"
    ruim.write_text("nao numeros aqui\n0 1\n")
    with pytest.raises(ValueError):
        carregar_mapa(str(ruim))
