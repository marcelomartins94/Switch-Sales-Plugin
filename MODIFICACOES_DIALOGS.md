# Resumo das Modificações Realizadas

## Problema Original
Quando o diálogo era disparado no PDV, se o usuário clicava fora da janela, a tela sumia, indo para trás de outras aplicações.

## Soluções Implementadas

### 1. Diálogos Sempre na Frente
**Arquivo modificado:** `src/dialogs.py`

**Modificações realizadas:**
- Adicionada função auxiliar `_configurar_janela_topmost()` que:
  - Define `attributes('-topmost', True)` para manter sempre na frente
  - Chama `lift()` e `focus_force()` para garantir foco
  - Centraliza a janela na tela automaticamente
  - Garante que a janela não esteja minimizada

- Todas as funções de diálogo foram modificadas:
  - `pergunta_sim_nao()`
  - `pedir_telefone()`
  - `pedir_valor()`
  - `mostrar_mensagem()`

### 2. Diálogo de Configuração Sempre na Frente
**Arquivo modificado:** `src/config_dialog.py`

**Modificações realizadas:**
- Configuração `attributes('-topmost', True)` no construtor
- Método `on_focus_out()` para reforçar que fique na frente quando perde foco
- Método `force_to_front()` para forçar janela para frente
- Método `on_closing()` para gerenciar fechamento adequado

### 3. Diálogo Personalizado para Telefone
**Arquivo modificado:** `src/dialogs.py`

**Nova funcionalidade na `pedir_telefone()`:**
- **Campos separados**: DDD (2 dígitos) + Telefone (8-9 dígitos)
- **Navegação automática**: Pula do DDD para o telefone após 2 dígitos
- **Validação em tempo real**: Aceita apenas números
- **Limitação de caracteres**: DDD máximo 2, telefone máximo 9
- **Prefixo automático**: Sistema adiciona "55" automaticamente
- **Interface melhorada**: Diálogo visual mais intuitivo

### 4. Arquivo de Teste
**Arquivo criado:** `teste_dialogs_topmost.py`

**Funcionalidades:**
- Testa todos os tipos de diálogos
- Demonstra o funcionamento do prefixo automático
- Permite validar se diálogos ficam sempre na frente

## Como Usar

### Telefones
**Antes**: Usuário digitava `5511999887766` em um campo único
**Agora**: 
- Campo DDD: `11` (máximo 2 dígitos)
- Campo Telefone: `999887766` (8 ou 9 dígitos)
- Resultado final: `5511999887766` (prefixo "55" automático)
- **Navegação**: Pula automaticamente para o telefone após digitar DDD

### Comportamento dos Diálogos
- Todos os diálogos agora ficam sempre visíveis
- Mesmo clicando em outras janelas, os diálogos permanecem na frente
- Janelas são centralizadas automaticamente na tela

## Compatibilidade
- Mantém 100% de compatibilidade com o código existente
- Não quebra nenhuma funcionalidade anterior
- Melhora apenas a experiência do usuário

## Teste
Execute o arquivo `teste_dialogs_topmost.py` para testar as funcionalidades:
```bash
python teste_dialogs_topmost.py
```