# -*- coding: utf-8 -*-
"""
Gerenciador de Sessão de Impressão - Terminal 3270 SIAPE

Módulo crítico para manter a sessão de impressão ativa no Terminal 3270.
A sessão de impressão falha silenciosamente após 6 minutos de inatividade,
impedindo a geração de PDFs mesmo que pareça estar funcionando.

Funcionalidades:
- Monitoramento de tempo de inatividade
- Reativação automática da sessão de impressão
- Gerenciamento de janela de relatórios
- Controle preventivo de timeout

Uso:
    >>> gerenciador = GerenciadorSessaoImpressao(callback_log=log_function)
    >>> gerenciador.reativar_se_necessario()  # Verifica e reativa se preciso
    >>> gerenciador.reativar_sessao_impressao()  # Força reativação

Versão: 1.0
Autor: Marco Aurélio - INTEGRA v3.7
"""

import time
import logging
from typing import Optional, Callable
from pywinauto import Application, Desktop


class GerenciadorSessaoImpressao:
    """
    Gerencia a sessão de impressão do Terminal 3270 SIAPE.
    
    A sessão de impressão do SIAPE apresenta falha silenciosa após 
    6 minutos de inatividade. Este gerenciador monitora e reativa 
    a sessão preventivamente.
    
    Attributes:
        callback_log: Função callback para logging
        ultima_reativacao: Timestamp da última reativação
        janela_impressao_titulo: Título da janela de relatórios
        tempo_limite_padrao: Tempo em segundos antes de reativar (padrão: 240s)
        
    Args:
        callback_log: Função para logging (assinatura: callback(msg, tipo))
        janela_titulo: Título customizado da janela (opcional)
        tempo_limite: Tempo customizado em segundos (opcional)
        
    Example:
        >>> def meu_log(msg, tipo="info"):
        ...     print("[{}] {}".format(tipo.upper(), msg))
        >>> 
        >>> gerenciador = GerenciadorSessaoImpressao(callback_log=meu_log)
        >>> gerenciador.reativar_se_necessario()
    """
    
    # Constantes do módulo
    JANELA_RELATORIOS_TITULO = "Relatorios 132 colunas - B"
    TEMPO_LIMITE_PADRAO = 240  # 4 minutos (margem de segurança antes dos 6 min)
    TIMEOUT_FECHAMENTO = 2.0
    TIMEOUT_REATIVACAO = 1.0
    DELAY_TAB = 0.6
    QUANTIDADE_TABS = 8
    
    def __init__(
        self,
        callback_log: Optional[Callable[[str, str], None]] = None,
        janela_titulo: Optional[str] = None,
        tempo_limite: Optional[int] = None
    ):
        """
        Inicializa o gerenciador de sessão de impressão.
        
        Args:
            callback_log: Função para logging (msg, tipo)
            janela_titulo: Título customizado da janela de relatórios
            tempo_limite: Tempo limite customizado em segundos
        """
        self.callback_log = callback_log
        self.logger = logging.getLogger(__name__)
        self.ultima_reativacao = time.time()
        
        # Configurações customizáveis
        self.janela_impressao_titulo = janela_titulo or self.JANELA_RELATORIOS_TITULO
        self.tempo_limite_padrao = tempo_limite or self.TEMPO_LIMITE_PADRAO
        
        self.log("Gerenciador de Sessão de Impressão inicializado", "info")
    
    def log(self, mensagem: str, tipo: str = "info"):
        """
        Registra mensagem via callback ou logger padrão.
        
        Args:
            mensagem: Mensagem a ser registrada
            tipo: Tipo do log (info, warning, error, debug, success)
        """
        if self.callback_log:
            try:
                self.callback_log(mensagem, tipo)
                return
            except Exception:
                pass  # Fallback para logger padrão
        
        # Logger padrão
        nivel = {
            'info': logging.INFO,
            'warning': logging.WARNING,
            'error': logging.ERROR,
            'debug': logging.DEBUG,
            'success': logging.INFO
        }.get(tipo.lower(), logging.INFO)
        
        self.logger.log(nivel, mensagem)
    
    def verificar_necessidade_reativacao(
        self,
        tempo_limite: Optional[int] = None
    ) -> bool:
        """
        Verifica se a sessão precisa ser reativada.
        
        Args:
            tempo_limite: Tempo limite customizado em segundos
                         Se None, usa tempo_limite_padrao
        
        Returns:
            True se precisa reativar, False caso contrário
            
        Example:
            >>> if gerenciador.verificar_necessidade_reativacao():
            ...     gerenciador.reativar_sessao_impressao()
        """
        limite = tempo_limite or self.tempo_limite_padrao
        tempo_decorrido = time.time() - self.ultima_reativacao
        
        precisa_reativar = tempo_decorrido > limite
        
        if precisa_reativar:
            self.log(
                "Tempo limite de {:.0f}s atingido ({:.0f}s decorridos)".format(
                    limite, tempo_decorrido
                ),
                "warning"
            )
        
        return precisa_reativar
    
    def reativar_sessao_impressao(self) -> bool:
        """
        Força a reativação da sessão de impressão.
        
        Processo:
        1. Fecha a janela de relatórios (se existir)
        2. Clica na impressora no Painel de Controle
        3. Atualiza timestamp de última reativação
        
        Returns:
            True se reativou com sucesso, False caso contrário
            
        Example:
            >>> if gerenciador.reativar_sessao_impressao():
            ...     print("Sessão reativada!")
        """
        try:
            self.log("Iniciando reativação da sessão de impressão...", "info")
            
            # PASSO 1: Fechar janela de relatórios
            self.log("  Fechando janela de relatórios...", "debug")
            if self._fechar_janela_relatorios():
                self.log("  ✅ Janela fechada", "debug")
                time.sleep(self.TIMEOUT_FECHAMENTO)
            else:
                self.log("  ℹ️ Janela não encontrada (pode já estar fechada)", "debug")
            
            # PASSO 2: Clicar na impressora
            self.log("  Clicando na impressora...", "debug")
            if not self._clicar_impressora_painel():
                self.log("❌ Falha ao clicar na impressora", "error")
                return False
            
            # PASSO 3: Atualizar timestamp
            self.ultima_reativacao = time.time()
            self.log("✅ Sessão de impressão reativada com sucesso", "success")
            return True
            
        except Exception as e:
            self.log("❌ Erro na reativação: {}".format(str(e)), "error")
            return False
    
    def _fechar_janela_relatorios(self) -> bool:
        """
        Fecha apenas a janela de Relatórios, preservando o Terminal.
        
        Returns:
            True se fechou com sucesso ou janela não existe
            False se erro ao tentar fechar
        """
        try:
            desktop = Desktop(backend="win32")
            
            # Buscar janela de relatórios
            for window in desktop.windows():
                try:
                    titulo = window.window_text()
                    
                    if self.janela_impressao_titulo in titulo:
                        self.log(
                            "  Janela encontrada: {}".format(titulo),
                            "debug"
                        )
                        
                        # Tentar fechar normalmente
                        window.close()
                        time.sleep(self.TIMEOUT_REATIVACAO)
                        
                        # Verificar se fechou
                        if not window.exists():
                            self.log("  Janela fechada com sucesso", "debug")
                            return True
                        
                        # Se não fechou, tentar ALT+F4
                        self.log("  Tentando ALT+F4...", "debug")
                        window.close_alt_f4()
                        time.sleep(self.TIMEOUT_REATIVACAO)
                        return True
                        
                except Exception as e:
                    self.log(
                        "  Erro ao processar janela: {}".format(str(e)),
                        "debug"
                    )
                    continue
            
            # Janela não encontrada (não é erro)
            self.log(
                "  Janela '{}' não encontrada".format(
                    self.janela_impressao_titulo
                ),
                "debug"
            )
            return True
            
        except Exception as e:
            self.log(
                "❌ Erro ao fechar janela: {}".format(str(e)),
                "error"
            )
            return False
    
    def _clicar_impressora_painel(self) -> bool:
        """
        Clica na impressora através do Painel de Controle do Terminal.
        
        Navega usando TAB (8 vezes) e ENTER para acessar a impressora.
        
        Returns:
            True se clicou com sucesso, False caso contrário
        """
        try:
            # Conectar ao Painel de Controle
            app = Application().connect(title='Painel de controle')
            dlg = app['Painel de controle']
            
            # Garantir foco na janela
            dlg.set_focus()
            time.sleep(self.TIMEOUT_REATIVACAO)
            
            # Navegar até impressora (8 TABs)
            self.log(
                "  Navegando até impressora ({} TABs)...".format(
                    self.QUANTIDADE_TABS
                ),
                "debug"
            )
            
            for i in range(self.QUANTIDADE_TABS):
                dlg.type_keys('{TAB}')
                time.sleep(self.DELAY_TAB)
            
            # Pressionar ENTER para ativar
            self.log("  Pressionando ENTER...", "debug")
            dlg.type_keys('{ENTER}')
            time.sleep(self.TIMEOUT_REATIVACAO)
            
            self.log("  ✅ Impressora ativada", "debug")
            return True
            
        except Exception as e:
            self.log(
                "❌ Erro ao clicar na impressora: {}".format(str(e)),
                "error"
            )
            return False
    
    def reativar_se_necessario(
        self,
        tempo_limite: Optional[int] = None
    ) -> bool:
        """
        Verifica e reativa apenas se necessário.
        
        Método principal recomendado para uso. Verifica o tempo
        decorrido e só reativa se ultrapassou o limite.
        
        Args:
            tempo_limite: Tempo limite customizado em segundos
        
        Returns:
            True se sessão está ativa (reativou ou não precisou)
            False se falhou ao reativar
            
        Example:
            >>> # Usar antes de cada operação de impressão
            >>> if not gerenciador.reativar_se_necessario():
            ...     print("Erro: sessão não pôde ser reativada")
            ...     return False
            >>> # Continuar com impressão...
        """
        if self.verificar_necessidade_reativacao(tempo_limite):
            self.log("Tempo limite atingido, reativando...", "warning")
            return self.reativar_sessao_impressao()
        else:
            tempo_restante = (
                (tempo_limite or self.tempo_limite_padrao) - 
                (time.time() - self.ultima_reativacao)
            )
            self.log(
                "Sessão ativa. Próxima reativação em {:.0f}s".format(
                    tempo_restante
                ),
                "debug"
            )
            return True
    
    def obter_tempo_decorrido(self) -> float:
        """
        Retorna o tempo decorrido desde a última reativação.
        
        Returns:
            Tempo em segundos desde última reativação
            
        Example:
            >>> tempo = gerenciador.obter_tempo_decorrido()
            >>> print("Tempo desde última reativação: {:.1f}s".format(tempo))
        """
        return time.time() - self.ultima_reativacao
    
    def obter_tempo_restante(self, tempo_limite: Optional[int] = None) -> float:
        """
        Retorna o tempo restante até precisar reativar.
        
        Args:
            tempo_limite: Tempo limite customizado em segundos
        
        Returns:
            Tempo em segundos até reativação (pode ser negativo)
            
        Example:
            >>> tempo = gerenciador.obter_tempo_restante()
            >>> if tempo < 60:
            ...     print("Atenção: menos de 1 minuto restante!")
        """
        limite = tempo_limite or self.tempo_limite_padrao
        return limite - self.obter_tempo_decorrido()
    
    def resetar_timer(self):
        """
        Reseta o timer manualmente sem reativar sessão.
        
        Útil quando você sabe que a sessão foi reativada externamente.
        
        Example:
            >>> # Após reiniciar o Terminal manualmente
            >>> gerenciador.resetar_timer()
        """
        self.ultima_reativacao = time.time()
        self.log("Timer de sessão resetado manualmente", "info")
