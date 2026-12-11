import json
import random
import threading
import time
from datetime import datetime, timezone

import paho.mqtt.client as mqtt


class MotorSimulator:
    def __init__(
        self,
        equip_code="MTR-USI-001",
        gateway_code="GW-USI-001",
        mqtt_broker="localhost",
        mqtt_port=1883,
        voltage_range=(360.0, 400.0),
        current_range=(6.0, 9.5),
        temperature_range=(40.0, 95.0),
        vibration_range=(0.1, 4.7),
        interval_seconds=3,
        profile_name="Default",
    ):
        self.equipment_code = equip_code
        self.gateway_code = gateway_code
        self.mqtt_broker = mqtt_broker
        self.mqtt_port = mqtt_port
        self.voltage_range = voltage_range
        self.current_range = current_range
        self.temperature_range = temperature_range
        self.vibration_range = vibration_range
        self.interval_seconds = interval_seconds
        self.profile_name = profile_name

        # Paho MQTT 2.x support with CallbackAPIVersion
        try:
            self.client = mqtt.Client(
                callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
                client_id=f"motor-{equip_code}",
            )
        except AttributeError:
            # Backward compatibility for Paho MQTT 1.x
            self.client = mqtt.Client(client_id=f"motor-{equip_code}")

        self.client.on_connect = self.on_connect
        self.topic = f"industry/machinery/{equip_code}"

    def on_connect(self, client, userdata, flags, rc, properties=None):
        if rc == 0:
            print(f"[MQTT][{self.equipment_code}] Connected successfully to {self.mqtt_broker}:{self.mqtt_port}")
        else:
            print(f"[MQTT][{self.equipment_code}] Connection failed with response code {rc}")

    # Para um motor industrial 5CV, 380V (Padrão ISO 20816)
    def generate_telemetry(self):
        return {
            "equipCode": self.equipment_code,      # Alinhado com Java DTO (equipCode) e EquipmentCodeGenerator (ex: MTR-USI-001)
            "gatewayCode": self.gateway_code,      # Alinhado com GatewayCodeGenerator (ex: GW-USI-001)
            "timestamp": datetime.now(timezone.utc).isoformat(),  # Formato ISO-8601 com Fuso UTC (+00:00)
            "readings": [
                {
                    "sensorCode": f"VOL-001-{self.equipment_code}",  # Alinhado com SensorCodeGenerator (VOL-001-MTR-USI-001)
                    "value": round(random.uniform(*self.voltage_range), 2),
                },
                {
                    "sensorCode": f"CUR-001-{self.equipment_code}",  # Alinhado com SensorCodeGenerator (CUR-001-MTR-USI-001)
                    "value": round(random.uniform(*self.current_range), 2),
                },
                {
                    "sensorCode": f"TEM-001-{self.equipment_code}",  # Alinhado com SensorCodeGenerator (TEM-001-MTR-USI-001)
                    "value": round(random.uniform(*self.temperature_range), 2),
                },
                {
                    "sensorCode": f"VIB-001-{self.equipment_code}",  # Alinhado com SensorCodeGenerator (VIB-001-MTR-USI-001)
                    "value": round(random.uniform(*self.vibration_range), 2),  # Vibração RMS (ISO 20816)
                },
            ],
        }

    def start(self, stop_event: threading.Event | None = None):
        self.client.connect(self.mqtt_broker, self.mqtt_port, 60)  # keepalive=60
        self.client.loop_start()

        print(f"[MotorSimulator] Starting {self.equipment_code} ({self.profile_name}) -> topic '{self.topic}'")

        try:
            while stop_event is None or not stop_event.is_set():
                telemetry = self.generate_telemetry()
                payload = json.dumps(telemetry)

                self.client.publish(self.topic, payload, qos=1)
                print(f"[PUBLISHED to {self.topic}] {payload}")

                if stop_event is not None:
                    stop_event.wait(self.interval_seconds)
                else:
                    time.sleep(self.interval_seconds)

        except KeyboardInterrupt:
            pass
        finally:
            print(f"[MotorSimulator] Stopping {self.equipment_code}...")
            self.client.loop_stop()
            self.client.disconnect()
            print(f"[MotorSimulator] {self.equipment_code} disconnected.")


if __name__ == "__main__":
    simulator = MotorSimulator()
    simulator.start()
