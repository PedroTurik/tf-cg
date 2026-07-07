"""Testes de conectividade de rua (T3) -- AC CITY-02.

conectividade(lin,col) devolve o indice da textura conforme a ordem do enum
de texturas/Texturas.h:
  CROSS=0, DL=1, DLR=2, DR=3, LR=4, None=5, UD=6, UDL=7, UDR=8, UL=9, ULR=10, UR=11
As letras indicam quais dos 4 vizinhos SAO rua (U=lin-1, D=lin+1, L=col-1, R=col+1).
Um teste por padrao de conectividade.
"""
from mapa import carregar_mapa


def _mapa_com_vizinhos(tmp_path, dirs):
    """Constroi um mapa 3x3 com a celula central (1,1) rua e os vizinhos
    indicados em `dirs` (subconjunto de {'U','D','L','R'}) tambem rua.
    Cantos sempre quadra (0). Retorna o Mapa carregado.
    """
    u = 1 if "U" in dirs else 0
    d = 1 if "D" in dirs else 0
    left = 1 if "L" in dirs else 0
    right = 1 if "R" in dirs else 0
    conteudo = (
        "3 3 25\n"
        f"0 {u} 0\n"
        f"{left} 1 {right}\n"
        f"0 {d} 0\n"
    )
    caminho = tmp_path / "conmap.txt"
    caminho.write_text(conteudo)
    return carregar_mapa(str(caminho))


def _idx(tmp_path, dirs):
    return _mapa_com_vizinhos(tmp_path, dirs).conectividade(1, 1)


def test_cross_quatro_vias(tmp_path):
    assert _idx(tmp_path, "UDLR") == 0


def test_dl(tmp_path):
    assert _idx(tmp_path, "DL") == 1


def test_dlr(tmp_path):
    assert _idx(tmp_path, "DLR") == 2


def test_dr(tmp_path):
    assert _idx(tmp_path, "DR") == 3


def test_lr_reta_horizontal(tmp_path):
    assert _idx(tmp_path, "LR") == 4


def test_none_isolada(tmp_path):
    assert _idx(tmp_path, "") == 5


def test_ud_reta_vertical(tmp_path):
    assert _idx(tmp_path, "UD") == 6


def test_udl(tmp_path):
    assert _idx(tmp_path, "UDL") == 7


def test_udr(tmp_path):
    assert _idx(tmp_path, "UDR") == 8


def test_ul(tmp_path):
    assert _idx(tmp_path, "UL") == 9


def test_ulr(tmp_path):
    assert _idx(tmp_path, "ULR") == 10


def test_ur(tmp_path):
    assert _idx(tmp_path, "UR") == 11


def test_dead_end_vertical_vira_ud(tmp_path):
    # so um vizinho vertical -> sem textura dedicada, usa reta vertical UD(6)
    assert _idx(tmp_path, "U") == 6
    assert _idx(tmp_path, "D") == 6


def test_dead_end_horizontal_vira_lr(tmp_path):
    # so um vizinho horizontal -> usa reta horizontal LR(4)
    assert _idx(tmp_path, "L") == 4
    assert _idx(tmp_path, "R") == 4
