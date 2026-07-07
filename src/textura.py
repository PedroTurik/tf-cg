"""textura.py -- carregamento das texturas de rua (camada OpenGL).

Baseado em OpenGL-PY/Texture.py, CORRIGIDO para os PNGs RGBA das ruas:
    - Image.open(nome).convert("RGB")  (os PNGs sao RGBA; GL_RGB exige RGB)
    - image.getdata()                  (NAO existe get_flattened_data)

NENHUMA chamada OpenGL acontece no import deste modulo. As funcoes que
tocam o contexto GL (LoadTexture / carregar_texturas_rua / usar_textura)
so devem ser chamadas apos a criacao da janela GLUT (dentro de init()).

NOMES_TEXTURAS e um dado puro (testavel sem GL): a lista dos arquivos de
textura na ordem do enum PISOS de texturas/Texturas.h:
    CROSS, DL, DLR, DR, LR, None, UD, UDL, UDR, UL, ULR, UR
Esse indice e exatamente o retornado por Mapa.conectividade(lin, col).
"""

import os

from OpenGL.GL import (
    GL_LINEAR,
    GL_RGB,
    GL_TEXTURE_2D,
    GL_TEXTURE_MAG_FILTER,
    GL_TEXTURE_MIN_FILTER,
    GL_TEXTURE_WRAP_S,
    GL_TEXTURE_WRAP_T,
    GL_REPEAT,
    GL_UNPACK_ALIGNMENT,
    GL_UNSIGNED_BYTE,
    glBindTexture,
    glDisable,
    glEnable,
    glGenTextures,
    glPixelStorei,
    glTexImage2D,
    glTexParameteri,
)

# Ordem do enum PISOS de texturas/Texturas.h (indice == Mapa.conectividade).
NOMES_TEXTURAS = [
    "CROSS.png",
    "DL.png",
    "DLR.png",
    "DR.png",
    "LR.png",
    "None.png",
    "UD.png",
    "UDL.png",
    "UDR.png",
    "UL.png",
    "ULR.png",
    "UR.png",
]

# ids das texturas de rua, indexados pelo enum (preenchido por carregar_texturas_rua).
_ids_rua = []


def LoadTexture(nome):
    """Carrega a imagem `nome` como textura 2D e devolve seu id (int).

    Converte para RGB (os PNGs de rua sao RGBA) e usa getdata(). Requer um
    contexto OpenGL ativo (janela ja criada).
    """
    from PIL import Image
    import numpy as np

    image = Image.open(nome).convert("RGB")
    img_data = np.array(list(image.getdata()), np.uint8)

    glEnable(GL_TEXTURE_2D)
    texture = glGenTextures(1)

    glPixelStorei(GL_UNPACK_ALIGNMENT, 1)
    glBindTexture(GL_TEXTURE_2D, texture)

    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_REPEAT)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_REPEAT)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)

    glTexImage2D(
        GL_TEXTURE_2D, 0, GL_RGB, image.size[0], image.size[1], 0,
        GL_RGB, GL_UNSIGNED_BYTE, img_data,
    )
    return int(texture)


def carregar_texturas_rua(diretorio):
    """Carrega as 12 texturas de rua (na ordem do enum) do `diretorio` dado.

    Guarda os ids em _ids_rua indexados pelo enum PISOS. Requer contexto GL.
    """
    global _ids_rua
    _ids_rua = []
    for nome in NOMES_TEXTURAS:
        caminho = os.path.join(diretorio, nome)
        _ids_rua.append(LoadTexture(caminho))
    usar_textura(-1)  # desabilita texturas inicialmente
    return _ids_rua


def usar_textura(idx):
    """Habilita a textura de rua de indice `idx` (0..11). idx < 0 desabilita.

    `idx` e o valor de Mapa.conectividade. Indice fora da faixa carregada
    tambem desabilita texturas (sem crash).
    """
    if idx < 0 or idx >= len(_ids_rua):
        glDisable(GL_TEXTURE_2D)
        return
    glEnable(GL_TEXTURE_2D)
    glBindTexture(GL_TEXTURE_2D, _ids_rua[idx])
