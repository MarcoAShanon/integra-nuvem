# -*- coding: utf-8 -*-
"""
Módulo para gerenciar navegação entre páginas no SEI.

Este módulo fornece funcionalidades para detectar e navegar entre páginas
de resultados no sistema SEI usando Selenium WebDriver.
"""

import time
from selenium.webdriver.common.by import By
from selenium.common.exceptions import NoSuchElementException, ElementClickInterceptedException


class PaginadorSEI:
    """Gerencia navegação entre páginas de resultados no SEI."""
    
    def __init__(self, navegador):
        """
        Inicializa o paginador.
        
        Args:
            navegador: Instância do Selenium WebDriver
        """
        self.driver = navegador
        self._xpath_botao = '//*[@id="lnkInfraProximaPaginaSuperior"]/img'
    
    def tem_proxima_pagina(self):
        """
        Verifica se botão de próxima página existe.
        
        Returns:
            bool: True se botão existe, False caso contrário
        """
        try:
            self.driver.find_element(By.XPATH, self._xpath_botao)
            return True
        except NoSuchElementException:
            return False
    
    def clicar_proxima(self):
        """
        Clica no botão de próxima página.
        
        Returns:
            bool: True se clique foi bem-sucedido, False caso contrário
        """
        try:
            botao = self.driver.find_element(By.XPATH, self._xpath_botao)
            botao.click()
            return True
        except (NoSuchElementException, ElementClickInterceptedException):
            return False
    
    def navegar_todas_paginas(self, callback_processamento):
        """
        Itera por todas as páginas executando callback em cada uma.
        
        Args:
            callback_processamento: Função a executar em cada página
            
        Returns:
            int: Total de páginas processadas
        """
        paginas = 0
        while True:
            paginas += 1
            callback_processamento()
            
            if not self.tem_proxima_pagina():
                break
                
            if not self.clicar_proxima():
                break
            
            time.sleep(0.5)
        
        return paginas
