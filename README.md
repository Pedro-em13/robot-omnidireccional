# Robot omnidireccional con evasión de obstáculos y control MQTT

Robot de 3 ruedas omnidireccionales basado en **ESP32 + MicroPython** que avanza de forma autónoma, detecta obstáculos con 3 sensores ultrasónicos y decide hacia dónde girar. Se arranca y se detiene de forma remota desde una PC por **WiFi usando MQTT**.

<!-- Agrega aquí una foto o GIF del robot funcionando: arrastra la imagen al editor de GitHub y pega el enlace que genera -->
<!-- ![Robot en funcionamiento](docs/robot.gif) -->

## Características

- Control remoto por MQTT (`w` avanzar, `s` pausa, `1` terminar) desde cualquier PC de la red.
- Máquina de estados no bloqueante: `PAUSA → AVANZANDO → ATRÁS → GIRANDO → AVANZANDO`.
- Evasión de obstáculos con 3 sensores HC-SR04 (frontal, izquierdo y derecho) y umbral de 30 cm.
- Filtro de lecturas falsas (< 2 cm) y tiempo de gracia de 500 ms tras cada giro.
- Compensación de velocidad por motor para mantener la trayectoria recta.
- Reconexión automática al broker MQTT.

## Arquitectura

```mermaid
flowchart LR
    PC["PC<br/>control_carro.py"] -- "publica w / s / 1" --> B[("Broker MQTT<br/>Mosquitto")]
    B -- "carro/pedro/control" --> E["ESP32<br/>MicroPython"]
    S1["HC-SR04 frontal"] --> E
    S2["HC-SR04 izquierdo"] --> E
    S3["HC-SR04 derecho"] --> E
    E -- "PWM + dirección" --> D["Puentes H"]
    D --> M["3 motores DC<br/>ruedas omni"]
```

## Máquina de estados

```mermaid
stateDiagram-v2
    [*] --> PAUSA
    PAUSA --> AVANZANDO: MQTT "w"
    AVANZANDO --> PAUSA: MQTT "s"
    AVANZANDO --> ATRAS: obstáculo < 30 cm
    ATRAS --> GIRANDO: 1 s de retroceso
    GIRANDO --> AVANZANDO: 1.04 s de giro
```

## Hardware

| Componente | Cantidad | Uso |
| --- | --- | --- |
| ESP32 DevKit | 1 | Controlador principal + WiFi |
| Motor DC con reductor | 3 | Tracción |
| Rueda omnidireccional | 3 | Movimiento holonómico |
| Puente H (driver de motor) | 2 | Control de dirección y velocidad (PWM) |
| Sensor ultrasónico HC-SR04 | 3 | Detección de obstáculos |
| Batería | 1 | Alimentación |

### Conexiones (pines GPIO del ESP32)

| Elemento | EN (PWM) | IN1 | IN2 |
| --- | --- | --- | --- |
| Motor frontal | 17 | 16 | 4 |
| Motor izquierdo | 33 | 15 | 5 |
| Motor derecho | 21 | 18 | 19 |

| Sensor | Trigger | Echo |
| --- | --- | --- |
| Frontal | 14 | 27 |
| Izquierdo | 13 | 12 |
| Derecho | 26 | 25 |

> Nota: el ECHO del HC-SR04 entrega 5 V; usa un divisor de voltaje para proteger el ESP32 (3.3 V).

## Estructura del repositorio

```
robot-omnidireccional-mqtt/
├── firmware/
│   ├── main.py              # Programa del ESP32
│   └── config.example.py    # Plantilla de WiFi y MQTT
└── control_pc/
    ├── control_carro.py     # Control desde la PC
    └── requirements.txt
```

## Cómo usarlo

1. **Broker MQTT:** instala [Mosquitto](https://mosquitto.org/download/) en tu PC y ejecútalo en el puerto 1883.
2. **Firmware:**
   - Flashea MicroPython en el ESP32.
   - Copia `firmware/config.example.py` como `config.py` y llena tu red WiFi y la IP de tu PC.
   - Sube al ESP32 `main.py`, `config.py` y la librería [`hcsr04.py`](https://github.com/rsc1975/micropython-hcsr04) (con Thonny o `mpremote`).
3. **Control desde la PC:**
   ```bash
   cd control_pc
   pip install -r requirements.txt
   python control_carro.py --broker 192.168.1.100
   ```
4. Escribe `w` para arrancar, `s` para pausar y `1` para terminar.

## Lo que aprendí

- Diseñar una máquina de estados no bloqueante con `ticks_ms()` en lugar de `sleep()` largos.
- Comunicación IoT con el patrón publicador/suscriptor de MQTT.
- Calibrar motores que no son idénticos para que el robot avance recto.
- Cinemática básica de una base omnidireccional de 3 ruedas.

## Mejoras futuras

- [ ] Control proporcional (PID) de velocidad con encoders en lugar de tiempos fijos de giro.
- [ ] Usar la cinemática inversa completa para moverse en cualquier dirección sin girar.
- [ ] Interfaz web o app móvil para el control.
- [ ] Mandar telemetría (distancias, estado) de regreso por MQTT.

## Autor

**Pedro Ernesto Martínez Morales** · Ingeniería Mecatrónica, Universidad Iberoamericana CDMX
[LinkedIn](https://www.linkedin.com/in/pedro-ernesto-martinez-morales-ba7b472b4)
