"""
Módulo para localização de marcadores na árvore de documentos do SEI.

Este módulo fornece funcionalidades para:
- Verificar se marcador está presente na árvore
- Validar presença de marcadores específicos
"""

import logging
import random
import time
from typing import Optional
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException

from .iframes import IframesSei


class MarcadorArvoreDocumentos:
    """
    Classe para localizar marcadores na árvore de documentos do SEI.

    Verifica se um marcador específico está presente na árvore
    de documentos de um processo.

    Args:
        navegador: Instância do WebDriver do Selenium
        marcador: Nome do marcador a ser localizado
        callback_log: Função de callback para logging (opcional)
    """

    def __init__(self, navegador, marcador: str, callback_log: Optional[callable] = None):
        self.driver = navegador
        self.marcador = marcador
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

    def localizar_marcador(self) -> bool:
        """
        Localiza marcador na árvore de documentos.

        Busca por um link que contenha uma imagem com o título
        correspondente ao marcador especificado.

        Returns:
            True se marcador foi encontrado, False caso contrário
        """
        try:
            self.log(f"Localizando marcador: {self.marcador}")

            # Volta ao contexto padrão
            self.driver.switch_to.default_content()
            time.sleep(self._tempo_aleatorio())

            # Navega para iframe da árvore
            IframesSei(self.driver, 'Arvore documentos', self.callback_log).navegar_iframes_sei()
            self.log("Navegação para iframe 'Arvore documentos' realizada")

            time.sleep(self._tempo_aleatorio())

            # Busca pelo link que contém a imagem com o marcador
            elemento = WebDriverWait(self.driver, 3).until(
                EC.element_to_be_clickable(
                    (By.XPATH, f'//a[@class="infraArvoreNoAcao"]//img[contains(@title, "{self.marcador}")]')
                )
            )

            self.log(f"Marcador '{self.marcador}' encontrado na árvore", "success")
            return True

        except TimeoutException:
            self.log(f"Marcador '{self.marcador}' não está presente", "warning")
            return False

        except Exception as e:
            self.log(f"Erro ao localizar marcador: {str(e)}", "error")
            return False

        finally:
            self.driver.switch_to.default_content()