"""gerar_mapa.py -- gera deterministicamente src/mapa_cidade.txt.

Mapa 40x40, cell_size 25 m (=> maior dimensao = 1000 m).
Ruas em GRADE que atravessam toda a cidade (linhas/colunas a cada 4 celulas);
quadras entre as ruas preenchidas com predios (codigo = altura 10-80 m,
variando por uma funcao fixa de (lin,col) -- sem aleatoriedade em runtime);
1 posicao inicial (codigo 2) sobre uma rua; capsulas (codigo 3) em ruas.

Rodar:  python gerar_mapa.py   -> escreve src/mapa_cidade.txt
"""
import os

N_LIN = 40
N_COL = 40
CELL_SIZE = 25          # 40 * 25 = 1000 m na maior dimensao
PASSO_GRADE = 4         # rua a cada 4 celulas (linhas 0,4,8,... e colunas idem)

CAMINHO_PADRAO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "mapa_cidade.txt")

# Posicao inicial: rua horizontal na linha 0 (segmento reto).
START = (0, 2)

# Capsulas em celulas de rua (todas com lin % PASSO_GRADE == 0 => rua garantida).
CAPSULAS = [
    (0, 6), (0, 14), (4, 4), (8, 8), (12, 12),
    (16, 16), (20, 20), (24, 24), (28, 28), (32, 32),
]

# Pracas: quarteiroes 3x3 inteiros convertidos em quadra verde (codigo 0), onde
# a decoracao (decoracao.plano_decoracao) planta arvores/bancos/postes e o
# monumento. Cada tupla e o canto superior-esquerdo (lin, col) do bloco de
# predios (lin,col == 1 mod PASSO_GRADE => o bloco 3x3 nao toca as ruas da
# grade). O bloco (17,17) cobre a celula central (19,19), onde cai o monumento.
PRACAS_BLOCOS = [
    (1, 5), (5, 29), (9, 13), (13, 33), (17, 17),
    (21, 5), (25, 25), (29, 9), (33, 21), (37, 37),
]


def _eh_rua(lin, col):
    return lin % PASSO_GRADE == 0 or col % PASSO_GRADE == 0


def _altura(lin, col):
    """Altura deterministica do predio em 10..80 (variacao por funcao fixa)."""
    return 10 + ((lin * 7 + col * 13) % 8) * 10


def construir_grid():
    """Constroi a matriz de codigos do mapa (lista de listas de int)."""
    grid = []
    for lin in range(N_LIN):
        row = []
        for col in range(N_COL):
            if _eh_rua(lin, col):
                row.append(1)          # rua
            else:
                row.append(_altura(lin, col))  # predio (codigo = altura)
        grid.append(row)

    # pracas: zera (quadra) todo o bloco 3x3 a partir do canto superior-esquerdo
    for r0, c0 in PRACAS_BLOCOS:
        for lin in range(r0, r0 + 3):
            for col in range(c0, c0 + 3):
                grid[lin][col] = 0  # quadra verde (sem predio)

    # posicao inicial sobre rua
    sl, sc = START
    grid[sl][sc] = 2

    # capsulas sobre ruas
    for cl, cc in CAPSULAS:
        grid[cl][cc] = 3

    return grid


def gerar(caminho=CAMINHO_PADRAO):
    """Gera o arquivo de mapa em `caminho`. Devolve o caminho escrito."""
    grid = construir_grid()
    linhas = [f"{N_LIN} {N_COL} {CELL_SIZE}"]
    for row in grid:
        linhas.append(" ".join(str(v) for v in row))
    with open(caminho, "w", encoding="utf-8") as f:
        f.write("\n".join(linhas) + "\n")
    return caminho


if __name__ == "__main__":
    destino = gerar()
    print(f"Mapa gerado em: {destino}")
