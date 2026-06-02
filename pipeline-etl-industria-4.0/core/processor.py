# Aqui ficam os processos para cada etapa do ETL
# --- Lista de funções ---
# --- 1. Função de Criação automática das tableas ---
# --- 2. Ingestão automática para a camada Bronze (Recebe os dados do MQTT e salva o JSON bruto) ---
# --- 3. Lógica de tratamento e validação (Bronze para Prata) ---
# --- 3.1 --- PASSO A: Extração (Acessando as gavetas do dicionário JSON) ---
# --- 3.2 --- PASSO B: Validações buscando eliminar (duplicatas, nulos, anomalias de dados) ---
# --- 3.3 --- PASSO C: CARGA (Salvando as variáveis estruturadas nas colunas reais) ---
# --- 4. Lógica de Cálculo de KPIs (a partir da Prata) ---
# --- 5. Função de Limpeza (Resetar todas as camadas) ---
import json
from db_connector import obter_conexao

# --- 1. Função de Criação automática das tableas ---
def garantir_tabelas_no_banco():
    conexao = obter_conexao()
    if conexao:
        cursor = conexao.cursor()

    # Criação da tabela Bronze
    cursor.execute("""
            CREATE TABLE IF NOT EXISTS bronze (
                id INT AUTO_INCREMENT PRIMARY KEY,
                payload_json JSON NOT NULL,
                data_recebimento TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

    # Criar tabela Prata (Onde salvamos as variáveis já limpas e tratadas)
    cursor.execute("""
            CREATE TABLE IF NOT EXISTS prata (
                id INT AUTO_INCREMENT PRIMARY KEY,
                maquina VARCHAR(50),
                temp_ar_celsius FLOAT,
                temp_processo_celsius FLOAT,
                velocidade_rpm INT,
                torque_nm FLOAT,
                tool_wear_min INT,
                status_maquina VARCHAR(20),
                vibracao_mm_s FLOAT,
                producao_hora INT,
                flag_anomalia BOOLEAN,
                timestamp_original DATETIME
            )
        """)
        
        # Criar tabela Ouro (Onde futuramente salvaremos os cálculos de OEE consolidados)
    cursor.execute("""
            CREATE TABLE IF NOT EXISTS ouro (
                id INT AUTO_INCREMENT PRIMARY KEY,
                nome_kpi VARCHAR(50),
                valor_kpi FLOAT,
                data_processamento TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
    conexao.commit()
    cursor.close()
    conexao.close()
    
# --- 2. Ingestão automática para a camada Bronze (Recebe os dados do MQTT e salva o JSON bruto) ---
def processar_ingestao_bronze(dados_json):
    """Insere o JSON bruto direto na tabela Bronze sem nenhum tratamento."""
    conexao = obter_conexao()
    if not conexao:
        return

    cursor = conexao.cursor()
    query = "INSERT INTO bronze (payload_json) VALUES (%s)"
    
    try:
        # json.dumps converte o dicionário Python de volta para uma string em formato JSON
        cursor.execute(query, (json.dumps(dados_json),))
        conexao.commit()
        print("-> Registro salvo na tabela Bronze (Bruto).")
    except Exception as e:
        print(f"Erro ao inserir na Bronze: {e}")
    finally:
        cursor.close()
        conexao.close()

# --- 3. Lógica de tratamento e validação (Bronze para Prata) ---
def processar_bronze_para_prata(dados_json):
    """
    Recebe o JSON, extrai as informações, trata usando IF/ELSE
    para evitar duplicados e ajustar variáveis, e salva na tabela Prata.
    """
    conexao = obter_conexao()
    if not conexao:
        return

    cursor = conexao.cursor()

    # --- PASSO A: EXTRAÇÃO (Acessando as gavetas do dicionário JSON) ---
    metadata = dados_json.get("metadata", {})
    payload = dados_json.get("payload", {})

    maquina = metadata.get("maquina")
    timestamp_original = metadata.get("timestamp")
    
    # --- PASSO B: TRATAMENTO COM IF/ELSE ---

    # 1. Teste de Duplicidade (Garante que a mesma máquina no mesmo segundo não entre de novo)
    query_checar_duplicado = "SELECT id FROM prata WHERE maquina = %s AND timestamp_original = %s"
    cursor.execute(query_checar_duplicado, (maquina, timestamp_original))
    resultado = cursor.fetchone()

    if resultado is not None:
        print(f"-> [Duplicado] Dado de {maquina} em {timestamp_original} já existe na Prata. Ignorando...")
        cursor.close()
        conexao.close()
        return  # O "return" faz o Python parar a função aqui e não executar o código abaixo

    # 2. Conversão de Temperatura de Ar (Kelvin para Celsius)
    temp_ar_k = payload.get("temperatura_ar_k")
    if temp_ar_k is not None:
        temp_ar_celsius = round(temp_ar_k - 273.15, 2)
    else:
        temp_ar_celsius = 0.0  # Valor de segurança (Tratamento de dados nulos)

    # 3. Conversão de Temperatura do Processo (Kelvin para Celsius)
    temp_proc_k = payload.get("temperatura_processo_k")
    if temp_proc_k is not None:
        temp_processo_celsius = round(temp_proc_k - 273.15, 2)
    else:
        temp_processo_celsius = 0.0
        
    # 4. Padronização do Status da Máquina (Remove espaços em branco e bota em Maiúsculo)
    status_bruto = payload.get("status", "DESCONHECIDO")
    status_limpo = status_bruto.strip().upper()

    # 5. Validação de Regra de Alerta / Anomalia (Testando limite de vibração)
    vibracao = payload.get("vibracao_mm_s", 0.0)
    if vibracao > 4.5:
        flag_anomalia = True
        print(f"   [ALERTA DETECTADO] Vibração crítica na máquina {maquina}: {vibracao} mm/s")
    else:
        flag_anomalia = False

    # Captura as demais variáveis já garantindo que estão nos formatos numéricos corretos
    velocidade = int(payload.get("velocidade_rpm", 0))
    torque = float(payload.get("torque_nm", 0.0))
    tool_wear = int(payload.get("tool_wear_min", 0))
    producao = int(payload.get("producao_hora", 0))

    # --- PASSO C: CARGA (Salvando as variáveis estruturadas nas colunas reais) ---
    query_insert = """
        INSERT INTO prata 
        (maquina, temp_ar_celsius, temp_processo_celsius, velocidade_rpm, torque_nm, tool_wear_min, status_maquina, vibracao_mm_s, producao_hora, flag_anomalia, timestamp_original)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
    """
    
    valores = (
        maquina, temp_ar_celsius, temp_processo_celsius, velocidade,
        torque, tool_wear, status_limpo, vibracao, producao,
        flag_anomalia, timestamp_original
    )

    try:
        cursor.execute(query_insert, valores)
        conexao.commit()
        print(f"-> [Sucesso] Variáveis da {maquina} tratadas e gravadas na Camada Prata!")
    except Exception as e:
        print(f"Erro ao salvar na tabela Prata: {e}")
    finally:
        cursor.close()
        conexao.close()

# --- 4. FUNÇÃO DO PROCESSO DA OURO (KPIs a partir da Prata) ---
def processar_prata_para_ouro():
    """
    Lê os dados da tabela Prata, calcula KPIs agregados e salva na tabela Ouro.
    """
    conexao = obter_conexao()
    if not conexao:
        return
    
    cursor = conexao.cursor()
    
    # Verificar se há dados na Prata
    cursor.execute("SELECT COUNT(*) FROM prata")
    count = cursor.fetchone()[0]
    
    if count == 0:
        print("⚠️ Nenhum dado na tabela Prata para processar na Ouro.")
        cursor.close()
        conexao.close()
        return
    
    print(f"📊 Processando {count} registros da Prata para gerar KPIs...")
    
    # AQUI COMEÇA A ALTERAÇÃO - QUERY CORRETA COM TODOS OS KPIs
    query = """
        INSERT INTO ouro (nome_kpi, valor_kpi)
        SELECT 
            CONCAT(kpi.tipo, '_', kpi.maquina, '_', kpi.data_dia) as nome_kpi,
            kpi.valor
        FROM (
            SELECT 
                maquina,
                DATE(timestamp_original) as data_dia,
                'disponibilidade' as tipo,
                SUM(CASE WHEN status_maquina = 'OPERANDO' THEN 1 ELSE 0 END) / COUNT(*) as valor
            FROM prata
            GROUP BY maquina, DATE(timestamp_original)
            
            UNION ALL
            
            SELECT 
                maquina,
                DATE(timestamp_original),
                'performance',
                LEAST(AVG(velocidade_rpm) / 1500.0, 1.0)
            FROM prata
            GROUP BY maquina, DATE(timestamp_original)
            
            UNION ALL
            
            SELECT 
                maquina,
                DATE(timestamp_original),
                'qualidade',
                1.0 - (SUM(flag_anomalia) / COUNT(*))
            FROM prata
            GROUP BY maquina, DATE(timestamp_original)
            
            UNION ALL
            
            SELECT 
                maquina,
                DATE(timestamp_original),
                'oee',
                (SUM(CASE WHEN status_maquina = 'OPERANDO' THEN 1 ELSE 0 END) / COUNT(*)) *
                LEAST(AVG(velocidade_rpm) / 1500.0, 1.0) *
                (1.0 - (SUM(flag_anomalia) / COUNT(*)))
            FROM prata
            GROUP BY maquina, DATE(timestamp_original)
            
            UNION ALL
            
            SELECT 
                maquina,
                DATE(timestamp_original),
                'total_anomalias',
                SUM(flag_anomalia)
            FROM prata
            GROUP BY maquina, DATE(timestamp_original)
            
            UNION ALL
            
            SELECT 
                maquina,
                DATE(timestamp_original),
                'temp_processo_media',
                AVG(temp_processo_celsius)
            FROM prata
            GROUP BY maquina, DATE(timestamp_original)
            
            UNION ALL
            
            SELECT 
                maquina,
                DATE(timestamp_original),
                'temp_processo_maxima',
                MAX(temp_processo_celsius)
            FROM prata
            GROUP BY maquina, DATE(timestamp_original)
            
            UNION ALL
            
            SELECT 
                maquina,
                DATE(timestamp_original),
                'temp_processo_minima',
                MIN(temp_processo_celsius)
            FROM prata
            GROUP BY maquina, DATE(timestamp_original)
            
            UNION ALL
            
            SELECT 
                maquina,
                DATE(timestamp_original),
                'temp_ambiente_media',
                AVG(temp_ar_celsius)
            FROM prata
            GROUP BY maquina, DATE(timestamp_original)
            
            UNION ALL
            
            SELECT 
                maquina,
                DATE(timestamp_original),
                'temp_ambiente_maxima',
                MAX(temp_ar_celsius)
            FROM prata
            GROUP BY maquina, DATE(timestamp_original)
            
            UNION ALL
            
            SELECT 
                maquina,
                DATE(timestamp_original),
                'temp_ambiente_minima',
                MIN(temp_ar_celsius)
            FROM prata
            GROUP BY maquina, DATE(timestamp_original)
            
            UNION ALL
            
            SELECT 
                maquina,
                DATE(timestamp_original),
                'diferenca_temp_media',
                AVG(temp_processo_celsius - temp_ar_celsius)
            FROM prata
            GROUP BY maquina, DATE(timestamp_original)
            
        ) as kpi
    """
    # AQUI TERMINA A ALTERAÇÃO
    
    try:
        # Limpa dados antigos da Ouro
        cursor.execute("TRUNCATE TABLE ouro")
        
        # Insere os novos KPIs
        cursor.execute(query)
        conexao.commit()
        
        # Mostra resumo
        cursor.execute("SELECT COUNT(*) FROM ouro")
        total_kpis = cursor.fetchone()[0]
        print(f"✅ {total_kpis} KPIs calculados e inseridos na camada Ouro!")
        
    except Exception as e:
        print(f"❌ Erro ao processar a Ouro: {e}")
        conexao.rollback()
    finally:
        cursor.close()
        conexao.close()
        
# --- 5. FUNÇÃO DE LIMPEZA (Resetar todas as camadas) ---
def limpar_todas_camadas():
    """
    Remove TODOS os dados das tabelas bronze, prata e ouro.
    Útil para rodar o ETL do zero.
    """
    conexao = obter_conexao()
    if not conexao:
        print(" Erro ao conectar ao banco para limpeza")
        return False
    
    cursor = conexao.cursor()
    
    try:
        # Desabilita verificação de chaves estrangeiras (se houver)
        cursor.execute("SET FOREIGN_KEY_CHECKS = 0")
        
        # Limpa as três tabelas
        cursor.execute("TRUNCATE TABLE ouro")
        print(" Camada Ouro limpa")
        
        cursor.execute("TRUNCATE TABLE prata")
        print(" Camada Prata limpa")
        
        cursor.execute("TRUNCATE TABLE bronze")
        print(" Camada Bronze limpa")
        
        # Reabilita verificação
        cursor.execute("SET FOREIGN_KEY_CHECKS = 1")
        
        conexao.commit()
        print(" Todas as camadas foram resetadas com sucesso!")
        return True
        
    except Exception as e:
        print(f" Erro ao limpar tabelas: {e}")
        conexao.rollback()
        return False
    finally:
        cursor.close()
        conexao.close()