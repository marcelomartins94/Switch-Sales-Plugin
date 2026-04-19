# -*- coding: utf-8 -*-
"""
Teste simples do diálogo de configuração
"""

import sys
import os

# Adiciona o diretório src ao path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from config_dialog import show_config_dialog

def testar_config_dialog():
    """Testa o diálogo de configuração."""
    print("Testando diálogo de configuração...")
    
    # String de conexão fake para teste
    conn_str_fake = "DRIVER={SQL Server};SERVER=localhost;DATABASE=test;UID=user;PWD=pass"
    
    try:
        show_config_dialog({}, conn_str_fake, None)
        print("Diálogo fechado com sucesso!")
    except Exception as e:
        print(f"Erro ao testar diálogo: {e}")

if __name__ == "__main__":
    testar_config_dialog()