from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import matplotlib.pyplot as plt
import numpy as np
import csv

from src.fuzzy_controller import MFS_DELTA_ERRO, MFS_ERRO, MFS_SAIDA, UNIVERSO_DELTA_ERRO, UNIVERSO_ERRO, UNIVERSO_SAIDA
from src.simulacao import simular_tres_setpoints

OUT = ROOT / "outputs"
OUT.mkdir(exist_ok=True)
RES = ROOT / "resultados"
RES.mkdir(exist_ok=True)


def plotar_mfs(ax, mfs, universo, titulo):
    x = np.linspace(universo[0], universo[1], 400)
    for nome, mf in mfs.items():
        ax.plot(x, [mf.eval(v) for v in x], label=nome)
    ax.set_title(titulo)
    ax.set_ylim(-0.05, 1.05)
    ax.grid(True)
    ax.legend()


def gerar_pertinencias():
    fig, axes = plt.subplots(3, 1, figsize=(9, 8))
    plotar_mfs(axes[0], MFS_ERRO, UNIVERSO_ERRO, "Funcoes de pertinencia - Erro")
    plotar_mfs(axes[1], MFS_DELTA_ERRO, UNIVERSO_DELTA_ERRO, "Funcoes de pertinencia - Variacao do erro")
    plotar_mfs(axes[2], MFS_SAIDA, UNIVERSO_SAIDA, "Funcoes de pertinencia - Saida")
    fig.tight_layout()
    fig.savefig(OUT / "funcoes_pertinencia.png", dpi=200)
    plt.close(fig)


def gerar_respostas():
    resultados = simular_tres_setpoints(sp1=22, sp2=28, sp3=34, temperatura_inicial=18, tempo_total=300, dt=1)

    fig, ax = plt.subplots(figsize=(9, 5))
    for nome, r in resultados.items():
        ax.plot(r.tempo, r.temperatura, label=f"{nome} - SP {r.setpoint[0]:.0f} C")
        ax.plot(r.tempo, r.setpoint, linestyle="--", linewidth=0.8)
    ax.set_title("Resposta temporal para os tres setpoints")
    ax.set_xlabel("Tempo (s)")
    ax.set_ylabel("Temperatura (C)")
    ax.grid(True)
    ax.legend()
    fig.tight_layout()
    fig.savefig(OUT / "resposta_tres_setpoints.png", dpi=200)
    plt.close(fig)

    with open(RES / "metricas_tres_setpoints.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f, delimiter=";")
        writer.writerow(["caso", "setpoint_C", "tempo_acomodacao_s", "sobressinal_C", "erro_regime_C", "valor_final_C"])
        for nome, r in resultados.items():
            m = r.metricas
            writer.writerow([
                nome,
                f"{r.setpoint[0]:.2f}",
                f"{m['tempo_acomodacao']:.2f}",
                f"{m['sobressinal']:.2f}",
                f"{m['erro_regime']:.2f}",
                f"{m['valor_final']:.2f}",
            ])


def main():
    gerar_pertinencias()
    gerar_respostas()
    print("Arquivos gerados em outputs/ e resultados/.")


if __name__ == "__main__":
    main()
