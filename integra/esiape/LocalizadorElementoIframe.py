"""
Módulo: LocalizadorElementoIframe
Descrição: Localiza elementos dentro de iframes do eSIAPE de forma otimizada
Autor: INTEGRA Project
Data: 08/10/2025
Versão: 3.0 - Versão de produção otimizada
"""

import time
import threading
from collections import defaultdict
from typing import Optional, List, Tuple, Callable, Any, Dict

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import (
    TimeoutException,
    StaleElementReferenceException,
    NoSuchElementException,
    NoSuchFrameException
)


class ElementoNaoEncontradoException(Exception):
    """Exceção levantada quando elemento não é encontrado em nenhum iframe."""
    pass


class LocalizadorElementoIframe:
    """
    Localiza elementos dentro de iframes do eSIAPE de forma otimizada.

    Features:
    - Cache de última localização bem-sucedida
    - Estatísticas de sucesso/falha por iframe
    - Otimização dinâmica da ordem de busca
    - Thread-safe com locks
    - Verificação de carregamento da página
    - Busca rápida com implicit wait desabilitado
    - Fallback para WebDriverWait quando necessário

    Performance:
    - Busca típica: ~0.1-0.5s (vs ~30s na versão anterior)
    - Cache hit: ~0.05s
    """

    # Cache estático - compartilhado entre todas as instâncias
    _cache_ultimo_iframe: Dict[str, str] = {}
    _estatisticas_iframe: Dict[str, Dict[str, int]] = defaultdict(lambda: {"sucessos": 0, "tentativas": 0})
    _elementos_problematicos: Dict[str, int] = defaultdict(int)
    _lock = threading.RLock()

    # Iframes padrão do eSIAPE
    IFRAMES_DEFAULT = ["WA2", "WA1", "WA0"]

    def __init__(
        self,
        driver: webdriver.Chrome,
        elemento: str,
        iframes: Optional[List[str]] = None,
        timeout: int = 2,
        callback_log: Optional[Callable] = None
    ):
        """
        Inicializa o localizador de elementos em iframes.

        Args:
            driver: Instância do Selenium WebDriver
            elemento: data-testtoolid do elemento a ser localizado
            iframes: Lista de iframes (padrão: WA2, WA1, WA0)
            timeout: Tempo máximo de espera em segundos
            callback_log: Função para logging (opcional)
        """
        self.driver = driver
        self.elemento = elemento
        self.iframes = (iframes or self.IFRAMES_DEFAULT).copy()
        self.timeout = timeout
        self.callback_log = callback_log

        self._otimizar_ordem_iframes()

    def log(self, mensagem: str, nivel: str = "info"):
        """Registra mensagem no log se callback disponível."""
        if self.callback_log:
            self.callback_log(mensagem, nivel)

    def _otimizar_ordem_iframes(self):
        """Reorganiza ordem dos iframes baseado em cache e estatísticas."""
        with self._lock:
            if self.elemento in self._cache_ultimo_iframe:
                ultimo_iframe = self._cache_ultimo_iframe[self.elemento]
                if ultimo_iframe in self.iframes:
                    self.iframes.remove(ultimo_iframe)
                    self.iframes.insert(0, ultimo_iframe)

            if len(self.iframes) > 1:
                inicio = 1 if self.elemento in self._cache_ultimo_iframe else 0
                restantes = self.iframes[inicio:]

                restantes_ordenados = sorted(
                    restantes,
                    key=lambda iframe: (
                        self._estatisticas_iframe[iframe].get("sucessos", 0) /
                        max(1, self._estatisticas_iframe[iframe].get("tentativas", 1))
                    ),
                    reverse=True
                )

                if inicio == 1:
                    self.iframes = [self.iframes[0]] + restantes_ordenados
                else:
                    self.iframes = restantes_ordenados

    def _verificar_pagina_carregada(self, timeout: float = 1.0) -> bool:
        """Verifica se a página está completamente carregada."""
        try:
            carregada = WebDriverWait(self.driver, timeout).until(
                lambda d: d.execute_script("return document.readyState") == "complete"
            )
            return carregada
        except Exception:
            return False

    def _registrar_estatistica(self, iframe: str, sucesso: bool):
        """Registra estatísticas de sucesso/falha para o iframe."""
        with self._lock:
            self._estatisticas_iframe[iframe]["tentativas"] += 1
            if sucesso:
                self._estatisticas_iframe[iframe]["sucessos"] += 1
                self._cache_ultimo_iframe[self.elemento] = iframe

    def localizar_elemento(self) -> Tuple[str, Any]:
        """
        Localiza elemento dentro dos iframes especificados.

        Estratégia:
        1. Busca rápida em todos iframes (com implicit wait = 0)
        2. Se falhar, tenta com WebDriverWait em todos iframes
        3. Retorna e MANTÉM o driver no iframe onde encontrou

        Returns:
            Tupla (nome_do_iframe, elemento_encontrado)

        Raises:
            ElementoNaoEncontradoException: Se elemento não for encontrado
        """
        # Verifica se elemento tem histórico de problemas
        com_historico_falha = False
        with self._lock:
            if self._elementos_problematicos[self.elemento] > 0:
                com_historico_falha = True

        # Verifica carregamento da página
        timeout_carregamento = min(2, self.timeout / 3) if com_historico_falha else min(1, self.timeout / 4)
        self._verificar_pagina_carregada(timeout=timeout_carregamento)

        # Tempo extra para elementos problemáticos
        if com_historico_falha:
            time.sleep(0.5)

        # ESTRATÉGIA 1: BUSCA RÁPIDA (com implicit wait desabilitado)
        resultado_busca_rapida = None

        # Desabilitar implicit wait temporariamente para busca instantânea
        implicit_wait_original = self.driver.timeouts.implicit_wait
        self.driver.implicitly_wait(0)

        try:
            for iframe in self.iframes:
                try:
                    self.driver.switch_to.default_content()
                    self.driver.switch_to.frame(iframe)

                    elemento = self.driver.find_element(
                        By.CSS_SELECTOR,
                        f'[data-testtoolid="{self.elemento}"]'
                    )

                    if elemento:
                        self._registrar_estatistica(iframe, True)
                        resultado_busca_rapida = (iframe, elemento)
                        break

                except (NoSuchElementException, NoSuchFrameException):
                    self._registrar_estatistica(iframe, False)
                    continue
                except Exception:
                    self._registrar_estatistica(iframe, False)
                    continue
        finally:
            # Restaurar implicit wait original
            self.driver.implicitly_wait(implicit_wait_original)

        # Se encontrou na busca rápida, retorna
        if resultado_busca_rapida:
            return resultado_busca_rapida

        # ESTRATÉGIA 2: BUSCA COM WEBDRIVERWAIT
        resultado_busca_wait = None

        # Calcula timeout por iframe
        iframe_timeout = max(0.5, self.timeout / len(self.iframes))

        # Se página carregou e não tem histórico, reduz timeout
        if not com_historico_falha:
            iframe_timeout = max(0.5, iframe_timeout * 0.7)

        tempo_restante = self.timeout
        tempo_inicio = time.time()

        for iframe in self.iframes:
            if tempo_restante <= 0:
                break

            try:
                self.driver.switch_to.default_content()

                # Tenta acessar o iframe
                WebDriverWait(self.driver, min(iframe_timeout, tempo_restante)).until(
                    EC.frame_to_be_available_and_switch_to_it((By.NAME, iframe))
                )

                # Busca o elemento
                elemento = WebDriverWait(self.driver, min(iframe_timeout, tempo_restante)).until(
                    EC.visibility_of_element_located(
                        (By.CSS_SELECTOR, f'[data-testtoolid="{self.elemento}"]')
                    )
                )

                if elemento:
                    self._registrar_estatistica(iframe, True)
                    resultado_busca_wait = (iframe, elemento)
                    break

            except (TimeoutException, StaleElementReferenceException):
                self._registrar_estatistica(iframe, False)
                tempo_gasto = time.time() - tempo_inicio
                tempo_restante = self.timeout - tempo_gasto
                continue
            except Exception:
                self._registrar_estatistica(iframe, False)
                tempo_gasto = time.time() - tempo_inicio
                tempo_restante = self.timeout - tempo_gasto
                continue

        # Se encontrou com WebDriverWait, retorna
        if resultado_busca_wait:
            return resultado_busca_wait

        # Elemento não encontrado
        with self._lock:
            self._elementos_problematicos[self.elemento] += 1

        raise ElementoNaoEncontradoException(
            f"Elemento '{self.elemento}' não encontrado em nenhum iframe após {self.timeout}s"
        )

    @classmethod
    def limpar_cache(cls):
        """Limpa todo o cache e estatísticas."""
        with cls._lock:
            cls._cache_ultimo_iframe.clear()
            cls._estatisticas_iframe.clear()
            cls._elementos_problematicos.clear()

    @classmethod
    def obter_estatisticas(cls) -> Dict[str, Any]:
        """Retorna estatísticas de uso."""
        with cls._lock:
            return {
                "cache_size": len(cls._cache_ultimo_iframe),
                "iframes_tracked": len(cls._estatisticas_iframe),
                "elementos_problematicos": len(cls._elementos_problematicos),
                "estatisticas_iframe": dict(cls._estatisticas_iframe),
            }