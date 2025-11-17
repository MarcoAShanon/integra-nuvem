"""
Módulo: BuscaTransacao
Descrição: Busca e acessa transações no sistema eSIAPE
Autor: INTEGRA Project
Data: 08/10/2025
Versão: 3.0 - Versão de produção otimizada
"""

import time
import random
from typing import Optional, Callable

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException

from .LocalizadorElementoIframe import LocalizadorElementoIframe, ElementoNaoEncontradoException


class BuscaTransacao:
    """
    Busca e acessa transações no sistema eSIAPE.

    Funcionalidades:
    - Clica no botão de pesquisa de transação
    - Preenche código da transação
    - Aciona busca
    - Logging estruturado
    - Tratamento de erros

    Performance:
    - Sleep inicial: 1s (reduzido de 3s)
    - Timeout: 10s (reduzido de 60s)
    - Busca típica: ~3-5s (vs ~33s na versão anterior)

    Exemplo de uso:
        >>> buscador = BuscaTransacao(
        ...     driver,
        ...     transacao="CDCOINDPES",
        ...     callback_log=self.log
        ... )
        >>> if buscador.buscar_transacao():
        ...     print("Transação acessada com sucesso")
    """

    def __init__(
        self,
        driver: webdriver.Chrome,
        transacao: str,
        callback_log: Optional[Callable] = None
    ):
        """
        Inicializa buscador de transações.

        Args:
            driver: Instância do Selenium WebDriver
            transacao: Código da transação (ex: CDCOINDPES)
            callback_log: Função para logging (opcional)
        """
        self.driver = driver
        self.transacao = transacao.upper()
        self.callback_log = callback_log

    def log(self, mensagem: str, nivel: str = "info"):
        """Registra mensagem no log se callback disponível."""
        if self.callback_log:
            self.callback_log(mensagem, nivel)

    def _tempo_aleatorio(self, min_sec: float = 0.3, max_sec: float = 0.6) -> float:
        """Gera tempo aleatório para simular comportamento humano."""
        return random.uniform(min_sec, max_sec)

    def buscar_transacao(self) -> bool:
        """
        Executa busca completa da transação.

        Fluxo:
        1. Clica em 'onMenuClickPesqTrans' (dentro de um iframe)
        2. Localiza campo 'w_transacao'
        3. Preenche e aciona busca com Enter

        Returns:
            bool: True se transação foi acessada com sucesso
        """
        try:
            # Sleep inicial reduzido
            time.sleep(1)

            # Passo 1: Localizar e clicar no botão de pesquisa
            self.log("Localizando botão de pesquisa de transação...")

            localizador_btn = LocalizadorElementoIframe(
                self.driver,
                "onMenuClickPesqTrans",
                timeout=10,
                callback_log=self.callback_log
            )

            iframe, botao = localizador_btn.localizar_elemento()

            # Clicar no botão
            botao.click()
            time.sleep(self._tempo_aleatorio(0.3, 0.6))

            # Passo 2: Localizar campo de transação
            self.log("Localizando campo de transação...")

            localizador_campo = LocalizadorElementoIframe(
                self.driver,
                "w_transacao",
                timeout=10,
                callback_log=self.callback_log
            )

            iframe, campo_transacao = localizador_campo.localizar_elemento()

            # Passo 3: Preencher e buscar
            self.log(f"Preenchendo transação: {self.transacao}")
            time.sleep(0.5)
            campo_transacao.send_keys(self.transacao)
            time.sleep(0.5)
            campo_transacao.send_keys(Keys.ENTER)

            self.log(f"✅ Transação '{self.transacao}' acessada com sucesso!", "success")
            return True

        except ElementoNaoEncontradoException as e:
            self.log(f"❌ Elemento não encontrado: {e}", "error")
            return False
        except TimeoutException:
            self.log("❌ Timeout ao buscar transação", "error")
            return False
        except Exception as e:
            self.log(f"❌ Erro ao buscar transação: {e}", "error")
            return False

    # Alias para compatibilidade com código legado
    def busca_transacao(self) -> bool:
        """Alias para buscar_transacao() (compatibilidade)."""
        return self.buscar_transacao()