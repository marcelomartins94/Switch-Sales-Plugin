# SwitchSalesPlugin/config_dialog.py
# -*- coding: utf-8 -*-
"""
Janela de configuração do plugin Switch Sales.
100 % Tkinter – não depende de bibliotecas gráficas do Colibri.
"""

from __future__ import annotations
import json
import tkinter as tk
from tkinter import ttk, messagebox
import logging
import traceback
import sys
import pyodbc

# Importa a função que executa a ACTION 1
from .plugin import _iniciar_terminal_switchsales

logger = logging.getLogger(__name__)

# --- Funções de Acesso Direto ao Banco de Dados ---

def _read_config_from_db(conn_str: str) -> dict:
    """Lê a configuração global do plugin diretamente do banco."""
    # Query corrigida conforme sua solicitação
    query = "SELECT valor FROM plugin_config WHERE plugin = 'SwitchSalesPlugin'"
    try:
        with pyodbc.connect(conn_str) as conn:
            with conn.cursor() as cursor:
                cursor.execute(query)
                row = cursor.fetchone()
                if row and row.valor:
                    return json.loads(row.valor)
    except Exception as e:
        logger.error("Erro ao ler configuração global do DB: %s", e)
    return {} # Retorna dict vazio se não encontrar ou der erro

def _write_config_to_db(conn_str: str, config_data: dict):
    """Grava a configuração global do plugin diretamente no banco."""
    config_json = json.dumps(config_data)
    
    # Query de atualização corrigida
    update_query = "UPDATE plugin_config SET valor = ? WHERE plugin = 'SwitchSalesPlugin'"
    # Query de inserção corrigida
    insert_query = "INSERT INTO plugin_config (plugin, maquina_id, configuracao, valor) VALUES ('SwitchSalesPlugin', null, 'config', ?)"
    
    with pyodbc.connect(conn_str) as conn:
        with conn.cursor() as cursor:
            cursor.execute(update_query, config_json)
            if cursor.rowcount == 0:
                cursor.execute(insert_query, config_json)
        conn.commit()

# ----------------------------------------------------------------------
#  Janela
# ----------------------------------------------------------------------
class ConfigDialog(tk.Toplevel):
    """Diálogo modal de configuração com acesso direto ao DB."""

    def __init__(self, parent: tk.Misc | None, conn_str: str):
        super().__init__(parent)
        self.conn_str = conn_str

        try:
            self.title("Configuração Global • Switch Sales")
            self.resizable(False, False)
            
            # --- Variáveis Tk ---
            self.url_var = tk.StringVar()
            self.terminal_id_var = tk.StringVar()
            self.acquirer_id_var = tk.StringVar()
            self.acquirer_pass_var = tk.StringVar()

            # --- Layout ---
            # Frame para os campos de configuração
            fields_frame = ttk.LabelFrame(self, text="Dados de Conexão", padding=(10, 5))
            fields_frame.grid(row=0, column=0, columnspan=2, sticky="ew", padx=5, pady=5)

            ttk.Label(fields_frame, text="URL da API").grid(row=0, column=0, sticky="w", padx=8, pady=4)
            ttk.Entry(fields_frame, textvariable=self.url_var, width=45).grid(row=0, column=1, padx=8, pady=4)

            ttk.Label(fields_frame, text="Terminal ID").grid(row=1, column=0, sticky="w", padx=8, pady=4)
            ttk.Entry(fields_frame, textvariable=self.terminal_id_var, width=25).grid(row=1, column=1, padx=8, pady=4)

            ttk.Label(fields_frame, text="Acquirer ID").grid(row=2, column=0, sticky="w", padx=8, pady=4)
            ttk.Entry(fields_frame, textvariable=self.acquirer_id_var, width=25).grid(row=2, column=1, padx=8, pady=4)

            ttk.Label(fields_frame, text="Senha").grid(row=3, column=0, sticky="w", padx=8, pady=4)
            ttk.Entry(fields_frame, textvariable=self.acquirer_pass_var, show="*", width=25).grid(row=3, column=1, padx=8, pady=4)

            # --- Botões de Ação ---
            action_frame = ttk.LabelFrame(self, text="Ações", padding=(10, 5))
            action_frame.grid(row=1, column=0, columnspan=2, sticky="ew", padx=5, pady=5)

            # Botão para iniciar o terminal
            ttk.Button(action_frame, text="Iniciar Terminal na API (ACTION 1)", command=self.run_action_1).pack(pady=5)

            # --- Botões de Controle ---
            btn_frame = ttk.Frame(self)
            btn_frame.grid(row=99, column=0, columnspan=2, pady=(12, 6))
            
            ttk.Button(btn_frame, text="Salvar Configuração", command=self.save_config).grid(row=0, column=0, padx=4)
            ttk.Button(btn_frame, text="Fechar", command=self.on_closing).grid(row=0, column=1, padx=4)

            # --- Inicialização ---
            self.load_config()
            self.center_window()
            
            # Configurações finais para exibição
            self.setup_window_behavior()
            
        except Exception as e:
            logger.error(f"Erro ao criar diálogo de configuração: {e}")
            self.destroy()
    
    def setup_window_behavior(self):
        """Configura comportamento da janela após criação completa."""
        try:
            # Previne que a janela seja minimizada ao clicar fora
            self.protocol("WM_DELETE_WINDOW", self.on_closing)
            
            # Configurações para manter sempre na frente - após a janela estar pronta
            self.after(100, self._configure_topmost)
            
            # Intercepta eventos de perda de foco - só depois que a janela estiver estável
            self.after(200, lambda: self.bind('<FocusOut>', self.on_focus_out))
            
        except Exception as e:
            logger.error(f"Erro ao configurar comportamento da janela: {e}")
    
    def _configure_topmost(self):
        """Configura a janela para ficar sempre na frente."""
        try:
            self.attributes('-topmost', True)
            self.lift()
            self.focus_force()
            self.grab_set()
        except Exception as e:
            logger.error(f"Erro ao configurar topmost: {e}")
    
    def on_focus_out(self, event):
        """Reforça que a janela fique sempre na frente quando perde o foco."""
        try:
            # Só aplica se o foco não foi para um widget filho desta janela
            if not str(event.widget).startswith(str(self)) and self.winfo_exists():
                self.after(50, self.force_to_front)
        except (AttributeError, tk.TclError):
            pass
    
    def force_to_front(self):
        """Força a janela para frente."""
        try:
            if self.winfo_exists():
                self.lift()
                self.attributes('-topmost', True)
                self.focus_force()
        except (AttributeError, tk.TclError):
            # Janela pode ter sido destruída
            pass
    
    def on_closing(self):
        """Gerencia o fechamento da janela."""
        self.destroy()

    def center_window(self):
        self.update_idletasks()
        w, h = self.winfo_width(), self.winfo_height()
        x = (self.winfo_screenwidth() - w) // 2
        y = (self.winfo_screenheight() - h) // 2
        self.geometry(f"{w}x{h}+{x}+{y}")

    def load_config(self, event=None):
        """Carrega a configuração global."""
        try:
            config = _read_config_from_db(self.conn_str)
            self.url_var.set(config.get("switch_sales_url", "https://api.switchsales.com"))
            self.terminal_id_var.set(config.get("terminal_id", ""))
            self.acquirer_id_var.set(config.get("acquirer_id", "POSFacil"))
            self.acquirer_pass_var.set(config.get("acquirer_pass", ""))
        except Exception as e:
            messagebox.showerror("Erro ao Carregar", f"Não foi possível ler a configuração do banco de dados:\n{e}", parent=self)

    def save_config(self):
        """Salva a configuração global."""
        config_data = {
            "switch_sales_url": self.url_var.get().strip(),
            "terminal_id": self.terminal_id_var.get().strip(),
            "acquirer_id": self.acquirer_id_var.get().strip(),
            "acquirer_pass": self.acquirer_pass_var.get(), # Senha não tem strip
        }
        
        try:
            _write_config_to_db(self.conn_str, config_data)
            messagebox.showinfo("Sucesso", "Configuração global salva com sucesso.", parent=self)
        except Exception as e:
            messagebox.showerror("Erro ao Salvar", f"Não foi possível gravar a configuração no banco de dados:\n{e}", parent=self)
            traceback.print_exc(file=sys.stderr)

    def run_action_1(self):
        """Executa a ACTION 1 e exibe o resultado para o usuário."""
        if not messagebox.askyesno("Confirmar Ação",
                                   "Isso tentará iniciar o terminal na API da Switch Sales com as configurações salvas.\n\nEsta ação só precisa ser feita uma vez.\n\nDeseja continuar?",
                                   parent=self):
            return

        try:
            # Chama a função diretamente do módulo do plugin
            result = _iniciar_terminal_switchsales()
            
            if "error" in result:
                messagebox.showerror("Erro na ACTION 1", f"A API retornou um erro:\n\n{result['error']}", parent=self)
            elif result.get("resultCode") == "00":
                messagebox.showinfo("Sucesso", "ACTION 1 executada com sucesso!\n\nO terminal foi iniciado na API.", parent=self)
            else:
                msg = result.get('toPrint', json.dumps(result))
                messagebox.showwarning("Aviso da ACTION 1", f"A API respondeu, mas com um status inesperado (resultCode: {result.get('resultCode')}).\n\nMensagem:\n{msg}", parent=self)

        except Exception as e:
            messagebox.showerror("Erro Crítico", f"Ocorreu uma falha de comunicação ao tentar executar a ACTION 1:\n\n{e}", parent=self)

def show_config_dialog(maquinas_info: dict, conn_str: str, parent: tk.Misc | None = None) -> None:
    """
    Exibe o diálogo de configuração.
    """
    created_root = False
    root = None
    
    try:
        if parent is not None:
            root = parent
        else:
            root = tk.Tk()
            root.withdraw()
            # Configurações para janela raiz oculta
            root.attributes('-topmost', True)
            created_root = True

        # evita múltiplos diálogos
        if root:
            for widget in root.winfo_children():
                if isinstance(widget, ConfigDialog):
                    try:
                        widget.lift()
                        widget.focus_force()
                        return
                    except tk.TclError:
                        # Widget pode ter sido destruído
                        pass

        # Cria e exibe o diálogo
        dlg = ConfigDialog(root, conn_str=conn_str)
        
        # Força a exibição após um pequeno delay
        dlg.after(50, lambda: dlg.deiconify())
        dlg.after(100, lambda: dlg.lift())
        
        # Espera o diálogo ser fechado
        dlg.wait_window()

    except Exception as e:
        logger.error(f"Erro ao exibir diálogo de configuração: {e}")
        
    finally:
        # Limpa a janela raiz se foi criada aqui
        if created_root and root:
            try:
                root.destroy()
            except tk.TclError:
                pass
