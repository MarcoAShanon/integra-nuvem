# -*- coding: utf-8 -*-
"""
LogManager - Gerenciador de logs com níveis USER/INFO/DEBUG

Permite controle granular de logs exibidos na interface vs arquivos de log.
Reduz drasticamente logs na interface para melhorar performance e UX.

Autor: Sistema INTEGRA
Data: 15/11/2025
"""

from typing import Callable, Optional


class LogManager:
    """
    Gerenciador de logs com níveis de verbosidade.
    
    Níveis:
        - USER (1): Apenas etapas principais para usuário final
        - INFO (2): Informações importantes para arquivo de log
        - DEBUG (3): Detalhes técnicos para desenvolvimento
    """
    
    # Níveis de log
    NIVEL_USER = 1   # Apenas etapas principais na interface
    NIVEL_INFO = 2   # Informações importantes
    NIVEL_DEBUG = 3  # Detalhes técnicos completos
    
    def __init__(
        self,
        callback_log: Callable[[str, str], None],
        nivel_interface: int = NIVEL_USER,
        nivel_arquivo: int = NIVEL_DEBUG
    ):
        """
        Inicializa gerenciador de logs.
        
        Args:
            callback_log: Função callback(mensagem, nivel)
            nivel_interface: Nível mínimo para exibir na interface (default: USER)
            nivel_arquivo: Nível mínimo para gravar em arquivo (default: DEBUG)
        """
        self.callback_log = callback_log
        self.nivel_interface = nivel_interface
        self.nivel_arquivo = nivel_arquivo
        self._buffer_logs = []  # Buffer para evitar acúmulo na pilha
        self._max_buffer = 50  # Flush automático após N logs
    
    def log(
        self,
        mensagem: str,
        tipo: str = "info",
        nivel_minimo: int = NIVEL_INFO
    ) -> None:
        """
        Registra log com controle de nível.
        
        Args:
            mensagem: Mensagem a logar
            tipo: Tipo do log (info, debug, error, warning, success)
            nivel_minimo: Nível mínimo necessário (USER=1, INFO=2, DEBUG=3)
        """
        # Errors sempre são exibidos
        if tipo == "error":
            self.callback_log(mensagem, tipo)
            return
        
        # Verifica nível antes de logar
        if self.nivel_interface >= nivel_minimo:
            # Usa buffer para evitar chamadas diretas excessivas
            self._buffer_logs.append((mensagem, tipo))
            
            # Flush se buffer atingir limite
            if len(self._buffer_logs) >= self._max_buffer:
                self._flush_buffer()
    
    def _flush_buffer(self) -> None:
        """Descarrega buffer de logs acumulados"""
        if not self._buffer_logs:
            return
        
        for mensagem, tipo in self._buffer_logs:
            self.callback_log(mensagem, tipo)
        
        self._buffer_logs.clear()
    
    def flush(self) -> None:
        """Força flush do buffer (chamar ao final de processos)"""
        self._flush_buffer()
    
    def user(self, mensagem: str, tipo: str = "info") -> None:
        """Log nível USER - aparece sempre na interface"""
        self.log(mensagem, tipo, self.NIVEL_USER)
    
    def info(self, mensagem: str, tipo: str = "info") -> None:
        """Log nível INFO - informações importantes"""
        self.log(mensagem, tipo, self.NIVEL_INFO)
    
    def debug(self, mensagem: str, tipo: str = "debug") -> None:
        """Log nível DEBUG - detalhes técnicos"""
        self.log(mensagem, tipo, self.NIVEL_DEBUG)
    
    def error(self, mensagem: str) -> None:
        """Log de erro - sempre exibido"""
        self.log(mensagem, "error", self.NIVEL_USER)
    
    def warning(self, mensagem: str, nivel_minimo: int = NIVEL_INFO) -> None:
        """Log de aviso"""
        self.log(mensagem, "warning", nivel_minimo)
    
    def success(self, mensagem: str, nivel_minimo: int = NIVEL_USER) -> None:
        """Log de sucesso"""
        self.log(mensagem, "success", nivel_minimo)


class LogManagerFactory:
    """Factory para criar LogManagers configurados"""
    
    @staticmethod
    def criar_para_usuario(callback_log: Callable[[str, str], None]) -> LogManager:
        """Cria LogManager para usuário final (apenas etapas principais)"""
        return LogManager(
            callback_log=callback_log,
            nivel_interface=LogManager.NIVEL_USER,
            nivel_arquivo=LogManager.NIVEL_DEBUG
        )
    
    @staticmethod
    def criar_para_desenvolvedor(callback_log: Callable[[str, str], None]) -> LogManager:
        """Cria LogManager para desenvolvedor (todos os logs)"""
        return LogManager(
            callback_log=callback_log,
            nivel_interface=LogManager.NIVEL_DEBUG,
            nivel_arquivo=LogManager.NIVEL_DEBUG
        )
