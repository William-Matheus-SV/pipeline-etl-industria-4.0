import sys
import os
# Adiciona a pasta raiz ao path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.processor import limpar_todas_camadas

limpar_todas_camadas()
print("Banco limpo! Agora pode rodar o ETL novamente.")