# -*- coding: utf-8 -*-
"""
Módulo para configuração de tipo de acesso em processos SEI.
"""
import logging
from typing import Optional
from selenium.webdriver.common.by import By
from selenium.webdriver.support.select import Select
from selenium.webdriver.remote.webdriver import WebDriver
from selenium.common.exceptions import NoSuchElementException, TimeoutException
from tenacity import retry, stop_after_attempt, wait_fixed

from integra.utils.tempo import TempoAleatorio


class TipoAcesso:
    """Classe para configurar tipo de acesso em processos SEI."""
    
    def __init__(self, navegador: WebDriver):
        """
        Inicializa o configurador de tipo de acesso.
        
        Args:
            navegador: Instância do WebDriver
        """
        self.driver = navegador
        self._tempo = TempoAleatorio()

    def escolher_acesso(self, tipo_restricao: str = "Informação Pessoal (Art. 31 da Lei nº 12.527/2011)") -> bool:
        """
        Configura o tipo de acesso do processo.
        
        Args:
            tipo_restricao: Texto da opção de restrição a ser selecionada
            
        Returns:
            bool: True se configurado com sucesso, False caso contrário
        """
        try:
            # Clica na opção de restrição
            elemento_restricao = self.driver.find_element(
                By.XPATH, '//*[@id="divOptRestrito"]/div/label'
            )
            elemento_restricao.click()
            logging.info('Opção de restrição selecionada.')

            # Seleciona o dropdown com retry
            if self._selecionar_dropdown(tipo_restricao):
                return True
                
        except NoSuchElementException as e:
            logging.error('Elemento de restrição não encontrado: {}'.format(str(e)))
        except Exception as e:
            logging.error('Erro ao marcar tipo de acesso: {}'.format(str(e)))
            
        return False

    @retry(stop=stop_after_attempt(3), wait=wait_fixed(1), reraise=False)
    def _selecionar_dropdown(self, texto_opcao: str) -> bool:
        """
        Seleciona opção no dropdown de hipótese legal.
        
        Args:
            texto_opcao: Texto da opção a ser selecionada
            
        Returns:
            bool: True se selecionado com sucesso
        """
        try:
            # Localiza e seleciona no dropdown
            dropdown_element = self.driver.find_element(By.XPATH, '//*[@id="selHipoteseLegal"]')
            dropdown = Select(dropdown_element)
            dropdown.select_by_visible_text(texto_opcao)
            
            logging.info('Hipótese legal "{}" selecionada.'.format(texto_opcao))
            return True
            
        except NoSuchElementException:
            logging.warning('Dropdown de hipótese legal não encontrado na tentativa')
            raise
        except Exception as e:
            logging.error('Erro ao selecionar dropdown: {}'.format(str(e)))
            raise
