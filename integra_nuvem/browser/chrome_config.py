#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Configuração do Selenium WebDriver - INTEGRA-NUVEM
===================================================

Configuração otimizada do Chrome headless para automação em ambiente cloud.

Adaptado de: integra/browser/
Autor: Projeto INTEGRA
Adaptação: INTEGRA-NUVEM (Cloud/Headless)
"""

import os
import logging
from typing import Optional
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from dotenv import load_dotenv

load_dotenv()
logger = logging.getLogger(__name__)


class ChromeConfig:
    """
    Configuração e gerenciamento do WebDriver Chrome para ambiente cloud.

    Otimizado para:
    - Execução headless em servidor
    - Performance máxima
    - Anti-detecção de automação
    - Compatibilidade com SEI e outros sistemas governamentais

    Exemplo:
        >>> config = ChromeConfig(headless=True)
        >>> driver = config.criar_driver()
        >>> driver.get("https://colaboragov.sei.gov.br")
    """

    # Configurações padrão
    DEFAULT_WINDOW_WIDTH = 1920
    DEFAULT_WINDOW_HEIGHT = 1080
    DEFAULT_PAGE_LOAD_TIMEOUT = 30
    DEFAULT_SCRIPT_TIMEOUT = 30
    DEFAULT_IMPLICIT_WAIT = 10

    def __init__(
        self,
        headless: Optional[bool] = None,
        window_width: Optional[int] = None,
        window_height: Optional[int] = None,
        chromedriver_path: Optional[str] = None
    ):
        """
        Inicializa configuração do Chrome.

        Args:
            headless: Se True, executa em modo headless. Padrão: True (ou variável HEADLESS_MODE)
            window_width: Largura da janela. Padrão: 1920px
            window_height: Altura da janela. Padrão: 1080px
            chromedriver_path: Caminho do chromedriver. Padrão: auto-detect
        """
        # Configurações do ambiente ou padrões
        self.headless = (
            headless if headless is not None
            else os.getenv('HEADLESS_MODE', 'true').lower() == 'true'
        )
        self.window_width = window_width or int(os.getenv('WINDOW_WIDTH', self.DEFAULT_WINDOW_WIDTH))
        self.window_height = window_height or int(os.getenv('WINDOW_HEIGHT', self.DEFAULT_WINDOW_HEIGHT))
        self.chromedriver_path = chromedriver_path or os.getenv('CHROMEDRIVER_PATH', '/usr/local/bin/chromedriver')

    def criar_driver(self) -> webdriver.Chrome:
        """
        Cria e retorna uma instância configurada do Chrome WebDriver.

        Returns:
            webdriver.Chrome: Instância do Chrome configurada

        Raises:
            Exception: Se não conseguir criar o driver
        """
        logger.info(f"Criando Chrome driver (headless={self.headless})...")

        options = self._configurar_opcoes()

        try:
            # Tentar com service especificado
            service = Service(self.chromedriver_path)
            driver = webdriver.Chrome(service=service, options=options)
            logger.info(f"Driver criado com sucesso usando: {self.chromedriver_path}")
        except Exception as e:
            logger.warning(f"Falha ao criar driver com path específico: {e}")
            logger.info("Tentando criar driver usando PATH do sistema...")
            # Tentar sem especificar o path (usa o chromedriver do PATH)
            driver = webdriver.Chrome(options=options)
            logger.info("Driver criado com sucesso usando PATH do sistema")

        # Configurar timeouts
        driver.set_page_load_timeout(self.DEFAULT_PAGE_LOAD_TIMEOUT)
        driver.set_script_timeout(self.DEFAULT_SCRIPT_TIMEOUT)
        driver.implicitly_wait(self.DEFAULT_IMPLICIT_WAIT)

        logger.info(f"Driver configurado: {driver.capabilities['browserVersion']}")
        return driver

    def _configurar_opcoes(self) -> Options:
        """
        Configura opções do Chrome para ambiente cloud.

        Inclui configurações de:
        - Modo headless
        - Segurança e sandbox
        - Anti-detecção
        - Performance

        Returns:
            Options: Opções configuradas do Chrome
        """
        options = Options()

        # ===== MODO HEADLESS =====
        if self.headless:
            options.add_argument('--headless=new')  # Novo modo headless (Chrome 109+)
            logger.debug("Modo headless ativado")

        # ===== CONFIGURAÇÕES ESSENCIAIS PARA CLOUD =====
        # Necessário para rodar em containers/servidores sem GUI
        options.add_argument('--no-sandbox')
        options.add_argument('--disable-dev-shm-usage')  # Resolve problemas de memória compartilhada
        options.add_argument('--disable-gpu')  # Desabilita aceleração GPU (não necessária em headless)

        # Tamanho da janela
        options.add_argument(f'--window-size={self.window_width},{self.window_height}')

        # ===== ANTI-DETECÇÃO =====
        # Remove sinais de que é um navegador automatizado
        options.add_argument('--disable-blink-features=AutomationControlled')
        options.add_experimental_option("excludeSwitches", ["enable-automation"])
        options.add_experimental_option('useAutomationExtension', False)

        # User agent real (opcional - Chrome já usa um bom)
        # options.add_argument('user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64)...')

        # ===== PERFORMANCE =====
        # Estratégia de carregamento: 'eager' carrega sem esperar recursos secundários
        options.page_load_strategy = 'eager'

        # Desabilitar imagens (OPCIONAL - economiza banda e acelera)
        # CUIDADO: Pode quebrar alguns sites que dependem de imagens carregadas
        # options.add_argument('--disable-images')

        # ===== SEGURANÇA =====
        # Desabilitar notificações e popups
        prefs = {
            "profile.default_content_setting_values.notifications": 2,  # Bloquear notificações
            "credentials_enable_service": False,  # Não salvar senhas
            "profile.password_manager_enabled": False  # Desabilitar gerenciador de senhas
        }
        options.add_experimental_option("prefs", prefs)

        # ===== LOGS =====
        # Reduzir verbosidade dos logs do Chrome
        options.add_argument('--log-level=3')  # Apenas erros críticos
        options.add_experimental_option('excludeSwitches', ['enable-logging'])

        logger.debug(f"Opções configuradas: headless={self.headless}, size={self.window_width}x{self.window_height}")
        return options


# ===== FUNÇÕES DE CONVENIÊNCIA =====

def criar_driver_headless(
    window_width: int = 1920,
    window_height: int = 1080
) -> webdriver.Chrome:
    """
    Cria driver Chrome headless com configurações padrão.

    Função de conveniência para criar rapidamente um driver headless.

    Args:
        window_width: Largura da janela (padrão: 1920)
        window_height: Altura da janela (padrão: 1080)

    Returns:
        webdriver.Chrome: Driver configurado

    Exemplo:
        >>> from integra_nuvem.browser import criar_driver_headless
        >>> driver = criar_driver_headless()
        >>> driver.get("https://colaboragov.sei.gov.br")
    """
    config = ChromeConfig(
        headless=True,
        window_width=window_width,
        window_height=window_height
    )
    return config.criar_driver()


def criar_driver_visivel(
    window_width: int = 1920,
    window_height: int = 1080
) -> webdriver.Chrome:
    """
    Cria driver Chrome visível (com interface gráfica).

    Útil para desenvolvimento e debugging.

    Args:
        window_width: Largura da janela (padrão: 1920)
        window_height: Altura da janela (padrão: 1080)

    Returns:
        webdriver.Chrome: Driver configurado

    Exemplo:
        >>> from integra_nuvem.browser import criar_driver_visivel
        >>> driver = criar_driver_visivel()
        >>> driver.get("https://colaboragov.sei.gov.br")
    """
    config = ChromeConfig(
        headless=False,
        window_width=window_width,
        window_height=window_height
    )
    return config.criar_driver()


# Exemplo de uso
if __name__ == "__main__":
    print("=== Teste do Módulo Browser INTEGRA-NUVEM ===\n")

    print("1. Criando driver headless...")
    driver = criar_driver_headless()
    print(f"   ✓ Driver criado: {driver.capabilities['browserVersion']}")

    print("\n2. Testando navegação...")
    driver.get("https://www.google.com")
    print(f"   ✓ Página carregada: {driver.title}")

    print("\n3. Encerrando driver...")
    driver.quit()
    print("   ✓ Driver encerrado")

    print("\n" + "="*60)
