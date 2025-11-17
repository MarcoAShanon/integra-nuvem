"""
Módulo para expandir pastas na árvore de documentos do SEI.
Permite expandir todas as pastas de uma vez para visualizar documentos.
"""

import logging
import time
import random
from typing import Optional

from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException


class ExpandirPastas:
    """
    Classe para expandir todas as pastas na árvore de documentos do SEI.

    Facilita a visualização de todos os documentos do processo ao
    expandir automaticamente todas as pastas da árvore.

    Attributes:
        driver: Instância do Selenium WebDriver
        callback_log: Função opcional para enviar logs para interface
    """

    def __init__(self, navegador, callback_log: Optional[callable] = None):
        """
        Inicializa a classe ExpandirPastas.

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

    def _navegar_para_arvore_documentos(self) -> bool:
        """
        Navega para o iframe da árvore de documentos.

        Returns:
            bool: True se conseguiu navegar, False caso contrário
        """
        try:
            self.driver.switch_to.default_content()
            time.sleep(self._tempo_aleatorio(0.3, 0.8))

            # Navegar para o iframe da árvore de documentos
            # TODO: Usar IframesSei quando disponível
            # IframesSei(self.driver, 'Arvore documentos').navegar_iframes_sei()

            # Por enquanto, navegação manual
            WebDriverWait(self.driver, 5).until(
                EC.frame_to_be_available_and_switch_to_it((By.NAME, 'ifrArvore'))
            )

            self.log("Navegação para árvore de documentos realizada", "info")
            return True

        except TimeoutException:
            self.log("Timeout ao navegar para árvore de documentos", "error")
            return False
        except Exception as e:
            self.log(f"Erro ao navegar para árvore de documentos: {str(e)}", "error")
            return False

    def expandir_todas_pastas(self) -> bool:
        """
        Expande todas as pastas na árvore de documentos do SEI.

        Clica no botão "Abrir todas as Pastas" para expandir
        toda a estrutura de documentos de uma vez.

        Returns:
            bool: True se expandiu ou se já estava expandido,
                  False em caso de erro
        """
        self.log("Expandindo todas as pastas da árvore de documentos...", "info")

        try:
            # Navegar para o iframe da árvore
            if not self._navegar_para_arvore_documentos():
                return False

            time.sleep(self._tempo_aleatorio(0.3, 0.8))

            # Localizar e clicar no botão "Abrir todas as Pastas"
            botao_expandir = WebDriverWait(self.driver, 3).until(
                EC.element_to_be_clickable((By.XPATH, '//img[@title="Abrir todas as Pastas"]'))
            )

            botao_expandir.click()
            self.log("Todas as pastas foram expandidas", "success")

            # Aguardar efeito do clique
            time.sleep(2)

            return True

        except TimeoutException:
            # Não encontrou o botão - provavelmente já está expandido
            self.log(
                "Árvore já está expandida ou botão não está disponível",
                "warning"
            )
            # Retorna True pois o objetivo (pastas expandidas) está alcançado
            return True

        except Exception as e:
            self.log(f"Erro ao expandir pastas: {str(e)}", "error")
            return False

        finally:
            # Voltar para o contexto padrão
            try:
                self.driver.switch_to.default_content()
            except:
                pass