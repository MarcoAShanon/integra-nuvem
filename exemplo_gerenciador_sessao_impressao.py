# -*- coding: utf-8 -*-
"""
Exemplo de Uso: GerenciadorSessaoImpressao

Demonstra como usar o gerenciador de sessão de impressão
no contexto do INTEGRA v3.7.
"""

from integra.siape import GerenciadorSessaoImpressao


# =====================================================
# EXEMPLO 1: Uso Básico
# =====================================================

def exemplo_basico():
    """Uso mais simples possível"""
    
    # Criar gerenciador
    gerenciador = GerenciadorSessaoImpressao()
    
    # Usar antes de cada impressão
    if gerenciador.reativar_se_necessario():
        print("Sessão OK - pode imprimir!")
    else:
        print("ERRO: Não foi possível reativar sessão")


# =====================================================
# EXEMPLO 2: Com Callback de Logging
# =====================================================

def exemplo_com_logging():
    """Uso com logging personalizado"""
    
    def meu_log(mensagem, tipo="info"):
        """Função de log customizada"""
        simbolo = {
            'info': 'ℹ️',
            'success': '✅',
            'warning': '⚠️',
            'error': '❌',
            'debug': '🔍'
        }.get(tipo, '📝')
        
        print("{} [{}] {}".format(simbolo, tipo.upper(), mensagem))
    
    # Criar com callback
    gerenciador = GerenciadorSessaoImpressao(callback_log=meu_log)
    
    # Usar
    gerenciador.reativar_se_necessario()


# =====================================================
# EXEMPLO 3: Loop de Processamento (Múltiplas Impressões)
# =====================================================

def exemplo_loop_processamento():
    """Uso em loop de múltiplos processos"""
    
    gerenciador = GerenciadorSessaoImpressao()
    processos = ["14022.001/2024", "14022.002/2024", "14022.003/2024"]
    
    for processo in processos:
        # IMPORTANTE: Verificar ANTES de cada impressão
        if not gerenciador.reativar_se_necessario():
            print("Erro ao reativar sessão - pulando processo {}".format(processo))
            continue
        
        # Fazer impressão
        print("Processando: {}".format(processo))
        # ... código de impressão aqui ...
        
        # Verificar tempo restante
        tempo_restante = gerenciador.obter_tempo_restante()
        print("Tempo até próxima reativação: {:.0f}s".format(tempo_restante))


# =====================================================
# GUIA DE INTEGRAÇÃO NO PROJETO
# =====================================================

"""
PASSO A PASSO PARA INTEGRAR NO SEU CÓDIGO:

1. IMPORTAR o módulo:
   
   from integra.siape import GerenciadorSessaoImpressao

2. CRIAR INSTÂNCIA na inicialização da classe:
   
   def __init__(self, driver, callback_log):
       self.gerenciador_impressao = GerenciadorSessaoImpressao(
           callback_log=callback_log
       )

3. USAR ANTES DE CADA IMPRESSÃO:
   
   # Antes de gerar PDF/comprovante/relatório
   if not self.gerenciador_impressao.reativar_se_necessario():
       self.log("Erro ao reativar sessão", "error")
       return False
   
   # Continuar com impressão...

4. LOCAIS CRÍTICOS NO SEU PROJETO:
   
   - ComprovanteLancamentoModulo.gerar_comprovante()
   - GriaproAdm (antes de confirmar lançamento)
   - GrinbenefSiape (antes de salvar)
   - Qualquer AutomacaoImpressao

IMPORTANTE:
- A sessão falha SILENCIOSAMENTE após 6 minutos
- Use tempo_limite=240s (4min) para margem de segurança
- SEMPRE verificar antes de operações de impressão
"""


if __name__ == "__main__":
    print("=" * 60)
    print("EXEMPLOS DE USO - GerenciadorSessaoImpressao")
    print("=" * 60)
    print()
    
    print("1. Exemplo Básico:")
    exemplo_basico()
