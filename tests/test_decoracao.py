"""Testes da regra determinística de povoamento (T6, MODEL-04).

Derivados do "Done when" da T6:
- determinismo (mesmo mapa e mapa idêntico recém-construído -> lista igual)
- nenhuma colocação sobre a rua dirigível
- exatamente um monumento, na célula não-rua mais central
- todos os modelos no conjunto permitido
- plano não-vazio para o mapa real do projeto
"""
import os
import textwrap

import pytest

from mapa import carregar_mapa
from decoracao import plano_decoracao, celula_central_nao_rua

# Fixture com quadras (0), ruas (1/2/3) e prédios (>=10), garantindo que a
# regra produza árvore/banco/poste além do monumento. Mesma construção do
# test_mapa (carregar_mapa a partir de arquivo).
FIXTURE = textwrap.dedent(
    """\
    5 5 25
    0 1 0 1 0
    1 1 2 1 1
    0 1 0 1 0
    1 1 3 1 1
    0 1 0 1 0
    """
)

MODELOS_PERMITIDOS = {"arvore", "poste", "banco", "monumento"}

# Caminho do mapa real do projeto (src/mapa_cidade.txt).
_MAPA_REAL = os.path.join(
    os.path.dirname(__file__), "..", "src", "mapa_cidade.txt"
)


@pytest.fixture
def mapa_deco(tmp_path):
    caminho = tmp_path / "mapa_deco.txt"
    caminho.write_text(FIXTURE)
    return carregar_mapa(str(caminho))


def _central_bruteforce(mapa):
    """Célula não-rua mais central por busca exaustiva (definição de referência)."""
    cy = (mapa.n_lin - 1) / 2.0
    cx = (mapa.n_col - 1) / 2.0
    melhor = None
    melhor_chave = None
    for lin in range(mapa.n_lin):
        for col in range(mapa.n_col):
            if mapa.eh_rua(lin, col):
                continue
            chave = ((lin - cy) ** 2 + (col - cx) ** 2, lin, col)
            if melhor_chave is None or chave < melhor_chave:
                melhor_chave = chave
                melhor = (lin, col)
    return melhor


def test_determinismo_mesma_instancia(mapa_deco):
    assert plano_decoracao(mapa_deco) == plano_decoracao(mapa_deco)


def test_determinismo_mapa_identico(tmp_path):
    p1 = tmp_path / "a.txt"
    p2 = tmp_path / "b.txt"
    p1.write_text(FIXTURE)
    p2.write_text(FIXTURE)
    assert plano_decoracao(carregar_mapa(str(p1))) == plano_decoracao(
        carregar_mapa(str(p2))
    )


def test_nunca_sobre_a_rua(mapa_deco):
    plano = plano_decoracao(mapa_deco)
    assert plano, "plano nao deveria ser vazio para a fixture"
    for c in plano:
        lin, col = mapa_deco.world_to_cell(c.x, c.z)
        assert mapa_deco.eh_rua(lin, col) is False, (
            f"colocacao {c.modelo} caiu em rua ({lin},{col})"
        )


def test_exatamente_um_monumento_e_central(mapa_deco):
    plano = plano_decoracao(mapa_deco)
    monumentos = [c for c in plano if c.modelo == "monumento"]
    assert len(monumentos) == 1
    central = _central_bruteforce(mapa_deco)
    # a funcao publica concorda com a referencia por forca bruta
    assert celula_central_nao_rua(mapa_deco) == central
    assert (mapa_deco.world_to_cell(monumentos[0].x, monumentos[0].z)) == central
    esperado_x, esperado_z = mapa_deco.cell_to_world_center(*central)
    assert (monumentos[0].x, monumentos[0].z) == (esperado_x, esperado_z)


def test_todos_modelos_no_conjunto_permitido(mapa_deco):
    for c in plano_decoracao(mapa_deco):
        assert c.modelo in MODELOS_PERMITIDOS


def test_campos_da_colocacao(mapa_deco):
    for c in plano_decoracao(mapa_deco):
        assert isinstance(c.x, float) and isinstance(c.z, float)
        assert isinstance(c.escala, float) and c.escala > 0
        assert isinstance(c.rot_graus, float)
        assert isinstance(c.cor_idx, int) and c.cor_idx >= 0


def test_plano_nao_vazio_mapa_real():
    mapa = carregar_mapa(_MAPA_REAL)
    plano = plano_decoracao(mapa)
    assert len(plano) >= 1
    monumentos = [c for c in plano if c.modelo == "monumento"]
    assert len(monumentos) == 1
    for c in plano:
        lin, col = mapa.world_to_cell(c.x, c.z)
        assert mapa.eh_rua(lin, col) is False
        assert c.modelo in MODELOS_PERMITIDOS
