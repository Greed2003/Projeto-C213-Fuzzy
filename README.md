# Projeto C213 - Controle Fuzzy de Temperatura

Este repositório contém o segundo trabalho da disciplina C213. O projeto desenvolvido foi um sistema de controle inteligente com lógica fuzzy para controlar a temperatura de uma estufa/câmara térmica.

A ideia foi montar o fluxo completo do trabalho: escolha da aplicação, modelagem da planta, projeto do controlador fuzzy, simulação, código para ESP32 com MQTT e dashboard em Python.

## Aplicação escolhida

A aplicação escolhida foi o controle de temperatura de uma estufa.

O objetivo do sistema é manter a temperatura interna próxima ao setpoint definido pelo usuário. Para isso, o controlador fuzzy recebe o erro e a variação do erro, e calcula a potência do aquecedor em porcentagem.

## Variáveis do sistema

| Variável | Descrição | Faixa usada |
|---|---|---|
| Temperatura | Variável controlada | 15 a 45 °C |
| Potência do aquecedor | Variável manipulada | 0 a 100 % |
| Erro | PV - SP | -15 a 15 °C |
| Variação do erro | erro atual - erro anterior | -5 a 5 °C/amostra |
| Setpoints | Pontos de operação avaliados | 22, 28 e 34 °C |

## Lógica fuzzy

O controlador implementado é do tipo Mamdani.

O fluxo usado foi:

```text
entradas crisp -> fuzzificação -> inferência por regras -> agregação -> defuzzificação -> saída crisp
```

As entradas do controlador são:

```text
erro = PV - SP
variação do erro = erro atual - erro anterior
```

A saída é:

```text
potência do aquecedor em %
```

A defuzzificação foi feita pelo método do centroide.

## Termos linguísticos

Para erro e variação do erro:

| Termo | Significado |
|---|---|
| MN | Muito negativo |
| PN | Pouco negativo |
| ZE | Zero |
| PP | Pouco positivo |
| MP | Muito positivo |

Para a saída:

| Termo | Significado |
|---|---|
| MB | Muito baixa |
| B | Baixa |
| M | Média |
| A | Alta |
| MA | Muito alta |

## Tabela de regras

Linhas: variação do erro.  
Colunas: erro.  
Valores: potência do aquecedor.

| var erro / erro | MN | PN | ZE | PP | MP |
|---|---|---|---|---|---|
| MN | MA | MA | A | M | M |
| PN | MA | A | A | B | B |
| ZE | MA | A | M | B | MB |
| PP | A | A | M | B | MB |
| MP | M | M | B | MB | MB |

Interpretação: quando o erro é negativo, a temperatura está abaixo do setpoint, então a potência deve ser maior para aquecer a estufa. Quando o erro é positivo, a temperatura está acima do setpoint, então a potência deve ser reduzida.

## Estrutura do projeto

```text
Projeto-C213-Fuzzy/
│
├── main.py
├── README.md
├── requirements.txt
│
├── src/
│   ├── __init__.py
│   ├── fuzzy_controller.py
│   ├── planta.py
│   ├── metricas.py
│   ├── mqtt_client.py
│   └── simulacao.py
│
├── esp32/
│   └── controlador_fuzzy_esp32.ino
│
├── ui/
│   └── main_window.ui
│
├── scripts/
│   └── gerar_resultados.py
│
├── resultados/
│   └── metricas_tres_setpoints.csv
│
├── docs/
│   ├── RELATORIO_MODELO.md
│   └── prints/
│
└── outputs/
```

## Principais arquivos

### `main.py`

Arquivo principal da aplicação. Abre o dashboard em PyQt5, conecta os botões da interface e mostra os gráficos.

### `src/fuzzy_controller.py`

Contém a lógica do controlador fuzzy:

- funções de pertinência;
- fuzzificação;
- tabela de regras;
- inferência Mamdani;
- agregação;
- defuzzificação por centroide.

### `src/planta.py`

Contém a planta térmica simulada. Foi usada uma planta de primeira ordem para representar a resposta da temperatura da estufa ao aquecimento.

### `src/simulacao.py`

Executa a simulação em malha fechada para um setpoint ou para os três setpoints do trabalho.

### `src/metricas.py`

Calcula as métricas de desempenho:

- tempo de acomodação;
- sobressinal;
- erro em regime permanente;
- valor final da temperatura.

### `esp32/controlador_fuzzy_esp32.ino`

Código para ESP32 em C/C++. O código contém a mesma lógica fuzzy usada na simulação Python e inclui comunicação MQTT.

### `scripts/gerar_resultados.py`

Gera automaticamente gráficos e tabela de métricas para usar no relatório.

## Como executar o dashboard

No terminal, dentro da pasta do projeto:

```bash
python -m venv .venv
```

No Windows:

```bash
.venv\Scripts\activate
```

Depois instale as dependências:

```bash
pip install -r requirements.txt
```

Execute:

```bash
python main.py
```

## Como gerar os gráficos do relatório

```bash
python scripts/gerar_resultados.py
```

Esse comando gera:

```text
outputs/funcoes_pertinencia.png
outputs/resposta_tres_setpoints.png
resultados/metricas_tres_setpoints.csv
```

## Como usar o código no ESP32

Abra o arquivo:

```text
esp32/controlador_fuzzy_esp32.ino
```

Altere:

```cpp
const char* WIFI_SSID = "SEU_WIFI";
const char* WIFI_PASS = "SUA_SENHA";
```

O setpoint pode ser alterado pelo tópico MQTT:

```text
c213/grupo8/estufa/setpoint
```

A telemetria é publicada em:

```text
c213/grupo8/estufa/telemetria
```

## Bases usadas no desenvolvimento

O projeto foi desenvolvido com base nos materiais da disciplina:

- aulas de lógica fuzzy;
- material de controle fuzzy Mamdani no ESP32;
- exemplos de código fuzzy em Python.