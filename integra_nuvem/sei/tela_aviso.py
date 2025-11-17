"""
TelaAviso - v2.0 - Adaptado para Cloud
Módulo para manipulação de telas de aviso do SEI.
"""

import time
import random
from typing import Optional, Callable, Tuple
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException
from selenium.webdriver.remote.webelement import WebElement


class TelaAviso:
    """Gerencia fechamento de telas de aviso do SEI."""

    # Timeouts otimizados
    TIMEOUT_AVISO = 3
    TIMEOUT_CLIQUE = 2

    # Seletores CSS
    SELETORES_CSS = [
        "img[title*='Fechar']",
        "img[alt*='Fechar']",
        "a.infraFechar img",
        "div.infraMensagemAlerta img",
        "div[style*='z-index'] img[src*='fechar']",
    ]

    # XPath relativos
    XPATHS_RELATIVOS = [
        "//img[contains(@title, 'Fechar')]",
        "//img[contains(@alt, 'Fechar')]",
        "//a[contains(@class, 'infraFechar')]/img",
        "//div[contains(@class, 'infraMensagemAlerta')]//img",
    ]

    def __init__(self, navegador, callback_log=None):
        self.driver = navegador
        self.callback_log = callback_log

    def fechar_tela_aviso_sei(self) -> bool:
        """Fecha a tela de aviso do SEI se houver."""
        self.log("Verificando tela de aviso do SEI...", "info")

        botao, estrategia = self._localizar_botao_fechar()

        if not botao:
            self.log("Nenhuma tela de aviso encontrada", "info")
            return True

        self.log(f"Tela de aviso encontrada ({estrategia})", "debug")

        if not self._clicar_botao_fechar(botao):
            self.log("Erro ao clicar no botão de fechar", "warning")
            return False

        self.log("Tela de aviso fechada com sucesso", "success")
        return True

    def _localizar_botao_fechar(self) -> Tuple[Optional[WebElement], Optional[str]]:
        """Localiza o botão de fechar usando múltiplas estratégias."""
        # CSS
        for seletor in self.SELETORES_CSS:
            elemento = self._buscar_elemento_css(seletor)
            if elemento:
                return elemento, "CSS"

        # XPath
        for xpath in self.XPATHS_RELATIVOS:
            elemento = self._buscar_elemento_xpath(xpath)
            if elemento:
                return elemento, "XPath"

        return None, None

    def _buscar_elemento_css(self, seletor: str) -> Optional[WebElement]:
        try:
            elemento = WebDriverWait(self.driver, self.TIMEOUT_AVISO).until(
                EC.element_to_be_clickable((By.CSS_SELECTOR, seletor))
            )
            return elemento
        except TimeoutException:
            return None
        except Exception:
            return None

    def _buscar_elemento_xpath(self, xpath: str) -> Optional[WebElement]:
        try:
            elemento = WebDriverWait(self.driver, self.TIMEOUT_AVISO).until(
                EC.element_to_be_clickable((By.XPATH, xpath))
            )
            return elemento
        except TimeoutException:
            return None
        except Exception:
            return None

    def _clicar_botao_fechar(self, botao: WebElement) -> bool:
        try:
            # Tenta clique normal
            botao.click()
            time.sleep(random.uniform(0.3, 0.6))
            return True
        except:
            try:
                # Fallback: JavaScript
                self.driver.execute_script("arguments[0].click();", botao)
                time.sleep(random.uniform(0.3, 0.6))
                return True
            except Exception as e:
                self.log(f"Erro ao clicar: {e}", "error")
                return False

    def log(self, mensagem: str, nivel: str = "info") -> None:
        if self.callback_log:
            self.callback_log(mensagem, nivel)
        else:
            prefixos = {
                "info": "ℹ️",
                "success": "✅",
                "warning": "⚠️",
                "error": "❌",
                "debug": "🔍"
            }
            print(f"{prefixos.get(nivel, '📌')} {mensagem}")
