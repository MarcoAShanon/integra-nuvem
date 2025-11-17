# -*- coding: utf-8 -*-
"""
Módulo para iniciar processos no sistema SEI.
"""
import logging
from typing import Optional, Dict, Any
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.alert import Alert
from selenium.webdriver.remote.webdriver import WebDriver
from selenium.common.exceptions import (
    NoSuchElementException, 
    TimeoutException,
    UnexpectedAlertPresentException
)

from integra.utils.tempo import TempoAleatorio
from integra.sei.tipo_acesso import TipoAcesso


class IniciaProcessos:
    """Classe para iniciar novos processos no SEI."""
    
    # Configurações padrão
    TIMEOUT_PADRAO = 10
    TIPO_PROCESSO_PADRAO = "Arrecadação: Cobrança"
    
    def __init__(
        self, 
        navegador: WebDriver,
        especificacao: str,
        classificacao: str, 
        interessado: str,
        observacao: Optional[str] = None,
        tipo: str = TIPO_PROCESSO_PADRAO
    ):
        """
        Inicializa o iniciador de processos.
        
        Args:
            navegador: Instância do WebDriver
            especificacao: Especificação do processo
            classificacao: Classificação do assunto
            interessado: Nome do interessado
            observacao: Observações adicionais (opcional)
            tipo: Tipo do processo
        """
        self.driver = navegador
        self.especificacao = especificacao
        self.classificacao = classificacao
        self.interessado = interessado
        self.observacao = observacao
        self.tipo = tipo
        self._tempo = TempoAleatorio()
        self._wait = WebDriverWait(self.driver, self.TIMEOUT_PADRAO)

    def iniciar_processo(self) -> bool:
        """
        Executa o fluxo completo de iniciar um processo.
        
        Returns:
            bool: True se o processo foi iniciado com sucesso
        """
        try:
            # 1. Clicar no botão iniciar processo
            if not self._clicar_iniciar_processo():
                return False
            
            # 2. Selecionar tipo de processo
            if not self._selecionar_tipo_processo():
                return False
            
            # 3. Preencher especificação
            if not self._preencher_especificacao():
                return False
                
            # 4. Configurar classificação
            if not self._configurar_classificacao():
                return False
                
            # 5. Adicionar interessado
            if not self._adicionar_interessado():
                return False                
            # 6. Adicionar observação se fornecida
            if self.observacao:
                self._adicionar_observacao()
                
            # 7. Configurar tipo de acesso
            tipo_acesso = TipoAcesso(self.driver)
            if not tipo_acesso.escolher_acesso():
                logging.warning('Tipo de acesso não configurado, usando padrão')
                
            # 8. Salvar processo
            if not self._salvar_processo():
                return False
                
            logging.info('Processo iniciado com sucesso')
            return True
            
        except Exception as e:
            logging.error('Erro ao iniciar processo: {}'.format(str(e)))
            return False
    def _clicar_iniciar_processo(self) -> bool:
        """Clica no botão para iniciar processo."""
        try:
            elemento = self._wait.until(
                EC.element_to_be_clickable((By.XPATH, '//span[text()="Iniciar Processo"]'))
            )
            elemento.click()
            logging.info('Botão "Iniciar Processo" clicado')
            return True
        except TimeoutException:
            logging.error('Timeout ao aguardar botão "Iniciar Processo"')
        except Exception as e:
            logging.error('Erro ao clicar em "Iniciar Processo": {}'.format(str(e)))
        return False
    
    def _selecionar_tipo_processo(self) -> bool:
        """Seleciona o tipo de processo."""
        try:
            # Tenta abrir lista completa de tipos
            try:
                img_exibir = self.driver.find_element(
                    By.XPATH, '//img[@title="Exibir todos os tipos"]'
                )
                img_exibir.click()
                logging.debug('Lista de tipos expandida')
            except NoSuchElementException:
                pass  # Já está expandida ou não existe            
            # Preenche campo de filtro
            campo_filtro = self._wait.until(
                EC.presence_of_element_located((By.ID, "txtFiltro"))
            )
            campo_filtro.clear()
            campo_filtro.send_keys(self.tipo)
            campo_filtro.send_keys(Keys.TAB)
            
            # Confirma seleção
            elemento_focado = self.driver.switch_to.active_element
            elemento_focado.send_keys(Keys.ENTER)
            
            logging.info('Tipo de processo "{}" selecionado'.format(self.tipo))
            return True
            
        except TimeoutException:
            logging.error('Timeout ao selecionar tipo de processo')
        except Exception as e:
            logging.error('Erro ao selecionar tipo: {}'.format(str(e)))
        return False    
    def _preencher_especificacao(self) -> bool:
        """Preenche o campo de especificação."""
        try:
            campo = self._wait.until(
                EC.presence_of_element_located((By.ID, "txtDescricao"))
            )
            campo.clear()
            campo.send_keys(self.especificacao)
            logging.info('Especificação preenchida: "{}"'.format(self.especificacao[:50]))
            return True
        except TimeoutException:
            logging.error('Timeout ao preencher especificação')
        except Exception as e:
            logging.error('Erro ao preencher especificação: {}'.format(str(e)))
        return False
    
    def _configurar_classificacao(self) -> bool:
        """Configura a classificação do processo."""
        try:
            # Remove classificação padrão se existir
            self._remover_classificacao_padrao()
            
            # Adiciona nova classificação
            campo = self._wait.until(
                EC.presence_of_element_located((By.ID, "txtAssunto"))
            )
            campo.clear()
            campo.send_keys(self.classificacao)            
            # Aguarda sugestões e seleciona primeira
            campo.send_keys(Keys.ARROW_DOWN)
            campo.send_keys(Keys.ENTER)
            
            logging.info('Classificação configurada: "{}"'.format(self.classificacao))
            return True
            
        except TimeoutException:
            logging.error('Timeout ao configurar classificação')
        except Exception as e:
            logging.error('Erro ao configurar classificação: {}'.format(str(e)))
        return False
    
    def _remover_classificacao_padrao(self):
        """Remove classificação padrão se existir."""
        try:
            # Tenta localizar e remover classificação pendente
            option = self.driver.find_element(
                By.XPATH, 
                '//option[text()="ASSUNTO - CLASSIFICAÇÃO PENDENTE DE AVALIAÇÃO"]'
            )
            option.click()
            
            # Remove assunto selecionado
            btn_remover = self.driver.find_element(
                By.XPATH, '//img[@title="Remover Assuntos Selecionados"]'
            )
            btn_remover.click()
            logging.debug('Classificação padrão removida')
        except NoSuchElementException:
            pass  # Não há classificação padrão
    
    def _adicionar_interessado(self) -> bool:
        """Adiciona interessado ao processo."""
        try:
            campo = self._wait.until(
                EC.presence_of_element_located((By.ID, "txtInteressadoProcedimento"))
            )
            campo.clear()
            campo.send_keys(self.interessado)
            campo.send_keys(Keys.ENTER)
            
            # Trata alerta se aparecer
            try:
                alert = Alert(self.driver)
                alert.accept()
                logging.debug('Alerta de interessado aceito')
            except:
                pass  # Não há alerta
            
            # Seleciona interessado na lista
            lista = self.driver.find_element(By.ID, "selInteressadosProcedimento")
            lista.click()
            
            logging.info('Interessado adicionado: "{}"'.format(self.interessado))
            return True
            
        except TimeoutException:
            logging.error('Timeout ao adicionar interessado')
        except Exception as e:            logging.error('Erro ao adicionar interessado: {}'.format(str(e)))
        return False
    
    def _adicionar_observacao(self) -> bool:
        """Adiciona observação ao processo se fornecida."""
        if not self.observacao:
            return True
            
        try:
            campo = self.driver.find_element(By.ID, "txaObservacoes")
            campo.clear()
            campo.send_keys(self.observacao)
            logging.info('Observação adicionada')
            return True
        except NoSuchElementException:
            logging.warning('Campo de observação não encontrado')
        except Exception as e:
            logging.error('Erro ao adicionar observação: {}'.format(str(e)))
        return False
    
    def _salvar_processo(self) -> bool:
        """Salva o processo."""
        try:
            btn_salvar = self._wait.until(
                EC.element_to_be_clickable((By.ID, "btnSalvar"))
            )
            btn_salvar.click()
            logging.info('Processo salvo com sucesso')
            return True
        except TimeoutException:
            logging.error('Timeout ao salvar processo')
        except Exception as e:
            logging.error('Erro ao salvar processo: {}'.format(str(e)))
        return False