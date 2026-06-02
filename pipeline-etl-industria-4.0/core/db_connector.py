# Contém as funções para conectar e executar queries no MySQL.
import mysql.connector
from mysql.connector import Error
import config

def obter_conexao():
    """Estabelece a conexão com o banco de dados MySQL usando as credenciais do config.py."""
    try:
        conexao = mysql.connector.connect(
            host=config.DB_HOST,
            user=config.DB_USER,
            password=config.DB_PASSWORD,
            database=config.DB_NAME
        )
        if conexao.is_connected():
            print("Conexão com o MySQL estabelecida com sucesso!")
            return conexao
    except Error as e:
        print(f"Erro ao conectar ao MySQL: {e}")
        return None