#include <WiFi.h>
#include <PubSubClient.h>
#include <LiquidCrystal_I2C.h>
#include <DHT.h>

// Configuracao WiFi/MQTT

const char* WIFI_SSID = "Wokwi-GUEST";
const char* WIFI_PASS = "";

const char* MQTT_BROKER = "test.mosquitto.org";
const int MQTT_PORT = 1883;

const char* TOPICO_DADOS = "c213/grupo8/estufa/dados";

WiFiClient espClient;
PubSubClient client(espClient);

// Pinos

const int PINO_AQUECEDOR = 25;
const int PINO_POTENCIOMETRO = 34;
const int PINO_DHT = 15;

// LCD e DHT22

LiquidCrystal_I2C lcd(0x27, 16, 2);

#define DHTTYPE DHT22
DHT dht(PINO_DHT, DHTTYPE);

// Variaveis do sistema

float setpoint = 28.0;
float temperatura = 18.0;
float temperaturaAmbiente = 18.0;

float erroAtual = 0.0;
float erroAnterior = 0.0;
float variacaoErro = 0.0;
float potencia = 0.0;

unsigned long tempoAnterior = 0;
const unsigned long intervalo = 1000;

// Funcoes de pertinencia

float triangular(float x, float a, float b, float c) {
  if (x <= a || x >= c) {
    return 0.0;
  }

  if (x == b) {
    return 1.0;
  }

  if (x > a && x < b) {
    return (x - a) / (b - a);
  }

  return (c - x) / (c - b);
}

float trapezoidal(float x, float a, float b, float c, float d) {
  if (x <= a || x >= d) {
    return 0.0;
  }

  if (x >= b && x <= c) {
    return 1.0;
  }

  if (x > a && x < b) {
    return (x - a) / (b - a);
  }

  return (d - x) / (d - c);
}

// Fuzzificacao do erro

void fuzzificarErro(float e, float pe[5]) {
  pe[0] = trapezoidal(e, -15, -15, -10, -5);  // MN
  pe[1] = triangular(e, -10, -5, 0);          // PN
  pe[2] = triangular(e, -3, 0, 3);            // ZE
  pe[3] = triangular(e, 0, 5, 10);            // PP
  pe[4] = trapezoidal(e, 5, 10, 15, 15);      // MP
}

// Fuzzificacao da variacao do erro

void fuzzificarVariacaoErro(float de, float pde[5]) {
  pde[0] = trapezoidal(de, -5, -5, -3, -1);  // MN
  pde[1] = triangular(de, -3, -1.5, 0);      // PN
  pde[2] = triangular(de, -1, 0, 1);         // ZE
  pde[3] = triangular(de, 0, 1.5, 3);        // PP
  pde[4] = trapezoidal(de, 1, 3, 5, 5);      // MP
}

// Saida fuzzy

float valorSaidaCentroide(int indice) {
  if (indice == 0) return 0.0;     // MB
  if (indice == 1) return 25.0;    // B
  if (indice == 2) return 50.0;    // M
  if (indice == 3) return 75.0;    // A
  return 100.0;                    // MA
}

// Controlador Fuzzy

float controladorFuzzy(float e, float de) {
  float pe[5];
  float pde[5];

  fuzzificarErro(e, pe);
  fuzzificarVariacaoErro(de, pde);

  int regras[5][5] = {
    {0, 0, 1, 1, 2},
    {0, 1, 1, 2, 3},
    {1, 1, 2, 3, 3},
    {1, 2, 3, 3, 4},
    {2, 3, 3, 4, 4}
  };

  float somaPesos = 0.0;
  float somaValores = 0.0;

  for (int i = 0; i < 5; i++) {
    for (int j = 0; j < 5; j++) {
      float ativacao = min(pe[i], pde[j]);
      int saida = regras[i][j];

      somaPesos += ativacao;
      somaValores += ativacao * valorSaidaCentroide(saida);
    }
  }

  if (somaPesos == 0.0) {
    return 0.0;
  }

  return somaValores / somaPesos;
}

// Potenciometro

float lerSetpointPotenciometro() {
  int leitura = analogRead(PINO_POTENCIOMETRO);

  float sp = map(leitura, 0, 4095, 220, 340) / 10.0;

  return sp;
}

// DHT22: temperatura da sala

float lerTemperaturaSala() {
  float temp = dht.readTemperature();

  if (isnan(temp)) {
    return temperaturaAmbiente;
  }

  return temp;
}

// Planta termica simulada

void atualizarPlanta(float u) {
  float dt = 1.0;
  float tauEstufa = 120.0;
  float ganhoMaxAquecedor = 24.0;

  float temperaturaEquilibrio;
  temperaturaEquilibrio = temperaturaAmbiente + ganhoMaxAquecedor * (u / 100.0);

  temperatura = temperatura + (dt / tauEstufa) * (temperaturaEquilibrio - temperatura);

  float ruido = random(-5, 6) / 100.0;
  temperatura = temperatura + ruido;

  if (temperatura < 10.0) {
    temperatura = 10.0;
  }

  if (temperatura > 50.0) {
    temperatura = 50.0;
  }
}

// Atuador: LED aquecedor

void atualizarAtuador(float u) {
  int pwm = map((int)u, 0, 100, 0, 255);

  if (pwm < 0) pwm = 0;
  if (pwm > 255) pwm = 255;

  analogWrite(PINO_AQUECEDOR, pwm);
}

// LCD

void atualizarLCD() {
  lcd.clear();

  lcd.setCursor(0, 0);
  lcd.print("SP:");
  lcd.print(setpoint, 1);
  lcd.print(" T:");
  lcd.print(temperatura, 1);

  lcd.setCursor(0, 1);
  lcd.print("Amb:");
  lcd.print(temperaturaAmbiente, 1);
  lcd.print(" U:");
  lcd.print(potencia, 0);
  lcd.print("%");
}

// WiFi

void conectarWiFi() {
  Serial.print("Conectando ao WiFi");

  WiFi.begin(WIFI_SSID, WIFI_PASS);

  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }

  Serial.println();
  Serial.println("WiFi conectado");
}

// MQTT

void conectarMQTT() {
  client.setServer(MQTT_BROKER, MQTT_PORT);

  while (!client.connected()) {
    Serial.print("Conectando ao MQTT... ");

    String clientId = "grupo8-fuzzy-esp32-";
    clientId += String(random(0xffff), HEX);

    if (client.connect(clientId.c_str())) {
      Serial.println("conectado");
    } else {
      Serial.print("falhou, rc=");
      Serial.println(client.state());
      delay(2000);
    }
  }
}

void publicarMQTT() {
  String payload = "{";
  payload += "\"setpoint\":";
  payload += String(setpoint, 2);
  payload += ",\"temperatura\":";
  payload += String(temperatura, 2);
  payload += ",\"temperatura_ambiente\":";
  payload += String(temperaturaAmbiente, 2);
  payload += ",\"erro\":";
  payload += String(erroAtual, 2);
  payload += ",\"variacao_erro\":";
  payload += String(variacaoErro, 2);
  payload += ",\"potencia\":";
  payload += String(potencia, 2);
  payload += "}";

  client.publish(TOPICO_DADOS, payload.c_str());
}

// Setup

void setup() {
  Serial.begin(115200);

  pinMode(PINO_AQUECEDOR, OUTPUT);
  pinMode(PINO_POTENCIOMETRO, INPUT);

  dht.begin();

  lcd.init();
  lcd.backlight();

  lcd.setCursor(0, 0);
  lcd.print("Controle Fuzzy");

  lcd.setCursor(0, 1);
  lcd.print("Estufa Grupo 8");

  delay(2000);
  lcd.clear();

  conectarWiFi();
  conectarMQTT();

  Serial.println("Sistema fuzzy iniciado");
  Serial.println("SP,TempEstufa,TempSala,Erro,VariacaoErro,Potencia");
}

// Loop principal

void loop() {
  if (!client.connected()) {
    conectarMQTT();
  }

  client.loop();

  unsigned long tempoAtual = millis();

  if (tempoAtual - tempoAnterior >= intervalo) {
    tempoAnterior = tempoAtual;

    erroAnterior = erroAtual;

    setpoint = lerSetpointPotenciometro();
    temperaturaAmbiente = lerTemperaturaSala();

    erroAtual = setpoint - temperatura;
    variacaoErro = erroAtual - erroAnterior;

    potencia = controladorFuzzy(erroAtual, variacaoErro);

    if (potencia < 0.0) {
      potencia = 0.0;
    }

    if (potencia > 100.0) {
      potencia = 100.0;
    }

    atualizarPlanta(potencia);
    atualizarAtuador(potencia);
    atualizarLCD();
    publicarMQTT();

    Serial.print(setpoint);
    Serial.print(",");
    Serial.print(temperatura);
    Serial.print(",");
    Serial.print(temperaturaAmbiente);
    Serial.print(",");
    Serial.print(erroAtual);
    Serial.print(",");
    Serial.print(variacaoErro);
    Serial.print(",");
    Serial.println(potencia);
  }
}