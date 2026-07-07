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
