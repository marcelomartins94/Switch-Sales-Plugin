#coding: utf-8
import os
import json
import logging
from logging.handlers import RotatingFileHandler
from .colibri import mostrar_mensagem

__main_logger = None


def find_file(name, basename=None, default=None):
    """
    Find a file path form current folder to the root path, recursivelly.
    """
    if basename is not None:
        filename = name
        dirname = basename
    else:
        filename = os.path.basename(name)
        dirname = os.getcwd()

    while dirname:
        path = os.path.join(dirname, filename)
        if os.path.exists(path):
            return path  # *********
        dirname = os.path.dirname(dirname)
        drive, innerpath = os.path.splitdrive(dirname)
        if innerpath.strip() in ['/', '\\']:
            break
    return default


def module_path(arquivo):
    cam = os.path.dirname(arquivo)
    while not os.path.isdir(cam):
        novo = os.path.dirname(cam)
        if novo == cam:
            return
        cam = novo
    return cam


PLUGIN_PATH = module_path(__file__)
BASE_LOG_PATH = find_file('logs', PLUGIN_PATH, PLUGIN_PATH)
# procuro uma pasta master, dentro de 'logs'
if PLUGIN_PATH == BASE_LOG_PATH:
    LOG_PATH = PLUGIN_PATH
else:
    LOG_PATH = None


def setup_logger(logger_name, log_file, level=logging.DEBUG):
    logger = logging.getLogger(logger_name)
    formatter = logging.Formatter('%(asctime)s %(levelname)s %(message)s')
    arquivo = os.path.split(log_file)[1]

    global LOG_PATH, __main_logger
    if LOG_PATH is None:
        LOG_PATH = os.path.join(BASE_LOG_PATH, 'plugin' +
                                arquivo.split('.')[0].capitalize())
        if not os.path.exists(LOG_PATH):
            os.mkdir(LOG_PATH)
    fileHandler = RotatingFileHandler(
        os.path.join(LOG_PATH, arquivo),
        maxBytes=10000000, backupCount=2
    )
    fileHandler.setFormatter(formatter)
    logger.setLevel(level)
    logger.addHandler(fileHandler)
    __main_logger = logger

    return logger


def get_main_logger():
    """ Obtém o log principal instanciado na setup_logger """
    return __main_logger


def retornar(**kwargs):
    return json.dumps(kwargs)


def run_elevated(exe):
    import ctypes
    ctypes.windll.shell32.ShellExecuteW(None, "runas", exe, "", None, 1)


def problema_atualizacao_windows(nome_plugin):
    mensagem = 'O plugin não pode ser carregado pois depende de um Service Pack mais recente. ' \
               'Se este Windows já está atualizado com o último Service Pack, tente corrigir o ' \
               'problema clicando na próxima tela em "Instalar" ou em "Reparar". ' \
               'Deseja tentar agora?'
    ret = mostrar_mensagem(nome_plugin, json.dumps(dict(mensagem=mensagem, tipo='pergunta')))
    if ret == 6:
        cam_bin = find_file('bin', PLUGIN_PATH, PLUGIN_PATH)
        if os.path.exists(cam_bin):
            run_elevated(os.path.join(cam_bin, 'vcredist_x86_2017.exe'))
        else:
            mostrar_mensagem(nome_plugin, json.dumps(
                dict(mensagem='Não foi possível localizar o instalador do vcredist', tipo='erro')
            ))


import json
from urllib.parse import urlparse

# Import seguro do SDK do Colibri
try:
    from colibri import obter_configs
except ImportError:
    def obter_configs(plugin, maquina):
        return '{}'

PLUGIN_NAME = "switchsales"

def obter_configuracoes(maquina_id: int = 0) -> dict:
    """
    Lê as configurações salvas no Colibri.
    Retorna um dicionário vazio se nada estiver salvo.
    """
    raw = obter_configs(PLUGIN_NAME, maquina_id)
    try:
        return json.loads(raw).get("configs", {})
    except Exception:
        return {}

def ensure_scheme(url: str, usar_https: bool = False) -> str:
    """
    Garante que a URL comece com http:// ou https://
    
    Exemplos:
    - "api.example.com" → "http://api.example.com"
    - "api.example.com" (https=True) → "https://api.example.com"
    - "http://api.example.com" → "http://api.example.com" (sem mudança)
    """
    if not url:
        return url
    
    parts = urlparse(url)
    if not parts.scheme:  # Se não tem http:// ou https://
        prefix = "https://" if usar_https else "http://"
        return prefix + url.lstrip("/")
    
    return url