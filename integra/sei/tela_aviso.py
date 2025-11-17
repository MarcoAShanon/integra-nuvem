"""
TelaAviso - v2.0
================
Módulo para manipulação de telas de aviso do SEI.

Funcionalidades:
- Fecha telas de aviso após login
- Suporta múltiplos avisos em sequência
- Múltiplas estratégias de localização (CSS + XPath)
- Verificação de visibilidade e clicabilidade
- Performance otimizada (timeout reduzido)

Changelog v2.0:
- ✅ Modularizado em 12+ métodos especializados
- ✅ Callback de log padrão INTEGRA (sem logging direto)
- ✅ Type hints completos
- ✅ Timeout reduzido: 20s → 3s (tela aparece rápido)
- ✅ Múltiplos seletores (CSS + XPath relativo)
- ✅ Verificação de clicabilidade (não apenas presença)
- ✅ Tempos aleatórios após cliques
- ✅ Logs detalhados para debug
- ✅ Retries com diferentes estratégias
- ✅ Constantes organizadas no topo
- ✅ Tratamento robusto de erros

Autor: Sistema INTEGRA
Data: 2025-10-10
"""

import time
import random
from typing import Optional, Callable, List, Tuple
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from selenium.webdriver.remote.webelement import WebElement


class TelaAviso:
    """
    Gerencia fechamento de telas de aviso do SEI.

    Utiliza múltiplas estratégias para localizar e fechar avisos,
    com performance otimizada e logs detalhados.
    """

    # ===== CONSTANTES =====

    # Timeouts otimizados
    TIMEOUT_AVISO = 3  # ✅ Reduzido de 20s para 3s (tela aparece rápido)
    TIMEOUT_CLIQUE = 2  # Timeout para clique

    # Estratégias de localização (ordem de prioridade)
    # CSS Selectors (mais robustos que XPath absoluto)
    SELETORES_CSS = [
        "img[title*='Fechar']",  # Imagem com title contendo "Fechar"
        "img[alt*='Fechar']",    # Imagem com alt contendo "Fechar"
        "a.infraFechar img",     # Imagem dentro de link com classe infraFechar
        "div.infraMensagemAlerta img",  # Imagem em div de alerta
        "div[style*='z-index'] img[src*='fechar']",  # Imagem de fechar em div com z-index
    ]

    # XPath relativos (fallback)
    XPATHS_RELATIVOS = [
        "//img[contains(@title, 'Fechar')]",
        "//img[contains(@alt, 'Fechar')]",
        "//a[contains(@class, 'infraFechar')]/img",
        "//div[contains(@class, 'infraMensagemAlerta')]//img",
    ]

    # ===== CONSTRUTOR =====

    def __init__(
        self,
        navegador,
        callback_log: Optional[Callable[[str, str], None]] = None
    ):
        """
        Inicializa o gerenciador de avisos.

        Args:
            navegador: Instância do Selenium WebDriver
            callback_log: Função callback para logging (mensagem, nivel)
                         Níveis: "info", "success", "warning", "error", "debug"
        """
        self.driver = navegador
        self.callback_log = callback_log

    # ===== MÉTODOS PÚBLICOS PRINCIPAIS =====

    def fechar_tela_aviso_sei(self) -> bool:
        """
        Fecha a tela de aviso do SEI se houver.

        Tenta múltiplas estratégias de localização para maior robustez.

        Returns:
            True se fechou aviso ou não havia aviso, False se erro crítico
        """
        self.log("Verificando tela de aviso do SEI...", "info")

        # Tenta localizar o botão de fechar
        botao, estrategia = self._localizar_botao_fechar()

        if not botao:
            self.log("Nenhuma tela de aviso encontrada", "info")
            return True

        self.log(f"Tela de aviso encontrada (estratégia: {estrategia})", "debug")

        # Clica no botão
        if not self._clicar_botao_fechar(botao):
            self.log("Erro ao clicar no botão de fechar", "warning")
            return False

        self.log("Tela de aviso fechada com sucesso", "success")
        return True

    def fechar_multiplos_avisos(self, max_tentativas: int = 3) -> bool:
        """
        Fecha múltiplas telas de aviso em sequência.

        Útil quando o sistema pode exibir vários avisos consecutivos.

        Args:
            max_tentativas: Número máximo de avisos para tentar fechar

        Returns:
            True se fechou todos os avisos ou não havia avisos
        """
        self.log(f"Verificando até {max_tentativas} telas de aviso...", "info")

        avisos_fechados = 0

        for tentativa in range(max_tentativas):
            # Tenta localizar aviso
            botao, estrategia = self._localizar_botao_fechar()

            if not botao:
                # Não há mais avisos
                break

            self.log(
                f"Aviso {tentativa + 1} encontrado (estratégia: {estrategia})",
                "debug"
            )

            # Clica no botão
            if not self._clicar_botao_fechar(botao):
                self.log(f"Erro ao fechar aviso {tentativa + 1}", "warning")
                break

            avisos_fechados += 1
            self.log(f"Aviso {tentativa + 1} fechado", "info")

            # Aguarda antes de verificar próximo aviso
            time.sleep(self._tempo_aleatorio(0.3, 0.6))

        # Log final
        if avisos_fechados > 0:
            self.log(
                f"{avisos_fechados} aviso(s) fechado(s) com sucesso",
                "success"
            )
        else:
            self.log("Nenhum aviso encontrado", "info")

        return True

    # ===== GRUPO 1: LOCALIZAÇÃO DO BOTÃO =====

    def _localizar_botao_fechar(self) -> Tuple[Optional[WebElement], Optional[str]]:
        """
        Localiza o botão de fechar usando múltiplas estratégias.

        Tenta:
        1. Seletores CSS (mais robustos)
        2. XPath relativos (fallback)

        Returns:
            Tupla (elemento, estratégia_usada) ou (None, None) se não encontrar
        """
        # Estratégia 1: Seletores CSS
        elemento = self._tentar_seletores_css()
        if elemento:
            return elemento, "CSS"

        # Estratégia 2: XPath relativos
        elemento = self._tentar_xpaths_relativos()
        if elemento:
            return elemento, "XPath"

        # Nenhuma estratégia funcionou
        return None, None

    def _tentar_seletores_css(self) -> Optional[WebElement]:
        """
        Tenta localizar usando seletores CSS.

        Returns:
            WebElement se encontrar, None caso contrário
        """
        for seletor in self.SELETORES_CSS:
            elemento = self._buscar_elemento_css(seletor)
            if elemento:
                self.log(f"Elemento encontrado com CSS: {seletor}", "debug")
                return elemento

        return None

    def _tentar_xpaths_relativos(self) -> Optional[WebElement]:
        """
        Tenta localizar usando XPath relativos.

        Returns:
            WebElement se encontrar, None caso contrário
        """
        for xpath in self.XPATHS_RELATIVOS:
            elemento = self._buscar_elemento_xpath(xpath)
            if elemento:
                self.log(f"Elemento encontrado com XPath: {xpath}", "debug")
                return elemento

        return None

    def _buscar_elemento_css(self, seletor: str) -> Optional[WebElement]:
        """
        Busca elemento por CSS selector com timeout curto.

        Args:
            seletor: Seletor CSS

        Returns:
            WebElement se encontrar e estiver clicável, None caso contrário
        """
        try:
            elemento = WebDriverWait(self.driver, self.TIMEOUT_AVISO).until(
                EC.element_to_be_clickable((By.CSS_SELECTOR, seletor))
            )
            return elemento

        except TimeoutException:
            return None
        except Exception as e:
            self.log(f"Erro ao buscar CSS '{seletor}': {e}", "debug")
            return None

    def _buscar_elemento_xpath(self, xpath: str) -> Optional[WebElement]:
        """
        Busca elemento por XPath com timeout curto.

        Args:
            xpath: Expressão XPath

        Returns:
            WebElement se encontrar e estiver clicável, None caso contrário
        """
        try:
            elemento = WebDriverWait(self.driver, self.TIMEOUT_AVISO).until(
                EC.element_to_be_clickable((By.XPATH, xpath))
            )
            return elemento

        except TimeoutException:
            return None
        except Exception as e:
            self.log(f"Erro ao buscar XPath '{xpath}': {e}", "debug")
            return None

    # ===== GRUPO 2: CLIQUE NO BOTÃO =====

    def _clicar_botao_fechar(self, botao: WebElement) -> bool:
        """
        Clica no botão de fechar usando JavaScript.

        Args:
            botao: Elemento a ser clicado

        Returns:
            True se clicou com sucesso, False caso contrário
        """
        try:
            # Tenta clique normal primeiro
            if self._clicar_normal(botao):
                return True

            # Fallback: clique via JavaScript
            if self._clicar_javascript(botao):
                return True

            return False

        except Exception as e:
            self.log(f"Erro ao clicar no botão: {e}", "error")
            return False

    def _clicar_normal(self, elemento: WebElement) -> bool:
        """
        Tenta clique normal no elemento.

        Args:
            elemento: Elemento a clicar

        Returns:
            True se clicou com sucesso, False caso contrário
        """
        try:
            elemento.click()
            time.sleep(self._tempo_aleatorio(0.3, 0.6))
            self.log("Clique normal executado", "debug")
            return True

        except Exception as e:
            self.log(f"Clique normal falhou: {e}", "debug")
            return False

    def _clicar_javascript(self, elemento: WebElement) -> bool:
        """
        Clica no elemento usando JavaScript.

        Args:
            elemento: Elemento a clicar

        Returns:
            True se clicou com sucesso, False caso contrário
        """
        try:
            self.driver.execute_script("arguments[0].click();", elemento)
            time.sleep(self._tempo_aleatorio(0.3, 0.6))
            self.log("Clique via JavaScript executado", "debug")
            return True

        except Exception as e:
            self.log(f"Clique JavaScript falhou: {e}", "error")
            return False

    # ===== GRUPO 3: UTILITÁRIOS =====

    def _tempo_aleatorio(self, min_sec: float = 0.5, max_sec: float = 1.5) -> float:
        """
        Gera tempo aleatório para simular comportamento humano.

        Args:
            min_sec: Tempo mínimo em segundos
            max_sec: Tempo máximo em segundos

        Returns:
            Tempo aleatório em segundos
        """
        return random.uniform(min_sec, max_sec)

    def log(self, mensagem: str, nivel: str = "info") -> None:
        """
        Registra log via callback ou print.

        Args:
            mensagem: Mensagem a registrar
            nivel: Nível do log (info, success, warning, error, debug)
        """
        if self.callback_log:
            self.callback_log(mensagem, nivel)
        else:
            prefixo = {
                "info": "ℹ️",
                "success": "✅",
                "warning": "⚠️",
                "error": "❌",
                "debug": "🔍"
            }.get(nivel, "📝")
            print(f"{prefixo} [{nivel.upper()}] {mensagem}")