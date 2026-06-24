from typing import Dict
import numpy as np

"Calcula tempo de acomodação, sobressinal e erro em regime permanente."
def calcular_metricas(t, y, sp: float, tolerancia: float = 1.0) -> Dict[str, float]:
    t = np.asarray(t, dtype=float)
    y = np.asarray(y, dtype=float)

    if len(t) == 0 or len(y) == 0:
        return {
            "tempo_acomodacao": float("nan"),
            "sobressinal": float("nan"),
            "erro_regime": float("nan"),
            "valor_final": float("nan"),
        }

    valor_final = float(y[-1])
    erro_regime = float(sp - valor_final)

    if sp >= y[0]:
        pico = float(np.max(y))
        sobressinal = max(0.0, pico - sp)
    else:
        vale = float(np.min(y))
        sobressinal = max(0.0, sp - vale)

    # Tempo de acomodação: primeiro instante a partir do qual todos os pontos
    # permanecem dentro da faixa SP ± tolerância.
    dentro = np.abs(y - sp) <= tolerancia
    tempo_acomodacao = float("nan")
    for i in range(len(dentro)):
        if np.all(dentro[i:]):
            tempo_acomodacao = float(t[i])
            break

    return {
        "tempo_acomodacao": tempo_acomodacao,
        "sobressinal": float(sobressinal),
        "erro_regime": erro_regime,
        "valor_final": valor_final,
    }
