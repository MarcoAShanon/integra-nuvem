"""
Módulo de logging padronizado para automações INTEGRA
"""

import logging
import os
from datetime import datetime
from pathlib import Path


class ConfigurarLogger:
    """
    Configura sistema de logs padronizado para as automações

    Características:
    - Logs em arquivo com rotação diária
    - Logs no console
    - Formato padronizado com timestamp
    """

    def __init__(self, nome_projeto, nivel=logging.INFO, pasta_logs="logs"):
        """
        Inicializa o logger

        Args:
            nome_projeto: Nome da automação/projeto
            nivel: Nível de log (DEBUG, INFO, WARNING, ERROR, CRITICAL)
            pasta_logs: Pasta onde salvar os logs
        """
        self.nome_projeto = nome_projeto
        self.logger = logging.getLogger(nome_projeto)
        self.logger.setLevel(nivel)

        # Evitar duplicação de handlers
        if self.logger.handlers:
            return

        # Criar pasta de logs se não existir
        Path(pasta_logs).mkdir(exist_ok=True)

        # Configurar handler de arquivo
        self._configurar_arquivo_log(pasta_logs)

        # Configurar handler de console
        self._configurar_console_log()

    def _configurar_arquivo_log(self, pasta_logs):
        """Configura logging em arquivo com nome baseado na data"""
        timestamp = datetime.now().strftime("%Y%m%d")
        arquivo_log = os.path.join(pasta_logs, f"{self.nome_projeto}_{timestamp}.log")

        arquivo_handler = logging.FileHandler(arquivo_log, encoding='utf-8')
        arquivo_handler.setLevel(logging.DEBUG)

        formatador = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        arquivo_handler.setFormatter(formatador)

        self.logger.addHandler(arquivo_handler)

    def _configurar_console_log(self):
        """Configura logging no console"""
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.INFO)

        formatador = logging.Formatter(
            '%(levelname)s - %(message)s'
        )
        console_handler.setFormatter(formatador)

        self.logger.addHandler(console_handler)

    def debug(self, mensagem):
        """Log nível DEBUG"""
        self.logger.debug(mensagem)

    def info(self, mensagem):
        """Log nível INFO"""
        self.logger.info(mensagem)

    def warning(self, mensagem):
        """Log nível WARNING"""
        self.logger.warning(mensagem)

    def error(self, mensagem):
        """Log nível ERROR"""
        self.logger.error(mensagem)

    def critical(self, mensagem):
        """Log nível CRITICAL"""
        self.logger.critical(mensagem)

    def exception(self, mensagem):
        """Log de exceção com traceback completo"""
        self.logger.exception(mensagem)


def criar_logger(nome_projeto, nivel=logging.INFO):
    """
    Função auxiliar para criar logger rapidamente

    Uso:
        logger = criar_logger("minha_automacao")
        logger.info("Mensagem")
    """
    return ConfigurarLogger(nome_projeto, nivel)