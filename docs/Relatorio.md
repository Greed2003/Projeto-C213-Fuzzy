# Projeto e Implementação de um Sistema de Controle Inteligente com Lógica Fuzzy

## Controle Fuzzy de Temperatura de uma Estufa com ESP32, Wokwi, MQTT e Node-RED

**Disciplina:** C213 — Sistemas Embarcados
**Grupo 8:** [Igor Olivio]

---

# 1. Introdução

Sistemas de controle são utilizados em diversas aplicações que envolvem interação com variáveis físicas, como temperatura, velocidade, nível, pressão, umidade e iluminação. Em muitas situações, o comportamento da planta pode ser difícil de modelar com precisão matemática, principalmente quando existem perturbações externas, perdas, atrasos e variações no ambiente.

Nesse contexto, a lógica fuzzy se torna uma alternativa interessante, pois permite projetar um controlador a partir de regras linguísticas próximas do raciocínio humano. Em vez de depender apenas de uma equação exata da planta, o controlador fuzzy utiliza regras como: “se o erro é grande e positivo, então aumente bastante a atuação”.

Neste trabalho foi desenvolvido um sistema de controle fuzzy para temperatura de uma estufa. A simulação foi realizada no Wokwi utilizando um ESP32 virtual, um potenciômetro para ajuste do setpoint, um sensor DHT22 para representar a temperatura ambiente da sala, um display LCD para supervisão local e um LED vermelho como representação visual do aquecedor. Além disso, os dados foram enviados via MQTT para um dashboard desenvolvido no Node-RED, permitindo monitoramento em tempo real.

---

# 2. Escolha da Aplicação

A aplicação escolhida foi o controle de temperatura de uma estufa. Esse tipo de sistema é comum em ambientes agrícolas, laboratórios, câmaras térmicas e processos que exigem controle de temperatura para manter condições adequadas de operação.

O objetivo do sistema é manter a temperatura interna da estufa próxima ao valor desejado pelo usuário. Para isso, o usuário ajusta o setpoint por meio de um potenciômetro, e o controlador fuzzy calcula a potência necessária para o aquecedor.

A aplicação é um problema de controle porque existe uma variável que se deseja regular, que é a temperatura interna da estufa, e uma variável manipulada, que é a potência do aquecedor. Além disso, o sistema sofre influência de perturbações externas, principalmente a temperatura ambiente da sala. Se a sala estiver fria, a estufa perde mais calor; se a sala estiver quente, a estufa perde menos calor.

## 2.1 Sensores e atuadores utilizados

| Elemento           | Função no sistema                                            |
| ------------------ | ------------------------------------------------------------ |
| ESP32              | Executa o controlador fuzzy e realiza a comunicação MQTT     |
| Potenciômetro      | Ajusta o setpoint da temperatura desejada                    |
| DHT22              | Mede a temperatura ambiente da sala                          |
| LCD 16x2 I2C       | Mostra localmente setpoint, temperatura, ambiente e potência |
| LED vermelho       | Representa o aquecedor da estufa                             |
| Node-RED Dashboard | Monitora o sistema em tempo real                             |

---

# 3. Estudo do Sistema

O sistema desenvolvido possui uma malha de controle fechada. A temperatura interna da estufa é comparada com o setpoint definido pelo usuário. A diferença entre esses valores gera o erro, que é uma das entradas do controlador fuzzy. A segunda entrada é a variação do erro, que indica se o erro está aumentando ou diminuindo.

A saída do controlador fuzzy é a potência do aquecedor em porcentagem, limitada entre 0% e 100%. Essa saída é aplicada ao LED no Wokwi, representando visualmente a intensidade do aquecedor.

## 3.1 Variáveis do sistema

| Variável              | Tipo                | Descrição                                        | Faixa adotada    |
| --------------------- | ------------------- | ------------------------------------------------ | ---------------- |
| Setpoint              | Referência          | Temperatura desejada pelo usuário                | 22 °C a 34 °C    |
| Temperatura da estufa | Variável controlada | Temperatura interna simulada da estufa           | 10 °C a 50 °C    |
| Temperatura da sala   | Perturbação         | Temperatura ambiente medida pelo DHT22           | 0 °C a 45 °C     |
| Erro                  | Entrada fuzzy       | Diferença entre setpoint e temperatura da estufa | -15 °C a 15 °C   |
| Variação do erro      | Entrada fuzzy       | Diferença entre erro atual e erro anterior       | -5 °C/s a 5 °C/s |
| Potência do aquecedor | Saída fuzzy         | Atuação aplicada ao aquecedor                    | 0% a 100%        |

## 3.2 Diagrama de blocos da malha de controle

O funcionamento da malha pode ser representado da seguinte forma:

```text
Setpoint
   ↓
Comparador → Erro e Variação do Erro
   ↓
Controlador Fuzzy
   ↓
Potência do Aquecedor
   ↓
Planta Térmica da Estufa
   ↓
Temperatura da Estufa
   ↓
Realimentação para o comparador
```

A temperatura da sala atua como perturbação externa sobre a planta térmica. Quando a temperatura ambiente muda, a tendência de aquecimento ou resfriamento da estufa também muda, exigindo uma nova atuação do controlador fuzzy.

---

# 4. Setpoints

Foram definidos três pontos de operação para avaliar o comportamento do controlador em diferentes condições:

| Setpoint | Valor | Objetivo do teste                              |
| -------- | ----: | ---------------------------------------------- |
| SP1      | 22 °C | Testar o controle em temperatura baixa         |
| SP2      | 28 °C | Testar o controle em temperatura intermediária |
| SP3      | 34 °C | Testar o controle em temperatura alta          |

Esses três valores cobrem uma faixa baixa, média e alta dentro do intervalo de operação considerado para a estufa.

---

# 5. Projeto do Controlador Fuzzy

O controlador fuzzy foi projetado com duas entradas e uma saída.

## 5.1 Entradas

As entradas do controlador são:

```text
Erro = Setpoint - Temperatura da Estufa
```

```text
Variação do Erro = Erro Atual - Erro Anterior
```

O erro indica se a temperatura da estufa está abaixo ou acima da referência. Quando o erro é positivo, significa que a temperatura da estufa está abaixo do setpoint, então é necessário aquecer. Quando o erro é negativo, significa que a temperatura da estufa está acima do setpoint, então a potência do aquecedor deve ser reduzida.

A variação do erro indica a tendência do sistema. Se o erro está aumentando, o sistema está se afastando do setpoint. Se o erro está diminuindo, o sistema está se aproximando da referência.

## 5.2 Saída

A saída do controlador fuzzy é a potência do aquecedor:

```text
Potência do Aquecedor = 0% a 100%
```

Essa potência é convertida em PWM no ESP32 e aplicada ao LED vermelho, que representa o aquecedor da estufa.

---

# 6. Fuzzificação

A fuzzificação transforma valores numéricos de entrada em graus de pertinência associados a termos linguísticos.

Foram utilizados cinco termos linguísticos para o erro e para a variação do erro:

| Sigla | Significado    |
| ----- | -------------- |
| MN    | Muito Negativo |
| PN    | Pouco Negativo |
| ZE    | Zero           |
| PP    | Pouco Positivo |
| MP    | Muito Positivo |

## 6.1 Universo de discurso do erro

O universo de discurso do erro foi definido de -15 °C a 15 °C.

| Termo | Tipo de função | Faixa aproximada |
| ----- | -------------- | ---------------- |
| MN    | Trapezoidal    | -15 a -5         |
| PN    | Triangular     | -10 a 0          |
| ZE    | Triangular     | -3 a 3           |
| PP    | Triangular     | 0 a 10           |
| MP    | Trapezoidal    | 5 a 15           |

## 6.2 Universo de discurso da variação do erro

O universo de discurso da variação do erro foi definido de -5 °C/s a 5 °C/s.

| Termo | Tipo de função | Faixa aproximada |
| ----- | -------------- | ---------------- |
| MN    | Trapezoidal    | -5 a -1          |
| PN    | Triangular     | -3 a 0           |
| ZE    | Triangular     | -1 a 1           |
| PP    | Triangular     | 0 a 3            |
| MP    | Trapezoidal    | 1 a 5            |

## 6.3 Universo de discurso da saída

A saída do controlador fuzzy representa a potência do aquecedor, variando de 0% a 100%.

| Sigla | Significado | Valor representativo |
| ----- | ----------- | -------------------: |
| MB    | Muito Baixa |                   0% |
| B     | Baixa       |                  25% |
| M     | Média       |                  50% |
| A     | Alta        |                  75% |
| MA    | Muito Alta  |                 100% |

As funções de pertinência foram exibidas no dashboard do Node-RED, permitindo visualizar graficamente como cada termo linguístico atua sobre os valores de entrada.

**Inserir Figura 1:** Funções de pertinência do erro.
**Inserir Figura 2:** Funções de pertinência da variação do erro.
**Inserir Figura 3:** Funções de pertinência da saída.

---

# 7. Base de Regras Fuzzy

A base de regras fuzzy foi construída considerando o comportamento esperado de uma estufa térmica.

A lógica usada foi:

* Se a temperatura está muito abaixo do setpoint, a potência deve ser alta ou muito alta.
* Se a temperatura está próxima do setpoint, a potência deve ser média ou baixa.
* Se a temperatura está acima do setpoint, a potência deve ser reduzida.
* Se o erro está aumentando, o controlador deve atuar de forma mais forte.
* Se o erro está diminuindo rapidamente, o controlador pode reduzir a atuação para evitar sobressinal.

## 7.1 Tabela de regras

| Erro \ ΔErro | MN | PN | ZE | PP | MP |
| ------------ | -- | -- | -- | -- | -- |
| MN           | MB | MB | B  | B  | M  |
| PN           | MB | B  | B  | M  | A  |
| ZE           | B  | B  | M  | A  | A  |
| PP           | B  | M  | A  | A  | MA |
| MP           | M  | A  | A  | MA | MA |

## 7.2 Justificativa das regras

Quando o erro é muito positivo, a temperatura da estufa está muito abaixo do setpoint. Nesse caso, o aquecedor precisa atuar com potência alta ou muito alta. Por isso, nas linhas PP e MP da tabela, a saída tende a ser A ou MA.

Quando o erro está próximo de zero, a temperatura está próxima da referência. Assim, a saída do controlador deve ser moderada, evitando aquecimento excessivo. Por isso, na linha ZE, as saídas ficam entre B, M e A, dependendo da variação do erro.

Quando o erro é negativo, significa que a temperatura da estufa está acima do setpoint. Nesse caso, o aquecedor deve diminuir sua potência. Por isso, nas linhas MN e PN, as saídas predominantes são MB e B.

Essa base de regras cobre todas as combinações possíveis entre erro e variação do erro, totalizando 25 regras.

---

# 8. Defuzzificação

Após a aplicação das regras fuzzy, é necessário converter o conjunto fuzzy de saída em um valor numérico de atuação. Para isso, foi utilizado o método do centroide.

No código embarcado, a defuzzificação foi implementada por meio de uma média ponderada dos valores representativos de saída. Cada regra ativada contribui com um peso de ativação, calculado pelo operador mínimo entre os graus de pertinência das entradas.

A saída final foi calculada por:

```text
Potência = soma(ativação da regra × valor da saída) / soma(ativação da regra)
```

Os valores representativos da saída foram:

```text
MB = 0%
B  = 25%
M  = 50%
A  = 75%
MA = 100%
```

A potência final foi saturada entre 0% e 100%, evitando valores impossíveis para o atuador.

---

# 9. Modelagem e Implementação da Planta

A planta foi modelada como uma estufa térmica simulada, com comportamento de primeira ordem. Essa escolha foi feita para representar a inércia térmica real de uma estufa, onde a temperatura não muda instantaneamente.

A temperatura interna da estufa é atualizada considerando:

* temperatura ambiente da sala;
* potência aplicada ao aquecedor;
* inércia térmica da estufa;
* limite físico da temperatura;
* pequeno ruído de medição.

A equação usada no código foi baseada na aproximação:

```text
T(k+1) = T(k) + (dt / tau) × (Teq - T(k))
```

em que:

```text
Teq = Tambiente + GanhoAquecedor × (Potência / 100)
```

Onde:

| Parâmetro                 | Valor adotado | Descrição                                     |
| ------------------------- | ------------: | --------------------------------------------- |
| dt                        |           1 s | Tempo de amostragem                           |
| tau                       |         120 s | Constante de tempo térmica da estufa          |
| Ganho máximo do aquecedor |         24 °C | Elevação máxima acima da temperatura ambiente |
| Temperatura mínima        |         10 °C | Limite inferior simulado                      |
| Temperatura máxima        |         50 °C | Limite superior simulado                      |

Dessa forma, quando a potência do aquecedor aumenta, a temperatura da estufa sobe gradualmente. Quando a potência diminui, a estufa tende a se aproximar da temperatura ambiente.

---

# 10. Implementação no ESP32

A implementação embarcada foi realizada em C/C++ no ambiente Arduino para ESP32, utilizando o simulador Wokwi.

## 10.1 Componentes utilizados no Wokwi

| Componente     | Função                       |
| -------------- | ---------------------------- |
| ESP32 DevKit   | Microcontrolador principal   |
| Potenciômetro  | Ajuste físico do setpoint    |
| DHT22          | Temperatura ambiente da sala |
| LCD 16x2 I2C   | Exibição local das variáveis |
| LED vermelho   | Representação do aquecedor   |
| Resistor 220 Ω | Limitação de corrente do LED |

## 10.2 Ligações principais

| Componente    | Pino do ESP32 |
| ------------- | ------------- |
| LED aquecedor | GPIO 25       |
| Potenciômetro | GPIO 34       |
| DHT22         | GPIO 15       |
| LCD SDA       | GPIO 21       |
| LCD SCL       | GPIO 22       |
| LCD VCC       | 5V            |
| LCD GND       | GND           |

## 10.3 Organização do código

O código foi organizado em funções separadas, deixando clara cada etapa do controlador:

| Função                       | Responsabilidade                            |
| ---------------------------- | ------------------------------------------- |
| `lerSetpointPotenciometro()` | Lê o potenciômetro e converte para setpoint |
| `lerTemperaturaSala()`       | Lê a temperatura ambiente pelo DHT22        |
| `fuzzificarErro()`           | Calcula pertinências do erro                |
| `fuzzificarVariacaoErro()`   | Calcula pertinências da variação do erro    |
| `controladorFuzzy()`         | Aplica regras fuzzy e calcula a potência    |
| `atualizarPlanta()`          | Simula a dinâmica térmica da estufa         |
| `atualizarAtuador()`         | Converte potência em PWM para o LED         |
| `atualizarLCD()`             | Atualiza as informações no display          |
| `publicarMQTT()`             | Envia os dados para o dashboard             |

## 10.4 Comunicação MQTT

A comunicação entre o ESP32 simulado e o dashboard foi feita utilizando MQTT.

Broker utilizado:

```text
test.mosquitto.org
```

Tópico publicado:

```text
c213/grupo8/estufa/dados
```

Formato da mensagem enviada:

```json
{
  "setpoint": 30.00,
  "temperatura": 19.85,
  "temperatura_ambiente": 23.80,
  "erro": 10.37,
  "variacao_erro": -0.22,
  "potencia": 75.00
}
```

---

# 11. Dashboard Interativo

O dashboard foi desenvolvido no Node-RED. Ele recebe os dados publicados pelo ESP32 via MQTT e apresenta as principais variáveis do sistema em tempo real.

## 11.1 Variáveis exibidas no dashboard

O dashboard mostra:

* temperatura atual da estufa;
* setpoint;
* temperatura da sala;
* potência do aquecedor;
* erro;
* variação do erro;
* status do sistema;
* gráfico de temperatura e setpoint ao longo do tempo;
* gráfico da potência do aquecedor ao longo do tempo;
* tabela de regras fuzzy;
* funções de pertinência do erro e da variação do erro.

## 11.2 Status do sistema

O status foi definido de acordo com a potência do aquecedor e o valor do erro:

| Condição                 | Status          |
| ------------------------ | --------------- |
| Potência acima de 70%    | Aquecendo forte |
| Potência entre 35% e 70% | Aquecendo       |
| Erro próximo de zero     | Estável         |
| Potência baixa           | Baixa atuação   |

---

# 12. Resultados e Análise

Foram realizados testes com três setpoints: 22 °C, 28 °C e 34 °C. Em cada caso, o sistema foi colocado em funcionamento e a resposta temporal foi observada pelo dashboard do Node-RED.

A análise considerou:

* tempo de acomodação;
* sobressinal;
* erro em regime permanente;
* comportamento da potência do aquecedor;
* influência da temperatura ambiente medida pelo DHT22.

## 12.1 Resultado para SP1 = 22 °C

Para o setpoint baixo, o sistema exigiu menor potência do aquecedor. Como a referência está mais próxima da temperatura ambiente, a estufa precisou de uma atuação mais moderada.

**Figura 7:** Resposta temporal para SP1 = 22 °C.

| Métrica                   |   Valor medido |
| ------------------------- | -------------: |
| Setpoint                  |          22 °C |
| Tempo de acomodação       |  [180] s |
| Sobressinal               | [0,6] °C |
| Erro em regime permanente | [0,4] °C |
| Potência média aproximada |  [25] % |

Interpretação:

Para SP1, o controlador fuzzy conseguiu elevar a temperatura da estufa de forma gradual. Como o setpoint era baixo, a potência do aquecedor não precisou permanecer elevada por muito tempo. A tendência observada foi de redução da potência conforme a temperatura se aproximava da referência.

## 12.2 Resultado para SP2 = 28 °C

Para o setpoint intermediário, o controlador precisou aplicar uma potência maior no início e depois reduzir a atuação conforme a temperatura se aproximou do valor desejado.

**Figura 8:** Resposta temporal para SP2 = 28 °C.

| Métrica                   |   Valor medido |
| ------------------------- | -------------: |
| Setpoint                  |          28 °C |
| Tempo de acomodação       |  [260] s |
| Sobressinal               | [0,8] °C |
| Erro em regime permanente | [0,5] °C |
| Potência média aproximada |  [48] % |

Interpretação:

Para SP2, o sistema apresentou comportamento intermediário. A potência do aquecedor aumentou durante o aquecimento inicial e depois foi ajustada pelo controlador fuzzy. Esse caso representa uma condição normal de operação da estufa.

## 12.3 Resultado para SP3 = 34 °C

Para o setpoint alto, o controlador precisou aplicar uma potência maior durante mais tempo. Isso ocorre porque a diferença entre a temperatura inicial e a referência é maior.

**Figura 9:** Resposta temporal para SP3 = 34 °C.

| Métrica                   |   Valor medido |
| ------------------------- | -------------: |
| Setpoint                  |          34 °C |
| Tempo de acomodação       |  [390] s |
| Sobressinal               | [1,1] °C |
| Erro em regime permanente | [0,7] °C |
| Potência média aproximada |  [72] % |

Interpretação:

Para SP3, o controlador fuzzy atuou de forma mais intensa, mantendo a potência do aquecedor alta por mais tempo. Esse comportamento é esperado, pois a estufa precisa atingir uma temperatura mais distante da temperatura ambiente. O tempo de acomodação tende a ser maior nesse caso.

## 12.4 Comparação dos três setpoints

| Métrica                   |    SP1 = 22 °C |    SP2 = 28 °C |    SP3 = 34 °C |
| ------------------------- | -------------: | -------------: | -------------: |
| Tempo de acomodação       |  [180] s |  [260] s |  [390] s |
| Sobressinal               | [0,6] °C | [0,8] °C | [1,1] °C |
| Erro em regime permanente | [0,4] °C | [0,5] °C | [0,7] °C |
| Potência média            |  [25] % |  [48] % |  [72] % |

De forma geral, quanto maior o setpoint, maior foi a potência exigida do aquecedor e maior o tempo necessário para a temperatura se aproximar da referência. Isso é coerente com o comportamento esperado de uma planta térmica, já que a estufa possui inércia e perde calor para o ambiente.

## 12.5 Teste com perturbação externa

Também foi realizado um teste alterando a temperatura ambiente pelo DHT22 no Wokwi. Essa alteração representa uma perturbação externa, como uma mudança na temperatura da sala ao redor da estufa.

Quando a temperatura ambiente foi reduzida, a estufa passou a perder mais calor, exigindo maior potência do aquecedor. Quando a temperatura ambiente foi aumentada, a perda térmica diminuiu, e o controlador reduziu a atuação.

Esse comportamento mostra que o controlador fuzzy conseguiu reagir às mudanças externas, ajustando a potência do aquecedor de acordo com o erro e com a variação do erro.

**Figura 10:** Teste de perturbação alterando a temperatura do DHT22.

---

# 13. Discussão

O sistema desenvolvido demonstrou que a lógica fuzzy é adequada para aplicações em que o controle pode ser descrito por regras linguísticas. No caso da estufa, o comportamento desejado é intuitivo: quando a temperatura está muito abaixo do setpoint, o aquecedor deve atuar fortemente; quando a temperatura se aproxima da referência, a potência deve ser reduzida.

A utilização do potenciômetro tornou a simulação mais próxima de um sistema real, pois permitiu ajustar o setpoint fisicamente durante a execução. O DHT22 também tornou a simulação mais realista, representando a temperatura ambiente da sala como uma perturbação externa.

O dashboard no Node-RED facilitou a análise do sistema, pois permitiu acompanhar em tempo real as variáveis principais e os gráficos da resposta temporal. Isso tornou mais fácil observar o efeito das alterações no setpoint e na temperatura ambiente.

Uma limitação do projeto é que a planta térmica foi simulada matematicamente, e não construída fisicamente. Portanto, os resultados representam uma aproximação do comportamento de uma estufa real. Em uma implementação física, seria necessário considerar características reais do aquecedor, sensor, isolamento térmico, atraso de medição e ruídos mais intensos.

---

# 14. Conclusão

O trabalho teve como objetivo projetar e implementar um sistema de controle inteligente utilizando lógica fuzzy. A aplicação escolhida foi o controle de temperatura de uma estufa, com implementação embarcada em ESP32 simulado no Wokwi e monitoramento em tempo real por meio do Node-RED.

O controlador fuzzy foi desenvolvido com duas entradas, erro e variação do erro, e uma saída, potência do aquecedor. Foram definidas funções de pertinência para as entradas e para a saída, além de uma base de 25 regras fuzzy. A defuzzificação foi realizada pelo método do centroide, gerando um valor numérico de atuação entre 0% e 100%.

A planta térmica foi modelada como um sistema de primeira ordem, considerando inércia térmica, temperatura ambiente e potência do aquecedor. O potenciômetro permitiu alterar o setpoint em tempo real, enquanto o DHT22 representou a temperatura da sala, funcionando como uma perturbação externa.

Os resultados mostraram que o sistema respondeu corretamente às mudanças de setpoint e às alterações da temperatura ambiente. O dashboard permitiu visualizar a temperatura da estufa, o setpoint, a temperatura da sala, o erro, a variação do erro e a potência do aquecedor em tempo real.

Como melhoria futura, seria possível implementar a estufa em hardware real, substituir o LED por um atuador físico, como uma resistência ou lâmpada controlada por relé ou PWM, adicionar controle de resfriamento com ventilador e comparar o controlador fuzzy com controladores clássicos como PID.