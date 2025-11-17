"""
Módulo para navegação entre iframes do SEI.

Este módulo fornece funcionalidades para:
- Navegar entre diferentes iframes do sistema SEI
- Retry automático em caso de falha
- Suporte para os principais iframes utilizados
"""

import logging
import random
import time
from typing import Optional
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

from .core.decorators import iframe_retry_decorator


class IframesSei:
    """
    Classe para navegação entre iframes do SEI.

    Gerencia a navegação entre os diferentes iframes do sistema SEI,
    com retry automático em caso de falhas.

    Args:
        navegador: Instância do WebDriver do Selenium
        iframe: Nome do iframe de destino
        callback_log: Função de callback para logging (opcional)
    """

    def __init__(self, navegador, iframe: str, callback_log: Optional[callable] = None):
        self.driver = navegador
        self.iframe = iframe
        self.callback_log = callback_log
        self.logger = logging.getLogger(__name__)

    def log(self, mensagem: str, tipo: str = "info"):
        """
        Loga uma mensagem através do callback ou logger padrão.

        Args:
            mensagem: Mensagem a ser logada
            tipo: Tipo de log - 'info', 'success', 'warning', 'error'
        """
        if self.callback_log:
            self.callback_log(mensagem, tipo)

        if tipo == "error":
            self.logger.error(mensagem)
        elif tipo == "warning":
            self.logger.warning(mensagem)
        else:
            self.logger.info(mensagem)

    def _tempo_aleatorio(self, min_sec: float = 0.5, max_sec: float = 1.5) -> float:
        """
        Gera um tempo aleatório para simular comportamento humano.

        Args:
            min_sec: Tempo mínimo em segundos
            max_sec: Tempo máximo em segundos

        Returns:
            Tempo aleatório em segundos
        """
        return random.uniform(min_sec, max_sec)

    @iframe_retry_decorator(max_tentativas=3, delay_segundos=2)
    def navegar_iframes_sei(self) -> bool:
        """
        Navega para o iframe especificado no construtor.

        Suporta os seguintes iframes:
        - "Arvore documentos": Árvore de documentos do processo
        - "Exibe frame documentos": Frame de visualização de documentos
        - "Exibe documentos": Documento interno completo

        Returns:
            True se navegação foi bem sucedida, False caso contrário

        Raises:
            TimeoutException: Se timeout ao aguardar iframe
            StaleElementReferenceException: Se elemento ficou obsoleto
        """
        self.log(f"Iniciando navegação para o iframe: {self.iframe}")

        if self.iframe == "Arvore documentos":
            self.driver.switch_to.default_content()
            WebDriverWait(self.driver, 10).until(
                EC.frame_to_be_available_and_switch_to_it((By.NAME, 'ifrArvore'))
            )
            self.log("Switch para iframe 'Arvore documentos' realizado com sucesso", "success")
            return True

        elif self.iframe == "Exibe frame documentos":
            self.driver.switch_to.default_content()
            WebDriverWait(self.driver, 10).until(
                EC.frame_to_be_available_and_switch_to_it((By.NAME, 'ifrVisualizacao'))
            )
            self.log("Switch para iframe 'Exibe frame documentos' realizado com sucesso", "success")
            return True

        elif self.iframe == "Exibe documentos":
            self.driver.switch_to.default_content()
            WebDriverWait(self.driver, 10).until(
                EC.frame_to_be_available_and_switch_to_it((By.NAME, 'ifrVisualizacao'))
            )
            self.log("Switch para iframe 'Exibe frame documentos' realizado com sucesso")

            # Aguarda tempo aleatório para simular comportamento humano
            time.sleep(self._tempo_aleatorio())

            WebDriverWait(self.driver, 10).until(
                EC.frame_to_be_available_and_switch_to_it((By.ID, 'ifrArvoreHtml'))
            )
            self.log("Switch para iframe 'Exibe documentos' realizado com sucesso", "success")
            return True

        else:
            self.log(f"Iframe '{self.iframe}' não reconhecido", "error")
            return False