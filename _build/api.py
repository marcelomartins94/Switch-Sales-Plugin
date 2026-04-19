# -*- coding: utf-8 -*-
"""
Switch Sales - Plugin para integração com o Colibri via API
Chave: B83D4952-4BFB-4027-84B8-65D7CB4264FE
"""
from __future__ import annotations

import json
import logging
import os
from typing import Any, Dict, Optional

import requests

# --------------------------- 1. IMPORTAÇÕES E CONFIGURAÇÕES GLOBAIS ----------------------------

logger = logging.getLogger("switchsalesplugin")
CFG_FILE = os.path.join(os.path.dirname(__file__), "plugin.cfg")

PLUGIN_NAME = "switchsalesplugin"
PLUGIN_VERSION = "1.0.0.0"
PLUGIN_KEY = "B83D4952-4BFB-4027-84B8-65D7CB4264FE"

# --------------------------- 2. DADOS DO FABRICANTE -------------------------------------------

DADOS_FABRICANTE = {
    "fabricante": {
        "empresa": "Sua Empresa LTDA",
        "desenvolvedor": "Equipe de Integração",
        "termos_da_licenca": "",
        "direitos_de_copia": "© 2025 Sua Empresa",
        "marcas_registradas": "",
    },
    "suporte": {
        "email": "suporte@empresa.com",
        "telefone": "+55 (11) 9999-9999",
    },
}

# --------------------------- 3. FUNÇÕES AUXILIARES --------------------------------------------

def retornar(**kwargs: Any) -> str:
    """Função padrão de retorno para o Colibri."""
    return json.dumps(kwargs, ensure_ascii=False)

def _load_config() -> Dict[str, Any]:
    """Carrega configurações salvas localmente."""
    try:
        with open(CFG_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {
            "switch_sales_url": "https://api.switchsales.com.brrrr",
            "merchant_name": "",
            "acquirer_id": "",
            "acquirer_pass": "",
        }

def _save_config(cfg: Dict[str, Any]):
    """Grava configurações localmente."""
    try:
        with open(CFG_FILE, "w", encoding="utf-8") as f:
            json.dump(cfg, f, indent=2)
    except Exception as e:
        logger.exception("Erro ao salvar configuração: %s", e)

# --------------------------- 4. CLIENTE SWITCH SALES -----------------------------------------

class SwitchSalesClient:
    def __init__(self, cfg: Dict[str, Any]):
        self.base_url = cfg.get("switch_sales_url", "").rstrip("/")
        self.auth = (cfg.get("acquirer_id"), cfg.get("acquirer_pass"))
        self.merchant = cfg.get("merchant_name")

    def get_cashback(self, customer_id: str) -> Dict[str, Any]:
        url = f"{self.base_url}/cashback/{customer_id}"
        response = requests.get(url, timeout=10, auth=self.auth)
        response.raise_for_status()
        return response.json()

    def redeem_cashback(self, customer_id: str, amount: float) -> None:
        url = f"{self.base_url}/cashback/{customer_id}/redeem"
        payload = {"amount": amount, "merchant": self.merchant}
        response = requests.post(url, json=payload, timeout=10, auth=self.auth)
        response.raise_for_status()

    def send_sale(self, sale_data: Dict[str, Any]) -> None:
        url = f"{self.base_url}/sales"
        payload = {**sale_data, "merchant": self.merchant}
        response = requests.post(url, json=payload, timeout=10, auth=self.auth)
        response.raise_for_status()

    def health_check(self) -> bool:
        if not all([self.base_url, self.merchant, self.auth[0], self.auth[1]]):
            raise ValueError("Configurações incompletas.")
        url = f"{self.base_url}/health"
        response = requests.get(url, timeout=10, auth=self.auth)
        response.raise_for_status()
        return response.status_code == 200

# --------------------------- 5. STUBS DE UI (substituídos pelo SDK) --------------------------

class _UI:
    """(STUB) Para testes locais. Substituir por chamadas reais do Colibri."""
    @staticmethod
    def ask_string(title: str, prompt: str, default: str = "") -> Optional[str]:
        try: return input(f"[{title}] {prompt}: ") or default
        except: return default

    @staticmethod
    def ask_yes_no(title: str, prompt: str, default: bool = False) -> bool:
        try: 
            v = input(f"[{title}] {prompt} (s/n)? ").strip().lower()
            return v.startswith("s") or v.startswith("y") or (not v and default)
        except: return default

    @staticmethod
    def ask_currency(title: str, prompt: str, max_val: float) -> Optional[float]:
        try:
            v = input(f"[{title}] {prompt} (max R${max_val:.2f}): ").replace(",", ".")
            f = float(v)
            return max(0, min(f, max_val))
        except: return None

    @staticmethod
    def show_info(title: str, message: str):
        print(f"[{title}] {message}")

# --------------------------- 6. EXPORTAÇÃO DAS FUNÇÕES PARA O COLIBRI ------------------------

def obter_dados_fabricante() -> str:
    return retornar(**DADOS_FABRICANTE)

def obter_dados_licenca(informacao: str) -> str:
    return retornar(chave_extensao=PLUGIN_KEY, sistema=True)

def configurar(maquinas: str):
    """Função chamada pelo Colibri ao abrir a tela de configuração."""
    cfg = _load_config()
    print("\n=== Configuração do Switch Sales ===")
    for key in ["switch_sales_url", "merchant_name", "acquirer_id", "acquirer_pass"]:
        nv = input(f"{key.replace('_', ' ').title()} [{cfg[key]}]: ") or cfg[key]
        cfg[key] = nv
    _save_config(cfg)
    print("🔧 Configurações salvas com sucesso.")

def configurar_db(servidor, banco, usuario, senha, provedor):
    """Função chamada para conectar ao banco do POS (não usado no plugin atual)."""
    logger.debug("configurar_db chamado com servidor=%s, banco=%s", servidor, banco)

def notificar(evento: str, contexto: str) -> str:
    """Função central de processamento de eventos."""
    logger.debug("Evento recebido: %s", evento)
    try:
        ctx = json.loads(contexto) if contexto else {}
    except Exception:
        ctx = {}

    cfg = _load_config()
    client = SwitchSalesClient(cfg)

    try:
        # === Evento: Caixa.AguardandoCaixa ===
        if evento == "Caixa.AguardandoCaixa":
            customer_id = _UI.ask_string("Switch Sales", "Telefone ou ID do cliente")
            if not customer_id: return retornar()

            info = client.get_cashback(customer_id)
            name = info.get("customer", {}).get("name", "Cliente")
            cash = float(info.get("balance", 0.0))

            if cash <= 0:
                _UI.show_info("Switch Sales", f"{name} não possui cashback disponível.")
                return retornar()

            if not _UI.ask_yes_no("Switch Sales", f"{name} tem R$ {cash:.2f} de cashback.\nResgatar agora?"):
                return retornar()

            value = _UI.ask_currency("Switch Sales", "Valor a resgatar", cash)
            if not value or value <= 0: return retornar()

            client.redeem_cashback(customer_id, value)
            _UI.show_info("Switch Sales", f"Resgate de R$ {value:.2f} confirmado.")

            return retornar(modificadores={
                "desconto_valor": value,
                "historico": f"Cashback Switch Sales -R$ {value:.2f}"
            })

        # === Evento: Venda.Concluida ===
        elif evento == "Venda.Concluida":
            venda = ctx.get("venda", {})
            cliente = venda.get("cliente", {})
            customer_id = cliente.get("id") or cliente.get("telefone")
            if not customer_id:
                logger.info("Venda sem cliente identificado.")
                return retornar()

            payload = {
                "customer_id": customer_id,
                "valor_total": venda.get("valor_total"),
                "itens": venda.get("itens"),
                "data": venda.get("data_hora"),
            }

            client.send_sale(payload)
            logger.info("✅ Venda enviada ao Switch Sales.")
            return retornar()

    except Exception as e:
        logger.exception("Falha ao processar evento: %s", e)
        return retornar(erro=str(e))

    return retornar()

def verificar_versao(info: str) -> str:
    try:
        ver_info = json.loads(info)
        if ver_info.get("versao", 0) >= 2000:
            return retornar(erro="Versão do GP não suportada")
    except Exception:
        pass
    return ''

def obter_verificacoes() -> str:
    return retornar(verificacoes=[
        {"id": 1, "descricao": "Verificar conectividade com API do Switch Sales"}
    ])

def verificar_problemas(id_verif: int) -> str:
    if id_verif != 1: return retornar()
    try:
        cfg = _load_config()
        client = SwitchSalesClient(cfg)
        ok = client.health_check()
        return retornar(mensagem="Conexão OK" if ok else "Erro de conexão", status="OK" if ok else "Falha")
    except Exception as e:
        return retornar(mensagem=f"Erro: {e}", status="Falha")

def registrar_assinaturas():
    """(Chamada automaticamente abaixo)"""
    try:
        from .comum.colibri_mod import assinar_evento
    except ImportError:
        def assinar_evento(plugin, evt): logger.info("Assinando evento '%s'", evt)

    assinar_evento(PLUGIN_NAME, "Caixa.AguardandoCaixa")
    assinar_evento(PLUGIN_NAME, "Venda.Concluida")

# Registro automático
try:
    registrar_assinaturas()
except Exception as e:
    logger.exception("Erro ao registrar eventos: %s", e)
