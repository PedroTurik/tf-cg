"""Testes de textura.py -- apenas a parte pura (NOMES_TEXTURAS e enum).

Nao exercita nenhuma chamada OpenGL (nao ha contexto GL nos testes).
"""

import os

import textura

# Ordem esperada do enum PISOS de texturas/Texturas.h.
ORDEM_ENUM = [
    "CROSS.png", "DL.png", "DLR.png", "DR.png", "LR.png", "None.png",
    "UD.png", "UDL.png", "UDR.png", "UL.png", "ULR.png", "UR.png",
]

_DIR_TEXTURAS = os.path.join(
    os.path.dirname(__file__), "..", "src", "texturas"
)


def test_nomes_texturas_ordem_do_enum():
    """NOMES_TEXTURAS tem 12 nomes na ordem exata do enum PISOS."""
    assert textura.NOMES_TEXTURAS == ORDEM_ENUM
    assert len(textura.NOMES_TEXTURAS) == 12


def test_arquivos_de_textura_existem():
    """Cada nome de NOMES_TEXTURAS corresponde a um arquivo em src/texturas/."""
    for nome in textura.NOMES_TEXTURAS:
        caminho = os.path.join(_DIR_TEXTURAS, nome)
        assert os.path.isfile(caminho), f"textura ausente: {caminho}"


def test_import_nao_chama_gl():
    """Importar o modulo nao deve exigir contexto GL (ids ainda vazios)."""
    assert textura._ids_rua == []
