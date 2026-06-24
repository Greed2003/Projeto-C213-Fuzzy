from typing import Optional
import json

try:
    import paho.mqtt.client as mqtt
except Exception:  # pragma: no cover
    mqtt = None


class ClienteMQTT:
    def __init__(self, broker: str = "test.mosquitto.org", porta: int = 1883, topico: str = "c213/grupo8/estufa"):
        self.broker = broker
        self.porta = porta
        self.topico = topico
        self.cliente: Optional[object] = None
        self.conectado = False

    def conectar(self) -> bool:
        if mqtt is None:
            self.conectado = False
            return False
        try:
            self.cliente = mqtt.Client()
            self.cliente.connect(self.broker, self.porta, keepalive=30)
            self.cliente.loop_start()
            self.conectado = True
            return True
        except Exception:
            self.conectado = False
            return False

    def publicar(self, dados: dict) -> bool:
        if not self.conectado or self.cliente is None:
            return False
        try:
            payload = json.dumps(dados, ensure_ascii=False)
            self.cliente.publish(self.topico, payload)
            return True
        except Exception:
            return False

    def desconectar(self) -> None:
        if self.cliente is not None:
            try:
                self.cliente.loop_stop()
                self.cliente.disconnect()
            except Exception:
                pass
        self.conectado = False
