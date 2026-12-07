# Copia este archivo como config.py y llena tus datos.
# config.py está en .gitignore: NUNCA subas tus contraseñas a GitHub.

WIFI_SSID = "NOMBRE_DE_TU_RED"
WIFI_PASSWORD = "TU_CONTRASEÑA"

MQTT_BROKER = "192.168.1.100"   # IP de la PC donde corre Mosquitto
MQTT_PORT = 1883
MQTT_TOPIC = b"carro/pedro/control"
MQTT_CLIENT_ID = "esp32_carro"
