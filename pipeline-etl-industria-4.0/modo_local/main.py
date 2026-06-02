# O ponto de entrada que inicia a conexão.
import sys
import os
# Adiciona a pasta raiz ao path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__ ))))

import json
from core.processor import garantir_tabelas_no_banco, processar_ingestao_bronze, processar_bronze_para_prata, processar_prata_para_ouro

if __name__ == "__main__":
    print("Iniciando o processo de ingestão e processamento de dados...")
    
    #Garantir que as tabelas existam no banco de dados
    garantir_tabelas_no_banco()
    
    #Abre o arquivo JSON de 2 meses que o gerador criou
    nome_arquivo = "dados_envase_2_meses.json"
    
    try:
        with open(nome_arquivo, "r", encoding="utf-8") as f:
            lista_de_dados = json.load(f)
        
        total_registros = len(lista_de_dados)
        print(f"Sucesso: Arquivo carregado! Encontrados {total_registros} registros de sensores.")
        
        # 3. Vamos ler registro por registro e mandar para o seu processador
        print("Processando os dados... Aguarde.")
        #Se quiser aumentar a quantidade de registros processados, basta alterar o número aqui (ex: [:1000] para processar os 1000 registros)
        for registro in lista_de_dados[:300]: 
            # Envia para a camada Bronze (Bruto)
            processar_ingestao_bronze(registro)
            # Envia para a camada Prata (Tratado com seus IFs e ELSEs)
            processar_bronze_para_prata(registro)
        
        print("Calculando os KPIs a partir da camada Prata para a camada Ouro...")
        processar_prata_para_ouro()    
        print("=== PIPELINE EM MASSA CONCLUÍDO COM SUCESSO ===")
        
    except FileNotFoundError:
        print(f"Erro: O arquivo '{nome_arquivo}' não foi encontrado na pasta do projeto.")
    except Exception as e:
        print(f"Ocorreu um erro inesperado: {e}")