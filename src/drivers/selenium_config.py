"""
Configuração do Selenium WebDriver para ambiente cloud/headless
Adaptado do projeto INTEGRA desktop para execução em servidor
"""
import os
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from dotenv import load_dotenv
load_dotenv()

class SeleniumConfig:
    """Configuração e gerenciamento do WebDriver Chrome para cloud"""
    
    def __init__(self):
        self.headless = os.getenv('HEADLESS_MODE', 'true').lower() == 'true'
        self.window_width = int(os.getenv('WINDOW_WIDTH', 1920))
        self.window_height = int(os.getenv('WINDOW_HEIGHT', 1080))
        self.chromedriver_path = '/usr/local/bin/chromedriver'
    
    def criar_driver(self):
        """Cria e retorna uma instância configurada do Chrome WebDriver"""
        options = self._configurar_opcoes()
        
        try:
            service = Service(self.chromedriver_path)
            driver = webdriver.Chrome(service=service, options=options)
        except:
            # Tentar sem especificar o path (usa o chromedriver do PATH)
            driver = webdriver.Chrome(options=options)
        
        driver.set_page_load_timeout(30)
        driver.set_script_timeout(30)
        driver.implicitly_wait(10)
        return driver
    
    def _configurar_opcoes(self):
        """Configura opções do Chrome para ambiente cloud"""
        options = Options()
        
        # Modo headless para servidor
        if self.headless:
            options.add_argument('--headless')
        
        # Configurações essenciais para cloud
        options.add_argument('--no-sandbox')
        options.add_argument('--disable-dev-shm-usage')
        options.add_argument('--disable-gpu')
        options.add_argument(f'--window-size={self.window_width},{self.window_height}')
        
        # Anti-detecção
        options.add_argument('--disable-blink-features=AutomationControlled')
        options.add_experimental_option("excludeSwitches", ["enable-automation"])
        options.add_experimental_option('useAutomationExtension', False)
        
        # Performance - NÃO desabilitar JavaScript pois o SEI precisa!
        # options.add_argument('--disable-images')  # Opcional
        # options.add_argument('--disable-javascript')  # REMOVIDO - SEI precisa de JS
        
        options.page_load_strategy = 'eager'
        
        return options

# Criar alias para compatibilidade
class SeleniumDriver:
    """Alias para compatibilidade com outros módulos"""
    @staticmethod
    def criar_driver_headless():
        config = SeleniumConfig()
        return config.criar_driver()
