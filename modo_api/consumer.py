# Vai consumir os dados da FastAPI existente
# Vai chamar meu ETL
# --- Lista das Funções ---
# FUNÇÃO 1: Obter último timestamp processado
# FUNÇÃO 2: Consumir todo o histórico (primeira execução)
# FUNÇÃO 3: Consumir apenas dados NOVOS (incremental)
# FUNÇÃO 4: Execução contínua (a cada 2 minutos)
import datetime
import sys
import os
# Adiciona a pasta raiz ao path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import requests
import time
from core.processor import (garantir_tabelas_no_banco, processar_ingestao_bronze,
                       processar_bronze_para_prata, processar_prata_para_ouro)
from core.db_connector import obter_conexao

# Importa configuração local
from .config import API_URL, TIMEOUT, INTERVALO_SEGUNDOS

# =============================================
# CONFIGURAÇÃO DA API EXISTENTE
# =============================================
API_URL = ""  # Coloque aqui a URL da sua FastAPI

# Endpoint para obter os dados dos sensores
# Usar os dados da API
# GETs e POSTs para consumir os dados da API e processar via ETL
ENDPOINT_HISTORICO = "/dados-sensores"
ENDPOINT_NOVOS_DADOS = "/novos-dados-sensores"
ENDPOINT_RECENTES = "/dados-sensores-recentes"

# =============================================
# FUNÇÃO 1: Obter último timestamp processado
# =============================================

def obter_ultimo_timestamp():
    # Conecta ao banco de dados e obtém o último timestamp processado
    conexao = obter_conexao()
    if not conexao:
        print("Erro: Não foi possível conectar ao banco de dados para obter o último timestamp.")
        return None

    cursor = conexao.cursor()
    try:
        cursor.execute("SELECT MAX(timestamp) FROM bronze")
        resultado = cursor.fetchone()

        if resultado and resultado[0]:
            print(f"Último timestamp processado: {resultado[0]}")
            return resultado[0]
        else:
            print("Nenhum timestamp encontrado na tabela bronze. Iniciando do início.")
            return None

    except Exception as e:
        print(f"Erro ao obter o último timestamp: {e}")
        return None
    finally:
        cursor.close()
        conexao.close()

# =============================================
# FUNÇÃO 2: Consumir todo o histórico (primeira execução)
# =============================================

def consumir_historico(limite=10000):
    print("Iniciando consumo do histórico de dados...")
    try:
        response = requests.get(f"{API_URL}{ENDPOINT_HISTORICO}", params={
                                "limite": limite}, timeout=30)
        if response.status_code == 200:
            dados = response.json()
            registros = dados if isinstance(
                dados, list) else dados.get("registros", [])

            print(f"Total de registros obtidos: {len(registros)}")

            for i, registro in enumerate(registros, 1):
                if i % 100 == 0:
                    print(
                        f"Processando registro {i+1}/{len(registros)}: {registro}")
                processar_ingestao_bronze(registro)
                processar_bronze_para_prata(registro)

            print("Consumo do histórico concluído.")
            processar_prata_para_ouro()
        else:
            print(
                f"Erro ao obter o histórico: {response.status_code} - {response.text}")

    except requests.exceptions.RequestException as e:
        print(f"Erro de conexão ao consumir o histórico: {e}")

# =============================================
# FUNÇÃO 3: Consumir apenas dados NOVOS (incremental)
# =============================================

def consumir_novos():
    print("Iniciando consumo de novos dados...")
    
    # Pega o último timestamp processado
    ultimo_timestamp = obter_ultimo_timestamp()
    
    # Se NÃO tem histórico, faz carga completa primeiro
    if ultimo_timestamp is None:
        print(" Nenhum dado encontrado. Executando carga histórica primeiro...")
        consumir_historico()
        return
    
    print(f" Buscando dados novos desde: {ultimo_timestamp}")
    
    try:
        response = requests.get(f"{API_URL}/dados-sensores-recentes?limite=1000", timeout=30)
        
        if response.status_code == 200:
            dados = response.json()
            registros = dados if isinstance(dados, list) else dados.get("registros", [])
            
            # Filtra apenas registros mais recentes
            novos = []
            for r in registros:
                timestamp_str = r.get("timestamp_str")
                if timestamp_str:
                    try:
                        timestamp_registro = datetime.fromisoformat(timestamp_str)
                        if timestamp_registro > ultimo_timestamp:
                            novos.append(r)
                    except ValueError as e:
                        print(f"Erro ao converter timestamp: {timestamp_str} - {e}")
                        pass
            
            if not novos:
                print("Nenhum novo dado encontrado.")
                return
            
            print(f"Total de novos registros: {len(novos)}")
            
            for i, registro in enumerate(novos, 1):
                print(f"   Processando novo registro {i}/{len(novos)}")
                processar_ingestao_bronze(registro)
                processar_bronze_para_prata(registro)
            
            print("Recalculando KPIs da Ouro...")
            processar_prata_para_ouro()
            print("Consumo de novos dados concluído.")
            
        else:
            print(f"Erro ao obter novos dados: {response.status_code} - {response.text}")
            
    except requests.exceptions.RequestException as e:
        print(f"Erro de conexão ao consumir novos dados: {e}")
    except Exception as e:
        print(f"Erro inesperado: {e}")
            
# =============================================
# FUNÇÃO 4: Execução contínua (a cada 2 minutos)
# =============================================

def execucao_continua(intervalo=120):
    print(f"Iniciando execução contínua {intervalo}...")
    
    #Loop infinito para execução contínua
    contador = 0
    try:
        while True:
            contador += 1
            print(f"\nExecução contínua - Iteração {contador} - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
            consumir_novos()
            print(f"Aguardando {intervalo} segundos para a próxima execução...")
            time.sleep(intervalo)
    except KeyboardInterrupt:
        print("Execução contínua interrompida pelo usuário.")

# =============================================
# FUNÇÃO 5: Consumir apenas os mais recentes (teste rápido)
# =============================================

def consumir_recentes(limite=100):
    print(f"\nBuscando últimos {limite} registros...")
    
    try:
        response = requests.get(f"{API_URL}/dados-sensores?limite={limite}", timeout=30)
        
        if response.status_code == 200:
            dados = response.json()
            registros = dados if isinstance(dados, list) else dados.get("registros", [])
            
            print(f"Obtidos {len(registros)} registros.")
            
            for i, registro in enumerate(registros, 1):
                print(f"\nProcessando {i}/{len(registros)}")
                processar_ingestao_bronze(registro)
                processar_bronze_para_prata(registro)
            
            print("\nCalculando KPIs...")
            processar_prata_para_ouro()
        else:
            print(f"Erro: {response.status_code}")
            
    except Exception as e:
        print(f"Erro: {e}")
        