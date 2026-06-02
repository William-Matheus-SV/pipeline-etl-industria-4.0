import json
import random
from datetime import datetime, timedelta

def gerar_base_dados_industrial():
    # Configurações da simulação
    maquinas = [f"Envase_{str(i).zfill(2)}" for i in range(1, 11)] # Cria Envase_01 até Envase_10
    data_final = datetime.now()
    data_inicial = data_final - timedelta(days=60) # 2 meses de dados
    
    base_dados = []
    data_atual = data_inicial

    print("Gerando dados fictícios, aguarde...")

    # Simula leituras a cada 1 hora para não gerar um arquivo pesado demais
    while data_atual <= data_final:
        for maq in maquinas:
            # Simulações de comportamento dos sensores (com pequenas variações aleatórias)
            status_sorteio = random.choices(["OPERANDO", "PARADA", "MANUTENCAO"], weights=[85, 10, 5])[0]
            
            if status_sorteio == "OPERANDO":
                velocidade = random.randint(1200, 1600)
                torque = round(random.uniform(35.0, 55.0), 1)
                producao = random.randint(100, 180)
                vibracao = round(random.uniform(1.0, 3.8), 2)
                # Se a máquina trabalha mais, ela esquenta um pouco mais
                temp_ar = round(random.uniform(295.15, 301.15), 2) # Kelvin
                temp_proc = round(temp_ar + random.uniform(10.0, 15.0), 2)
            else:
                # Máquina parada ou em manutenção consome quase nada e esfria
                velocidade = 0
                torque = 0.0
                producao = 0
                vibracao = round(random.uniform(0.1, 0.5), 2)
                temp_ar = round(random.uniform(293.15, 296.15), 2)
                temp_proc = temp_ar

            # Evento esporádico de anomalia crônica (ex: pico de vibração)
            if random.random() < 0.02 and status_sorteio == "OPERANDO":
                vibracao = round(random.uniform(4.6, 6.2), 2) # Força o if do seu processor.py a disparar o alerta

            # Monta a estrutura exatamente como seu processor.py espera receber
            registro = {
                "metadata": {
                    "maquina": maq,
                    "timestamp": data_atual.strftime("%Y-%m-%d %H:%M:%S")
                },
                "payload": {
                    "temperatura_ar_k": temp_ar,
                    "temperatura_processo_k": temp_proc,
                    "velocidade_rpm": velocidade,
                    "torque_nm": torque,
                    "tool_wear_min": random.randint(0, 240),
                    "status": status_sorteio,
                    "vibracao_mm_s": vibracao,
                    "producao_hora": producao
                }
            }
            base_dados.append(registro)
            
        # Avança 1 hora no tempo
        data_atual += timedelta(hours=1)

    # Salva tudo no arquivo JSON
    with open("dados_envase_2_meses.json", "w", encoding="utf-8") as f:
        json.dump(base_dados, f, indent=2, ensure_ascii=False)
        
    print(f"Sucesso! Arquivo 'dados_envase_2_meses.json' gerado com {len(base_dados)} registros.")

if __name__ == "__main__":
    gerar_base_dados_industrial()