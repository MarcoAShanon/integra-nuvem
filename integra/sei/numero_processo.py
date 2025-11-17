"""
Módulo para obter informações do processo no SEI.
Permite capturar número do processo e técnico atribuído.
"""

import logging
import time
import random
from typing import Optional

from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException


class NumeroProcesso:
    """
    Classe para obter informações do processo no SEI.

    Permite capturar:
    - Número do processo selecionado
    - Nome do técnico atribuído ao processo

    Attributes:
        driver: Instância do Selenium WebDriver
        callback_log: Função opcional para enviar logs para interface
    """

    def __init__(self, navegador, callback_log: Optional[callable] = None):
        """
        Inicializa a classe NumeroProcesso.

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

    def _navegar_para_iframe_arvore(self) -> bool:
        """
        Navega para o iframe da árvore de processos.

        Returns:
            bool: True se conseguiu navegar, False caso contrário
        """
        try:
            self.driver.switch_to.default_content()
            WebDriverWait(self.driver, 5).until(
                EC.frame_to_be_available_and_switch_to_it((By.NAME, 'ifrArvore'))
            )
            return True
        except TimeoutException:
            self.log("Timeout ao navegar para iframe da árvore", "error")
            return False
        except Exception as e:
            self.log(f"Erro ao navegar para iframe da árvore: {str(e)}", "error")
            return False

    def obter_numero_processo(self) -> Optional[str]:
        """
        Obtém o número do processo atualmente selecionado na árvore do SEI.

        O método:
        1. Navega para o iframe da árvore
        2. Localiza o nó selecionado
        3. Extrai o texto (número do processo)

        Returns:
            str: Número do processo ou None se não conseguir obter
        """
        self.log("Obtendo número do processo...", "info")

        try:
            # Navegar para iframe da árvore
            if not self._navegar_para_iframe_arvore():
                return None

            # Localizar processo selecionado
            elemento_processo = WebDriverWait(self.driver, 5).until(
                EC.presence_of_element_located((By.CLASS_NAME, 'infraArvoreNoSelecionado'))
            )

            numero_processo = elemento_processo.text.strip()
            time.sleep(self._tempo_aleatorio())

            if numero_processo:
                self.log(f"Número do processo obtido: {numero_processo}", "success")
                return numero_processo
            else:
                self.log("Número do processo está vazio", "warning")
                return None

        except TimeoutException:
            self.log("Timeout ao obter número do processo", "error")
            return None
        except Exception as e:
            self.log(f"Erro ao obter número do processo: {str(e)}", "error")
            return None
        finally:
            # Voltar para o contexto padrão
            try:
                self.driver.switch_to.default_content()
            except:
                pass

    def obter_nome_tecnico(self) -> str:
        """
        Obtém o nome do técnico atribuído ao processo.

        O método:
        1. Navega para o iframe da árvore
        2. Clica no processo selecionado
        3. Navega para o frame de documentos
        4. Procura pelo email do técnico nos atributos dos elementos
        5. Extrai o nome do técnico

        Returns:
            str: Nome do técnico ou "processo sem atribuição" se não houver
        """
        self.log("Obtendo nome do técnico atribuído...", "info")

        try:
            # Navegar para iframe da árvore
            if not self._navegar_para_iframe_arvore():
                return "processo sem atribuição"

            # Localizar e clicar no processo selecionado
            elemento_processo = WebDriverWait(self.driver, 5).until(
                EC.presence_of_element_located((By.CLASS_NAME, 'infraArvoreNoSelecionado'))
            )
            elemento_processo.click()
            time.sleep(self._tempo_aleatorio())

            # TODO: Usar IframesSei quando disponível
            # Por enquanto, navegar manualmente para o frame de documentos
            self.driver.switch_to.default_content()

            # Aguardar e mudar para o frame de visualização
            try:
                WebDriverWait(self.driver, 5).until(
                    EC.frame_to_be_available_and_switch_to_it((By.NAME, 'ifrVisualizacao'))
                )
            except:
                # Se não houver ifrVisualizacao, pode estar em outro frame
                self.log("Frame ifrVisualizacao não encontrado, tentando alternativas", "warning")
                return "processo sem atribuição"

            # Localizar div com informações de atribuição
            elemento_div = WebDriverWait(self.driver, 5).until(
                EC.presence_of_element_located((By.ID, "divArvoreInformacao"))
            )

            # Procurar elementos <a> dentro do div
            elementos_a = elemento_div.find_elements(By.TAG_NAME, "a")

            # Procurar pelo técnico (elemento que contém @)
            for elemento in elementos_a:
                texto = elemento.text.strip()

                if "@" in texto:
                    # Pegar o atributo 'alt' ou 'title' que contém o nome completo
                    alt_texto = elemento.get_attribute('alt')
                    title_texto = elemento.get_attribute('title')

                    nome_tecnico = alt_texto if alt_texto else title_texto

                    if nome_tecnico:
                        self.log(f"Técnico atribuído: {nome_tecnico}", "success")
                        return nome_tecnico.strip()

            # Se não encontrou nenhum técnico
            self.log("Processo sem atribuição de técnico", "info")
            return "processo sem atribuição"

        except TimeoutException:
            self.log("Timeout ao obter nome do técnico", "warning")
            return "processo sem atribuição"
        except Exception as e:
            self.log(f"Erro ao obter nome do técnico: {str(e)}", "error")
            return "processo sem atribuição"
        finally:
            # Voltar para o contexto padrão
            try:
                self.driver.switch_to.default_content()
            except:
                pass