# -*- coding: utf-8 -*-
"""
Módulo para controle de prazos em processos SEI.
"""
import logging
from typing import Optional
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.remote.webdriver import WebDriver
from selenium.common.exceptions import (
    NoSuchElementException,
    TimeoutException,
    UnexpectedAlertPresentException
)

from integra.utils.tempo import TempoAleatorio
from integra.sei.iframes import IframesSei
from integra.sei.icones_barra_processo import IconesBarraProcessoSei


class ControlePrazosSei:
    """Classe para gerenciar controle de prazos em processos SEI."""
    
    # Configurações padrão
    TIMEOUT_PADRAO = 10
    
    # XPaths e seletores
    XPATH_ARVORE_DOC = '.infraArvoreNoSelecionado, .infraArvoreNo, .noVisitado'
    XPATH_BTN_EXCLUIR = '//*[@id="btnExcluir"]'
    XPATH_OPT_DIAS = '//*[@id="divOptDias"]/div/label'
    XPATH_CAMPO_DIAS = '//*[@id="txtDias"]'
    XPATH_BTN_DEFINIR = '//*[@id="sbmDefinirControlePrazo"]'
    
    def __init__(self, navegador: WebDriver, prazo: str):
        """
        Inicializa o controlador de prazos.
        
        Args:
            navegador: Instância do WebDriver
            prazo: Prazo em dias (string). Use "0" para excluir prazo
        """
        self.driver = navegador
        self.prazo = prazo
        self._tempo = TempoAleatorio()
        self._wait = WebDriverWait(self.driver, self.TIMEOUT_PADRAO)
    def inserir_prazo(self) -> bool:
        """
        Executa o fluxo completo de inserção ou exclusão de prazo.
        
        Returns:
            bool: True se o prazo foi definido/excluído com sucesso
        """
        try:
            logging.info('Iniciando processo de controle de prazo')
            
            # 1. Navegar para árvore de documentos
            if not self._navegar_arvore_documentos():
                return False
            
            # 2. Selecionar elemento na árvore
            if not self._selecionar_elemento_arvore():
                return False
            
            # 3. Navegar para frame de documentos
            if not self._navegar_frame_documentos():
                return False
            
            # 4. Abrir controle de prazo
            if not self._abrir_controle_prazo():
                return False
            
            # 5. Processar prazo (excluir ou definir)
            if self.prazo == "0":
                return self._excluir_prazo()
            else:
                return self._definir_prazo()
                
        except Exception as e:
            logging.error('Erro ao controlar prazo: {}'.format(str(e)))
            return False
    def _navegar_arvore_documentos(self) -> bool:
        """Navega para o iframe da árvore de documentos."""
        try:
            self.driver.switch_to.default_content()
            IframesSei(self.driver, 'Arvore documentos').navegar_iframes_sei()
            logging.info('Navegado para iframe "Arvore documentos"')
            return True
        except Exception as e:
            logging.error('Erro ao navegar para árvore: {}'.format(str(e)))
            return False
    
    def _selecionar_elemento_arvore(self) -> bool:
        """Seleciona elemento na árvore de documentos."""
        try:
            elemento = self._wait.until(
                EC.element_to_be_clickable(
                    (By.CSS_SELECTOR, self.XPATH_ARVORE_DOC)
                )
            )
            elemento.click()
            logging.info('Elemento da árvore selecionado')
            return True
        except TimeoutException:
            logging.error('Timeout ao selecionar elemento na árvore')
            return False
    
    def _navegar_frame_documentos(self) -> bool:
        """Navega para o frame de exibição de documentos."""
        try:
            IframesSei(self.driver, "Exibe frame documentos").navegar_iframes_sei()
            logging.info('Navegado para frame de documentos')
            return True
        except Exception as e:
            logging.error('Erro ao navegar para frame: {}'.format(str(e)))
            return False
    def _abrir_controle_prazo(self) -> bool:
        """Abre a interface de controle de prazo."""
        try:
            logging.info('Abrindo controle de prazo')
            IconesBarraProcessoSei(self.driver, "Controle de Prazo").clicar_icone_barra()
            self._tempo.aguardar()  # Aguarda carregamento
            return True
        except Exception as e:
            logging.error('Erro ao abrir controle de prazo: {}'.format(str(e)))
            return False
    
    def _excluir_prazo(self) -> bool:
        """Exclui um prazo existente."""
        try:
            # Clica no botão excluir
            btn_excluir = self._wait.until(
                EC.element_to_be_clickable((By.XPATH, self.XPATH_BTN_EXCLUIR))
            )
            btn_excluir.click()
            logging.info('Botão excluir clicado')
            
            # Aceita alerta de confirmação
            alert = self._wait.until(EC.alert_is_present())
            alert.accept()
            logging.info('Prazo excluído com sucesso')
            return True
            
        except TimeoutException:
            logging.error('Timeout ao excluir prazo')
        except UnexpectedAlertPresentException as e:
            logging.warning('Alerta inesperado: {}'.format(str(e)))
        except Exception as e:
            logging.error('Erro ao excluir prazo: {}'.format(str(e)))
        return False
    def _definir_prazo(self) -> bool:
        """Define um novo prazo em dias."""
        try:
            # Seleciona opção de prazo em dias
            if not self._selecionar_opcao_dias():
                return False
            
            # Preenche campo de dias
            if not self._preencher_dias():
                return False
            
            # Confirma definição
            if not self._confirmar_prazo():
                return False
            
            logging.info('Prazo de {} dias definido com sucesso'.format(self.prazo))
            return True
            
        except Exception as e:
            logging.error('Erro ao definir prazo: {}'.format(str(e)))
            return False
    
    def _selecionar_opcao_dias(self) -> bool:
        """Seleciona a opção de definir prazo em dias."""
        try:
            opt_dias = self._wait.until(
                EC.element_to_be_clickable((By.XPATH, self.XPATH_OPT_DIAS))
            )
            opt_dias.click()
            logging.info('Opção de prazo em dias selecionada')
            return True
        except TimeoutException:
            logging.error('Timeout ao selecionar opção de dias')
            return False
    def _preencher_dias(self) -> bool:
        """Preenche o campo com número de dias."""
        try:
            # Clica no campo primeiro
            campo_dias = self._wait.until(
                EC.element_to_be_clickable((By.XPATH, self.XPATH_CAMPO_DIAS))
            )
            campo_dias.click()
            
            # Limpa e preenche
            campo_dias = self.driver.find_element(By.ID, 'txtDias')
            campo_dias.clear()
            campo_dias.send_keys(self.prazo)
            
            logging.info('Campo de dias preenchido: {}'.format(self.prazo))
            return True
            
        except TimeoutException:
            logging.error('Timeout ao preencher dias')
        except Exception as e:
            logging.error('Erro ao preencher dias: {}'.format(str(e)))
        return False
    
    def _confirmar_prazo(self) -> bool:
        """Confirma a definição do prazo."""
        try:
            btn_definir = self._wait.until(
                EC.element_to_be_clickable((By.XPATH, self.XPATH_BTN_DEFINIR))
            )
            btn_definir.click()
            logging.info('Prazo confirmado')
            return True
            
        except TimeoutException:
            logging.error('Timeout ao confirmar prazo')
        except Exception as e:
            logging.error('Erro ao confirmar prazo: {}'.format(str(e)))
        return False
    def validar_prazo(self) -> bool:
        """
        Valida se o prazo informado é válido.
        
        Returns:
            bool: True se o prazo é válido
        """
        try:
            # Verifica se é para excluir ou um número válido
            if self.prazo == "0":
                return True
                
            prazo_int = int(self.prazo)
            if prazo_int > 0 and prazo_int <= 9999:
                return True
            else:
                logging.error('Prazo deve estar entre 1 e 9999 dias')
                return False
                
        except ValueError:
            logging.error('Prazo inválido: {}'.format(self.prazo))
            return False
    
    def definir_prazo_com_validacao(self) -> bool:
        """
        Define prazo com validação prévia.
        
        Returns:
            bool: True se o prazo foi definido com sucesso
        """
        if not self.validar_prazo():
            logging.error('Prazo inválido, operação cancelada')
            return False
            
        return self.inserir_prazo()
    
    def obter_status_operacao(self) -> str:
        """
        Retorna descrição da operação a ser realizada.
        
        Returns:
            str: Descrição da operação
        """
        if self.prazo == "0":
            return "Exclusão de prazo"
        else:
            return "Definição de prazo de {} dias".format(self.prazo)