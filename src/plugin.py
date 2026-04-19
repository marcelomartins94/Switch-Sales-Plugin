# SwitchSalesPlugin/plugin.py
# -*- coding: utf-8 -*-
"""
Plugin de Integração Colibri ↔ Switch Sales

• Consulta créditos de cliente (ACTION 3)  
• Aplica descontos (ACTION 8)  
• Registra vendas (ACTION 4 / ACTION 6)

O código foi revisado para:

1. Adotar uma abordagem "sem estado", buscando a configuração a cada uso.
2. Usar somente obter_configs / gravar_config do módulo Colibri.  
3. Manter 100 % de compatibilidade com o SDK da NCR/Colibri.
"""
from __future__ import annotations

# ================================================================
#  IMPORTS
# ================================================================
import json, logging, requests, datetime as dt
import hashlib
from pathlib import Path
from typing import Any
import pyodbc # <-- ADICIONE ESTA LINHA
from datetime import timezone, timedelta

# ----------------------------------------------------------------
#  Imports que dependem do ambiente Colibri
# ----------------------------------------------------------------
try:
    from .util import retornar, setup_logger               # type: ignore
    from . import dialogs                                  # type: ignore
    from .colibri import obter_configs, obter_maquina_atual, gravar_config       # type: ignore
except ImportError:                                        # Execução local / testes
    from util import setup_logger                           # type: ignore
    import dialogs                                          # type: ignore

    def obter_configs(*_): return None                      # type: ignore
    def obter_maquina_atual(): return "localhost"           # type: ignore
    def gravar_config(*_): return None                     # type: ignore

try:
    from colibri import assinar_evento                     # type: ignore
except ImportError:
    def assinar_evento(*_, **__):
        logging.getLogger(__name__).warning(
            "colibri.assinar_evento ausente – chamada ignorada."
        )

# ================================================================
#  CONSTANTES DO PLUGIN
# ================================================================
PLUGIN_NAME    = "SwitchSalesPlugin"
PLUGIN_VERSION = "1.0.0"

EVENTOS_ASSINADOS = [
    "EventoDeCaixa.CaixaIniciado",
    "EventoDeCaixa.CaixaFinalizado",
]

VALORES_PADRAO = {
    "switch_sales_url": "",
    "terminal_id"     : "",
    "acquirer_id"     : "",
    "acquirer_pass"   : "",
}

# ================================================================
#  LOG
# ================================================================
_PLUGIN_DIR = Path(__file__).parent
_LOG_FPATH  = _PLUGIN_DIR / "SwitchSalesPlugin.log"
_ULTIMO_CLIENTE_ID: str = ""
_ULTIMO_RRN: str = ""
_ULTIMO_TIMESTAMP: str = ""
_ULTIMO_TOKEN: str = "" 
_DESCONTO_SWITCH_SALES_APLICADO: bool = False  # <-- Nova variável para rastrear desconto aplicado

def _init_logger() -> logging.Logger:
    try:
        lg = setup_logger("SwitchSalesPlugin", _LOG_FPATH)  # SDK util.py
        lg.setLevel(logging.DEBUG)
        return lg
    except Exception:                                       # fallback local
        lg = logging.getLogger("SwitchSalesPlugin")
        lg.setLevel(logging.DEBUG)
        if not lg.handlers:
            fh = logging.FileHandler(_LOG_FPATH, encoding="utf-8")
            fmt = "%(asctime)s %(levelname)-8s [%(name)s] %(message)s"
            fh.setFormatter(logging.Formatter(fmt))
            lg.addHandler(fh)
        return lg

logger = _init_logger()
logger.info("=" * 60)
logger.info("Plugin %s v%s inicializado – log em %s",
            PLUGIN_NAME, PLUGIN_VERSION, _LOG_FPATH)
logger.info("=" * 60)

# ================================================================
#  CONFIGURAÇÃO (Abordagem "Stateless")
# ================================================================
_db_conexao: dict[str, Any] | None = None

def _obter_config_atual() -> dict[str, str]:
    """
    Busca a configuração diretamente do banco de dados do Colibri via SQL,
    contornando a função obter_configs do SDK.
    """
    config_final = VALORES_PADRAO.copy()

    if not _db_conexao:
        logger.error("Conexão com o banco de dados não configurada. Não é possível ler a configuração.")
        return config_final

    # A consulta SQL busca a configuração do plugin onde maquina_id é NULL,
    # conforme a estrutura que você forneceu.
    query = """
    SELECT valor FROM plugin_config
    WHERE plugin = ? AND configuracao = 'config' AND maquina_id IS NULL
    """
    
    try:
        # Monta a string de conexão para SQL Server
        conn_str = (
            f"DRIVER={{ODBC Driver 17 for SQL Server}};"
            f"SERVER={_db_conexao['servidor']};"
            f"DATABASE={_db_conexao['banco']};"
            f"UID={_db_conexao['usuario']};"
            f"PWD={_db_conexao['senha']}"
        )
        
        with pyodbc.connect(conn_str) as conn:
            with conn.cursor() as cursor:
                # Tenta com o nome do plugin em minúsculas
                cursor.execute(query, PLUGIN_NAME.lower())
                row = cursor.fetchone()
                
                if row and row[0]:
                    logger.info("Configuração lida diretamente do banco de dados com sucesso.")
                    # O valor é uma string JSON que precisa ser decodificada
                    config_decodificada = json.loads(row[0])
                    config_final.update(config_decodificada)
                    logger.debug("Configuração processada: %s", config_final)
                    return config_final

    except Exception as exc:
        logger.error("Falha ao ler configuração diretamente do banco de dados: %s", exc, exc_info=True)

    logger.warning("Nenhuma configuração encontrada no banco de dados. Usando valores padrão.")
    return config_final

# ================================================================
#  UTILITÁRIOS
# ================================================================
def _obter_timestamp_gmt_menos_3():
    """
    Gera timestamp no fuso horário GMT-3 (Brasília).
    Retorna tupla (rrn, timestamp) formatados para a Switch Sales.
    """
    # Cria timezone GMT-3
    gmt_menos_3 = timezone(timedelta(hours=-3))
    # Obtém datetime atual no fuso GMT-3
    now = dt.datetime.now(gmt_menos_3)
    
    # Formato para 'rrn' (ACTION 6): YYYYMMDDHHmmssSS (com centésimos de segundo)
    rrn = now.strftime("%Y%m%d%H%M%S") + f"{now.microsecond // 10000:02d}"
    # Formato para 'created': YYYYMMDDHHmmssSSS (com milissegundos)
    timestamp = now.strftime("%Y%m%d%H%M%S") + f"{now.microsecond // 1000:03d}"
    
    logger.debug("Timestamp gerado com GMT-3: RRN=%s, Created=%s", rrn, timestamp)
    return rrn, timestamp

def _log_http(lbl: str, url: str, hdrs: dict,
              body: dict, resp: requests.Response | None = None) -> None:
    try:
        logger.debug("--- HTTP %s ---", lbl)
        logger.debug("POST %s", url)
        logger.debug("Headers: %s", hdrs)
        logger.debug("Payload: %s", json.dumps(body, indent=2, ensure_ascii=False))
        if resp is not None:
            logger.debug("Status %s %s – %s",
                         resp.status_code, resp.reason, resp.text)
        logger.debug("--- fim HTTP %s ---", lbl)
    except Exception:                                       # pragma: no cover
        logger.exception("Falha ao logar HTTP (%s).", lbl)

# ================================================================
#  SWITCH SALES API
# ================================================================
def criar_token_switchsales(timeout: int = 10) -> dict:
    """
    Faz POST para {url_base}/createToken e devolve
    • {"token": "<jwt>", "raw": <json da resposta inteira>}
    • ou {"error": "<mensagem>"} em caso de falha.
    """
    config = _obter_config_atual()
    url_base     = config.get("switch_sales_url", "").strip()
    terminal_id  = config.get("terminal_id", "").strip()
    acquirer_id  = config.get("acquirer_id", "").strip()
    acquirer_pwd = config.get("acquirer_pass", "").strip()

    logger.info("Tentando obter token da Switch Sales API.")

    if not url_base or not url_base.startswith(("http://", "https://")):
        msg = (f"URL da API inválida ou não configurada: '{url_base}'. "
               f"Verifique as configurações do plugin no Colibri.")
        logger.error(msg)
        return {"error": msg}

    try:
        url = f"{url_base.rstrip('/')}/createToken"
        payload = {
            "terminalID": terminal_id,
            "acquirerID": acquirer_id,
            "language"  : "en",
            "password"  : acquirer_pwd
        }
        headers = {"Content-Type": "application/json"}

        r = requests.post(url, json=payload, headers=headers, timeout=timeout)
        _log_http("createToken", url, headers, payload, r)

        r.raise_for_status()
        j = r.json()

        token = (j.get("token")
                 or j.get("accessToken")
                 or j.get("tokenId")
                 or (isinstance(j.get("data"), dict)
                     and (j["data"].get("token")
                          or j["data"].get("accessToken")
                          or j["data"].get("tokenId"))))
        if not token:
            logger.error("Token não encontrado na resposta da API: %s", j)
            return {"error": f"Token não encontrado na resposta: {j}"}

        logger.info("Token obtido com sucesso.")
        return {"token": token, "raw": j}

    except requests.HTTPError as exc:
        logger.exception("Erro HTTP ao criar token.")
        return {"error": f"HTTP {exc.response.status_code}: {exc.response.text}"}

    except Exception as exc:
        logger.exception("Erro inesperado ao criar token.")
        return {"error": str(exc)}

def _iniciar_terminal_switchsales() -> dict:
    """
    Executa a ACTION 1 para iniciar/provisionar o terminal na API da Switch Sales.
    Esta é uma operação de configuração, chamada a partir da tela de configuração.
    """
    logger.info("ACTION 1 – Iniciando terminal na Switch Sales.")
    config = _obter_config_atual()
    
    # 1. Obter um token para esta operação específica
    tok_res = criar_token_switchsales()
    if "error" in tok_res:
        return {"error": f"Falha ao obter token antes da ACTION 1: {tok_res['error']}"}
    
    token = tok_res["token"]

    # 2. Gerar RRN e Timestamp para esta chamada (GMT-3)
    rrn, timestamp = _obter_timestamp_gmt_menos_3()

    hdrs = {
        "Content-Type" : "application/json",
        "Authorization": f"Bearer {token}",
    }
    body = {
        "actionType": "1",
        "terminalID": config.get("terminal_id", ""),
        "acquirerID": config.get("acquirer_id", ""),
        "created"   : timestamp,
        "rrn"       : rrn,
    }
    url = config["switch_sales_url"].rstrip("/") + "/action"
    
    try:
        r = requests.post(url, json=body, headers=hdrs, timeout=15)
        _log_http("ACTION1", url, hdrs, body, r)
        r.raise_for_status()
        return r.json()
    except Exception as e:
        logger.error("Falha na execução da ACTION 1: %s", e)
        return {"error": f"Erro de comunicação na ACTION 1: {e}"}


def _consultar_desconto_switchsales(operacao: dict, telefone: str, rrn: str, timestamp: str, token: str) -> dict:
    """
    Envia apenas os dados básicos (ACTION 3) para consultar desconto do cliente.
    """
    logger.info("ACTION 3 – Consultando desconto para o cliente.")
    config = _obter_config_atual()

    hdrs = {
        "Content-Type" : "application/json",
        "Authorization": f"Bearer {token}", # <-- USA O TOKEN RECEBIDO
    }
    body = {
        "actionType": "3",
        "terminalID": config.get("terminal_id", ""),
        "acquirerID": config.get("acquirer_id", ""),
        "created"   : timestamp, # <-- USA O TIMESTAMP RECEBIDO
        "clientID"  : telefone,
    }
    url  = config["switch_sales_url"].rstrip("/") + "/action"
    r = requests.post(url, json=body, headers=hdrs, timeout=15)
    _log_http("ACTION3", url, hdrs, body, r)
    r.raise_for_status()
    return r.json()

def _informar_uso_desconto(cliente_id: str, valor: float, venda_id: str) -> dict:
    logger.info("ACTION 8 – uso de crédito: cliente=%s valor=%.2f venda=%s",
                cliente_id, valor, venda_id)
    config = _obter_config_atual()
    tok = criar_token_switchsales()
    if "error" in tok:
        raise RuntimeError(tok["error"])

    hdrs = {
        "Content-Type" : "application/json",
        "Authorization": f"Bearer {tok['token']}",
    }
    body = {
        "actionType": 8,
        "terminalID": config.get("terminal_id", ""),
        "acquirerID": config.get("acquirer_id", ""),
        "payload": {
            "customerId": cliente_id,
            "amount"    : valor,
            "saleId"    : venda_id,
        },
    }
    url = config["switch_sales_url"].rstrip("/") + "/action"
    r   = requests.post(url, json=body, headers=hdrs, timeout=15)
    _log_http("ACTION8", url, hdrs, body, r)
    r.raise_for_status()
    return r.json()

def _montar_produtos_para_action(venda: dict) -> tuple[list[dict], str]:
    prods: list[dict] = []
    
    # Obtém o desconto total aplicado na venda
    desconto_total_venda = float(venda.get("valor_desconto_total", 0))
    valor_total_itens = sum(float(it.get("preco", 0)) * float(it.get("quantidade", 1)) 
                           for it in venda.get("itens", []))
    
    logger.info("Montando produtos - Desconto total da venda: %.2f, Valor total dos itens: %.2f", 
                desconto_total_venda, valor_total_itens)
    
    total_pcost_com_markup = 0.0  # Para calcular totalPcost
    
    for it in venda.get("itens", []):
        try:
            price = float(it.get("preco", 0))
            quantity = float(it.get("quantidade", 1))
            pcost_original = float(it.get("preco_custo", 0))
            valor_item = price * quantity
            
            # Calcula o markup discount rateado proporcionalmente
            if valor_total_itens > 0 and desconto_total_venda > 0:
                proporcao_item = valor_item / valor_total_itens
                markup_discount_item = desconto_total_venda * proporcao_item
            else:
                markup_discount_item = 0.0
            
            # pCost = price - markupDiscount (por unidade)
            markup_discount_unitario = markup_discount_item / quantity if quantity > 0 else 0
            pcost_calculado = price - markup_discount_unitario
            
            # Garante que pCost não seja negativo
            pcost_final = max(pcost_calculado, 0)
            
            # Para totalPcost: soma (pCost + markupDiscount) * quantity
            total_pcost_com_markup += (pcost_final + markup_discount_unitario) * quantity
            
            logger.debug("Item %s: price=%.2f, pcost_orig=%.2f, markup_discount=%.2f, pcost_final=%.2f", 
                        it.get("descricao", ""), price, pcost_original, markup_discount_unitario, pcost_final)

        except (ValueError, TypeError):
            price, quantity, pcost_final, markup_discount_unitario = 0.0, 1.0, 0.0, 0.0

        prods.append({
            "name"          : str(it.get("descricao", "")),
            "productId"     : str(it.get("codigo", "")),
            "pCost"         : str(int(round(pcost_final * 100))),  # pCost em centavos
            "price"         : str(int(round(price * 100))),
            "quantity"      : str(int(round(quantity * 1000))),
            "markupDiscount": str(int(round(markup_discount_unitario * 100))) if markup_discount_unitario > 0 else "",
            "tax"           : "",  # TODO: Implementar se necessário
            "barcode"       : str(it.get("codigo_de_barra", "")),
            "group"         : "",  # TODO: Implementar se necessário
            "flag"          : "",
        })
    
    logger.debug("Produtos montados: %s", prods)
    logger.info("Total pCost + markup discount: %.2f", total_pcost_com_markup)
    
    # Retorna totalPcost em centavos
    return prods, str(int(round(total_pcost_com_markup * 100)))

def _enviar_action_4_6_ou_8(action_type: int, operacao: dict) -> dict:
    global _ULTIMO_RRN, _ULTIMO_TIMESTAMP, _ULTIMO_TOKEN
    logger.info("Preparando ACTION %d", action_type)
    config = _obter_config_atual()
    url_base = config["switch_sales_url"].rstrip("/")
    if not url_base:
        raise RuntimeError("API URL não configurada.")

    venda  = operacao.get("consumos", [{}])[0].get("venda", {})
    total  = str(int(round(float(operacao.get("valor_total", 0)) * 100)))
    
    # Injeta informações de desconto na venda para cálculo do markupDiscount
    # Procura o desconto total em diferentes locais possíveis
    desconto_total = (
        float(operacao.get("totais", {}).get("desconto", 0)) or
        float(operacao.get("desconto", 0)) or
        sum(float(item.get("valor_desconto", 0)) for item in venda.get("itens", []))
    )
    venda["valor_desconto_total"] = desconto_total
    logger.info("Desconto total identificado para rateio: %.2f", desconto_total)
    
    prods, total_pcost = _montar_produtos_para_action(venda)

    # Monta payload base
    payload = {
        "actionType": str(action_type),
        "terminalID": config["terminal_id"],
        "acquirerID": config["acquirer_id"],
        "created"   : _ULTIMO_TIMESTAMP,
        "clientID"  : venda.get("cliente_id", ""),
        "rrn"       : _ULTIMO_RRN,
        "totalAmount": total,
        "additionalData": {"products": prods, "totalPcost": total_pcost},
    }
    
    # Ajusta a moeda baseado no tipo de action
    if action_type == 8:
        # Para ACTION 8, o totalAmount deve ser o valor do desconto Switch Sales utilizado
        desconto_switch_sales = desconto_total  # Valor do desconto aplicado via Switch Sales
        total_amount_action8 = str(int(round(desconto_switch_sales * 100)))
        payload["totalAmount"] = total_amount_action8
        payload["currency"] = "986"  # BRL para ACTION 8 (resgate de desconto)
        logger.info("ACTION 8: Enviando resgate de desconto - valor do desconto utilizado: %s centavos (R$ %.2f)", 
                    total_amount_action8, desconto_switch_sales)
    else:
        payload["currency"] = "986"  # BRL para ACTION 4/6 também
        logger.info("ACTION %d: Enviando venda com valor total: %s centavos", action_type, total)

    hdrs = {
        "Content-Type" : "application/json",
        "Authorization": f"Bearer {_ULTIMO_TOKEN}",
    }
    url = url_base + "/action"
    r   = requests.post(url, json=payload, headers=hdrs, timeout=15)
    _log_http(f"ACTION{action_type}", url, hdrs, payload, r)
    r.raise_for_status()
    return r.json()

# ================================================================
#  HANDLERS DE EVENTO
# ================================================================
def _handle_caixa_iniciado(ctx: dict) -> str:
    global _ULTIMO_CLIENTE_ID, _ULTIMO_RRN, _ULTIMO_TIMESTAMP, _ULTIMO_TOKEN, _DESCONTO_SWITCH_SALES_APLICADO
    _ULTIMO_CLIENTE_ID = "" # Limpa o ID do cliente anterior
    _ULTIMO_RRN = ""        # Limpa o RRN anterior
    _ULTIMO_TIMESTAMP = ""  # Limpa o timestamp anterior
    _ULTIMO_TOKEN = ""      # Limpa o token anterior
    _DESCONTO_SWITCH_SALES_APLICADO = False  # Limpa o flag de desconto anterior

    logger.info("--- HANDLER: CaixaIniciado ---")
    logger.info("Contexto recebido no handler: %s", json.dumps(ctx, indent=2, ensure_ascii=False))
    
    operacao = ctx.get("operacao", {})
    logger.info("Operação extraída: %s", json.dumps(operacao, indent=2, ensure_ascii=False))

    if not dialogs.pergunta_sim_nao(
            "Deseja identificar o cliente para consultar benefícios na Switch Sales?"):
        return ""

    telefone = dialogs.pedir_telefone()
    if not telefone:
        return ""

    try:
        # Gera o token UMA VEZ e armazena
        tok_res = criar_token_switchsales()
        if "error" in tok_res:
            raise RuntimeError(tok_res["error"])
        _ULTIMO_TOKEN = tok_res["token"]
        logger.info("Token da transação armazenado com sucesso.")

        # Criptografa o telefone conforme especificação da Switch Sales: 0f + sha1(telefone)
        sha1_hash = hashlib.sha1(telefone.encode('utf-8')).hexdigest()
        cliente_id_hash = f"0f{sha1_hash}"
        logger.info("Telefone '%s' criptografado para '%s'", telefone, cliente_id_hash)

        # Gera e armazena um RRN e um Timestamp únicos para toda a transação (GMT-3)
        rrn, timestamp = _obter_timestamp_gmt_menos_3()
        _ULTIMO_RRN = rrn
        _ULTIMO_TIMESTAMP = timestamp
        logger.info("RRN da transação '%s' armazenado.", rrn)
        logger.info("Timestamp da transação '%s' armazenado.", timestamp)

        # REMOVIDO: A chamada da ACTION 1 foi retirada do fluxo de venda.

        # Armazena o hash para uso posterior no CaixaFinalizado, ANTES da chamada.
        _ULTIMO_CLIENTE_ID = cliente_id_hash
        logger.info("ID do cliente (hash) '%s' armazenado para o final da venda.", cliente_id_hash)

        # Envia a venda, o hash, o RRN, o timestamp e o TOKEN para a consulta de desconto
        res = _consultar_desconto_switchsales(operacao, cliente_id_hash, rrn, timestamp, _ULTIMO_TOKEN)
        
        # LOG DE DIAGNÓSTICO: Exibe a resposta completa da ACTION 3
        resposta_completa_str = json.dumps(res, indent=2)
        logger.info("RESPOSTA COMPLETA DA ACTION 3:\n%s", resposta_completa_str)
        # dialogs.mostrar_mensagem(f"Resposta ACTION 3 (para debug):\n{resposta_completa_str}") # Pode ser removido
        # FIM DO LOG DE DIAGNÓSTICO

        if res.get("resultCode") != "00":
            msg_erro = res.get("toPrint", "Erro desconhecido da API Switch Sales.")
            logger.error("API retornou erro na consulta: %s", msg_erro)
            dialogs.mostrar_mensagem(f"Consulta falhou: {msg_erro}")
            # Limpa tudo em caso de falha
            _ULTIMO_CLIENTE_ID, _ULTIMO_RRN, _ULTIMO_TIMESTAMP, _ULTIMO_TOKEN = "", "", "", ""
            return ""

        # O saldo disponível vem no campo 'additionalData.balance' da resposta
        saldo_disponivel_centavos = res.get("additionalData", {}).get("balance", "0")
        try:
            saldo_disponivel = float(saldo_disponivel_centavos) / 100.0
        except (ValueError, TypeError):
            saldo_disponivel = 0.0

    except Exception as exc:
        logger.exception("Falha na consulta de desconto.")
        dialogs.mostrar_mensagem(str(exc))
        # Limpa tudo em caso de falha
        _ULTIMO_CLIENTE_ID, _ULTIMO_RRN, _ULTIMO_TIMESTAMP, _ULTIMO_TOKEN = "", "", "", ""
        return ""

    if saldo_disponivel <= 0:
        dialogs.mostrar_mensagem("Cliente sem saldo disponível para desconto.")
        # Não limpa o ID aqui, pois a venda ainda pode precisar ser registrada sem desconto.
        return ""

    # Pergunta se o cliente quer usar o desconto
    if not dialogs.pergunta_sim_nao(
            f"Cliente possui R$ {saldo_disponivel:,.2f} em saldo disponível. Deseja aplicar desconto nesta venda?"):
        # O cliente não quis o desconto, mas a venda ainda deve ser registrada.
        return ""

    # Solicita o valor do desconto que o cliente quer usar
    # Busca subtotal_para_desconto nos locais possíveis
    subtotal_para_desconto_raw = (
        operacao.get("totais", {}).get("subtotal_para_desconto") or
        operacao.get("consumos", [{}])[0].get("venda", {}).get("subtotal_para_desconto") or
        0
    )
    logger.info("subtotal_para_desconto RAW: %s (tipo: %s)", subtotal_para_desconto_raw, type(subtotal_para_desconto_raw))
    logger.info("Buscando em operacao.totais: %s", operacao.get("totais", {}).get("subtotal_para_desconto"))
    logger.info("Buscando em operacao.consumos[0].venda: %s", 
                operacao.get("consumos", [{}])[0].get("venda", {}).get("subtotal_para_desconto"))
    
    try:
        # Aceita int, float, string com números, etc.
        if isinstance(subtotal_para_desconto_raw, str):
            # Se for string, normaliza vírgula para ponto antes de converter
            subtotal_para_desconto_raw = subtotal_para_desconto_raw.replace(",", ".")
        subtotal_para_desconto = float(subtotal_para_desconto_raw)
        logger.info("Conversão bem-sucedida de %s (%s) para float: %.2f", 
                    subtotal_para_desconto_raw, type(subtotal_para_desconto_raw), subtotal_para_desconto)
    except (ValueError, TypeError) as e:
        logger.warning("Erro ao converter subtotal_para_desconto '%s' (%s) para float: %s. Usando 0.", 
                       subtotal_para_desconto_raw, type(subtotal_para_desconto_raw), e)
        subtotal_para_desconto = 0.0
    
    logger.info("subtotal_para_desconto convertido: %.2f", subtotal_para_desconto)
    valor_maximo_desconto = min(saldo_disponivel, subtotal_para_desconto)
    logger.info("Valor máximo de desconto calculado: %.2f (saldo: %.2f, subtotal: %.2f)", 
                valor_maximo_desconto, saldo_disponivel, subtotal_para_desconto)
    
    valor_desconto_str = dialogs.pedir_valor(
        f"Informe o valor do desconto a ser aplicado nessa venda (máximo: R$ {valor_maximo_desconto:.2f})"
    )
    
    if not valor_desconto_str:
        # Usuário cancelou a entrada do valor
        return ""
    
    try:
        # Permite vírgula ou ponto como separador decimal
        valor_desconto_normalizado = valor_desconto_str.strip().replace(",", ".")
        valor_desconto = float(valor_desconto_normalizado)
        logger.info("Valor do desconto informado pelo usuário: '%s' -> convertido para: %.2f", 
                    valor_desconto_str, valor_desconto)
    except ValueError:
        dialogs.mostrar_mensagem("Valor inválido informado. Use apenas números com vírgula ou ponto como separador decimal.")
        return ""
    
    # Valida o valor do desconto
    if valor_desconto <= 0:
        dialogs.mostrar_mensagem("O valor do desconto deve ser maior que zero.")
        return ""
    
    if valor_desconto > valor_maximo_desconto:
        dialogs.mostrar_mensagem(f"O valor do desconto não pode ser maior que R$ {valor_maximo_desconto:,.2f}.")
        return ""

    # Retorna o JSON completo do evento original, alterando o desconto nos modificadores e operação
    ctx_retorno = ctx.copy()  # Copia o contexto original completo
    
    # MARCA que o desconto foi aplicado via Switch Sales
    _DESCONTO_SWITCH_SALES_APLICADO = True
    logger.info("MARCADO: Desconto aplicado via Switch Sales (será ACTION 8 no fechamento)")
    
    # Aplica o desconto nos modificadores
    if "modificadores" not in ctx_retorno:
        ctx_retorno["modificadores"] = {}
    
    ctx_retorno["modificadores"]["desconto_valor"] = f"{valor_desconto:.2f}"
    ctx_retorno["modificadores"]["desconto_motivo"] = "Benefício Switch Sales"
    
    # Também aplica o desconto na operação.totais.desconto para garantir
    if "operacao" in ctx_retorno and "totais" in ctx_retorno["operacao"]:
        ctx_retorno["operacao"]["totais"]["desconto"] = valor_desconto
        # Recalcula o total (subtotal + servico + taxa_externa - desconto + acrescimo)
        totais = ctx_retorno["operacao"]["totais"]
        novo_total = (totais.get("subtotal", 0) + 
                     totais.get("servico", 0) + 
                     totais.get("taxa_externa", 0) - 
                     valor_desconto + 
                     totais.get("acrescimo", 0))
        ctx_retorno["operacao"]["totais"]["total"] = novo_total
        ctx_retorno["operacao"]["totais"]["saldo"] = novo_total
        ctx_retorno["operacao"]["totais"]["falta"] = novo_total
        
        logger.info("Totais atualizados: desconto=%.2f, total=%.2f", valor_desconto, novo_total)
    
    # Atualiza o valor_total da operação
    if "operacao" in ctx_retorno:
        ctx_retorno["operacao"]["valor_total"] = ctx_retorno["operacao"]["totais"]["total"]
    
    logger.info("Desconto aplicado: modificadores.desconto_valor=%s, operacao.totais.desconto=%.2f", 
                f"{valor_desconto:.2f}", valor_desconto)
    return json.dumps(ctx_retorno)


def _handle_caixa_finalizado(ctx: dict) -> str:
    global _ULTIMO_CLIENTE_ID, _DESCONTO_SWITCH_SALES_APLICADO
    logger.info("--- HANDLER: CaixaFinalizado ---")
    logger.info("Contexto recebido no handler: %s", json.dumps(ctx, indent=2, ensure_ascii=False))
    
    operacao = ctx.get("operacao", {})
    logger.info("Operação extraída: %s", json.dumps(operacao, indent=2, ensure_ascii=False))

    # Usa o ID do cliente armazenado, em vez de depender do 'consumidor'
    if not _ULTIMO_CLIENTE_ID:
        logger.info("Nenhum cliente da Switch Sales foi identificado nesta venda → nada a enviar.")
        return ""

    # Injeta o clientID salvo na operação para a função _enviar_action_4_ou_6
    if operacao.get("consumos"):
        operacao["consumos"][0]["venda"]["cliente_id"] = _ULTIMO_CLIENTE_ID

    meios = [
        (it.get("meio", {}).get("descricao") or "").lower().strip()
        for it in operacao.get("caixa", {}).get("itens", [])
    ]
    
    # Verifica se houve uso de desconto Switch Sales nesta venda
    # Usa apenas a variável global que é marcada quando o desconto é aplicado via plugin
    
    # Se houve desconto Switch Sales (aplicado via plugin), usa ACTION 8
    # Se houve desconto manual do PDV (não aplicado via plugin), usa ACTION 4
    if _DESCONTO_SWITCH_SALES_APLICADO:
        action_type = 8
        logger.info("Enviando ACTION 8 (resgate de desconto) - desconto foi aplicado via Switch Sales.")
    else:
        # Provisoriamente sempre ACTION 4, independente do meio de pagamento
        # TODO: Quando a API for corrigida, voltar a usar ACTION 6 para dinheiro
        action_type = 4
        desconto_total = operacao.get("totais", {}).get("desconto", 0)
        if desconto_total > 0:
            logger.info("Enviando ACTION 4 - desconto manual do PDV detectado (%.2f).", desconto_total)
        else:
            logger.info("Enviando ACTION 4 - sem desconto.")
        
        if meios and all("dinheiro" in m for m in meios):
            logger.info("Pagamento detectado como dinheiro - futuramente será ACTION 6.")

    try:
        res = _enviar_action_4_6_ou_8(action_type, operacao)
        
        # Analisa a resposta da API
        result_code = res.get("resultCode")
        to_print = res.get("toPrint", "")

        if result_code == "00":
            logger.info("ACTION %d enviada com sucesso total (resultCode: 00).", action_type)
        # Códigos de falha que ainda são considerados "transferidos com sucesso"
        elif result_code in ("016", "018", "102", "105", "106", "211"):
            logger.warning(
                "ACTION %d foi recebida pela API, mas com um aviso (resultCode: %s). Mensagem: %s",
                action_type, result_code, to_print
            )
        else:
            # Outros códigos são erros que não foram transferidos
            logger.error(
                "Falha ao enviar ACTION %d. A API retornou um erro (resultCode: %s). Mensagem: %s",
                action_type, result_code, to_print
            )

    except Exception:
        logger.exception("Falha ao enviar ACTION %d", action_type)
    
    # Limpa as variáveis após o uso
    _ULTIMO_CLIENTE_ID = "" 
    _DESCONTO_SWITCH_SALES_APLICADO = False  # Limpa o flag de desconto
    return ""

# ================================================================
#  FUNÇÕES OBRIGATÓRIAS DO SDK
# ================================================================
def ativar_plugin(maquina: str) -> None:
    """Função chamada pelo Colibri quando o plugin é ativado."""
    logger.info("Plugin ativado na máquina: %s", maquina)
    registrar_assinaturas()
    

def configurar(maquinas_param: str | dict) -> None:
    """Abre o diálogo de configuração do plugin."""
    logger.info("Abrindo diálogo de configuração.")
    try:
        if not _db_conexao:
            msg = "A conexão com o banco de dados ainda não foi configurada pelo Colibri."
            logger.error(msg)
            dialogs.mostrar_mensagem(msg)
            return

        # Monta a string de conexão a partir do dicionário global
        conn_str = (
            f"DRIVER={{ODBC Driver 17 for SQL Server}};"
            f"SERVER={_db_conexao['servidor']};"
            f"DATABASE={_db_conexao['banco']};"
            f"UID={_db_conexao['usuario']};"
            f"PWD={_db_conexao['senha']}"
        )

        maquinas_info = {}
        if isinstance(maquinas_param, str):
            maquinas_info = json.loads(maquinas_param)
        elif isinstance(maquinas_param, dict):
            maquinas_info = maquinas_param
        
        from .config_dialog import show_config_dialog
        # Passa a string de conexão recém-criada para o diálogo
        show_config_dialog(maquinas_info, conn_str=conn_str)
    except Exception as exc:
        logger.exception("Erro na configuração.")
        dialogs.mostrar_mensagem(str(exc))
        

def desativar_plugin(maquina: str) -> None:
    """Função chamada pelo Colibri quando o plugin é desativado."""
    logger.info("Plugin desativado na máquina %s", maquina)

def registrar_assinaturas() -> None:
    for ev in EVENTOS_ASSINADOS:
        try:
            assinar_evento(PLUGIN_NAME, ev)
            logger.info("Assinado evento %s", ev)
        except Exception:
            logger.exception("Falha ao assinar evento %s", ev)

def configurar_db(servidor, banco, usuario, senha, provedor) -> None:
    global _db_conexao
    _db_conexao = {
        "servidor": servidor,
        "banco"   : banco,
        "usuario" : usuario,
        "senha"   : senha,
        "provedor": provedor,
    }
    logger.info("DB configurado (%s, %s)", provedor, banco)

def notificar(evento: str, contexto: str) -> str:
    logger.info("=" * 80)
    logger.info("EVENTO RECEBIDO: %s", evento)
    logger.info("CONTEXTO ORIGINAL (STRING): %s", contexto)
    
    try:
        ctx = json.loads(contexto)
        logger.info("CONTEXTO DECODIFICADO (JSON):")
        logger.info("%s", json.dumps(ctx, indent=2, ensure_ascii=False))
    except Exception:
        logger.exception("Contexto JSON inválido.")
        logger.info("=" * 80)
        return ""

    resultado = ""
    if evento == "EventoDeCaixa.CaixaIniciado":
        resultado = _handle_caixa_iniciado(ctx)
    elif evento == "EventoDeCaixa.CaixaFinalizado":
        resultado = _handle_caixa_finalizado(ctx)
    
    if resultado:
        logger.info("RESULTADO RETORNADO PARA O COLIBRI: %s", resultado)
    else:
        logger.info("NENHUM RESULTADO RETORNADO PARA O COLIBRI.")
    
    logger.info("=" * 80)
    return resultado

# ================================================================
#  ENDPOINTS REST / CHECKLIST / MACROS 
# ================================================================
def obter_dados_REST() -> str:
    return json.dumps({"endpoints": [
        {"caminho": "switchsales/status",  "metodo": "GET"},
        {"caminho": "switchsales/cliente", "metodo": "POST"},
    ]})

def tratar_REST(req_stream: str) -> str:
    logger.info("tratar_REST %s", req_stream)
    req = json.loads(req_stream)
    uri, cmd = req.get("URI", ""), req.get("Command", "GET")
    post    = req.get("PostStream", "{}")

    if "/switchsales/status" in uri and cmd == "GET":
        return json.dumps({"status": "ok", "versao": PLUGIN_VERSION})

    # Adiciona um novo endpoint para a ACTION 1
    if "/switchsales/iniciar_terminal" in uri and cmd == "POST":
        try:
            res = _iniciar_terminal_switchsales()
            return json.dumps(res)
        except Exception as exc:
            logger.exception("Erro ao tratar REST para /iniciar_terminal")
            return json.dumps({"error": str(exc)})

    if "/switchsales/cliente" in uri and cmd == "POST":
        phone = json.loads(post).get("phone", "")
        try:
            res = _consultar_desconto_switchsales(phone)
            return json.dumps(res)
        except Exception as exc:
            return json.dumps({"erro": str(exc)})

    return json.dumps({"erro": "Endpoint não encontrado"})

def obter_macro(nome: str) -> str:
    return {"VERSION": PLUGIN_VERSION, "NAME": PLUGIN_NAME}.get(nome, "")

def obter_verificacoes() -> str:
    return json.dumps([
        {"id": "ss_api_connection", "descricao": "Conexão com Switch Sales"},
    ])

def verificar_problemas(vid: str) -> str:
    if vid != "ss_api_connection":
        return json.dumps({"status": "desconhecido"})

    config = _obter_config_atual()
    if not config["switch_sales_url"]:
        return json.dumps({"status": "erro", "mensagem": "API não configurada"})

    tok = criar_token_switchsales()
    if "error" in tok:
        return json.dumps({"status": "erro", "mensagem": tok["error"]})
    return json.dumps({"status": "ok"})

def registrar_permissoes() -> str:
    return json.dumps({
        "descricao_plugin": "Integração com Switch Sales",
        "permissoes": [
            {"id": "ss_consultar_credito",
             "descricao": "Consultar crédito Switch Sales",
             "grupos_liberados": []},
            {"id": "ss_aplicar_desconto",
             "descricao": "Aplicar desconto Switch Sales",
             "grupos_liberados": []},
        ],
    })

def obter_dados_fabricante() -> str:
    return json.dumps({
        "fabricante": {
            "empresa": "Virtual Consultoria",
            "desenvolvedor": "Marcelo Martins",
        },
        "suporte": {
            "email": "marcelo.martins@virtualconsultoria.com",
            "telefone": "(22) 2647-6162",
        },
    }, ensure_ascii=False)

def obter_dados_licenca(_info) -> str:
    return json.dumps({
        "chave_extensao": "B83D4952-4BFB-4027-84B8-65D7CB4264FE",
        "sistema": True,
    })

def verificar_versao(_info) -> str:
    return ""  