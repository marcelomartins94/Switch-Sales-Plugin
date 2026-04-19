# -*- coding: utf-8 -*-
"""
Teste do diálogo de configuração do Switch Sales Plugin
Para rodar diretamente no VS Code
"""

import sys
import os

# Adiciona o diretório do plugin ao path
sys.path.insert(0, os.path.dirname(__file__))

# Importa o diálogo
from dialog import executar

# Executa o diálogo
if __name__ == "__main__":
    executar()
