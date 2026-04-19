"""Diálogos auxiliares para o plugin."""

import tkinter as tk
from tkinter import simpledialog, messagebox



DADOS_FABRICANTE = {
    "fabricante":
        {
            "empresa": "NCR Corporation",
            "desenvolvedor": "Equipe Colibri Agile",
            "termos_da_licenca": "",
            "direitos_de_copia": "",
            "marcas_registradas":
                "Colibri® é marca registrada da NCR Corporation"
        },
    "suporte":
        {
            "email": "suporte.canais@ncr.com",
            "url": "",
            "telefone": "(11)3323-3731"
        }
}



def pergunta_sim_nao(mensagem):
    """Exibe diálogo Sim/Não. Retorna True para Sim."""
    root = tk.Tk()
    root.withdraw()
    root.attributes('-topmost', True)
    
    resultado = messagebox.askyesno("Pergunta", mensagem, parent=root)
    root.destroy()
    return resultado


class TelefoneDialog:
    """Diálogo personalizado para entrada de telefone com campos separados."""
    
    def __init__(self):
        self.resultado = ""
        self.cancelado = True
        
    def mostrar(self):
        """Mostra o diálogo e retorna o resultado."""
        try:
            # Cria janela principal
            self.root = tk.Tk()
            self.root.title("Telefone do Cliente")
            self.root.geometry("400x200")
            self.root.resizable(False, False)
            
            # Configurações para ficar sempre na frente
            self.root.attributes('-topmost', True)
            self.root.lift()
            self.root.focus_force()
            
            # Centralizar na tela
            self.root.update_idletasks()
            x = (self.root.winfo_screenwidth() // 2) - (400 // 2)
            y = (self.root.winfo_screenheight() // 2) - (200 // 2)
            self.root.geometry(f"400x200+{x}+{y}")
            
            # Criar interface
            self._criar_interface()
            
            # Intercepta fechamento da janela
            self.root.protocol("WM_DELETE_WINDOW", self._cancelar)
            
            # Foco no DDD
            self.entry_ddd.focus_set()
            
            # Inicia loop da janela
            self.root.mainloop()
            
            return self.resultado
            
        except Exception:
            return ""
    
    def _criar_interface(self):
        """Cria os elementos da interface."""
        # Frame principal com padding
        main_frame = tk.Frame(self.root, bg='white', padx=20, pady=20)
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Título
        titulo = tk.Label(main_frame, text="Digite o telefone do cliente", 
                         font=('Arial', 12, 'bold'), bg='white')
        titulo.pack(pady=(0, 10))
        
        # Subtítulo
        subtitulo = tk.Label(main_frame, text="O código do país (55) será adicionado automaticamente", 
                           font=('Arial', 9), fg='gray', bg='white')
        subtitulo.pack(pady=(0, 20))
        
        # Frame dos campos
        campos_frame = tk.Frame(main_frame, bg='white')
        campos_frame.pack(pady=(0, 20))
        
        # Campo DDD
        tk.Label(campos_frame, text="DDD:", font=('Arial', 10), bg='white').grid(row=0, column=0, sticky='e', padx=(0, 5))
        self.entry_ddd = tk.Entry(campos_frame, width=5, font=('Arial', 12), justify='center')
        self.entry_ddd.grid(row=0, column=1, padx=(0, 20))
        self.entry_ddd.bind('<KeyRelease>', self._validar_ddd)
        self.entry_ddd.bind('<KeyPress>', self._filtrar_numeros)
        
        # Campo Telefone  
        tk.Label(campos_frame, text="Telefone:", font=('Arial', 10), bg='white').grid(row=0, column=2, sticky='e', padx=(0, 5))
        self.entry_telefone = tk.Entry(campos_frame, width=15, font=('Arial', 12))
        self.entry_telefone.grid(row=0, column=3)
        self.entry_telefone.bind('<KeyRelease>', self._validar_telefone)
        self.entry_telefone.bind('<KeyPress>', self._filtrar_numeros)
        
        # Frame dos botões
        botoes_frame = tk.Frame(main_frame, bg='white')
        botoes_frame.pack()
        
        # Botões
        btn_ok = tk.Button(botoes_frame, text="OK", width=10, command=self._confirmar)
        btn_ok.pack(side=tk.LEFT, padx=(0, 10))
        
        btn_cancelar = tk.Button(botoes_frame, text="Cancelar", width=10, command=self._cancelar)
        btn_cancelar.pack(side=tk.LEFT)
        
        # Binds de teclado
        self.root.bind('<Return>', lambda e: self._confirmar())
        self.root.bind('<Escape>', lambda e: self._cancelar())
    
    def _filtrar_numeros(self, event):
        """Permite apenas números e teclas de controle."""
        if event.char.isdigit() or event.keysym in ['BackSpace', 'Delete', 'Left', 'Right', 'Tab']:
            return True
        return "break"
    
    def _validar_ddd(self, event):
        """Valida e limita DDD a 2 dígitos."""
        ddd = self.entry_ddd.get()
        # Remove não numéricos
        ddd_limpo = ''.join(filter(str.isdigit, ddd))
        
        # Limita a 2 dígitos
        if len(ddd_limpo) > 2:
            ddd_limpo = ddd_limpo[:2]
        
        # Atualiza se necessário
        if ddd != ddd_limpo:
            self.entry_ddd.delete(0, tk.END)
            self.entry_ddd.insert(0, ddd_limpo)
        
        # Pula para telefone quando completo
        if len(ddd_limpo) == 2:
            self.entry_telefone.focus_set()
    
    def _validar_telefone(self, event):
        """Valida e limita telefone a 9 dígitos."""
        telefone = self.entry_telefone.get()
        # Remove não numéricos
        telefone_limpo = ''.join(filter(str.isdigit, telefone))
        
        # Limita a 9 dígitos
        if len(telefone_limpo) > 9:
            telefone_limpo = telefone_limpo[:9]
        
        # Atualiza se necessário
        if telefone != telefone_limpo:
            self.entry_telefone.delete(0, tk.END)
            self.entry_telefone.insert(0, telefone_limpo)
    
    def _confirmar(self):
        """Confirma e valida os dados."""
        ddd = self.entry_ddd.get().strip()
        telefone = self.entry_telefone.get().strip()
        
        # Validações
        if len(ddd) != 2:
            messagebox.showerror("DDD Inválido", "O DDD deve ter exatamente 2 dígitos.", parent=self.root)
            self.entry_ddd.focus_set()
            return
        
        if len(telefone) < 8 or len(telefone) > 9:
            messagebox.showerror("Telefone Inválido", "O telefone deve ter entre 8 e 9 dígitos.", parent=self.root)
            self.entry_telefone.focus_set()
            return
        
        # Monta resultado
        self.resultado = f"55{ddd}{telefone}"
        self.cancelado = False
        self.root.destroy()
    
    def _cancelar(self):
        """Cancela o diálogo."""
        self.cancelado = True
        self.resultado = ""
        self.root.destroy()


def pedir_telefone():
    """Solicita número de telefone com diálogo personalizado."""
    try:
        dialog = TelefoneDialog()
        resultado = dialog.mostrar()
        return resultado if resultado else ""
    except Exception:
        # Fallback para diálogo simples
        try:
            root = tk.Tk()
            root.withdraw()
            root.attributes('-topmost', True)
            
            telefone_entrada = simpledialog.askstring(
                "Telefone do Cliente", 
                "Digite DDD + telefone (ex: 11999999999):",
                parent=root
            )
            
            root.destroy()
            
            if telefone_entrada:
                telefone_limpo = ''.join(filter(str.isdigit, telefone_entrada))
                if len(telefone_limpo) >= 10 and len(telefone_limpo) <= 11:
                    return f"55{telefone_limpo}"
            
            return ""
            
        except Exception:
            return ""


class ValorDialog:
    """Diálogo personalizado para entrada de valor monetário."""
    
    def __init__(self, mensagem):
        self.mensagem = mensagem
        self.resultado = ""
        self.cancelado = True
        
    def mostrar(self):
        """Mostra o diálogo e retorna o resultado."""
        try:
            # Cria janela principal
            self.root = tk.Tk()
            self.root.title("Valor do Desconto")
            self.root.geometry("400x180")
            self.root.resizable(False, False)
            
            # Configurações para ficar sempre na frente
            self.root.attributes('-topmost', True)
            self.root.lift()
            self.root.focus_force()
            
            # Centralizar na tela
            self.root.update_idletasks()
            x = (self.root.winfo_screenwidth() // 2) - (400 // 2)
            y = (self.root.winfo_screenheight() // 2) - (180 // 2)
            self.root.geometry(f"400x180+{x}+{y}")
            
            # Criar interface
            self._criar_interface()
            
            # Intercepta fechamento da janela
            self.root.protocol("WM_DELETE_WINDOW", self._cancelar)
            
            # Foco no campo de valor
            self.entry_valor.focus_set()
            
            # Inicia loop da janela
            self.root.mainloop()
            
            return self.resultado
            
        except Exception:
            return ""
    
    def _criar_interface(self):
        """Cria os elementos da interface."""
        # Frame principal com padding
        main_frame = tk.Frame(self.root, bg='white', padx=20, pady=20)
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Mensagem
        label_msg = tk.Label(main_frame, text=self.mensagem, 
                           font=('Arial', 10), bg='white', wraplength=350, justify='left')
        label_msg.pack(pady=(0, 20))
        
        # Frame do campo
        campo_frame = tk.Frame(main_frame, bg='white')
        campo_frame.pack(pady=(0, 20))
        
        # Campo de valor
        tk.Label(campo_frame, text="R$", font=('Arial', 12), bg='white').pack(side=tk.LEFT)
        self.entry_valor = tk.Entry(campo_frame, width=20, font=('Arial', 12))
        self.entry_valor.pack(side=tk.LEFT, padx=(5, 0))
        self.entry_valor.bind('<KeyPress>', self._validar_entrada)
        
        # Frame dos botões
        botoes_frame = tk.Frame(main_frame, bg='white')
        botoes_frame.pack()
        
        # Botões
        btn_ok = tk.Button(botoes_frame, text="OK", width=10, command=self._confirmar)
        btn_ok.pack(side=tk.LEFT, padx=(0, 10))
        
        btn_cancelar = tk.Button(botoes_frame, text="Cancelar", width=10, command=self._cancelar)
        btn_cancelar.pack(side=tk.LEFT)
        
        # Binds de teclado
        self.root.bind('<Return>', lambda e: self._confirmar())
        self.root.bind('<Escape>', lambda e: self._cancelar())
    
    def _validar_entrada(self, event):
        """Valida entrada para permitir apenas números, vírgula e ponto."""
        char = event.char
        if char.isdigit() or char in '.,':
            return True
        elif event.keysym in ['BackSpace', 'Delete', 'Left', 'Right', 'Tab']:
            return True
        return "break"
    
    def _confirmar(self):
        """Confirma e retorna o valor."""
        valor = self.entry_valor.get().strip()
        
        if not valor:
            messagebox.showerror("Valor Inválido", "Por favor, informe um valor.", parent=self.root)
            self.entry_valor.focus_set()
            return
        
        # Substitui vírgula por ponto e valida
        try:
            valor_normalizado = valor.replace(',', '.')
            float(valor_normalizado)  # Testa se é um número válido
            self.resultado = valor
            self.cancelado = False
            self.root.destroy()
        except ValueError:
            messagebox.showerror("Valor Inválido", "Por favor, informe um valor numérico válido.", parent=self.root)
            self.entry_valor.focus_set()
    
    def _cancelar(self):
        """Cancela o diálogo."""
        self.cancelado = True
        self.resultado = ""
        self.root.destroy()


def pedir_valor(mensagem):
    """Solicita um valor monetário com diálogo personalizado sempre na frente."""
    try:
        dialog = ValorDialog(mensagem)
        resultado = dialog.mostrar()
        return resultado if resultado else ""
    except Exception:
        # Fallback para diálogo simples
        try:
            root = tk.Tk()
            root.withdraw()
            root.attributes('-topmost', True)
            root.lift()
            root.focus_force()
            
            valor = simpledialog.askstring("Valor do Desconto", mensagem, parent=root)
            root.destroy()
            return valor if valor else ""
        except Exception:
            return ""


def mostrar_mensagem(mensagem):
    """Exibe uma mensagem informativa."""
    root = tk.Tk()
    root.withdraw()
    root.attributes('-topmost', True)
    
    messagebox.showinfo("Informação", mensagem, parent=root)
    root.destroy()
