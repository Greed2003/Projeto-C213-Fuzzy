import os
import sys
from pathlib import Path

import numpy as np
from PyQt5 import QtCore, QtWidgets, uic

from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure

from src.fuzzy_controller import (
    DESCRICAO_TERMOS,
    MFS_DELTA_ERRO,
    MFS_ERRO,
    MFS_SAIDA,
    TERMOS_ENTRADA,
    TERMOS_SAIDA,
    UNIVERSO_DELTA_ERRO,
    UNIVERSO_ERRO,
    UNIVERSO_SAIDA,
    calcular_fuzzy,
    matriz_regras_para_texto,
)
from src.simulacao import ResultadoSimulacao, simular_setpoint, simular_tres_setpoints


BASE_DIR = Path(__file__).resolve().parent
UI_PATH = BASE_DIR / "ui" / "main_window.ui"
OUTPUTS_DIR = BASE_DIR / "outputs"
OUTPUTS_DIR.mkdir(exist_ok=True)


class MplCanvas(FigureCanvas):
    def __init__(self, width=6, height=4, dpi=100):
        self.fig = Figure(figsize=(width, height), dpi=dpi)
        self.ax = self.fig.add_subplot(111)
        super().__init__(self.fig)


class JanelaPrincipal(QtWidgets.QMainWindow):
    def __init__(self):
        super().__init__()
        uic.loadUi(str(UI_PATH), self)
        self.setWindowTitle("C213 - Controle Fuzzy de Temperatura")

        self.resultado_atual: ResultadoSimulacao | None = None
        self.resultados_tres = {}

        self._montar_interface()
        self._conectar_sinais()
        self._preencher_regras()
        self._plotar_pertinencias()
        self._simular_setpoint_unico()

    def _montar_interface(self):
        self.tabs = QtWidgets.QTabWidget()
        self.mainLayout.addWidget(self.tabs)

        self.tab_inicio = QtWidgets.QWidget()
        self.tab_aplicacao = QtWidgets.QWidget()
        self.tab_fuzzy = QtWidgets.QWidget()
        self.tab_regras = QtWidgets.QWidget()
        self.tab_simulacao = QtWidgets.QWidget()
        self.tab_resultados = QtWidgets.QWidget()

        self.tabs.addTab(self.tab_inicio, "Inicio")
        self.tabs.addTab(self.tab_aplicacao, "Aplicacao")
        self.tabs.addTab(self.tab_fuzzy, "Pertinencia")
        self.tabs.addTab(self.tab_regras, "Regras")
        self.tabs.addTab(self.tab_simulacao, "Dashboard")
        self.tabs.addTab(self.tab_resultados, "Resultados")

        self._montar_inicio()
        self._montar_aplicacao()
        self._montar_fuzzy()
        self._montar_regras()
        self._montar_dashboard()
        self._montar_resultados()

    def _montar_inicio(self):
        layout = QtWidgets.QVBoxLayout(self.tab_inicio)
        titulo = QtWidgets.QLabel("Projeto C213 - Sistema de Controle Inteligente com Logica Fuzzy")
        titulo.setStyleSheet("font-size: 20px; font-weight: bold;")
        texto = QtWidgets.QLabel(
            "Aplicacao: controle de temperatura de uma estufa/camara termica.\n\n"
            "O sistema simula uma planta termica de primeira ordem e usa um controlador "
            "fuzzy Mamdani em malha fechada. As entradas do controlador sao o erro "
            "e a variacao do erro. A saida e a potencia do aquecedor em porcentagem.\n\n"
            "Fluxo: SP e PV -> erro -> fuzzificacao -> regras -> centroide -> atuador -> planta."
        )
        texto.setWordWrap(True)
        layout.addWidget(titulo)
        layout.addWidget(texto)
        layout.addStretch()

    def _montar_aplicacao(self):
        layout = QtWidgets.QVBoxLayout(self.tab_aplicacao)
        texto = QtWidgets.QLabel(
            "Descricao da aplicacao\n\n"
            "A estufa precisa manter a temperatura proxima ao valor desejado. "
            "A variavel controlada e a temperatura interna da estufa. A variavel "
            "manipulada e a potencia do aquecedor, variando de 0 a 100%.\n\n"
            "Sensor: sensor de temperatura.\n"
            "Atuador: aquecedor controlado por PWM.\n"
            "Perturbacoes: temperatura ambiente, abertura da estufa e perda de calor.\n"
            "Setpoints avaliados: 22 C, 28 C e 34 C."
        )
        texto.setWordWrap(True)
        layout.addWidget(texto)

        tabela = QtWidgets.QTableWidget(5, 3)
        tabela.setHorizontalHeaderLabels(["Item", "Descricao", "Faixa"])
        dados = [
            ("Variavel controlada", "Temperatura interna", "15 a 45 C"),
            ("Variavel manipulada", "Potencia do aquecedor", "0 a 100 %"),
            ("Erro", "PV - SP", "-15 a 15 C"),
            ("Variacao do erro", "erro atual - erro anterior", "-5 a 5 C/amostra"),
            ("Perturbacoes", "Ambiente e perdas termicas", "dependente do processo"),
        ]
        for i, linha in enumerate(dados):
            for j, valor in enumerate(linha):
                tabela.setItem(i, j, QtWidgets.QTableWidgetItem(valor))
        tabela.horizontalHeader().setStretchLastSection(True)
        tabela.resizeColumnsToContents()
        layout.addWidget(tabela)

    def _montar_fuzzy(self):
        layout = QtWidgets.QVBoxLayout(self.tab_fuzzy)
        texto = QtWidgets.QLabel(
            "Funcoes de pertinencia trapezoidais usadas no controlador. "
            "Os termos MN, PN, ZE, PP e MP sao usados para erro e variacao do erro. "
            "Os termos MB, B, M, A e MA sao usados para a potencia do aquecedor."
        )
        texto.setWordWrap(True)
        layout.addWidget(texto)
        self.canvas_pertinencia = MplCanvas(width=7, height=4)
        layout.addWidget(self.canvas_pertinencia)
        btn = QtWidgets.QPushButton("Exportar grafico de pertinencia")
        btn.clicked.connect(self._exportar_pertinencias)
        layout.addWidget(btn)

    def _montar_regras(self):
        layout = QtWidgets.QVBoxLayout(self.tab_regras)
        texto = QtWidgets.QLabel(
            "Tabela de regras fuzzy. Linhas: variacao do erro. Colunas: erro. "
            "A saida indica a potencia do aquecedor."
        )
        texto.setWordWrap(True)
        layout.addWidget(texto)
        self.tabela_regras = QtWidgets.QTableWidget()
        layout.addWidget(self.tabela_regras)
        self.label_regra_explicacao = QtWidgets.QLabel(
            "Exemplo de leitura: se o erro e MN, a temperatura esta muito abaixo do setpoint, "
            "entao a potencia deve ser alta ou muito alta para aquecer a estufa."
        )
        self.label_regra_explicacao.setWordWrap(True)
        layout.addWidget(self.label_regra_explicacao)

    def _montar_dashboard(self):
        layout = QtWidgets.QVBoxLayout(self.tab_simulacao)

        form = QtWidgets.QGridLayout()
        self.spin_sp1 = QtWidgets.QDoubleSpinBox()
        self.spin_sp2 = QtWidgets.QDoubleSpinBox()
        self.spin_sp3 = QtWidgets.QDoubleSpinBox()
        for spin, valor in [(self.spin_sp1, 22.0), (self.spin_sp2, 28.0), (self.spin_sp3, 34.0)]:
            spin.setRange(15.0, 45.0)
            spin.setDecimals(1)
            spin.setValue(valor)
            spin.setSuffix(" C")

        self.combo_sp = QtWidgets.QComboBox()
        self.combo_sp.addItems(["SP1", "SP2", "SP3", "Manual"])
        self.spin_sp_manual = QtWidgets.QDoubleSpinBox()
        self.spin_sp_manual.setRange(15.0, 45.0)
        self.spin_sp_manual.setDecimals(1)
        self.spin_sp_manual.setValue(28.0)
        self.spin_sp_manual.setSuffix(" C")

        self.spin_temp_ini = QtWidgets.QDoubleSpinBox()
        self.spin_temp_ini.setRange(0.0, 60.0)
        self.spin_temp_ini.setDecimals(1)
        self.spin_temp_ini.setValue(18.0)
        self.spin_temp_ini.setSuffix(" C")

        self.spin_tempo = QtWidgets.QDoubleSpinBox()
        self.spin_tempo.setRange(60.0, 1200.0)
        self.spin_tempo.setDecimals(0)
        self.spin_tempo.setValue(300.0)
        self.spin_tempo.setSuffix(" s")

        self.spin_dt = QtWidgets.QDoubleSpinBox()
        self.spin_dt.setRange(0.1, 10.0)
        self.spin_dt.setDecimals(1)
        self.spin_dt.setValue(1.0)
        self.spin_dt.setSuffix(" s")

        form.addWidget(QtWidgets.QLabel("SP1"), 0, 0)
        form.addWidget(self.spin_sp1, 0, 1)
        form.addWidget(QtWidgets.QLabel("SP2"), 0, 2)
        form.addWidget(self.spin_sp2, 0, 3)
        form.addWidget(QtWidgets.QLabel("SP3"), 0, 4)
        form.addWidget(self.spin_sp3, 0, 5)

        form.addWidget(QtWidgets.QLabel("Setpoint usado"), 1, 0)
        form.addWidget(self.combo_sp, 1, 1)
        form.addWidget(QtWidgets.QLabel("SP manual"), 1, 2)
        form.addWidget(self.spin_sp_manual, 1, 3)
        form.addWidget(QtWidgets.QLabel("Temperatura inicial"), 1, 4)
        form.addWidget(self.spin_temp_ini, 1, 5)

        form.addWidget(QtWidgets.QLabel("Tempo total"), 2, 0)
        form.addWidget(self.spin_tempo, 2, 1)
        form.addWidget(QtWidgets.QLabel("Passo dt"), 2, 2)
        form.addWidget(self.spin_dt, 2, 3)

        self.btn_simular = QtWidgets.QPushButton("Simular setpoint selecionado")
        self.btn_simular_tres = QtWidgets.QPushButton("Simular SP1, SP2 e SP3")
        self.btn_exportar = QtWidgets.QPushButton("Exportar grafico atual")
        form.addWidget(self.btn_simular, 3, 0, 1, 2)
        form.addWidget(self.btn_simular_tres, 3, 2, 1, 2)
        form.addWidget(self.btn_exportar, 3, 4, 1, 2)

        layout.addLayout(form)

        self.label_valores = QtWidgets.QLabel("Resultados ainda nao simulados.")
        self.label_valores.setWordWrap(True)
        layout.addWidget(self.label_valores)

        self.canvas_resposta = MplCanvas(width=8, height=4)
        layout.addWidget(self.canvas_resposta)

    def _montar_resultados(self):
        layout = QtWidgets.QVBoxLayout(self.tab_resultados)
        self.tabela_metricas = QtWidgets.QTableWidget(0, 5)
        self.tabela_metricas.setHorizontalHeaderLabels(
            ["Caso", "SP (C)", "Tempo acomodacao (s)", "Sobressinal (C)", "Erro regime (C)"]
        )
        self.tabela_metricas.horizontalHeader().setStretchLastSection(True)
        layout.addWidget(self.tabela_metricas)

        self.canvas_comparacao = MplCanvas(width=8, height=4)
        layout.addWidget(self.canvas_comparacao)

        self.label_interpretacao = QtWidgets.QLabel(
            "Interpretacao: setpoints mais altos exigem maior potencia media do aquecedor. "
            "O controlador fuzzy aumenta a atuacao quando a temperatura esta abaixo da referencia "
            "e reduz a atuacao conforme a estufa se aproxima do valor desejado."
        )
        self.label_interpretacao.setWordWrap(True)
        layout.addWidget(self.label_interpretacao)

    def _conectar_sinais(self):
        self.btn_simular.clicked.connect(self._simular_setpoint_unico)
        self.btn_simular_tres.clicked.connect(self._simular_tres_setpoints)
        self.btn_exportar.clicked.connect(self._exportar_resposta)

    def _sp_selecionado(self) -> float:
        texto = self.combo_sp.currentText()
        if texto == "SP1":
            return self.spin_sp1.value()
        if texto == "SP2":
            return self.spin_sp2.value()
        if texto == "SP3":
            return self.spin_sp3.value()
        return self.spin_sp_manual.value()

    def _simular_setpoint_unico(self):
        sp = self._sp_selecionado()
        self.resultado_atual = simular_setpoint(
            sp=sp,
            temperatura_inicial=self.spin_temp_ini.value(),
            tempo_total=self.spin_tempo.value(),
            dt=self.spin_dt.value(),
        )
        self._plotar_resposta(self.resultado_atual, titulo=f"Resposta temporal para SP = {sp:.1f} C")
        self._atualizar_label_valores(self.resultado_atual, sp)

    def _simular_tres_setpoints(self):
        self.resultados_tres = simular_tres_setpoints(
            sp1=self.spin_sp1.value(),
            sp2=self.spin_sp2.value(),
            sp3=self.spin_sp3.value(),
            temperatura_inicial=self.spin_temp_ini.value(),
            tempo_total=self.spin_tempo.value(),
            dt=self.spin_dt.value(),
        )
        self._atualizar_tabela_metricas()
        self._plotar_comparacao()
        self.tabs.setCurrentWidget(self.tab_resultados)

    def _atualizar_label_valores(self, resultado: ResultadoSimulacao, sp: float):
        m = resultado.metricas
        potencia_final = resultado.potencia[-1]
        erro_final = resultado.erro[-1]
        delta_final = resultado.delta_erro[-1]
        self.label_valores.setText(
            f"SP = {sp:.2f} C | Temperatura final = {m['valor_final']:.2f} C | "
            f"Erro final = {erro_final:.2f} C | Delta erro final = {delta_final:.2f} C | "
            f"Potencia final = {potencia_final:.2f}% | "
            f"Tempo de acomodacao = {m['tempo_acomodacao']:.2f} s | "
            f"Sobressinal = {m['sobressinal']:.2f} C | "
            f"Erro em regime = {m['erro_regime']:.2f} C"
        )

    def _preencher_regras(self):
        matriz = matriz_regras_para_texto()
        self.tabela_regras.setRowCount(len(matriz) - 1)
        self.tabela_regras.setColumnCount(len(matriz[0]) - 1)
        self.tabela_regras.setHorizontalHeaderLabels(matriz[0][1:])
        self.tabela_regras.setVerticalHeaderLabels([linha[0] for linha in matriz[1:]])
        for i, linha in enumerate(matriz[1:]):
            for j, valor in enumerate(linha[1:]):
                item = QtWidgets.QTableWidgetItem(valor)
                item.setTextAlignment(QtCore.Qt.AlignCenter)
                self.tabela_regras.setItem(i, j, item)
        self.tabela_regras.resizeColumnsToContents()

    def _plotar_pertinencias(self):
        fig = self.canvas_pertinencia.fig
        fig.clear()
        axes = fig.subplots(3, 1)

        self._plotar_mfs(axes[0], MFS_ERRO, UNIVERSO_ERRO, "Erro = PV - SP (C)")
        self._plotar_mfs(axes[1], MFS_DELTA_ERRO, UNIVERSO_DELTA_ERRO, "Variacao do erro (C/amostra)")
        self._plotar_mfs(axes[2], MFS_SAIDA, UNIVERSO_SAIDA, "Potencia do aquecedor (%)")

        fig.tight_layout()
        self.canvas_pertinencia.draw()

    def _plotar_mfs(self, ax, mfs, universo, titulo):
        x = np.linspace(universo[0], universo[1], 400)
        for nome, mf in mfs.items():
            y = [mf.eval(v) for v in x]
            ax.plot(x, y, label=f"{nome} - {DESCRICAO_TERMOS.get(nome, '')}")
        ax.set_title(titulo)
        ax.set_ylim(-0.05, 1.05)
        ax.grid(True)
        ax.legend(fontsize=8, loc="best")

    def _plotar_resposta(self, resultado: ResultadoSimulacao, titulo: str):
        fig = self.canvas_resposta.fig
        fig.clear()
        ax = fig.add_subplot(111)
        ax.plot(resultado.tempo, resultado.temperatura, label="Temperatura")
        ax.plot(resultado.tempo, resultado.setpoint, linestyle="--", label="Setpoint")
        ax.set_xlabel("Tempo (s)")
        ax.set_ylabel("Temperatura (C)")
        ax.set_title(titulo)
        ax.grid(True)
        ax.legend()

        ax2 = ax.twinx()
        ax2.plot(resultado.tempo, resultado.potencia, linestyle=":", label="Potencia (%)")
        ax2.set_ylabel("Potencia (%)")

        fig.tight_layout()
        self.canvas_resposta.draw()

    def _plotar_comparacao(self):
        fig = self.canvas_comparacao.fig
        fig.clear()
        ax = fig.add_subplot(111)
        for nome, resultado in self.resultados_tres.items():
            ax.plot(resultado.tempo, resultado.temperatura, label=f"{nome} - SP {resultado.setpoint[0]:.1f} C")
            ax.plot(resultado.tempo, resultado.setpoint, linestyle="--", linewidth=0.8)
        ax.set_xlabel("Tempo (s)")
        ax.set_ylabel("Temperatura (C)")
        ax.set_title("Comparacao dos tres setpoints")
        ax.grid(True)
        ax.legend()
        fig.tight_layout()
        self.canvas_comparacao.draw()

    def _atualizar_tabela_metricas(self):
        self.tabela_metricas.setRowCount(len(self.resultados_tres))
        for i, (nome, resultado) in enumerate(self.resultados_tres.items()):
            m = resultado.metricas
            valores = [
                nome,
                f"{resultado.setpoint[0]:.2f}",
                f"{m['tempo_acomodacao']:.2f}",
                f"{m['sobressinal']:.2f}",
                f"{m['erro_regime']:.2f}",
            ]
            for j, valor in enumerate(valores):
                item = QtWidgets.QTableWidgetItem(valor)
                item.setTextAlignment(QtCore.Qt.AlignCenter)
                self.tabela_metricas.setItem(i, j, item)
        self.tabela_metricas.resizeColumnsToContents()

    def _exportar_resposta(self):
        if self.resultado_atual is None:
            QtWidgets.QMessageBox.warning(self, "Aviso", "Simule primeiro antes de exportar.")
            return
        caminho = OUTPUTS_DIR / "resposta_temporal_setpoint.png"
        self.canvas_resposta.fig.savefig(caminho, dpi=200)
        QtWidgets.QMessageBox.information(self, "Exportado", f"Grafico salvo em:\n{caminho}")

    def _exportar_pertinencias(self):
        caminho = OUTPUTS_DIR / "funcoes_pertinencia.png"
        self.canvas_pertinencia.fig.savefig(caminho, dpi=200)
        QtWidgets.QMessageBox.information(self, "Exportado", f"Grafico salvo em:\n{caminho}")


def main():
    app = QtWidgets.QApplication(sys.argv)
    janela = JanelaPrincipal()
    janela.resize(1100, 760)
    janela.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
