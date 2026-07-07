"""decoracao.py -- regra determinística de povoamento da cidade (MODEL-04).

Lógica pura (stdlib apenas, sem OpenGL, sem aleatoriedade), espelhando o estilo
de `mapa.py`. Decide, de forma reproduzível, quais modelos decorativos vão em
quais células -- NUNCA sobre a rua dirigível.

Interface (ver design.md):
    Colocacao = namedtuple("Colocacao", "modelo x z escala rot_graus cor_idx")
    plano_decoracao(mapa) -> list[Colocacao]

Regras:
    - Determinístico: duas chamadas com o mesmo mapa devolvem listas IGUAIS.
    - Só células NÃO-RUA recebem modelo (`mapa.eh_rua(lin,col) == False`).
    - Por célula, a decisão vem de um hash de (lin,col) (à la `_cor_predio`).
      Quadras verdes recebem árvore/banco; quadra adjacente a rua recebe poste
      (deslocado para a borda, mas ainda dentro da própria célula não-rua).
    - EXATAMENTE UM `monumento`, na célula não-rua mais central.
    - modelo ∈ {"arvore","poste","banco","monumento"}.
"""

from collections import namedtuple

from mapa import QUADRA

Colocacao = namedtuple("Colocacao", "modelo x z escala rot_graus cor_idx")

# Modelos válidos (contrato testável).
MODELOS = ("arvore", "poste", "banco", "monumento")

# Cor semântica por modelo -> índice em ListaDeCoresRGB.colors (100 entradas).
# Não importamos ListaDeCoresRGB aqui para manter o módulo puro (aquele módulo
# depende de OpenGL); só precisamos produzir um índice inteiro válido.
_COR_POR_MODELO = {
    "arvore": 5,      # Green
    "banco": 9,       # Brown
    "poste": 0,       # Black
    "monumento": 2,   # Gray
}

# Vizinhos ortogonais: (dlin, dcol) para U, D, L, R.
_VIZINHOS = ((-1, 0), (1, 0), (0, -1), (0, 1))


def _hash_celula(lin, col):
    """Hash determinístico não-negativo de (lin,col), à la `_cor_predio`."""
    return (lin * 31 + col * 17) & 0x7FFFFFFF


def _direcao_rua(mapa, lin, col):
    """Primeira direção (dlin,dcol) para um vizinho que é rua, ou None."""
    for dl, dc in _VIZINHOS:
        if mapa.eh_rua(lin + dl, col + dc):
            return (dl, dc)
    return None


def celula_central_nao_rua(mapa):
    """Célula não-rua mais próxima do centro geométrico do grid.

    Desempate determinístico por (distância², lin, col). Devolve None se não
    houver célula não-rua.
    """
    cy = (mapa.n_lin - 1) / 2.0
    cx = (mapa.n_col - 1) / 2.0
    melhor = None
    melhor_chave = None
    for lin in range(mapa.n_lin):
        for col in range(mapa.n_col):
            if mapa.eh_rua(lin, col):
                continue
            dist2 = (lin - cy) ** 2 + (col - cx) ** 2
            chave = (dist2, lin, col)
            if melhor_chave is None or chave < melhor_chave:
                melhor_chave = chave
                melhor = (lin, col)
    return melhor


def _colocacao(modelo, mapa, lin, col, dx=0.0, dz=0.0):
    """Monta uma Colocacao para (lin,col) com deslocamento (dx,dz) em metros."""
    x, z = mapa.cell_to_world_center(lin, col)
    h = _hash_celula(lin, col)
    escala = round(1.0 + (h % 3) * 0.1, 2)
    rot_graus = float(h % 360)
    cor_idx = _COR_POR_MODELO[modelo]
    return Colocacao(modelo, x + dx, z + dz, escala, rot_graus, cor_idx)


def _decidir_modelo(mapa, lin, col):
    """Decide (modelo, dx, dz) para uma célula NÃO-RUA, ou None.

    Só decora QUADRAS (verdes) -- evita sobrepor prédios. Poste vai numa quadra
    adjacente a rua, deslocado até a borda mas SEM sair da própria célula.
    """
    if mapa.tipo(lin, col) != QUADRA:
        return None
    h = _hash_celula(lin, col)
    direcao = _direcao_rua(mapa, lin, col)
    if direcao is not None and h % 3 == 0:
        dl, dc = direcao
        # 0.3 < 0.5 célula: o ponto continua dentro da mesma célula não-rua.
        off = 0.3 * mapa.cell_size
        return ("poste", dc * off, dl * off)
    r = h % 5
    if r == 1:
        return ("arvore", 0.0, 0.0)
    if r == 2:
        return ("banco", 0.0, 0.0)
    return None


def plano_decoracao(mapa):
    """Plano determinístico de decoração da cidade.

    Percorre as células em ordem row-major. Emite modelos apenas em células
    não-rua; a célula central não-rua recebe o único monumento (substituindo o
    que teria por regra normal).
    """
    central = celula_central_nao_rua(mapa)
    colocacoes = []
    for lin in range(mapa.n_lin):
        for col in range(mapa.n_col):
            if mapa.eh_rua(lin, col):
                continue
            if central is not None and (lin, col) == central:
                colocacoes.append(_colocacao("monumento", mapa, lin, col))
                continue
            decisao = _decidir_modelo(mapa, lin, col)
            if decisao is None:
                continue
            modelo, dx, dz = decisao
            colocacoes.append(_colocacao(modelo, mapa, lin, col, dx, dz))
    return colocacoes
