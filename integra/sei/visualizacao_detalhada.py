"""
Módulo para ativar visualização detalhada no SEI.
Permite visualizar processos em modo detalhado na lista de processos.
"""

import logging
import time
import random
from typing import Optional

from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException


class VisualizacaoDetalhada:
    """
    Classe para ativar a visualização detalhada de processos no SEI.

    A visualização detalhada exibe mais informações sobre os processos
    na lista (como descrição, interessados, etc).

    Attributes:
        driver: Instância do Selenium WebDriver
        callback_log: Função opcional para enviar logs para interface
    """

    def __init__(self, navegador, callback_log: Optional[callable] = None):
        """
        Inicializa a classe VisualizacaoDetalhada.

        Args:
            navegador: Instância do Selenium WebDriver
            callback_log: Função opcional para callback de logs
        """
        self.driver = navegador
        self.callback_log = callback_log
        self.logger = logging.getLogger(__name__)

    def log(self, mensagem: str, tipo: str = "info"):
        """
        Envia log via callback ou logging padrão.

        Args:
            mensagem: Mensagem a ser logada
            tipo: Tipo do log (info, success, warning, error)
        """
        if self.callback_log:
            self.callback_log(mensagem, tipo)

        if tipo == "error":
            self.logger.error(mensagem)
        elif tipo == "warning":
            self.logger.warning(mensagem)
        elif tipo == "success":
            self.logger.info(mensagem)
        else:
            self.logger.info(mensagem)

    def _tempo_aleatorio(self, min_sec: float = 0.5, max_sec: float = 1.5) -> float:
        """
        Gera um tempo aleatório para simular comportamento humano.

        Args:
            min_sec: Tempo mínimo em segundos
            max_sec: Tempo máximo em segundos

        Returns:
            float: Tempo aleatório entre min_sec e max_sec
        """
        return random.uniform(min_sec, max_sec)

    def visualizar_detalhado(self) -> bool:
        """
        Ativa a visualização detalhada na lista de processos do SEI.

        A visualização detalhada mostra informações adicionais dos processos
        como descrição, interessados, observações, etc.

        Nota: O XPath usado é absoluto pois o botão não possui identificadores
        únicos consistentes. Este é o padrão do SEI para este elemento.

        Returns:
            bool: True se ativou a visualização detalhada com sucesso,
                  False caso contrário
        """
        self.log('Ativando visualização detalhada...', "info")
        time.sleep(self._tempo_aleatorio())

        try:
            # XPath absoluto necessário - botão não tem ID ou classe única
            # Estrutura: body > div[1] > div > div[2] > form > div > div[4] > div[1] > a
            xpath_botao = '/html/body/div[1]/div/div[2]/form/div/div[4]/div[1]/a'

            botao_detalhado = WebDriverWait(self.driver, 10).until(
                EC.element_to_be_clickable((By.XPATH, xpath_botao))
            )

            botao_detalhado.click()
            self.log('Visualização detalhada ativada com sucesso!', "success")
            time.sleep(self._tempo_aleatorio())

            return True

        except TimeoutException:
            self.log(
                "Botão de visualização detalhada não encontrado ou não clicável dentro do tempo limite.",
                "error"
            )
            self.log(
                "Verifique se você está na tela de lista de processos.",
                "warning"
            )
            return False

        except Exception as e:
            self.log(f'Erro inesperado ao ativar visualização detalhada: {str(e)}', "error")
            return False