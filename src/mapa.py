"""mapa.py -- logica pura de parsing e consulta do mapa da cidade.

Sem dependencia de OpenGL (stdlib apenas), para ser testavel com pytest.

Formato do arquivo (ver design.md):
    <n_lin> <n_col> <cell_size_m>
    <matriz n_lin x n_col de inteiros>

Codigos por celula:
    0     -> quadra vazia (sem predio)
    1     -> rua
    2     -> posicao inicial do veiculo (tratada como rua)
    3     -> celula de rua com capsula de combustivel
    >= 10 -> predio (celula de quadra); o valor e a ALTURA em metros (10-80)

A textura de conectividade da rua e DERIVADA em runtime (ver Mapa.conectividade).
"""

# Tipos de celula
QUADRA = "QUADRA"
RUA = "RUA"
PREDIO = "PREDIO"

# Codigos especiais de rua
_COD_QUADRA = 0
_COD_RUA = 1
_COD_START = 2
_COD_CAPSULA = 3
_COD_PREDIO_MIN = 10


# Lookup de conectividade: conjunto de direcoes-rua -> indice da textura.
# Ordem do enum de texturas/Texturas.h.
_CONECTIVIDADE_IDX = {
    frozenset("UDLR"): 0,   # CROSS
    frozenset("DL"): 1,     # DL
    frozenset("DLR"): 2,    # DLR
    frozenset("DR"): 3,     # DR
    frozenset("LR"): 4,     # LR
    frozenset(""): 5,       # None
    frozenset("UD"): 6,     # UD
    frozenset("UDL"): 7,    # UDL
    frozenset("UDR"): 8,    # UDR
    frozenset("UL"): 9,     # UL
    frozenset("ULR"): 10,   # ULR
    frozenset("UR"): 11,    # UR
    # Becos (1 vizinho) caem na reta correspondente
    frozenset("U"): 6,      # -> UD
    frozenset("D"): 6,      # -> UD
    frozenset("L"): 4,      # -> LR
    frozenset("R"): 4,      # -> LR
}


def carregar_mapa(caminho):
    """Le o arquivo de mapa e devolve um objeto Mapa.

    Lanca FileNotFoundError se o arquivo nao existir e ValueError se o
    conteudo for malformado (header invalido, contagem de linhas/colunas
    incorreta, tokens nao inteiros ou codigos invalidos).
    """
    try:
        with open(caminho, "r", encoding="utf-8") as f:
            conteudo = f.read()
    except FileNotFoundError:
        raise FileNotFoundError(f"Arquivo de mapa nao encontrado: {caminho}")

    linhas = [ln.strip() for ln in conteudo.splitlines() if ln.strip() != ""]
    if not linhas:
        raise ValueError("Arquivo de mapa vazio")

    # Header
    header = linhas[0].split()
    if len(header) != 3:
        raise ValueError(
            "Header do mapa invalido; esperado '<n_lin> <n_col> <cell_size>', "
            f"recebido: {linhas[0]!r}"
        )
    try:
        n_lin = int(header[0])
        n_col = int(header[1])
        cell_size = float(header[2])
    except ValueError:
        raise ValueError(f"Header do mapa com valores nao numericos: {linhas[0]!r}")
    if n_lin <= 0 or n_col <= 0 or cell_size <= 0:
        raise ValueError(
            f"Dimensoes/cell_size invalidos: n_lin={n_lin} n_col={n_col} "
            f"cell_size={cell_size}"
        )

    corpo = linhas[1:]
    if len(corpo) != n_lin:
        raise ValueError(
            f"Numero de linhas da matriz ({len(corpo)}) diferente de n_lin ({n_lin})"
        )

    grid = []
    for i, ln in enumerate(corpo):
        tokens = ln.split()
        if len(tokens) != n_col:
            raise ValueError(
                f"Linha {i} tem {len(tokens)} colunas, esperado {n_col}"
            )
        row = []
        for tk in tokens:
            try:
                v = int(tk)
            except ValueError:
                raise ValueError(f"Valor de celula nao inteiro na linha {i}: {tk!r}")
            if v not in (_COD_QUADRA, _COD_RUA, _COD_START, _COD_CAPSULA) and v < _COD_PREDIO_MIN:
                raise ValueError(
                    f"Codigo de celula invalido na linha {i}: {v} "
                    "(esperado 0, 1, 2, 3 ou >= 10)"
                )
            row.append(v)
        grid.append(row)

    return Mapa(n_lin, n_col, cell_size, grid)


class Mapa:
    """Cidade carregada, consultavel por celula ou por coordenada de mundo."""

    def __init__(self, n_lin, n_col, cell_size, grid):
        self.n_lin = n_lin
        self.n_col = n_col
        self.cell_size = cell_size
        self._grid = grid

        self.player_start = None
        self.capsulas = set()
        self.predios = []

        for lin in range(n_lin):
            for col in range(n_col):
                v = grid[lin][col]
                if v == _COD_START:
                    self.player_start = (lin, col)
                elif v == _COD_CAPSULA:
                    self.capsulas.add((lin, col))
                elif v >= _COD_PREDIO_MIN:
                    self.predios.append((lin, col, v))

    # ----- consultas por celula -----

    def dentro(self, lin, col):
        """True se (lin,col) esta dentro dos limites do mapa."""
        return 0 <= lin < self.n_lin and 0 <= col < self.n_col

    def codigo(self, lin, col):
        """Codigo bruto da celula (ou None fora dos limites)."""
        if not self.dentro(lin, col):
            return None
        return self._grid[lin][col]

    def tipo(self, lin, col):
        """Tipo da celula: QUADRA, RUA ou PREDIO."""
        v = self.codigo(lin, col)
        if v is None:
            raise IndexError(f"Celula fora dos limites: ({lin},{col})")
        if v in (_COD_RUA, _COD_START, _COD_CAPSULA):
            return RUA
        if v >= _COD_PREDIO_MIN:
            return PREDIO
        return QUADRA

    def altura_predio(self, lin, col):
        """Altura (m) do predio na celula. ValueError se nao for predio."""
        v = self.codigo(lin, col)
        if v is None or v < _COD_PREDIO_MIN:
            raise ValueError(f"Celula ({lin},{col}) nao e um predio")
        return v

    def eh_rua(self, lin, col):
        """True se a celula e transitavel (rua, start ou capsula).

        Fora dos limites -> False (usado por colisao/limites do veiculo).
        """
        v = self.codigo(lin, col)
        return v in (_COD_RUA, _COD_START, _COD_CAPSULA)

    # ----- conectividade de rua -----

    def conectividade(self, lin, col):
        """Indice da textura de rua (0..11) derivado dos 4 vizinhos que sao rua.

        Ordem do enum de texturas/Texturas.h:
          CROSS=0, DL=1, DLR=2, DR=3, LR=4, None=5,
          UD=6, UDL=7, UDR=8, UL=9, ULR=10, UR=11
        U=lin-1, D=lin+1, L=col-1, R=col+1.
        Vizinhancas de tamanho 1 (becos) nao tem textura dedicada e caem na
        reta correspondente (vertical -> UD, horizontal -> LR).
        """
        dirs = frozenset(
            d
            for d, (dl, dc) in (
                ("U", (-1, 0)),
                ("D", (1, 0)),
                ("L", (0, -1)),
                ("R", (0, 1)),
            )
            if self.eh_rua(lin + dl, col + dc)
        )
        return _CONECTIVIDADE_IDX[dirs]

    # ----- conversao mundo <-> celula -----

    def cell_to_world_center(self, lin, col):
        """Centro (x, z) em metros da celula (lin, col)."""
        x = (col + 0.5) * self.cell_size
        z = (lin + 0.5) * self.cell_size
        return (x, z)

    def world_to_cell(self, x, z):
        """Celula (lin, col) que contem o ponto de mundo (x, z)."""
        col = int(x // self.cell_size)
        lin = int(z // self.cell_size)
        return (lin, col)
