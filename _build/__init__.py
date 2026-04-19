# -*- coding: utf-8 -*-
PLUGIN_NAME = 'SwitchSalesPlugin'
PLUGIN_VERSION = '1.0.0.0'

import json
import logging

logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(PLUGIN_NAME)

def retornar(**kwargs):
    return json.dumps(kwargs, ensure_ascii=False)


def obter_dados_fabricante():
    logger.debug("obter_dados_fabricante() chamada")
    return retornar(
        fabricante=dict(
            empresa="Virtual Consultoria",
            desenvolvedor="Marcelo Martins",
            termos_da_licenca="",
            direitos_de_copia="© virtualconsultoria 2025",
            marcas_registradas=""
        ),
        suporte=dict(
            email="marcelo.martins@virtualconsultoria.com",
            telefone="+55 22 2647-6162"
        )
    )

def obter_dados_licenca(info):
    logger.debug("obter_dados_licenca() chamada")
    return retornar(chave_extensao='B83D4952-4BFB-4027-84B8-65D7CB4264FE', sistema=True)

def configurar(maquinas):
    logger.debug("configurar() chamada")
    print("[Switch Sales] Abrindo tela de configuração...")

def configurar_db(servidor, banco, usuario, senha, provedor):
    logger.debug("configurar_db chamado")

def notificar(evento, contexto):
    logger.debug("notificar() evento=%s", evento)
    return retornar()

def verificar_versao(info):
    logger.debug("verificar_versao() chamada")
    return ''

def obter_verificacoes():
    logger.debug("obter_verificacoes() chamada")
    return retornar(verificacoes=[{"id":1,"descricao":"Diagnóstico"}])

def verificar_problemas(id):
    logger.debug("verificar_problemas() id=%s", id)
    return retornar(mensagem="OK", status="OK")

def assinar_evento(nome, evento):
    logger.info("Assinando evento '%s' para '%s'", evento, nome)

def registrar_assinaturas():
    logger.debug("Registrando assinaturas de eventos")
    assinar_evento(PLUGIN_NAME, 'Caixa.AguardandoCaixa')
    assinar_evento(PLUGIN_NAME, 'Venda.Concluida')

# Registra eventos na inicialização do módulo
try:
    registrar_assinaturas()
except Exception as e:
    logger.exception("Erro ao registrar eventos: %s", e)
