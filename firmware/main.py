"""
Robot omnidireccional de 3 ruedas con evasión de obstáculos y control por MQTT.
Plataforma: ESP32 con MicroPython.

Comandos MQTT (tópico definido en config.py):
    w -> avanzar (modo autónomo con evasión de obstáculos)
    s -> pausa
    1 -> terminar programa
"""
from machine import Pin, PWM
from hcsr04 import HCSR04
import utime
from umqtt.simple import MQTTClient
import network

import config  # WIFI_SSID, WIFI_PASSWORD, MQTT_BROKER, MQTT_PORT, MQTT_TOPIC, MQTT_CLIENT_ID


# ================= WIFI =================
def conectar_wifi():
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)
    wlan.connect(config.WIFI_SSID, config.WIFI_PASSWORD)

    while not wlan.isconnected():
        utime.sleep_ms(500)

    print("WiFi conectado:", wlan.ifconfig())


conectar_wifi()


# ================= CLASE MOTOR =================
class Motor:
    """Motor DC controlado con puente H (EN = PWM, IN1/IN2 = dirección)."""

    def __init__(self, en, in1, in2):
        self.in1 = Pin(in1, Pin.OUT)
        self.in2 = Pin(in2, Pin.OUT)
        self.pwm = PWM(Pin(en))
        self.pwm.freq(1000)

    def mover(self, velocidad):
        """velocidad en rango -1023..1023 (signo = dirección)."""
        v = min(abs(velocidad), 1023)

        if velocidad > 0:
            self.in1.on()
            self.in2.off()
            self.pwm.duty(v)
        elif velocidad < 0:
            self.in1.off()
            self.in2.on()
            self.pwm.duty(v)
        else:
            self.in1.off()
            self.in2.off()
            self.pwm.duty(0)


# ================= ESTADOS =================
PAUSA = 0
AVANZANDO = 1
GIRANDO = 2
ATRAS = 3

ESTADO = PAUSA
SALIR = False

UMBRAL = 30  # cm: distancia mínima a un obstáculo

giro_actual = ""
giro_inicio = utime.ticks_ms()
tiempo_ignorar_sensor = utime.ticks_ms()
tiempo_retroceso = utime.ticks_ms()


# ================= MQTT CALLBACK =================
def on_mensaje(topic, msg):
    global ESTADO, SALIR, tiempo_ignorar_sensor
    print("MQTT:", msg)

    if msg == b"w":
        tiempo_ignorar_sensor = utime.ticks_ms()
        ESTADO = AVANZANDO
    elif msg == b"s":
        ESTADO = PAUSA
    elif msg == b"1":
        SALIR = True


# ================= SENSORES ULTRASÓNICOS =================
sensor_front = HCSR04(trigger_pin=14, echo_pin=27)
sensor_left = HCSR04(trigger_pin=13, echo_pin=12)
sensor_right = HCSR04(trigger_pin=26, echo_pin=25)

# ================= MOTORES =================
motor_frente = Motor(17, 16, 4)
motor_izq = Motor(33, 15, 5)
motor_der = Motor(21, 18, 19)


# ================= MOVIMIENTOS =================
# Los valores 367 / 352 compensan diferencias entre motores (calibración empírica).
def detener():
    motor_frente.mover(0)
    motor_izq.mover(0)
    motor_der.mover(0)


def delante():
    motor_frente.mover(0)
    motor_izq.mover(-367)
    motor_der.mover(350)


def atras():
    motor_frente.mover(0)
    motor_izq.mover(367)
    motor_der.mover(-350)


def girar_derecha():
    motor_frente.mover(-350)
    motor_izq.mover(-350)
    motor_der.mover(-352)


def girar_izquierda():
    motor_frente.mover(350)
    motor_izq.mover(350)
    motor_der.mover(352)


def decidir_giro():
    """Mide ambos lados y elige hacia dónde girar."""
    global ESTADO, giro_inicio, giro_actual
    try:
        d_izq = sensor_left.distance_cm()
        utime.sleep_ms(50)
        d_der = sensor_right.distance_cm()
        print("Midiendo lados - I:", d_izq, " D:", d_der)

        if d_izq > UMBRAL:
            giro_actual = "IZQ"
        elif d_der > UMBRAL:
            giro_actual = "DER"
        else:
            giro_actual = "DER"  # todo bloqueado: girar a la derecha

        print("Girando:", giro_actual)
        giro_inicio = utime.ticks_ms()
        ESTADO = GIRANDO
    except OSError:
        ESTADO = AVANZANDO


# ================= MQTT =================
client = MQTTClient(config.MQTT_CLIENT_ID, config.MQTT_BROKER, config.MQTT_PORT)
client.set_callback(on_mensaje)
client.connect()
client.subscribe(config.MQTT_TOPIC)

print("Sistema listo")

# ================= MÁQUINA DE ESTADOS =================
while not SALIR:
    try:
        client.check_msg()
    except OSError:
        print("MQTT desconectado, reconectando...")
        try:
            client.connect()
            client.subscribe(config.MQTT_TOPIC)
        except OSError:
            pass

    if ESTADO == AVANZANDO:
        delante()
        # Tiempo de gracia de 500 ms tras arrancar o girar
        if utime.ticks_diff(utime.ticks_ms(), tiempo_ignorar_sensor) > 500:
            try:
                dist_f = sensor_front.distance_cm()
                if 2 < dist_f < UMBRAL:  # < 2 cm se considera ruido
                    print("Obstáculo detectado a:", dist_f, "cm")
                    detener()
                    utime.sleep_ms(200)
                    tiempo_retroceso = utime.ticks_ms()
                    ESTADO = ATRAS
            except OSError:
                pass

    elif ESTADO == ATRAS:
        atras()
        if utime.ticks_diff(utime.ticks_ms(), tiempo_retroceso) > 1000:
            detener()
            utime.sleep_ms(200)
            decidir_giro()

    elif ESTADO == GIRANDO:
        if giro_actual == "IZQ":
            girar_izquierda()
        else:
            girar_derecha()

        if utime.ticks_diff(utime.ticks_ms(), giro_inicio) > 1040:
            detener()
            print("Giro completado, avanzando...")
            tiempo_ignorar_sensor = utime.ticks_ms()
            ESTADO = AVANZANDO

    elif ESTADO == PAUSA:
        detener()

    utime.sleep_ms(50)

detener()
client.disconnect()
print("Programa terminado")
