# Nova Main criada para chamar os métodos do consumer.py
import json
from processor import garantir_tabelas_no_banco, processar_ingestao_bronze, processar_bronze_para_prata, processar_prata_para_ouro
from consumer import obter_ultimo_timestamp, consumir_historico, consumir_novos_dados, execucao_continua, consumir_recentes

if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        modo = sys.argv[1]
    
    if modo == "continuo":
        execucao_continua(120) # a cada 2 minutos
    
    elif modo == "novos":
        consumir_novos_dados()
    
    elif modo == "historico":
        consumir_historico()
        
    elif modo == "recentes":
        limite = int(sys.argv[2]) if len(sys.argv) > 2 else 100 
        consumir_recentes(limite)   

    elif modo == "limpar":
        limpar_todas_as_camadas()
        
    else:
        print("Modo de execução não reconhecido. Use: 'continuo', 'novos', 'historico', 'recentes' ou 'limpar'.")
        consumir_recentes(100)