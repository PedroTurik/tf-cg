"""CidadeVirtual.py -- aplicacao principal (camada de render + GLUT).

Trabalho II de FCG: cidade virtual dirigivel. Este modulo e a "casca" grafica
que reune a logica pura (mapa/jogo/camera) e a desenha com PyOpenGL + GLUT.

IMPORTANTE (testabilidade): TODO o bootstrap GLUT (glutInit, criacao de janela,
registro de callbacks, glutMainLoop) fica sob `if __name__ == "__main__":`.
Assim, `import CidadeVirtual` NAO abre janela nem toca o contexto GL -- o teste
de smoke import consegue importar o modulo sem display. As funcoes que exigem
contexto GL (init, display, ...) so sao chamadas pelo bootstrap.
"""

import os
import time

from OpenGL.GL import *
from OpenGL.GLU import *
from OpenGL.GLUT import *

from Ponto import Ponto
from ListaDeCoresRGB import defineCor, colors
import textura
from mapa import carregar_mapa, PREDIO
from jogo import Jogo, PRIMEIRA, TERCEIRA, CENTRO, VEICULO, direcao_heading
from camera import parametros_camera

# ---------------------------------------------------------------------------
# Estado global (preenchido em init(), que so roda no bootstrap sob __main__)
# ---------------------------------------------------------------------------
mapa = None
jogo = None

_DIR = os.path.dirname(os.path.abspath(__file__))
ARQUIVO_MAPA = os.path.join(_DIR, "mapa_cidade.txt")
DIR_TEXTURAS = os.path.join(_DIR, "texturas")

# Parametros de projecao / interacao
ANGULO_VISAO = 60.0
AspectRatio = 1.0
PASSO_GIRO = 4.0    # graus por toque de seta esq./dir.
PASSO_OLHAR = 4.0   # graus por toque de tecla de olhar

# Fracao inferior da janela reservada ao HUD 2D
AlturaViewportDeMensagens = 0.14


# **********************************************************************
# init() -- inicializa OpenGL, carrega mapa/jogo e as texturas de rua.
# So e chamada pelo bootstrap (ha contexto GL ativo neste ponto).
# **********************************************************************
def init():
    global mapa, jogo

    glClearColor(0.53, 0.81, 0.92, 1.0)  # ceu azul claro
    glClearDepth(1.0)
    glDepthFunc(GL_LESS)
    glShadeModel(GL_SMOOTH)
    glEnable(GL_DEPTH_TEST)
    glEnable(GL_NORMALIZE)
    glEnable(GL_COLOR_MATERIAL)
    glColorMaterial(GL_FRONT_AND_BACK, GL_AMBIENT_AND_DIFFUSE)
    glPolygonMode(GL_FRONT_AND_BACK, GL_FILL)

    mapa = carregar_mapa(ARQUIVO_MAPA)
    jogo = Jogo(mapa)

    # Exige contexto GL -> so aqui, nunca no import.
    textura.carregar_texturas_rua(DIR_TEXTURAS)
    textura.usar_textura(-1)


# **********************************************************************
# reshape(w, h) -- trata o redimensionamento da janela.
# **********************************************************************
def reshape(w, h):
    global AspectRatio
    if h == 0:
        h = 1
    glViewport(0, 0, w, h)
    AspectRatio = w / h
    glMatrixMode(GL_PROJECTION)
    glLoadIdentity()
    gluPerspective(ANGULO_VISAO, AspectRatio, 0.1, 3000.0)
    glMatrixMode(GL_MODELVIEW)
    glLoadIdentity()


# **********************************************************************
# display() -- esqueleto (o desenho do mundo/veiculo/HUD entra nas tasks
# seguintes desta fase).
# **********************************************************************
def display():
    glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
    glutSwapBuffers()


# **********************************************************************
# animate() -- idle callback: calcula dt real e avanca o estado do jogo.
# **********************************************************************
_old_time = time.time()


def animate():
    global _old_time
    now = time.time()
    dt = now - _old_time
    _old_time = now
    if jogo is not None:
        jogo.atualizar(dt)
    glutPostRedisplay()


# ***********************************************************************************
# Programa Principal -- bootstrap GLUT (NAO executa no import; so como script).
# ***********************************************************************************
if __name__ == "__main__":
    import sys

    glutInit(sys.argv)
    glutInitDisplayMode(GLUT_RGBA | GLUT_DEPTH | GLUT_DOUBLE)
    glutInitWindowPosition(0, 0)
    glutInitWindowSize(1000, 750)
    glutCreateWindow(b"Cidade Virtual - FCG Trabalho II")

    init()

    glutDisplayFunc(display)
    glutReshapeFunc(reshape)
    glutIdleFunc(animate)

    try:
        glutMainLoop()
    except SystemExit:
        pass
