import sys
import os
# Adiciona a pasta raiz ao path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.processor import processar_prata_para_ouro

print("Recalculando KPIs da camada Ouro...")
processar_prata_para_ouro()
print("Ouro atualizada com sucesso!")