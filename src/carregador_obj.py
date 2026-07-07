"""carregador_obj.py -- parser puro de Wavefront .obj -> Malha triangulada.

Sem dependencia de OpenGL (stdlib apenas), para ser testavel com pytest.
Espelha o estilo puro de `mapa.py`.

Formato suportado (subconjunto do Wavefront .obj):
    v  x y z        -> vertice (coordenada)
    vn nx ny nz     -> normal de vertice
    f  ...          -> face; cada token pode ser
                         `v`, `v/vt`, `v/vt/vn` ou `v//vn`
                       (o campo `vt` de textura e ignorado)

Regras:
    - Indices `.obj` sao 1-based; convertidos para 0-based.
    - Indices negativos/relativos NAO sao suportados (fora de escopo).
    - Faces com n>3 vertices sao trianguladas por leque:
        (v0,v1,v2), (v0,v2,v3), ...
    - `normais` tem exatamente UMA normal unitaria por triangulo (flat shading):
        * se a face tem `vn`, usa a soma normalizada das normais dos vertices;
        * senao, computa a normal de face por produto vetorial das arestas.

Erros:
    - arquivo inexistente               -> FileNotFoundError
    - sem geometria (sem faces/vertices) -> ValueError
    - indice fora do intervalo          -> ValueError
"""

import math
from collections import namedtuple

Malha = namedtuple("Malha", "vertices triangulos normais")


def _normalizar(v):
    """Devolve o vetor unitario; (0,0,0) se o comprimento for nulo."""
    x, y, z = v
    n = math.sqrt(x * x + y * y + z * z)
    if n == 0.0:
        return (0.0, 0.0, 0.0)
    return (x / n, y / n, z / n)


def _normal_de_face(a, b, c):
    """Normal unitaria do triangulo (a,b,c) via produto vetorial das arestas."""
    ux, uy, uz = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
    vx, vy, vz = (c[0] - a[0], c[1] - a[1], c[2] - a[2])
    cross = (
        uy * vz - uz * vy,
        uz * vx - ux * vz,
        ux * vy - uy * vx,
    )
    return _normalizar(cross)


def _parse_token_face(token):
    """Extrai (idx_vertice_1based, idx_normal_1based|None) de um token de face.

    Aceita `v`, `v/vt`, `v/vt/vn`, `v//vn`. O campo `vt` e ignorado.
    """
    partes = token.split("/")
    vi = int(partes[0])
    ni = None
    if len(partes) >= 3 and partes[2] != "":
        ni = int(partes[2])
    return vi, ni


def carregar_obj(caminho):
    """Le um arquivo Wavefront `.obj` e devolve uma `Malha` triangulada.

    Lanca FileNotFoundError se o arquivo nao existir; ValueError se nao houver
    geometria ou se algum indice estiver fora do intervalo.
    """
    try:
        with open(caminho, "r", encoding="utf-8") as f:
            conteudo = f.read()
    except FileNotFoundError:
        raise FileNotFoundError(f"Arquivo .obj nao encontrado: {caminho}")

    vertices = []
    normais_vertice = []
    # faces: lista de listas de (idx_vertice_0based, idx_normal_0based|None)
    faces = []

    for numero, linha_bruta in enumerate(conteudo.splitlines(), start=1):
        linha = linha_bruta.strip()
        if linha == "" or linha.startswith("#"):
            continue
        tokens = linha.split()
        chave = tokens[0]

        if chave == "v":
            if len(tokens) < 4:
                raise ValueError(f"Vertice invalido na linha {numero}: {linha!r}")
            try:
                vertices.append(
                    (float(tokens[1]), float(tokens[2]), float(tokens[3]))
                )
            except ValueError:
                raise ValueError(
                    f"Vertice com valores nao numericos na linha {numero}: {linha!r}"
                )
        elif chave == "vn":
            if len(tokens) < 4:
                raise ValueError(f"Normal invalida na linha {numero}: {linha!r}")
            try:
                normais_vertice.append(
                    (float(tokens[1]), float(tokens[2]), float(tokens[3]))
                )
            except ValueError:
                raise ValueError(
                    f"Normal com valores nao numericos na linha {numero}: {linha!r}"
                )
        elif chave == "f":
            corpo = tokens[1:]
            if len(corpo) < 3:
                raise ValueError(
                    f"Face com menos de 3 vertices na linha {numero}: {linha!r}"
                )
            face = []
            for token in corpo:
                try:
                    vi, ni = _parse_token_face(token)
                except ValueError:
                    raise ValueError(
                        f"Token de face invalido na linha {numero}: {token!r}"
                    )
                face.append((vi, ni))
            faces.append(face)
        else:
            # Tokens ignorados: vt, g, o, s, l, mtllib, usemtl, etc.
            continue

    if not vertices or not faces:
        raise ValueError(
            f"Arquivo .obj sem geometria (vertices/faces): {caminho}"
        )

    n_vert = len(vertices)
    n_norm = len(normais_vertice)

    triangulos = []
    normais = []

    for face in faces:
        # Resolve indices 1-based -> 0-based, validando intervalo.
        resolvida = []
        for vi, ni in face:
            iv = vi - 1
            if iv < 0 or iv >= n_vert:
                raise ValueError(
                    f"Indice de vertice fora do intervalo: {vi} "
                    f"(ha {n_vert} vertices)"
                )
            iN = None
            if ni is not None:
                inn = ni - 1
                if inn < 0 or inn >= n_norm:
                    raise ValueError(
                        f"Indice de normal fora do intervalo: {ni} "
                        f"(ha {n_norm} normais)"
                    )
                iN = inn
            resolvida.append((iv, iN))

        # Fan-triangulation: (0, i, i+1)
        for i in range(1, len(resolvida) - 1):
            (a_v, a_n) = resolvida[0]
            (b_v, b_n) = resolvida[i]
            (c_v, c_n) = resolvida[i + 1]
            triangulos.append((a_v, b_v, c_v))

            if a_n is not None and b_n is not None and c_n is not None:
                soma = (
                    normais_vertice[a_n][0]
                    + normais_vertice[b_n][0]
                    + normais_vertice[c_n][0],
                    normais_vertice[a_n][1]
                    + normais_vertice[b_n][1]
                    + normais_vertice[c_n][1],
                    normais_vertice[a_n][2]
                    + normais_vertice[b_n][2]
                    + normais_vertice[c_n][2],
                )
                normal = _normalizar(soma)
                if normal == (0.0, 0.0, 0.0):
                    normal = _normal_de_face(
                        vertices[a_v], vertices[b_v], vertices[c_v]
                    )
            else:
                normal = _normal_de_face(
                    vertices[a_v], vertices[b_v], vertices[c_v]
                )
            normais.append(normal)

    return Malha(vertices, triangulos, normais)
