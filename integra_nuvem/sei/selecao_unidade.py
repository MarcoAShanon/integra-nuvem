#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Módulo para seleção de unidade no SEI - INTEGRA-NUVEM
======================================================

Adaptado de: integra/sei/selecao_unidade.py
Autor: Projeto INTEGRA
Adaptação: INTEGRA-NUVEM (Cloud/Headless)

Diferenças da versão desktop:
- Removido JanelaSelecaoUnidade (PyQt5) - não necessário em ambiente headless
- Mantido SelecaoUnidadeDireta para seleção automática
- Adicionado ListadorUnidades para apenas obter lista (sem selecionar)
- Logging simplificado para ambiente cloud
"""

import time
import logging
from typing import Optional, List, Dict, Any

from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import (
    TimeoutException,
    NoSuchElementException
)


class ListadorUnidades:
    """
    Obtém lista de unidades disponíveis sem selecionar.
    Ideal para uso em APIs que retornam as opções ao frontend.
    """

    ORGAO_PADRAO = 'MGI'
    TIMEOUT = 10

    def __init__(self, navegador, callback_log: Optional[callable] = None):
        """
        Inicializa o listador de unidades.

        Args:
            navegador: Instância do WebDriver (Selenium)
            callback_log: Função opcional para enviar logs
        """
        self.driver = navegador
        self.callback_log = callback_log
        self.logger = logging.getLogger(__name__)

    def log(self, mensagem: str, tipo: str = "info"):
        """Envia log via callback ou logging padrão"""
        if self.callback_log:
            self.callback_log(mensagem, tipo)

        if tipo == "error":
            self.logger.error(mensagem)
        elif tipo == "warning":
            self.logger.warning(mensagem)
        else:
            self.logger.info(mensagem)

    def _aguardar_overlay_desaparecer(self, timeout: int = 10):
        """
        Aguarda overlays/modais do SEI desaparecerem.

        Args:
            timeout: Tempo máximo de espera em segundos
        """
        try:
            # Aguarda overlay invisível (se existir)
            WebDriverWait(self.driver, timeout).until(
                EC.invisibility_of_element_located((By.CLASS_NAME, "sparkling-modal-overlay"))
            )
            time.sleep(0.5)  # Pequena pausa adicional
        except TimeoutException:
            # Overlay não existe ou já desapareceu
            pass

    def _clicar_com_javascript(self, elemento):
        """
        Clica em elemento usando JavaScript (ignora overlays).

        Args:
            elemento: WebElement para clicar
        """
        self.driver.execute_script("arguments[0].click();", elemento)

    def obter_unidades_disponiveis(self, orgao: str = None) -> List[str]:
        """
        Obtém todas as unidades disponíveis na página.

        Args:
            orgao: Órgão a filtrar (padrão: MGI)

        Returns:
            Lista de strings com nomes das unidades disponíveis
        """
        if orgao is None:
            orgao = self.ORGAO_PADRAO

        self.log(f'Obtendo lista de unidades disponíveis para o órgão {orgao}...', 'info')
        unidades = []

        try:
            # Aguardar qualquer overlay desaparecer
            self._aguardar_overlay_desaparecer()

            # Navega para a página de seleção de unidades
            self.log('Clicando em seleção de unidade...', 'info')
            elemento = WebDriverWait(self.driver, self.TIMEOUT).until(
                EC.presence_of_element_located(
                    (By.CSS_SELECTOR, 'div.nav-item:nth-child(3) > div:nth-child(1) > a:nth-child(1)'))
            )

            # Tentar clicar com JavaScript (mais confiável com overlays)
            try:
                self._clicar_com_javascript(elemento)
            except:
                # Fallback: clique normal
                elemento.click()

            time.sleep(2)
            self._aguardar_overlay_desaparecer()

            # Seleciona o órgão
            self.log(f'Selecionando órgão {orgao}...', 'info')
            dropdown_orgao = WebDriverWait(self.driver, self.TIMEOUT).until(
                EC.presence_of_element_located((By.XPATH, '//*[@id="selInfraOrgaoUnidade"]'))
            )
            dropdown_orgao.send_keys(orgao)
            time.sleep(2)
            self._aguardar_overlay_desaparecer()

            # Obtém todas as unidades da tabela
            self.log('Carregando lista de unidades da tabela...', 'info')
            rows = self.driver.find_elements(By.XPATH, '/html/body/div[1]/div/div[2]/form/div[3]/table/tbody/tr')
            self.log(f'Encontradas {len(rows)} linhas na tabela (incluindo cabeçalho)', 'info')

            for row in rows[1:]:  # Pula o cabeçalho
                try:
                    second_column_text = row.find_element(By.XPATH, "./td[2]").text
                    if second_column_text.strip():
                        unidades.append(second_column_text.strip())
                except NoSuchElementException:
                    continue

            self.log(f'✅ Encontradas {len(unidades)} unidades disponíveis', 'info')
            return unidades

        except TimeoutException as e:
            self.log(f'Timeout ao tentar obter as unidades disponíveis: {str(e)}', 'error')
            return []
        except Exception as e:
            self.log(f'Erro inesperado ao obter unidades: {str(e)}', 'error')
            return []

    def obter_unidades_com_detalhes(self, orgao: str = None) -> List[Dict[str, Any]]:
        """
        Obtém unidades com mais detalhes (incluindo índice, seleção atual).

        Args:
            orgao: Órgão a filtrar (padrão: MGI)

        Returns:
            Lista de dicionários com informações das unidades
        """
        if orgao is None:
            orgao = self.ORGAO_PADRAO

        self.log(f'Obtendo detalhes das unidades para o órgão {orgao}...', 'info')
        unidades = []

        try:
            # Navega para a página de seleção de unidades
            elemento = WebDriverWait(self.driver, self.TIMEOUT).until(
                EC.element_to_be_clickable(
                    (By.CSS_SELECTOR, 'div.nav-item:nth-child(3) > div:nth-child(1) > a:nth-child(1)'))
            )
            elemento.click()
            time.sleep(2)

            # Seleciona o órgão
            WebDriverWait(self.driver, self.TIMEOUT).until(
                EC.element_to_be_clickable((By.XPATH, '//*[@id="selInfraOrgaoUnidade"]'))
            ).send_keys(orgao)
            time.sleep(2)

            # Obtém todas as unidades da tabela
            rows = self.driver.find_elements(By.XPATH, '/html/body/div[1]/div/div[2]/form/div[3]/table/tbody/tr')

            for idx, row in enumerate(rows[1:], start=1):  # Pula o cabeçalho
                try:
                    # Nome da unidade
                    nome = row.find_element(By.XPATH, "./td[2]").text.strip()

                    if not nome:
                        continue

                    # Verifica se está selecionada
                    try:
                        radiobutton = row.find_element(By.XPATH, "./td[1]//input[@type='radio']")
                        is_selecionada = radiobutton.get_attribute('checked') is not None
                    except NoSuchElementException:
                        is_selecionada = False

                    unidades.append({
                        'index': idx,
                        'nome': nome,
                        'selecionada': is_selecionada,
                        'orgao': orgao
                    })

                except NoSuchElementException:
                    continue

            self.log(f'Encontradas {len(unidades)} unidades com detalhes', 'info')
            return unidades

        except TimeoutException:
            self.log('Timeout ao tentar obter detalhes das unidades', 'error')
            return []
        except Exception as e:
            self.log(f'Erro inesperado ao obter detalhes: {str(e)}', 'error')
            return []


class SelecaoUnidadeDireta:
    """
    Seleção direta de unidade (sem janela interativa).
    Ideal para automação headless/cloud.
    """

    ORGAO_PADRAO = 'MGI'
    TIMEOUT = 10

    def __init__(self, navegador, unidade: str, orgao: str = None, callback_log: Optional[callable] = None):
        """
        Inicializa o selecionador de unidade.

        Args:
            navegador: Instância do WebDriver (Selenium)
            unidade: Nome da unidade a selecionar
            orgao: Órgão (padrão: MGI)
            callback_log: Função opcional para enviar logs
        """
        self.driver = navegador
        self.unidade = unidade
        self.orgao = orgao or self.ORGAO_PADRAO
        self.callback_log = callback_log
        self.logger = logging.getLogger(__name__)

    def log(self, mensagem: str, tipo: str = "info"):
        """Envia log via callback ou logging padrão"""
        if self.callback_log:
            self.callback_log(mensagem, tipo)

        if tipo == "error":
            self.logger.error(mensagem)
        elif tipo == "warning":
            self.logger.warning(mensagem)
        else:
            self.logger.info(mensagem)

    def _aguardar_overlay_desaparecer(self, timeout: int = 10):
        """
        Aguarda overlays/modais do SEI desaparecerem.

        Args:
            timeout: Tempo máximo de espera em segundos
        """
        try:
            WebDriverWait(self.driver, timeout).until(
                EC.invisibility_of_element_located((By.CLASS_NAME, "sparkling-modal-overlay"))
            )
            time.sleep(0.5)
        except TimeoutException:
            pass

    def _clicar_com_javascript(self, elemento):
        """
        Clica em elemento usando JavaScript (ignora overlays).

        Args:
            elemento: WebElement para clicar
        """
        self.driver.execute_script("arguments[0].click();", elemento)

    def selecionar_unidade_sei(self) -> bool:
        """
        Seleciona unidade diretamente (sem interação do usuário).

        Returns:
            bool: True se selecionou com sucesso, False caso contrário
        """
        self.log(f'Verificando unidade atual...', 'info')

        try:
            # Verifica se a unidade desejada já está selecionada
            elemento = WebDriverWait(self.driver, self.TIMEOUT).until(
                EC.element_to_be_clickable(
                    (By.CSS_SELECTOR, 'div.nav-item:nth-child(3) > div:nth-child(1) > a:nth-child(1)'))
            )

            if elemento.text == self.unidade:
                self.log(f'Unidade "{self.unidade}" já está selecionada', 'info')
                return True
            else:
                self.log(f'Unidade atual: {elemento.text}. Trocando para: {self.unidade}', 'info')
                return self._trocar_unidade()

        except TimeoutException:
            self.log('Timeout ao verificar unidade atual', 'error')
            return False

    def _trocar_unidade(self) -> bool:
        """
        Realiza a troca de unidade.

        Returns:
            bool: True se trocou com sucesso, False caso contrário
        """
        try:
            # Aguardar overlay desaparecer
            self._aguardar_overlay_desaparecer()

            # Clica para abrir seleção
            elemento = WebDriverWait(self.driver, self.TIMEOUT).until(
                EC.presence_of_element_located(
                    (By.CSS_SELECTOR, 'div.nav-item:nth-child(3) > div:nth-child(1) > a:nth-child(1)'))
            )

            # Usar JavaScript para clicar (mais confiável)
            try:
                self._clicar_com_javascript(elemento)
            except:
                elemento.click()

            time.sleep(2)
            self._aguardar_overlay_desaparecer()

            # Seleciona o órgão
            dropdown_orgao = WebDriverWait(self.driver, self.TIMEOUT).until(
                EC.presence_of_element_located((By.XPATH, '//*[@id="selInfraOrgaoUnidade"]'))
            )
            dropdown_orgao.send_keys(self.orgao)
            time.sleep(2)
            self._aguardar_overlay_desaparecer()

            # Procura a unidade na tabela
            rows = self.driver.find_elements(By.XPATH, '/html/body/div[1]/div/div[2]/form/div[3]/table/tbody/tr')
            found = False

            for row in rows[1:]:
                try:
                    second_column_text = row.find_element(By.XPATH, "./td[2]").text
                    if self.unidade in second_column_text:
                        first_column_radiobutton = row.find_element(By.XPATH, "./td[1]//input[@type='radio']")
                        self.driver.execute_script("arguments[0].click();", first_column_radiobutton)
                        time.sleep(2)

                        # Confirma seleção
                        confirmar_btn = WebDriverWait(self.driver, self.TIMEOUT).until(
                            EC.element_to_be_clickable(
                                (By.XPATH, '/html/body/div[1]/nav/div/div[3]/div[2]/div[4]/a/img'))
                        )
                        confirmar_btn.click()

                        found = True
                        break
                except NoSuchElementException:
                    continue

            if not found:
                self.log(f'Unidade "{self.unidade}" não encontrada. Verifique sua habilitação.', 'error')
                return False

            time.sleep(2)
            self.log(f'Unidade "{self.unidade}" selecionada com sucesso!', 'info')
            return True

        except Exception as e:
            self.log(f'Erro ao trocar unidade: {str(e)}', 'error')
            return False


# Funções de conveniência para uso rápido
def listar_unidades(navegador, orgao: str = 'MGI') -> List[str]:
    """
    Função de conveniência para listar unidades rapidamente.

    Args:
        navegador: Instância do WebDriver
        orgao: Órgão a filtrar (padrão: MGI)

    Returns:
        Lista de strings com nomes das unidades

    Exemplo:
        >>> from selenium import webdriver
        >>> driver = webdriver.Chrome()
        >>> # ... fazer login ...
        >>> unidades = listar_unidades(driver)
        >>> print(unidades)
        ['UNIDADE 1', 'UNIDADE 2', ...]
    """
    listador = ListadorUnidades(navegador)
    return listador.obter_unidades_disponiveis(orgao)


def selecionar_unidade(navegador, unidade: str, orgao: str = 'MGI') -> bool:
    """
    Função de conveniência para selecionar uma unidade rapidamente.

    Args:
        navegador: Instância do WebDriver
        unidade: Nome da unidade a selecionar
        orgao: Órgão (padrão: MGI)

    Returns:
        bool: True se selecionou com sucesso

    Exemplo:
        >>> from selenium import webdriver
        >>> driver = webdriver.Chrome()
        >>> # ... fazer login ...
        >>> sucesso = selecionar_unidade(driver, "MINHA UNIDADE")
        >>> print(sucesso)
        True
    """
    selecionador = SelecaoUnidadeDireta(navegador, unidade, orgao)
    return selecionador.selecionar_unidade_sei()


# Exemplo de uso
if __name__ == "__main__":
    print("=== Teste do Módulo de Seleção de Unidade INTEGRA-NUVEM ===\n")
    print("Este módulo foi adaptado para uso headless/cloud.")
    print("\nClasses disponíveis:")
    print("  - ListadorUnidades: Obtém lista de unidades disponíveis")
    print("  - SelecaoUnidadeDireta: Seleciona unidade automaticamente")
    print("\nFunções de conveniência:")
    print("  - listar_unidades(navegador, orgao='MGI')")
    print("  - selecionar_unidade(navegador, unidade, orgao='MGI')")
    print("\n" + "="*60)
