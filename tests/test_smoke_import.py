"""Smoke test do modulo principal (SYS-01 parcial).

Garante que `import CidadeVirtual` NAO abre janela GLUT nem toca o contexto
GL (todo o bootstrap fica sob `if __name__ == "__main__":`). Importar deve
apenas definir funcoes/globais, com o estado de jogo/mapa ainda nao inicializado.
"""


def test_import_nao_abre_janela():
    """Importar o modulo principal nao deve erro nem abrir janela."""
    import CidadeVirtual  # noqa: F401

    # init() so roda no bootstrap; sem ele, mapa/jogo ainda sao None.
    assert CidadeVirtual.mapa is None
    assert CidadeVirtual.jogo is None


def test_callbacks_definidos():
    """As funcoes-callback existem e sao chamaveis apos o import."""
    import CidadeVirtual

    for nome in ("init", "reshape", "display", "animate"):
        assert callable(getattr(CidadeVirtual, nome))
