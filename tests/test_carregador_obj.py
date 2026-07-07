"""Testes do parser Wavefront .obj (carregador_obj) -- Requisito MODEL-01.

Fixtures escritas via `tmp_path` para nao commitar arquivos avulsos.
"""

import math

import pytest

from carregador_obj import Malha, carregar_obj


def _escrever(tmp_path, nome, conteudo):
    p = tmp_path / nome
    p.write_text(conteudo, encoding="utf-8")
    return str(p)


def _comprimento(v):
    return math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2])


def test_triangulo_simples(tmp_path):
    conteudo = (
        "v 0 0 0\n"
        "v 1 0 0\n"
        "v 0 1 0\n"
        "f 1 2 3\n"
    )
    malha = carregar_obj(_escrever(tmp_path, "tri.obj", conteudo))

    assert isinstance(malha, Malha)
    assert malha.vertices == [(0.0, 0.0, 0.0), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0)]
    # indices convertidos 1-based -> 0-based
    assert malha.triangulos == [(0, 1, 2)]
    # uma normal unitaria por triangulo
    assert len(malha.normais) == 1
    assert _comprimento(malha.normais[0]) == pytest.approx(1.0)


def test_quad_vira_dois_triangulos_por_leque(tmp_path):
    conteudo = (
        "v 0 0 0\n"
        "v 1 0 0\n"
        "v 1 1 0\n"
        "v 0 1 0\n"
        "f 1 2 3 4\n"
    )
    malha = carregar_obj(_escrever(tmp_path, "quad.obj", conteudo))

    # leque: (v0,v1,v2),(v0,v2,v3)
    assert malha.triangulos == [(0, 1, 2), (0, 2, 3)]
    assert len(malha.normais) == 2
    for n in malha.normais:
        assert _comprimento(n) == pytest.approx(1.0)


def test_sem_vn_normal_computada_por_cross_product(tmp_path):
    # Triangulo no plano XY, orientado CCW -> normal deve ser +Z.
    conteudo = (
        "v 0 0 0\n"
        "v 1 0 0\n"
        "v 0 1 0\n"
        "f 1 2 3\n"
    )
    malha = carregar_obj(_escrever(tmp_path, "noN.obj", conteudo))

    normal = malha.normais[0]
    assert _comprimento(normal) == pytest.approx(1.0)
    # orientacao conhecida: (1,0,0) x (0,1,0) = (0,0,1)
    assert normal == pytest.approx((0.0, 0.0, 1.0))


def test_sintaxe_v_vt_vn_e_v_barrabarra_vn(tmp_path):
    # vn aponta para +X (diferente da normal geometrica +Z) para provar
    # que o `vn` da face e usado e o `vt` e ignorado.
    conteudo = (
        "v 0 0 0\n"
        "v 1 0 0\n"
        "v 0 1 0\n"
        "vn 1 0 0\n"
        "vt 0 0\n"
        "f 1/1/1 2/1/1 3//1\n"
    )
    malha = carregar_obj(_escrever(tmp_path, "vtvn.obj", conteudo))

    assert malha.triangulos == [(0, 1, 2)]
    normal = malha.normais[0]
    assert _comprimento(normal) == pytest.approx(1.0)
    # usa o vn (+X), nao a normal geometrica (+Z)
    assert normal == pytest.approx((1.0, 0.0, 0.0))


def test_tokens_desconhecidos_e_comentarios_ignorados(tmp_path):
    conteudo = (
        "# comentario inicial\n"
        "mtllib cidade.mtl\n"
        "o objeto1\n"
        "g grupo1\n"
        "usemtl material1\n"
        "s 1\n"
        "\n"
        "v 0 0 0\n"
        "vt 0.5 0.5\n"
        "v 1 0 0\n"
        "v 0 1 0\n"
        "l 1 2\n"
        "f 1 2 3\n"
    )
    malha = carregar_obj(_escrever(tmp_path, "ruido.obj", conteudo))

    assert len(malha.vertices) == 3
    assert malha.triangulos == [(0, 1, 2)]


def test_arquivo_inexistente_lanca_filenotfound(tmp_path):
    caminho = str(tmp_path / "nao_existe.obj")
    with pytest.raises(FileNotFoundError):
        carregar_obj(caminho)


def test_sem_geometria_lanca_valueerror(tmp_path):
    conteudo = "# apenas comentarios\ng grupo\nusemtl mat\n"
    caminho = _escrever(tmp_path, "vazio.obj", conteudo)
    with pytest.raises(ValueError):
        carregar_obj(caminho)


def test_indice_fora_do_intervalo_lanca_valueerror(tmp_path):
    conteudo = (
        "v 0 0 0\n"
        "v 1 0 0\n"
        "v 0 1 0\n"
        "f 1 2 5\n"  # 5 nao existe (so ha 3 vertices)
    )
    caminho = _escrever(tmp_path, "oob.obj", conteudo)
    with pytest.raises(ValueError):
        carregar_obj(caminho)
