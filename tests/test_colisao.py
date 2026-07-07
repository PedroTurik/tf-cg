"""Testes de colisao e limites do veiculo (T6).

Derivados da AC VEHI-03 (preso as ruas / colisao / limites) e dos edge cases
da spec (borda do mapa, beco sem saida) e do "Done when" da T6:
- para ao encontrar quadra/predio a frente
- para na borda sem sair do mapa (posicao permanece dentro)
- segue em rua livre
- beco (sem direcao valida a frente) permanece parado

Fixtures pequenos e deterministicos. Convencao: heading 90 => +X (col+1),
world x da coluna col-centro = (col+0.5)*25.
"""
import textwrap

import pytest

from mapa import carregar_mapa
from jogo import Jogo


def _jogo(tmp_path, texto, nome="m.txt"):
    caminho = tmp_path / nome
    caminho.write_text(textwrap.dedent(texto))
    return Jogo(carregar_mapa(str(caminho)))


def test_para_ao_encontrar_predio_a_frente(tmp_path):
    # row1: start(1,0) rua, col1 rua, col2 rua, col3 predio(10), col4 quadra
    jogo = _jogo(
        tmp_path,
        """\
        3 5 25
        0 0 0 0 0
        2 1 1 10 0
        0 0 0 0 0
        """,
    )
    jogo.heading_graus = 90.0            # +X, rumo ao predio em col3
    jogo.pos.x = 62.5                    # centro da col2 (rua)
    jogo.em_movimento = True
    jogo.atualizar(0.25)                 # dist=25 => alvo x=87.5 (col3 = predio)
    assert jogo.em_movimento is False    # colidiu com final de rua
    assert jogo.pos.x == 62.5            # NAO avancou; nao ultrapassa o limite


def test_segue_em_rua_livre(tmp_path):
    jogo = _jogo(
        tmp_path,
        """\
        3 5 25
        0 0 0 0 0
        2 1 1 10 0
        0 0 0 0 0
        """,
    )
    jogo.heading_graus = 90.0
    jogo.pos.x = 12.5                     # centro da col0
    jogo.em_movimento = True
    jogo.atualizar(0.25)                  # dist=25 => alvo x=37.5 (col1 = rua)
    assert jogo.em_movimento is True      # segue
    assert jogo.pos.x == pytest.approx(37.5)


def test_para_na_borda_sem_sair_do_mapa(tmp_path):
    # 1x2 todo rua; da col1 (borda direita) apontando +X sai do mapa.
    jogo = _jogo(
        tmp_path,
        """\
        1 2 25
        2 1
        """,
    )
    mapa = jogo.mapa
    jogo.heading_graus = 90.0
    jogo.pos.x = 37.5                      # centro da col1 (ultima coluna)
    jogo.em_movimento = True
    jogo.atualizar(0.25)                  # alvo x=62.5 => col2 (fora dos limites)
    assert jogo.em_movimento is False
    assert jogo.pos.x == 37.5             # permaneceu dentro
    lin, col = mapa.world_to_cell(jogo.pos.x, jogo.pos.z)
    assert 0 <= lin < mapa.n_lin and 0 <= col < mapa.n_col  # dentro do mapa


def test_veiculo_nunca_ocupa_celula_nao_rua(tmp_path):
    # Apos colidir, a celula atual do veiculo deve continuar sendo rua.
    jogo = _jogo(
        tmp_path,
        """\
        3 5 25
        0 0 0 0 0
        2 1 1 10 0
        0 0 0 0 0
        """,
    )
    jogo.heading_graus = 90.0
    jogo.pos.x = 62.5
    jogo.em_movimento = True
    jogo.atualizar(0.25)                  # tentaria entrar no predio
    lin, col = jogo.mapa.world_to_cell(jogo.pos.x, jogo.pos.z)
    assert jogo.mapa.eh_rua(lin, col) is True


def test_beco_sem_direcao_valida_permanece_parado(tmp_path):
    # Celula de rua isolada (1,1) cercada de quadras; heading aponta para quadra.
    jogo = _jogo(
        tmp_path,
        """\
        3 3 25
        0 0 0
        0 2 0
        0 0 0
        """,
    )
    jogo.heading_graus = 90.0
    jogo.em_movimento = True
    x0, z0 = jogo.pos.x, jogo.pos.z       # (37.5, 37.5)
    jogo.atualizar(0.25)                  # alvo x=62.5 => col2 = quadra
    assert jogo.em_movimento is False
    assert (jogo.pos.x, jogo.pos.z) == (x0, z0)  # permanece parado
