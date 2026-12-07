"""
Control remoto del robot desde la PC por MQTT.
Requiere: pip install paho-mqtt
Uso: python control_carro.py --broker 192.168.1.100
"""
import argparse

import paho.mqtt.client as mqtt

TOPIC = "carro/pedro/control"
COMANDOS = {"w": "avanzar", "s": "pausa", "1": "salir"}


def main():
    parser = argparse.ArgumentParser(description="Control del robot omnidireccional")
    parser.add_argument("--broker", default="localhost", help="IP del broker MQTT")
    parser.add_argument("--port", type=int, default=1883)
    args = parser.parse_args()

    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    client.connect(args.broker, args.port)
    client.loop_start()

    print("Comandos:", ", ".join(f"{k} = {v}" for k, v in COMANDOS.items()))
    while True:
        cmd = input("Comando: ").strip()
        if cmd not in COMANDOS:
            print("Comando no válido")
            continue
        client.publish(TOPIC, cmd)
        if cmd == "1":
            break

    client.loop_stop()
    client.disconnect()


if __name__ == "__main__":
    main()
