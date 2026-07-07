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

# Em sistemas Wayland, o PyOpenGL escolhe por padrao a plataforma EGL, mas o
# freeglut cria um contexto GLX (via XWayland). Esse descasamento faz o
# glutDisplayFunc falhar com "Attempt to retrieve context when no valid context".
# Forcar a plataforma GLX resolve em X/XWayland; permanece sobrescrivivel por env.
os.environ.setdefault("PYOPENGL_PLATFORM", "glx")

from OpenGL.GL import *
from OpenGL.GLU import *
from OpenGL.GLUT import *

from Ponto import Ponto
from ListaDeCoresRGB import defineCor, colors, Red, Yellow, Black, White, Green
import textura
from mapa import carregar_mapa, PREDIO
from jogo import (
    Jogo, PRIMEIRA, TERCEIRA, CENTRO, VEICULO, direcao_heading, TANQUE_MAX,
)
from camera import parametros_camera
from carregador_obj import carregar_obj
from decoracao import plano_decoracao

# ---------------------------------------------------------------------------
# Estado global (preenchido em init(), que so roda no bootstrap sob __main__)
# ---------------------------------------------------------------------------
mapa = None
jogo = None
# Plano de decoracao (list[Colocacao]) calculado 1x no init (nao no import).
plano_deco = []
# Modelos .obj compilados em display lists: nome -> id de lista GL (preenchido
# no init, nunca no import -- exige contexto GL).
MODELOS = {}

_DIR = os.path.dirname(os.path.abspath(__file__))
ARQUIVO_MAPA = os.path.join(_DIR, "mapa_cidade.txt")
DIR_TEXTURAS = os.path.join(_DIR, "texturas")
DIR_MODELOS = os.path.join(_DIR, "modelos")

# Modelos do acervo carregados de src/modelos/<nome>.obj.
NOMES_MODELOS = ("predio", "carro", "arvore", "poste", "banco", "monumento")

# Parametros de projecao / interacao
ANGULO_VISAO = 60.0
AspectRatio = 1.0
# O giro do veiculo (setas) vem de jogo.gira_esquerda/gira_direita (PASSO_GIRO
# vive na logica pura). O olhar deixou de usar teclado: agora e exclusivo do
# mouse (glutPassiveMotionFunc -> jogo.olhar_mouse), estilo FPS.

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

    _carregar_modelos()
    global plano_deco
    plano_deco = plano_decoracao(mapa)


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
# desenhar_ladrilho_rua(idx_textura, tam)
# Ladrilho de rua (quad no plano XZ, centrado na origem local, lado `tam`),
# texturizado com a textura de conectividade `idx_textura`.
# **********************************************************************
def desenhar_ladrilho_rua(idx_textura, tam):
    h = tam / 2.0
    glColor3f(1.0, 1.0, 1.0)  # branco: nao "tinge" a textura
    textura.usar_textura(idx_textura)
    glBegin(GL_QUADS)
    glNormal3f(0.0, 1.0, 0.0)
    glTexCoord2f(0.0, 1.0)
    glVertex3f(-h, 0.0, -h)
    glTexCoord2f(0.0, 0.0)
    glVertex3f(-h, 0.0, h)
    glTexCoord2f(1.0, 0.0)
    glVertex3f(h, 0.0, h)
    glTexCoord2f(1.0, 1.0)
    glVertex3f(h, 0.0, -h)
    glEnd()
    textura.usar_textura(-1)


# **********************************************************************
# desenhar_ladrilho_cor(tam, cor_idx)
# Ladrilho de chao solido (quadra sem predio) na cor dada, sem textura.
# **********************************************************************
def desenhar_ladrilho_cor(tam, cor_idx):
    h = tam / 2.0
    textura.usar_textura(-1)
    defineCor(cor_idx)
    glBegin(GL_QUADS)
    glNormal3f(0.0, 1.0, 0.0)
    glVertex3f(-h, 0.0, -h)
    glVertex3f(-h, 0.0, h)
    glVertex3f(h, 0.0, h)
    glVertex3f(h, 0.0, -h)
    glEnd()


# **********************************************************************
# _compilar_malha(malha) -- compila uma Malha (.obj) numa display list de
# triangulos com normais (para iluminacao). Devolve o id da lista GL.
# Exige contexto GL: so chamada por _carregar_modelos (no init).
# **********************************************************************
def _compilar_malha(malha):
    lista = glGenLists(1)
    glNewList(lista, GL_COMPILE)
    glBegin(GL_TRIANGLES)
    for (i, j, k), (nx, ny, nz) in zip(malha.triangulos, malha.normais):
        glNormal3f(nx, ny, nz)
        for idx in (i, j, k):
            vx, vy, vz = malha.vertices[idx]
            glVertex3f(vx, vy, vz)
    glEnd()
    glEndList()
    return lista


# **********************************************************************
# _carregar_modelos() -- carrega cada .obj de DIR_MODELOS e o compila numa
# display list, preenchendo MODELOS[nome] = id. So no init (contexto GL).
# **********************************************************************
def _carregar_modelos():
    for nome in NOMES_MODELOS:
        caminho = os.path.join(DIR_MODELOS, nome + ".obj")
        malha = carregar_obj(caminho)
        MODELOS[nome] = _compilar_malha(malha)


# **********************************************************************
# desenhar_modelo(nome, x, z, escala, rot_graus, cor_idx, escala_y=None)
# Instancia um modelo do acervo: posiciona em (x, 0, z), gira rot_graus em Y,
# escala (uniforme, ou escala_y separado no eixo Y para o predio) e chama a
# display list. A cor e aplicada FORA da lista (variedade por instancia).
# **********************************************************************
def desenhar_modelo(nome, x, z, escala, rot_graus, cor_idx, escala_y=None):
    lista = MODELOS.get(nome)
    if lista is None:
        return
    ey = escala if escala_y is None else escala_y
    textura.usar_textura(-1)
    defineCor(cor_idx)
    glPushMatrix()
    glTranslatef(x, 0.0, z)
    glRotatef(rot_graus, 0.0, 1.0, 0.0)
    glScalef(escala, ey, escala)
    glCallList(lista)
    glPopMatrix()


# **********************************************************************
# desenhar_predio(altura, largura, cor_idx)
# Paralelepipedo com base no chao (y=0) e topo em y=altura, centrado na
# origem local, com cor variada. Sem textura.
# **********************************************************************
def desenhar_predio(altura, largura, cor_idx):
    textura.usar_textura(-1)
    defineCor(cor_idx)
    glPushMatrix()
    glTranslatef(0.0, altura / 2.0, 0.0)
    glScalef(largura, altura, largura)
    glutSolidCube(1.0)
    glPopMatrix()


# Indice de cor de predio derivado da celula (cores variadas, deterministicas).
# Evita as primeiras cores (preto/branco/cinza/azul-ceu) usando um offset.
def _cor_predio(lin, col):
    return 7 + (lin * 31 + col * 17) % (len(colors) - 7)


# **********************************************************************
# desenhar_cidade(m)
# Desenha o piso de toda a cidade: ruas texturizadas por conectividade,
# quadras solidas e predios (paralelepipedos) com altura do mapa e cor variada.
# **********************************************************************
def desenhar_cidade(m):
    from mapa import RUA

    for lin in range(m.n_lin):
        for col in range(m.n_col):
            x, z = m.cell_to_world_center(lin, col)
            t = m.tipo(lin, col)
            glPushMatrix()
            glTranslatef(x, 0.0, z)
            if t == RUA:
                desenhar_ladrilho_rua(m.conectividade(lin, col), m.cell_size)
            else:
                # Quadra: chao verde-acinzentado (grama/calcada).
                desenhar_ladrilho_cor(m.cell_size, 14)  # DarkOliveGreen
                if t == PREDIO:
                    altura = m.altura_predio(lin, col)
                    largura = m.cell_size * 0.8
                    desenhar_predio(altura, largura, _cor_predio(lin, col))
            glPopMatrix()


# **********************************************************************
# desenhar_veiculo(j)
# Paralelepipedo do veiculo (~4 m compr x 2 m larg x 1.5 m alt) na posicao
# atual, orientado pelo heading. Local +Z e a "frente"; glRotatef(heading,Y)
# mapeia +Z -> direcao_heading(heading), coerente com jogo/camera.
# **********************************************************************
def desenhar_veiculo(j):
    comprimento, largura, altura = 4.0, 2.0, 1.5
    glPushMatrix()
    glTranslatef(j.pos.x, altura / 2.0, j.pos.z)
    glRotatef(j.heading_graus, 0.0, 1.0, 0.0)
    textura.usar_textura(-1)
    # corpo
    defineCor(Red)
    glPushMatrix()
    glScalef(largura, altura, comprimento)
    glutSolidCube(1.0)
    glPopMatrix()
    # marcador da frente (para orientacao visual), levemente a frente (+Z)
    defineCor(Black)
    glPushMatrix()
    glTranslatef(0.0, 0.2, comprimento / 2.0)
    glScalef(largura * 0.9, altura * 0.5, 0.3)
    glutSolidCube(1.0)
    glPopMatrix()
    glPopMatrix()


# **********************************************************************
# desenhar_capsulas(j, m)
# Marcador de cada capsula ainda nao coletada (esfera amarela flutuante no
# centro da celula). Capsulas coletadas ja foram removidas de j.capsulas.
# **********************************************************************
def desenhar_capsulas(j, m):
    textura.usar_textura(-1)
    defineCor(Yellow)
    for (lin, col) in j.capsulas:
        x, z = m.cell_to_world_center(lin, col)
        glPushMatrix()
        glTranslatef(x, 4.0, z)
        glutSolidSphere(2.5, 14, 14)
        glPopMatrix()


# **********************************************************************
# PosicUser() -- monta projecao perspectiva e a camera (gluLookAt) a partir
# de camera.parametros_camera, que devolve (olho, alvo, up) como Ponto para
# o modo atual (1a/3a pessoa + olhar ao redor).
# **********************************************************************
def PosicUser():
    global AspectRatio
    w = glutGet(GLUT_WINDOW_WIDTH)
    h = glutGet(GLUT_WINDOW_HEIGHT)
    if h == 0:
        h = 1
    AspectRatio = w / h

    glMatrixMode(GL_PROJECTION)
    glLoadIdentity()
    gluPerspective(ANGULO_VISAO, AspectRatio, 0.1, 3000.0)

    glMatrixMode(GL_MODELVIEW)
    glLoadIdentity()
    olho, alvo, up = parametros_camera(jogo, mapa)
    gluLookAt(
        olho.x, olho.y, olho.z,
        alvo.x, alvo.y, alvo.z,
        up.x, up.y, up.z,
    )


# **********************************************************************
# PrintString(s, x, y, cor) -- escreve texto 2D na posicao (x,y) atual.
# **********************************************************************
def PrintString(s, x, y, cor):
    defineCor(cor)
    glRasterPos3f(x, y, 0.0)
    for c in s:
        glutBitmapCharacter(GLUT_BITMAP_HELVETICA_18, ord(c))


# **********************************************************************
# desenhar_hud(j) -- area 2D (glOrtho) na base da janela com combustivel,
# camera atual, estado (movimento/parado) e capsulas restantes.
# Segue o padrao de DesenhaEm2D/PrintString do exemplo base: troca para
# projecao ortografica num viewport inferior e restaura o estado ao final.
# **********************************************************************
def desenhar_hud(j):
    textura.usar_textura(-1)
    glDisable(GL_DEPTH_TEST)

    w = glutGet(GLUT_WINDOW_WIDTH)
    h = glutGet(GLUT_WINDOW_HEIGHT)

    glMatrixMode(GL_PROJECTION)
    glLoadIdentity()
    glViewport(0, 0, w, int(h * AlturaViewportDeMensagens))
    glOrtho(0.0, 100.0, 0.0, 10.0, -1.0, 1.0)

    glMatrixMode(GL_MODELVIEW)
    glLoadIdentity()

    # Linha divisoria entre a area 2D (base) e a cena 3D.
    defineCor(White)
    glLineWidth(4)
    glBegin(GL_LINES)
    glVertex2f(0.0, 10.0)
    glVertex2f(100.0, 10.0)
    glEnd()
    glLineWidth(1)

    modo = "1a pessoa" if j.modo_camera == PRIMEIRA else "3a pessoa"
    estado = "Movimento" if j.em_movimento else "Parado"
    PrintString(
        f"Combustivel: {j.combustivel:.0f}/{int(TANQUE_MAX)}", 2.0, 3.0, Yellow
    )
    PrintString(f"Camera: {modo}", 38.0, 3.0, White)
    PrintString(f"Estado: {estado}", 60.0, 3.0, White)
    PrintString(f"Capsulas: {len(j.capsulas)}", 82.0, 3.0, Green)

    # Restaura o viewport de tela cheia para a proxima cena 3D.
    glViewport(0, 0, w, h)
    glEnable(GL_DEPTH_TEST)


# **********************************************************************
# display() -- posiciona a camera e desenha o cenario, o veiculo, as
# capsulas e o HUD 2D.
# **********************************************************************
def display():
    glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)

    if jogo is not None and mapa is not None:
        PosicUser()
        desenhar_cidade(mapa)
        desenhar_capsulas(jogo, mapa)
        desenhar_veiculo(jogo)
        desenhar_hud(jogo)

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


# **********************************************************************
# keyboard(key, x, y) -- teclas comuns.
#   ESC     -> sai do programa (a qualquer momento)
#   espaco  -> inicia/para o movimento do veiculo
#   c       -> alterna camera 1a <-> 3a pessoa
#   t       -> alterna alvo da 3a pessoa (centro <-> veiculo)
# O olhar (yaw/pitch) NAO usa mais teclado: e exclusivo do mouse (mouse_motion).
# **********************************************************************
ESCAPE = b"\x1b"


def keyboard(key, x, y):
    if key == ESCAPE:
        os._exit(0)
    if jogo is None:
        return
    if key == b" ":
        jogo.alterna_movimento()
    elif key in (b"c", b"C"):
        jogo.alterna_camera()
    elif key in (b"t", b"T"):
        jogo.alterna_alvo_terceira()
    glutPostRedisplay()


# **********************************************************************
# special_keys(key, x, y) -- teclas especiais (setas).
#   ESQ -> gira o veiculo para a esquerda (jogo.gira_esquerda)
#   DIR -> gira o veiculo para a direita  (jogo.gira_direita)
# As setas CIMA/BAIXO nao fazem mais nada (olhar migrou para o mouse).
# **********************************************************************
def special_keys(key, x, y):
    if jogo is None:
        return
    if key == GLUT_KEY_LEFT:
        jogo.gira_esquerda()
    elif key == GLUT_KEY_RIGHT:
        jogo.gira_direita()
    glutPostRedisplay()


# **********************************************************************
# mouse_motion(x, y) -- olhar ao redor (estilo FPS). Calcula o deslocamento
# do cursor em relacao ao centro da janela, converte em yaw/pitch via
# jogo.olhar_mouse (sem afetar o carro) e recentraliza o cursor com
# glutWarpPointer. O evento gerado pela propria recentralizacao cai no centro
# (dx==dy==0) e e descartado, evitando acumular delta espurio.
# **********************************************************************
def mouse_motion(x, y):
    if jogo is None:
        return
    cx = glutGet(GLUT_WINDOW_WIDTH) // 2
    cy = glutGet(GLUT_WINDOW_HEIGHT) // 2
    dx = x - cx
    dy = y - cy
    if dx == 0 and dy == 0:
        return  # evento da recentralizacao: ignora
    jogo.olhar_mouse(dx, dy)
    glutWarpPointer(cx, cy)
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
    glutKeyboardFunc(keyboard)
    glutSpecialFunc(special_keys)
    glutPassiveMotionFunc(mouse_motion)

    # Olhar estilo FPS: esconde o cursor e o prende no centro da janela.
    glutSetCursor(GLUT_CURSOR_NONE)
    glutWarpPointer(1000 // 2, 750 // 2)

    try:
        glutMainLoop()
    except SystemExit:
        pass
