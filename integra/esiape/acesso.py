"""
Módulo para acesso ao sistema eSIAPE.

Este módulo fornece funcionalidades para:
- Acessar o eSIAPE com certificado digital
- Gerenciar autenticação automática
- Navegar pela interface inicial
"""

import logging
import random
import time
from typing import Optional
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException

from integra.comum import PrimeiroPlanoNavegador
from .gerenciador_certificado import GerenciadorCertificado


class AcessarEsiape:
    """
    Classe para acessar o sistema eSIAPE.

    Gerencia o acesso ao eSIAPE usando certificado digital,
    incluindo preenchimento automático do PIN.

    Args:
        navegador: Instância do WebDriver do Selenium
        token: PIN do certificado digital
        abrir_nova_aba: Se deve abrir em nova aba (padrão: True)
        callback_log: Função de callback para logging (opcional)
    """

    URL_ESIAPE = "https://esiape.sigepe.gov.br/modsiape/servlet/StartCISPage?PAGEURL=/cisnatural/NatLogon.html&xciParameters.natsession=modsiape"

    def __init__(
            self,
            navegador,
            token: str,
            abrir_nova_aba: bool = True,
            callback_log: Optional[callable] = None
    ):
        self.driver = navegador
        self.token = token
        self.abrir_nova_aba = abrir_nova_aba
        self.callback_log = callback_log
        self.logger = logging.getLogger(__name__)
        self.gerenciador_certificado = GerenciadorCertificado(callback_log)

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

    def acessar_esiape(self) -> bool:
        """
        Realiza o acesso completo ao eSIAPE.

        Executa o fluxo completo:
        1. Abre nova aba (se configurado)
        2. Inicia monitoramento de PIN
        3. Acessa URL do eSIAPE
        4. Navega pelos iframes de autenticação
        5. Clica em "Avançar" e "Pular"

        Returns:
            True se acesso foi bem-sucedido, False caso contrário
        """
        try:
            self.log("Iniciando acesso ao eSIAPE")

            # Passo 1: Abrir nova aba se configurado
            if self.abrir_nova_aba:
                self.log("Abrindo nova aba")
                self.driver.execute_script("window.open('', '_blank');")
                self.driver.switch_to.window(self.driver.window_handles[-1])

            # Trazer janela para frente
            PrimeiroPlanoNavegador(
                self.driver,
                "about:blank",
                self.callback_log
            ).enviar_primeiro_plano()

            # Passo 2: Iniciar monitoramento de certificado
            self.log("Iniciando preenchimento automático do certificado")
            self.gerenciador_certificado.iniciar_thread_monitoramento(self.token)

            # Passo 3: Acessar URL do eSIAPE
            self.log(f"Acessando URL: {self.URL_ESIAPE}")
            self.driver.get(self.URL_ESIAPE)
            time.sleep(self._tempo_aleatorio())

            # Passo 4: Clicar no botão "Avançar" (iframe WA1)
            if not self._clicar_botao_avancar():
                return False

            # Passo 5: Clicar no botão "Pular" (iframe WA2)
            if not self._clicar_botao_pular():
                return False

            self.log("Acesso ao eSIAPE concluído com sucesso!", "success")
            return True

        except Exception as e:
            self.log(f"Erro ao acessar eSIAPE: {str(e)}", "error")
            return False

    def _clicar_botao_avancar(self) -> bool:
        """
        Clica no botão "Avançar" no iframe WA1.

        Returns:
            True se clicou com sucesso, False caso contrário
        """
        try:
            self.log("Navegando para iframe WA1")
            self.driver.switch_to.default_content()

            WebDriverWait(self.driver, 20).until(
                EC.frame_to_be_available_and_switch_to_it((By.NAME, 'WA1'))
            )

            self.log("Clicando no botão 'Avançar'")
            WebDriverWait(self.driver, 20).until(
                EC.element_to_be_clickable(
                    (By.CSS_SELECTOR, '[data-testtoolid="meucert.onCheck"]')
                )
            ).click()

            self.log("Botão 'Avançar' clicado com sucesso", "success")
            return True

        except TimeoutException:
            self.log("Iframe WA1 ou botão 'Avançar' não encontrado", "error")
            return False
        except Exception as e:
            self.log(f"Erro ao clicar no botão 'Avançar': {str(e)}", "error")
            return False
        finally:
            self.driver.switch_to.default_content()

    def _clicar_botao_pular(self) -> bool:
        """
        Clica no botão "Pular" no iframe WA2.

        Returns:
            True se clicou com sucesso, False caso contrário
        """
        try:
            self.log("Navegando para iframe WA2")
            self.driver.switch_to.default_content()

            WebDriverWait(self.driver, 20).until(
                EC.frame_to_be_available_and_switch_to_it((By.NAME, 'WA2'))
            )

            time.sleep(self._tempo_aleatorio())

            self.log("Clicando no botão 'Pular'")
            WebDriverWait(self.driver, 20).until(
                EC.element_to_be_clickable(
                    (By.CSS_SELECTOR, '[data-testtoolid="onClickBtnPular"]')
                )
            ).click()

            self.log("Botão 'Pular' clicado com sucesso", "success")
            return True

        except TimeoutException:
            self.log("Iframe WA2 ou botão 'Pular' não encontrado", "error")
            return False
        except Exception as e:
            self.log(f"Erro ao clicar no botão 'Pular': {str(e)}", "error")
            return False
        finally:
            self.driver.switch_to.default_content()