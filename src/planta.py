from dataclasses import dataclass
from typing import Tuple


@dataclass
class PlantaTermica:
    temperatura: float = 18.0
    temperatura_ambiente: float = 18.0
    ganho_aquecedor: float = 25.0
    tau: float = 35.0
    perturbacao: float = 0.0

    def resetar(self, temperatura_inicial: float = 18.0) -> None:
        self.temperatura = float(temperatura_inicial)
        
"Atualiza a temperatura para um passo de simulação."
def passo(self, potencia: float, dt: float = 1.0) -> float:
        potencia = max(0.0, min(100.0, float(potencia)))
        alvo = self.temperatura_ambiente + self.ganho_aquecedor * (potencia / 100.0) + self.perturbacao
        self.temperatura += (dt / self.tau) * (alvo - self.temperatura)
        return float(self.temperatura)

    def faixa_operacao(self) -> Tuple[float, float]:
        return (self.temperatura_ambiente, self.temperatura_ambiente + self.ganho_aquecedor)
