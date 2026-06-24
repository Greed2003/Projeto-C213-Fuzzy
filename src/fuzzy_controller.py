from dataclasses import dataclass
from typing import Dict, List, Tuple
import numpy as np

"Função de pertinência trapezoidal definida por quatro pontos."
@dataclass(frozen=True)
class MF:
   
    a: float
    b: float
    c: float
    d: float

"Calcula o grau de pertinência de x no intervalo [0, 1]."
def eval(self, x: float) -> float:
        if self.b > self.a:
            rise = (x - self.a) / (self.b - self.a)
        else:
            rise = 1.0 if x >= self.a else 0.0

        if self.d > self.c:
            fall = (self.d - x) / (self.d - self.c)
        else:
            fall = 1.0 if x <= self.d else 0.0

        return float(max(0.0, min(1.0, min(rise, fall))))


TERMOS_ENTRADA = ["MN", "PN", "ZE", "PP", "MP"]
TERMOS_SAIDA = ["MB", "B", "M", "A", "MA"]

DESCRICAO_TERMOS = {
    "MN": "muito negativo",
    "PN": "pouco negativo",
    "ZE": "zero",
    "PP": "pouco positivo",
    "MP": "muito positivo",
    "MB": "muito baixa",
    "B": "baixa",
    "M": "media",
    "A": "alta",
    "MA": "muito alta",
}

# Universos de discurso definidos de forma coerente com a aplicação térmica.
UNIVERSO_ERRO = (-15.0, 15.0)       # graus Celsius
UNIVERSO_DELTA_ERRO = (-5.0, 5.0)   # graus Celsius por amostra
UNIVERSO_SAIDA = (0.0, 100.0)       # potência do aquecedor em porcentagem

# Funções de pertinência de entrada.
# MN e MP são ombros; os demais termos são triangulares/trapezoidais estreitos.
MFS_ERRO: Dict[str, MF] = {
    "MN": MF(-15, -15, -9, -4),
    "PN": MF(-8, -3, -3, 0),
    "ZE": MF(-1, 0, 0, 1),
    "PP": MF(0, 3, 3, 8),
    "MP": MF(4, 9, 15, 15),
}

MFS_DELTA_ERRO: Dict[str, MF] = {
    "MN": MF(-5, -5, -3, -1),
    "PN": MF(-3, -1.5, -1.5, 0),
    "ZE": MF(-0.5, 0, 0, 0.5),
    "PP": MF(0, 1.5, 1.5, 3),
    "MP": MF(1, 3, 5, 5),
}

# Funções de pertinência da saída: potência do aquecedor.
MFS_SAIDA: Dict[str, MF] = {
    "MB": MF(0, 0, 0, 8),
    "B": MF(0, 15, 15, 30),
    "M": MF(25, 40, 40, 55),
    "A": MF(50, 65, 65, 80),
    "MA": MF(70, 90, 100, 100),
}

# Tabela de regras de malha fechada fuzzy.
# Linhas: variação do erro. Colunas: erro.
# Saída: potência do aquecedor.
TABELA_REGRAS = [
    ["MA", "MA", "A", "M", "M"],
    ["MA", "A", "A", "B", "B"],
    ["MA", "A", "M", "B", "MB"],
    ["A", "A", "M", "B", "MB"],
    ["M", "M", "B", "MB", "MB"],
]

"Limita o valor dentro dos limites físicos do sistema."
def saturar(valor: float, minimo: float, maximo: float) -> float:
    return float(max(minimo, min(maximo, valor)))

"Calcula o grau de pertinência em todos os termos de uma variável."
def fuzzificar(valor: float, mfs: Dict[str, MF]) -> Dict[str, float]:
    return {nome: mf.eval(valor) for nome, mf in mfs.items()}

"Retorna as regras no formato (delta_erro, erro, saida)."
def listar_regras() -> List[Tuple[str, str, str]]:
    regras: List[Tuple[str, str, str]] = []
    for i_de, termo_de in enumerate(TERMOS_ENTRADA):
        for i_e, termo_e in enumerate(TERMOS_ENTRADA):
            regras.append((termo_de, termo_e, TABELA_REGRAS[i_de][i_e]))
    return regras

"Executa o controlador fuzzy Mamdani e retorna a potência crisp."
def calcular_fuzzy(erro: float, delta_erro: float, passo_saida: float = 1.0) -> Tuple[float, Dict[str, object]]:
    erro = saturar(erro, *UNIVERSO_ERRO)
    delta_erro = saturar(delta_erro, *UNIVERSO_DELTA_ERRO)

    mu_erro = fuzzificar(erro, MFS_ERRO)
    mu_delta = fuzzificar(delta_erro, MFS_DELTA_ERRO)

    x_saida = np.arange(UNIVERSO_SAIDA[0], UNIVERSO_SAIDA[1] + passo_saida, passo_saida)
    agregado = np.zeros_like(x_saida, dtype=float)
    regras_ativadas = []

    for termo_de, termo_e, termo_saida in listar_regras():
        # Operador E do Mamdani: mínimo dos antecedentes.
        forca = min(mu_delta[termo_de], mu_erro[termo_e])

        if forca > 0:
            regras_ativadas.append(
                {
                    "delta_erro": termo_de,
                    "erro": termo_e,
                    "saida": termo_saida,
                    "forca": float(forca),
                }
            )

        # Implicação: recorta a função de saída na força da regra.
        saida_recortada = np.array([min(forca, MFS_SAIDA[termo_saida].eval(x)) for x in x_saida])

        # Agregação: máximo entre todas as regras.
        agregado = np.maximum(agregado, saida_recortada)

    soma = float(np.sum(agregado))
    if soma == 0:
        potencia = 0.0
    else:
        # Defuzzificação por centroide.
        potencia = float(np.sum(x_saida * agregado) / soma)

    potencia = saturar(potencia, *UNIVERSO_SAIDA)

    debug = {
        "erro": erro,
        "delta_erro": delta_erro,
        "mu_erro": mu_erro,
        "mu_delta": mu_delta,
        "regras_ativadas": regras_ativadas,
        "x_saida": x_saida,
        "agregado": agregado,
    }
    return potencia, debug

"Retorna a matriz de regras com cabeçalhos para exibição na interface/README."
def matriz_regras_para_texto() -> List[List[str]]:
    linhas = [["var erro / erro"] + TERMOS_ENTRADA]
    for termo_de, linha in zip(TERMOS_ENTRADA, TABELA_REGRAS):
        linhas.append([termo_de] + linha)
    return linhas
