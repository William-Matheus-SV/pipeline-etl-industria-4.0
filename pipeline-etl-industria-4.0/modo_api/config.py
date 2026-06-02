# Armazena as credenciais do Banco de Dados (MySQL) e do Broker MQTT.

#Dados do Banco de Dados MySQL
DB_HOST = "localhost"
DB_USER = "root"
DB_PASSWORD = ""
DB_NAME = "pdai_industrial"

#Para quando for simular envio ou conexão de dados usando Broker MQTT
MQTT_BROKER = "localhost"
MQTT_PORT = 1883

# Para a o envio por HTTP (modo API)
API_URL = "http://localhost:5000" #exemplo
TIMEOUT = 30  # Tempo máximo de espera para respostas da API (em segundos)
INTERVALO_SEGUNDOS = 120  # Intervalo de tempo entre as execuções contínuas (em segundos)