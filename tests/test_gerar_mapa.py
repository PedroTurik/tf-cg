"""Testes do mapa gerado (T4) -- ACs CITY-01/03/04.

Carrega o src/mapa_cidade.txt (gerado por gerar_mapa.py) via carregar_mapa e
verifica as garantias do "Done when": >=50 predios, maior dimensao = 1000 m,
>=1 posicao inicial em rua, >=8 capsulas em celulas de rua.
"""
import gerar_mapa
from mapa import carregar_mapa


def _carrega():
    return carregar_mapa(gerar_mapa.CAMINHO_PADRAO)


def test_arquivo_parseia():
    m = _carrega()
    assert m.n_lin == 40
    assert m.n_col == 40
    assert m.cell_size == 25


def test_pelo_menos_50_predios():
    m = _carrega()
    assert len(m.predios) >= 50


def test_maior_dimensao_1000m():
    m = _carrega()
    maior = max(m.n_lin * m.cell_size, m.n_col * m.cell_size)
    assert maior == 1000


def test_posicao_inicial_em_rua():
    m = _carrega()
    assert m.player_start is not None
    assert m.eh_rua(*m.player_start) is True


def test_pelo_menos_8_capsulas_em_rua():
    m = _carrega()
    assert len(m.capsulas) >= 8
    for lin, col in m.capsulas:
        assert m.eh_rua(lin, col) is True


def test_alturas_de_predio_no_intervalo_10_80():
    m = _carrega()
    for _, _, h in m.predios:
        assert 10 <= h <= 80


def test_geracao_determinista(tmp_path):
    a = tmp_path / "a.txt"
    b = tmp_path / "b.txt"
    gerar_mapa.gerar(str(a))
    gerar_mapa.gerar(str(b))
    assert a.read_text() == b.read_text()
