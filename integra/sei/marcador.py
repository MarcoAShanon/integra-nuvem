"""
Módulo para manipulação de marcadores no SEI.
Permite selecionar marcadores específicos na interface do SEI.
"""

import logging
import time
import random
from typing import Optional

from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException


class MarcadorSei:
    """
    Classe para procurar e selecionar marcadores no SEI.

    Attributes:
        driver: Instância do Selenium WebDriver
        marcador: Código/ID do marcador a ser selecionado
        callback_log: Função opcional para enviar logs para interface
    """

    def __init__(self, navegador, marcador: str, callback_log: Optional[callable] = None):
        """
        Inicializa a classe MarcadorSei.

        Args:
            navegador: Instância do Selenium WebDriver
            marcador: Código/ID do marcador (ex: "1", "2", "3")
            callback_log: Função opcional para callback de logs
        """
        self.driver = navegador
        self.marcador = marcador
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

    def procurar_marcador_sei(self) -> bool:
        """
        Procura e seleciona um marcador específico no SEI.

        Sequência de ações:
        1. Clica no link "Ver por marcadores"
        2. Clica no marcador específico usando seu código

        Returns:
            bool: True se o marcador foi encontrado e selecionado com sucesso,
                  False caso contrário
        """
        self.log(f'Iniciando a procura pelo marcador: {self.marcador}', "info")

        try:
            # Clica no link "Ver por marcadores"
            link_marcadores = WebDriverWait(self.driver, 10).until(
                EC.element_to_be_clickable((By.LINK_TEXT, "Ver por marcadores"))
            )
            link_marcadores.click()
            self.log('Link "Ver por marcadores" clicado com sucesso.', "info")
            time.sleep(self._tempo_aleatorio())

            # Clica no marcador específico usando o código do marcador
            xpath_marcador = f'//*[@onclick="filtrarMarcador({self.marcador})"]'
            elemento_marcador = WebDriverWait(self.driver, 10).until(
                EC.element_to_be_clickable((By.XPATH, xpath_marcador))
            )
            elemento_marcador.click()
            self.log(f'Marcador "{self.marcador}" selecionado com sucesso.', "success")
            time.sleep(self._tempo_aleatorio())

            return True

        except TimeoutException:
            self.log(
                f'Não foi possível encontrar ou clicar no marcador "{self.marcador}" dentro do tempo limite.',
                "error"
            )
            self.log("Não há processos para o marcador ou o marcador não existe.", "warning")
            return False

        except Exception as e:
            self.log(f'Erro inesperado ao procurar marcador: {str(e)}', "error")
            return False