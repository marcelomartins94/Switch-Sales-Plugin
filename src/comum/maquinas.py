# coding: utf-8
import adodbapi
from scripts.strings_conn import obter_ado_connstr
from .util import get_main_logger


def obter_maquinas_ativas(um_plugin, dados_conexao):
    query = """
    select p.maquina_id, nm_maquina = m.nome
    from plugin_maquina p with(nolock)
    left join maquina m with(nolock) on p.maquina_id = m.id
    where p.nome = '{}' and p.ativo=1
    """

    c = adodbapi.connect(obter_ado_connstr(dados_conexao))
    try:
        cursor = c.cursor()
        cursor.execute(
            query.format(um_plugin)
        )
        rows = cursor.fetchall()
        return {x[0]: x[1] for x in rows}
    except:
        get_main_logger().exception('erro na lista de máquinas')
    finally:
        c.close()
