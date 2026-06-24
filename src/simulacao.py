from dataclasses import dataclass
from typing import Dict, List
import numpy as np

from .fuzzy_controller import calcular_fuzzy
from .planta import PlantaTermica
from .metricas import calcular_metricas


@dataclass
class ResultadoSimulacao:
    tempo: np.ndarray
    temperatura: np.ndarray
    setpoint: np.ndarray
    erro: np.ndarray
    delta_erro: np.ndarray
    potencia: np.ndarray
    metricas: Dict[str, float]
    debug_final: Dict[str, object]

"Simula o controle fuzzy de temperatura para um setpoint fixo."
def simular_setpoint(
    sp: float,
    temperatura_inicial: float = 18.0,
    tempo_total: float = 300.0,
    dt: float = 1.0,
    temperatura_ambiente: float = 18.0,
    ganho_aquecedor: float = 25.0,
    tau: float = 35.0,
    perturbacao: float = 0.0,
) -> ResultadoSimulacao:
    planta = PlantaTermica(
        temperatura=temperatura_inicial,
        temperatura_ambiente=temperatura_ambiente,
        ganho_aquecedor=ganho_aquecedor,
        tau=tau,
        perturbacao=perturbacao,
    )

    n = int(tempo_total / dt) + 1
    tempo = np.linspace(0, tempo_total, n)

    temperaturas: List[float] = []
    erros: List[float] = []
    delta_erros: List[float] = []
    potencias: List[float] = []
    debug_final: Dict[str, object] = {}

    erro_anterior = planta.temperatura - sp

    for _ in tempo:
        temperatura_atual = planta.temperatura
        erro = temperatura_atual - sp
        delta_erro = erro - erro_anterior

        potencia, debug = calcular_fuzzy(erro, delta_erro)
        nova_temperatura = planta.passo(potencia, dt=dt)

        temperaturas.append(nova_temperatura)
        erros.append(erro)
        delta_erros.append(delta_erro)
        potencias.append(potencia)

        erro_anterior = erro
        debug_final = debug

    temperatura = np.array(temperaturas, dtype=float)
    setpoint = np.ones_like(temperatura) * sp
    erro_arr = np.array(erros, dtype=float)
    delta_arr = np.array(delta_erros, dtype=float)
    potencia_arr = np.array(potencias, dtype=float)

    metricas = calcular_metricas(tempo, temperatura, sp, tolerancia=1.0)

    return ResultadoSimulacao(
        tempo=tempo,
        temperatura=temperatura,
        setpoint=setpoint,
        erro=erro_arr,
        delta_erro=delta_arr,
        potencia=potencia_arr,
        metricas=metricas,
        debug_final=debug_final,
    )


def simular_tres_setpoints(sp1=22.0, sp2=28.0, sp3=34.0, **kwargs) -> Dict[str, ResultadoSimulacao]:
    """Executa a simulação para os três setpoints do trabalho."""
    return {
        "SP1": simular_setpoint(sp1, **kwargs),
        "SP2": simular_setpoint(sp2, **kwargs),
        "SP3": simular_setpoint(sp3, **kwargs),
    }
