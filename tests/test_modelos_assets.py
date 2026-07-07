"""Testes dos assets .obj (src/modelos/) -- Requisito MODEL-02.

Cada asset committed deve carregar em uma `Malha` nao-vazia. O caminho e
resolvido relativo a este arquivo de teste (espelha o padrao `DIR_*` da casca,
que e relativo a `__file__`).
"""

import os

import pytest

from carregador_obj import carregar_obj

_DIR_MODELOS = os.path.join(
    os.path.dirname(__file__), "..", "src", "modelos"
)

MODELOS = [
    "predio",
    "carro",
    "arvore",
    "poste",
    "banco",
    "monumento",
]


@pytest.mark.parametrize("nome", MODELOS)
def test_asset_carrega_malha_nao_vazia(nome):
    caminho = os.path.join(_DIR_MODELOS, nome + ".obj")
    malha = carregar_obj(caminho)
    assert len(malha.vertices) > 0
    assert len(malha.triangulos) > 0
    # invariante do loader: uma normal por triangulo
    assert len(malha.normais) == len(malha.triangulos)
