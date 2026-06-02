# Pipeline ETL para Indústria 4.0

## 📋 Sobre o Projeto

Este projeto implementa um pipeline ETL (Extract, Transform, Load) completo para processamento de dados de sensores industriais. O sistema simula o recebimento de dados de máquinas em uma linha de envase, processa as informações em três camadas (Bronze, Prata e Ouro) e calcula KPIs relevantes para análise de eficiência industrial.

### Arquitetura do Pipeline
Fonte (JSON/API) → Bronze (Dados Brutos) → Prata (Dados Tratados) → Ouro (KPIs Agregados)

## 🏗️ Estrutura do Projeto
  Pipeline ETL Industria 4.0
- processor.py  (Lógica principal do ETL (Bronze, Prata, Ouro))
- db_connector.py  (Conexão com o banco de dados MySQL)
- consumer.py  (Consumidor da API (futuro))
- main.py  (Execução local (arquivo JSON))
- requirements.txt  (Dependências do projeto)
- README.md  Documentação


## 🗄️ Camadas do ETL

### Camada Bronze
- **Função**: `processar_ingestao_bronze()`
- **Armazena**: JSON bruto exatamente como recebido
- **Tabela**: `bronze` (id, payload_json, data_recebimento)

### Camada Prata
- **Função**: `processar_bronze_para_prata()`
- **Transformações**:
  - Conversão de temperatura (Kelvin → Celsius)
  - Padronização de status da máquina
  - Detecção de anomalias (vibração > 4.5 mm/s)
  - Eliminação de duplicatas
- **Tabela**: `prata` (dados estruturados e validados)

### Camada Ouro
- **Função**: `processar_prata_para_ouro()`
- **KPIs calculados** (por máquina/dia):
  - Disponibilidade
  - Performance
  - Qualidade
  - OEE (Overall Equipment Effectiveness)
  - Total de anomalias
  - Temperatura média/máx/mín da máquina
  - Temperatura média/máx/mín do ambiente
- **Tabela**: `ouro` (nome_kpi, valor_kpi, data_processamento)

## 🚀 Modelo Local (Arquivo JSON)

### Como funciona:

O modelo local lê dados de um arquivo JSON (`dados_envase_2_meses.json`) e processa registro por registro, simulando o recebimento de mensagens de sensores.

### Instalar dependências

Pré-requisitos:
pip install mysql-connector-python
Configuração do Banco de Dados
Certifique-se de ter o MySQL instalado e rodando

Configure a conexão no arquivo db_connector.py:

python
def obter_conexao():
    return mysql.connector.connect(
        host="localhost",
        user="seu_usuario",
        password="sua_senha",
        database="nome_do_banco"
    )
Executando o Pipeline Local

# Executar com arquivo JSON local
python main.py
Fluxo de Execução Local

1. Criar/verificar tabelas no MySQL
2. Carregar JSON com dados dos sensores
3. Para cada registro:
   - Inserir na camada Bronze (JSON bruto)
   - Processar e inserir na camada Prata (dados tratados)
4. Calcular KPIs e inserir na camada Ouro
🌐 Modelo Futuro (Consumindo API)
Visão Geral
A implementação futura consumirá dados de uma FastAPI fornecida por outro grupo, em vez de um arquivo JSON local. O sistema fará requisições HTTP periódicas para obter novos dados dos sensores.

Arquitetura Proposta

FastAPI (Outro Grupo) → Consumer (Python) → ETL Pipeline (Bronze/Prata/Ouro)
↓
MySQL (Tabelas)

- Endpoints Esperados da API
- Endpoint	Método	Descrição
- /dados-sensores	GET	Lista dados dos sensores (paginado)
- /dados-sensores-recentes	GET	Busca apenas dados novos
- /saude	GET	Verifica status da API

Formato Esperado do JSON
```json
{
  "metadata": {
    "maquina": "envase_01",
    "timestamp": "2024-01-15T10:30:00"
  },
  "payload": {
    "temperatura_ar_k": 298.15,
    "temperatura_processo_k": 350.50,
    "velocidade_rpm": 1500,
    "torque_nm": 25.5,
    "tool_wear_min": 500,
    "status": "OPERANDO",
    "vibracao_mm_s": 3.2,
    "producao_hora": 100
  }
}
```

# Estrutura prevista para o consumer.py

def obter_ultimo_timestamp():
    """Consulta o banco para saber qual o dado mais recente já processado"""
    # Busca MAX(timestamp_original) na tabela prata
    # Retorna None se não houver dados

def consumir_historico():
    """Busca TODO o histórico da API (primeira execução)"""
    # GET /dados-sensores?limite=10000
    # Processa todos os registros de uma vez
    # Salva na Bronze e Prata

def consumir_novos():
    """Busca apenas dados NOVOS (incremental)"""
    # Verifica último timestamp processado
    # GET /dados-sensores-recentes?after={timestamp}
    # Filtra registros mais recentes
    # Processa apenas os novos

def executar_continuamente(intervalo=120):
    """Loop contínuo rodando a cada X segundos"""
    # Primeiro: consumir_historico() (carga inicial)
    # Depois: a cada 2 minutos executa consumir_novos()
    
## Funcionalidades principais

| Função | Quando usar | O que faz |
|--------|-------------|-----------|
| `obter_ultimo_timestamp()` | Interno | Descobre último dado processado |
| `consumir_historico()` | Primeira execução | Carrega todos os dados antigos |
| `consumir_novos()` | Execuções seguintes | Busca apenas dados novos |
| `executar_continuamente()` | Deixar rodando | Loop automático a cada 2 minutos |

## Modos de Execução

def consumir_novos():
    """Busca apenas dados novos (incremental)"""
    # Verifica último timestamp processado
    # GET /dados-sensores-recentes?after={timestamp}
    # Processa apenas registros novos

def executar_continuamente(intervalo=120):
    """Loop contínuo a cada 2 minutos"""
    # Primeiro: carga histórica
    # Depois: coleta incremental a cada 120 segundos

## Modos de Execução Futuros

 Primeira execução - carregar histórico
python consumer.py historico

 Execução contínua (a cada 2 minutos)
python consumer.py continuo

 Buscar apenas dados novos (uma vez)
python consumer.py novos

 Testar últimos 100 registros
python consumer.py recentes 100
Variáveis de Ambiente Necessárias

## Fluxo de Execução

1. Início
   - Verificar se há tabelas
   - Conectar ao banco

2. Primeira execução (historico)
   - Buscar todos os dados da API
   - Salvar na Bronze
   - Processar para Prata
   - Calcular KPIs na Ouro

3. Execuções seguintes (novos)
   - Verificar último timestamp
   - Buscar apenas dados novos
   - Processar apenas os novos
   - Recalcular KPIs

4. Modo contínuo
   - Repetir passo 3 a cada 2 minutos

## Configurar no Railway ou localmente
<p>API_URL=http://endereco-da-api:8000</p>
<p>DB_HOST=localhost</p>
<p>DB_USER=usuario</p>
<p>DB_PASSWORD=senha</p>
<p>DB_NAME=pdai_industrial</p>

### 📊 KPIs Gerados na Camada Ouro
- KPI	Descrição	Fórmula
- Disponibilidade	Tempo operacional	(Status OPERANDO) / Total
- Performance	Velocidade vs ideal	Velocidade_media / 1500
- Qualidade	Produção sem anomalias	1 - (Anomalias/Total)
- OEE	Eficiência global	Disponibilidade × Performance × Qualidade
- Temp_Processo	Temperatura da máquina	AVG/MAX/MIN (temp_processo_celsius)
- Temp_Ambiente	Temperatura do ar	AVG/MAX/MIN (temp_ar_celsius)

### 🔍 Consultas Úteis

-- Ver OEE das máquinas
SELECT * FROM ouro WHERE nome_kpi LIKE 'oee_%';

-- Média de OEE por máquina
SELECT 
    SUBSTRING_INDEX(nome_kpi, '_', 2) as maquina,
    AVG(valor_kpi) as oee_medio
FROM ouro 
WHERE nome_kpi LIKE 'oee_%' 
GROUP BY maquina;

-- Temperaturas máximas da máquina
SELECT * FROM ouro WHERE nome_kpi LIKE 'temp_processo_maxima%';

-- Anomalias por máquina
SELECT * FROM ouro WHERE nome_kpi LIKE 'total_anomalias%';
🛠️ Tecnologias Utilizadas
Python 3.10+

MySQL - Banco de dados relacional

Requests - Consumo de API (futuro)

mysql-connector-python - Conexão com MySQL

### 📦 Dependências

mysql-connector-python>=8.0.0
requests>=2.31.0
python-dotenv>=1.0.0

### 🧹 Limpeza do Banco
from processor import limpar_todas_camadas

limpar_todas_camadas()

# 📈 Próximos Passos (Roadmap)

✅ Pipeline ETL com arquivo JSON local

✅ Cálculo de KPIs na camada Ouro

⏳ Implementar consumer da FastAPI

⏳ Adicionar suporte a execução contínua (polling)

⏳ Deploy no Railway ou Render

⏳ Implementar logs e monitoramento

👨‍💻 Autores
Projeto acadêmico - Pipeline ETL para Indústria 4.0

📄 Licença
Este projeto é para fins educacionais.

