# -*- coding: utf-8 -*-
"""
Colibri SDK – Plugin Switch Sales (Versão Refatorada)
Chave do plugin: B83D4952-4BFB-4027-84B8-65D7CB4264FE
===========================================================

Integra o Colibri PoS ao Switch Sales, seguindo as convenções
e boas práticas observadas no plugin de exemplo (CEP).

Funções:
1. Consulta e resgate de cashback no evento "Caixa.AguardandoCaixa".
2. Transmissão de vendas concluídas com cliente identificado.
3. Tela de configuração para dados de conexão com a API.
4. Verificação de diagnóstico para validar a comunicação.
"""
from __future__ import annotations

import json
import logging
import os
from typing import Any, Dict, Optional

import requests

# ------------------------------------------------------------------------------
# ❶ CONFIGURAÇÕES E CONSTANTES GLOBAIS
# ------------------------------------------------------------------------------
PLUGIN_NAME = 'SwitchSalesPlugin'
PLUGIN_KEY = 'B83D4952-4BFB-4027-84B8-65D7CB4264FE'
CONFIG_FILE = os.path.join(os.path.expanduser("~"), "switch_sales_config.json")

# Configuração do Logger (em um plugin real, usaria o logger do Colibri)
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(PLUGIN_NAME)

# Dados do Fabricante (padrão do plugin de exemplo)
DADOS_FABRICANTE = {
    "fabricante": {
        "empresa": "Sua Empresa LTDA",
        "desenvolvedor": "Equipe de Integração",
        "termos_da_licenca": "Licença de uso para o cliente final.",
        "direitos_de_copia": "© 2025 Sua Empresa",
        "marcas_registradas": "Colibri e Switch Sales são marcas registradas.",
    },
    "suporte": {
        "email": "suporte@suaempresa.com",
        "telefone": "+55 (11) 4000-0000",
    },
}

# ------------------------------------------------------------------------------
# ❷ FUNÇÕES AUXILIARES E STUBS DO SDK
# ------------------------------------------------------------------------------

def retornar(**kwargs: Any) -> str:
    """Centraliza a criação da resposta JSON para o Colibri."""
    return json.dumps(kwargs, ensure_ascii=False)

def assinar_evento(plugin_name: str, event_name: str):
    """(STUB) Simula a função do SDK para assinar um evento."""
    logger.info(f"Plugin '{plugin_name}' assinando o evento '{event_name}'")
    # Em um ambiente real: colibri.assinar_evento(plugin_name, event_name, 'notificar')

class PosUI:
    """(STUB) Simula a interação com a UI do Colibri PoS."""
    @staticmethod
    def ask_string(title: str, prompt: str, default: str = "") -> Optional[str]:
        print(f"[UI:{title}] {prompt} (default={default})")
        return input() or default

    @staticmethod
    def ask_yes_no(title: str, prompt: str, default: bool = False) -> bool:
        print(f"[UI:{title}] {prompt} (y/n, default={'y' if default else 'n'})")
        val = input().strip().lower()
        if not val: return default
        return val.startswith("y") or val.startswith("s")

    @staticmethod
    def ask_currency(title: str, prompt: str, max_value: float) -> Optional[float]:
        print(f"[UI:{title}] {prompt} - valor máximo {max_value:.2f}")
        try:
            val = input().replace(",", ".")
            f = float(val)
            return min(max_value, max(f, 0))
        except (ValueError, TypeError):
            return None

    @staticmethod
    def show_info(title: str, message: str):
        print(f"[UI:{title}] {message}")

# ------------------------------------------------------------------------------
# ❸ LÓGICA DE NEGÓCIO E CLIENTE API
# ------------------------------------------------------------------------------

def obter_configs() -> Dict[str, Any]:
    """Lê as configurações de um arquivo JSON local (simulando a persistência do Colibri)."""
    try:
        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {
            "switch_sales_url": "https://api.switchsales.com.brrr",
            "merchant_name": "",
            "acquirer_id": "",
            "acquirer_pass": "",
        }

def salvar_configs(configs: Dict[str, Any]):
    """Salva as configurações em um arquivo JSON local."""
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(configs, f, indent=2)

class SwitchSalesClient:
    """Cliente HTTP para a API do Switch Sales."""
    def __init__(self, configs: Dict[str, Any]):
        self.configs = configs
        self.base_url = configs.get("switch_sales_url", "").rstrip("/")
        self.auth = (configs.get("acquirer_id"), configs.get("acquirer_pass"))

    def get_cashback(self, customer_id: str) -> Dict[str, Any]:
        url = f"{self.base_url}/cashback/{customer_id}"
        resp = requests.get(url, timeout=10, auth=self.auth)
        resp.raise_for_status()
        return resp.json()

    def redeem_cashback(self, customer_id: str, amount: float) -> None:
        url = f"{self.base_url}/cashback/{customer_id}/redeem"
        payload = {"amount": amount, "merchant": self.configs.get("merchant_name")}
        resp = requests.post(url, json=payload, timeout=10, auth=self.auth)
        resp.raise_for_status()

    def send_sale(self, sale_payload: Dict[str, Any]) -> None:
        url = f"{self.base_url}/sales"
        payload = {**sale_payload, "merchant": self.configs.get("merchant_name")}
        resp = requests.post(url, json=payload, timeout=10, auth=self.auth)
        resp.raise_for_status()
        
    def health_check(self) -> bool:
        """Verifica a conectividade com a API."""
        if not all([self.base_url, self.configs.get("merchant_name"), self.auth[0], self.auth[1]]):
            raise ValueError("Configurações incompletas.")
        
        # Tenta uma chamada simples, como um GET para um endpoint que não exija parâmetros
        # Aqui, vamos simular um endpoint /health
        url = f"{self.base_url}/health"
        resp = requests.get(url, timeout=10, auth=self.auth)
        resp.raise_for_status()
        return resp.status_code == 200

# ------------------------------------------------------------------------------
# ❹ FUNÇÕES EXPORTADAS PARA O COLIBRI
# ------------------------------------------------------------------------------

def obter_dados_fabricante() -> str:
    """Retorna os dados do fabricante. Função obrigatória."""
    return retornar(**DADOS_FABRICANTE)

def obter_dados_licenca(informacao: str) -> str:
    """Retorna a chave da extensão. Função obrigatória."""
    return retornar(chave_extensao=PLUGIN_KEY, sistema=True)

def registrar_assinaturas():
    """Registra os eventos que este plugin deseja escutar."""
    assinar_evento(PLUGIN_NAME, 'Caixa.AguardandoCaixa')
    assinar_evento(PLUGIN_NAME, 'Venda.Concluida')

def configurar(maquinas: str):
    """
    Chamado pelo Colibri para abrir a tela de configuração.
    Aqui, simulamos um diálogo que lê e salva as configurações.
    """
    logger.info("Função 'configurar' foi chamada.")
    # Em um plugin real, aqui você abriria uma janela (PyQt, Tkinter, etc.)
    # Para este exemplo, faremos uma configuração via console.
    configs = obter_configs()
    print("\n--- Configuração do Plugin Switch Sales ---")
    configs["switch_sales_url"] = input(f"URL da API ({configs['switch_sales_url']}): ") or configs["switch_sales_url"]
    configs["merchant_name"] = input(f"Nome do Merchant ({configs['merchant_name']}): ") or configs["merchant_name"]
    configs["acquirer_id"] = input(f"Acquirer ID ({configs['acquirer_id']}): ") or configs["acquirer_id"]
    configs["acquirer_pass"] = input(f"Acquirer Pass (********): ") or configs["acquirer_pass"]
    
    salvar_configs(configs)
    print("--- Configurações salvas! ---")

def notificar(evento: str, contexto: str) -> str:
    """
    Manipulador de eventos central. Chamado pelo Colibri para cada evento assinado.
    """
    logger.debug(f"Evento recebido: {evento} com contexto: {contexto}")
    configs = obter_configs()
    client = SwitchSalesClient(configs)
    
    try:
        ctx = json.loads(contexto)
        
        # --- Tratamento do Evento: Início de Venda ---
        if evento == 'Caixa.AguardandoCaixa':
            phone_or_id = PosUI.ask_string("Switch Sales", "Digite o telefone ou ID do consumidor:")
            if not phone_or_id:
                return retornar() # Nenhuma ação
                
            info = client.get_cashback(phone_or_id)
            nome, saldo = info.get("customer", {}).get("name"), float(info.get("balance", 0))

            if saldo <= 0:
                PosUI.show_info("Switch Sales", f"Cliente {nome} não possui cashback para resgate.")
                return retornar()
            
            deseja_resgatar = PosUI.ask_yes_no("Switch Sales", f"Cliente {nome} tem R$ {saldo:.2f} de cashback. Resgatar agora?")
            if not deseja_resgatar:
                return retornar()

            valor_resgate = PosUI.ask_currency("Switch Sales", "Valor a resgatar:", max_value=saldo)
            if not valor_resgate or valor_resgate <= 0:
                return retornar()

            client.redeem_cashback(phone_or_id, valor_resgate)
            PosUI.show_info("Switch Sales", f"Resgate de R$ {valor_resgate:.2f} confirmado.")

            # Retorna modificadores para o Colibri aplicar o desconto
            modificadores = {
                "desconto_valor": valor_resgate,
                "historico": f"Cashback Switch Sales: -R$ {valor_resgate:.2f}"
            }
            return retornar(modificadores=modificadores)

        # --- Tratamento do Evento: Fim de Venda ---
        elif evento == 'Venda.Concluida':
            venda = ctx.get("venda", {})
            cliente = venda.get("cliente", {})
            customer_id = cliente.get("id") or cliente.get("telefone")

            if not customer_id:
                logger.info("Venda sem cliente identificado. Não será enviada ao Switch Sales.")
                return retornar()

            sale_payload = {
                "customer_id": customer_id,
                "valor_total": venda.get("valor_total"),
                "itens": venda.get("itens"),
                "data": venda.get("data_hora"),
            }
            client.send_sale(sale_payload)
            logger.info(f"Venda do cliente {customer_id} enviada ao Switch Sales.")
            return retornar()

    except Exception as e:
        logger.exception(f"Erro ao processar evento '{evento}'")
        return retornar(erro=str(e)) # Retorna um erro para o Colibri

    return retornar() # Retorno padrão

def obter_verificacoes() -> str:
    """Retorna a lista de verificações de diagnóstico que este plugin suporta."""
    return retornar(verificacoes=[
        {"id": 1, "descricao": "Verificar comunicação com a API do Switch Sales"}
    ])

def verificar_problemas(id: int) -> str:
    """Executa uma verificação de diagnóstico específica."""
    if id != 1:
        return retornar()

    try:
        configs = obter_configs()
        client = SwitchSalesClient(configs)
        
        # A função health_check internamente verifica se as configs estão preenchidas
        if client.health_check():
            return retornar(
                mensagem='Comunicação com a API do Switch Sales OK.',
                status='OK'
            )
        else:
            # Isso não deveria acontecer se health_check não lançar exceção
             return retornar(
                mensagem='A API do Switch Sales retornou uma resposta inesperada.',
                status='Falha'
            )

    except ValueError as e: # Erro de configuração incompleta
        return retornar(
            mensagem=str(e),
            status='Falha'
        )
    except requests.exceptions.RequestException as e:
        logger.exception('Falha de comunicação com a API')
        return retornar(
            mensagem=f"Falha de comunicação: {e}",
            status="Falha"
        )
    except Exception as e:
        logger.exception('Falha inesperada ao verificar problemas')
        return retornar(status="Falha", mensagem=f"Erro inesperado: {e}")
