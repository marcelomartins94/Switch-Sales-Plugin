# -*- coding: utf-8 -*-
"""
Teste para verificar se os diálogos ficam sempre na frente.
Execute este arquivo para testar os diálogos modificados.
"""

import sys
import os

# Adiciona o diretório src ao path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

# Importa os diálogos
from dialogs import pergunta_sim_nao, pedir_telefone, pedir_valor, mostrar_mensagem

def testar_dialogs():
    """Testa todos os tipos de diálogos."""
    print("Iniciando teste dos diálogos...")
    print("="*50)
    
    # Teste 1: Mensagem informativa
    print("1. Testando mostrar_mensagem...")
    mostrar_mensagem("Este é um teste da função mostrar_mensagem.\nA janela deve ficar sempre na frente!")
    
    # Teste 2: Pergunta Sim/Não
    print("2. Testando pergunta_sim_nao...")
    resposta = pergunta_sim_nao("Esta janela está ficando sempre na frente?\n\nTente clicar em outras janelas para testar!")
    print(f"Resposta: {'Sim' if resposta else 'Não'}")
    
    # Teste 3: Pedir telefone (com diálogos sequenciais)
    print("3. Testando pedir_telefone...")
    print("   ATENÇÃO: Agora usa 2 diálogos sequenciais")
    print("   - Primeiro: DDD (2 dígitos, ex: 11)")
    print("   - Segundo: Telefone (8 ou 9 dígitos, ex: 999887766)")
    print("   - Resultado: 55 + DDD + Telefone")
    telefone = pedir_telefone()
    if telefone:
        ddd = telefone[2:4]
        numero = telefone[4:]
        print(f"DDD digitado: {ddd}")
        print(f"Número digitado: {numero}")
        print(f"Telefone completo final: {telefone} (55+{ddd}+{numero})")
    else:
        print("Telefone não informado (cancelado)")
    
    # Teste 4: Pedir valor
    print("4. Testando pedir_valor...")
    valor = pedir_valor("Digite um valor de teste (ex: 10,50):")
    print(f"Valor digitado: {valor}")
    
    print("="*50)
    print("Teste concluído!")
    print("Principais melhorias:")
    print("✓ Diálogos ficam sempre na frente")
    print("✓ Prefixo 55 adicionado automaticamente ao telefone")
    print("✓ Validação do formato do telefone")

if __name__ == "__main__":
    testar_dialogs()