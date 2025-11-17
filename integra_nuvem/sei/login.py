#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Módulo de autenticação no Sistema Eletrônico de Informações (SEI) - INTEGRA-NUVEM
==================================================================================

Adaptado de: integra/sei/login.py
Autor: Projeto INTEGRA
Adaptação: INTEGRA-NUVEM (Cloud/Headless)

v2.1 - Performance Otimizada
- TIMEOUT_ALERTA reduzido: 5s → 1s
- Removidos time.sleep() desnecessários
- Preparado para execução headless
"""

import logging
from typing import Optional, Callable, Dict, Any

from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import (
    TimeoutException,
    NoSuchElementException,
    NoAlertPresentException
)

from integra_nuvem.sei.core.enums import StatusLogin


class LoginSei:
    """
    Classe responsável por realizar o login no Sistema Eletrônico de Informações (SEI).

    v2.1 - Otimizada para máxima performance e uso headless

    Uso:
        >>> from integra_nuvem.browser import criar_driver_headless
        >>> driver = criar_driver_headless()
        >>> login = LoginSei(driver, "usuario@exemplo.com", "senha123")
        >>> status = login.logar_sei()
        >>> if status == StatusLogin.SUCESSO:
        >>>     print("Login realizado!")
    """

    # ===== CONSTANTES =====
    URL_LOGIN = (
        'https://colaboragov.sei.gov.br/sip/modulos/MF/login_especial/'
        'login_especial.php?sigla_orgao_sistema=MGI&sigla_sistema=SEI'
    )
    TIMEOUT_PADRAO = 10
    TIMEOUT_ALERTA = 1  # ⚡ v2.1: Reduzido de 5s para 1s
    ORGAO = 'MGI'

    # ===== CONSTRUTOR =====
    def __init__(
        self,
        navegador,
        usuario: str,
        senha: str,
        orgao: str = 'MGI',
        callback_log: Optional[Callable[[str, str], None]] = None
    ):
        """
        Inicializa a classe com as informações necessárias para login.

        Args:
            navegador: Instância do WebDriver do Selenium
            usuario: Nome de usuário para login (email)
            senha: Senha do usuário
            orgao: Órgão (padrão: MGI)
            callback_log: Função opcional para enviar logs (mensagem, nivel)
        """
        self.driver = navegador
        self.usuario = usuario
        self.senha = senha
        self.orgao = orgao or self.ORGAO
        self.wait = WebDriverWait(self.driver, self.TIMEOUT_PADRAO)
        self.callback_log = callback_log
        self.logger = logging.getLogger(__name__)

    # ===== MÉTODO PÚBLICO PRINCIPAL =====
    def logar_sei(self) -> StatusLogin:
        """
        Realiza o processo de login no sistema SEI.

        v2.1 - Otimizado para performance máxima

        Returns:
            StatusLogin: Enum representando o status do login
                - SUCESSO: Login realizado com sucesso
                - CREDENCIAIS_INVALIDAS: Usuário/senha incorretos
                - ERRO: Erro durante processo
        """
        self.log('🔐 Iniciando processo de login no SEI...', 'info')

        try:
            self._acessar_pagina_login()
            self._preencher_formulario_login()
            return self._verificar_resultado_login()

        except Exception as e:
            self.log(f'❌ Erro durante o processo de login: {e}', 'error')
            return StatusLogin.ERRO

    # ===== NAVEGAÇÃO E PREENCHIMENTO =====
    def _acessar_pagina_login(self) -> None:
        """
        Acessa a página de login do SEI.

        v2.1 - Sleep removido (próximo wait já garante carregamento)
        """
        try:
            self.log('Acessando SEI...', 'info')
            self.driver.get(self.URL_LOGIN)
            # ⚡ v2.1: time.sleep(1) REMOVIDO - desnecessário

        except Exception as e:
            self.log(f'Erro ao acessar página de login: {e}', 'error')
            raise

    def _preencher_formulario_login(self) -> None:
        """
        Preenche o formulário de login.

        v2.1 - Todos os sleeps removidos (element_to_be_clickable já aguarda)
        Economia: 4 x 0.5s = 2 segundos
        """
        try:
            # ⚡ v2.1: time.sleep(0.5) REMOVIDO
            self.log('Preenchendo usuário...', 'info')
            campo_usuario = self.wait.until(
                EC.element_to_be_clickable((By.ID, 'txtUsuario'))
            )
            campo_usuario.send_keys(self.usuario)

            # ⚡ v2.1: time.sleep(0.5) REMOVIDO
            self.log('Preenchendo senha...', 'info')
            campo_senha = self.wait.until(
                EC.element_to_be_clickable((By.ID, 'pwdSenha'))
            )
            campo_senha.send_keys(self.senha)

            # ⚡ v2.1: time.sleep(0.5) REMOVIDO
            self.log(f'Selecionando órgão: {self.orgao}', 'info')
            dropdown = self.wait.until(
                EC.element_to_be_clickable((By.XPATH, '//*[@id="selOrgao"]'))
            )
            dropdown.send_keys(self.orgao)

            # ⚡ v2.1: time.sleep(0.5) REMOVIDO
            self.log('Efetuando login...', 'info')
            botao_acessar = self.wait.until(
                EC.element_to_be_clickable((By.XPATH, '//*[@id="Acessar"]'))
            )
            botao_acessar.click()

        except TimeoutException as e:
            self.log(f'Timeout ao preencher formulário: {e}', 'error')
            raise
        except Exception as e:
            self.log(f'Erro ao preencher formulário: {e}', 'error')
            raise

    # ===== VERIFICAÇÃO DE RESULTADO =====
    def _verificar_resultado_login(self) -> StatusLogin:
        """
        Verifica se o login foi bem-sucedido.

        v2.1 - Timeout de alerta reduzido de 5s para 1s

        Lógica:
        1. Aguarda alerta de erro (1s max)
        2. Se alerta aparecer → CREDENCIAIS_INVALIDAS
        3. Se timeout (sem alerta) → Verifica sucesso

        Returns:
            StatusLogin: Status do login
        """
        try:
            # ⚡ v2.1: Wait reduzido de 5s para 1s
            wait_alerta = WebDriverWait(self.driver, self.TIMEOUT_ALERTA)
            alerta = wait_alerta.until(EC.alert_is_present())
            alerta.accept()
            self.log('⚠️ Credenciais inválidas!', 'warning')
            return StatusLogin.CREDENCIAIS_INVALIDAS

        except TimeoutException:
            # Sem alerta = possível sucesso, verifica
            if self.verificar_login_bem_sucedido():
                self.log('✅ Login realizado com sucesso!', 'success')
                return StatusLogin.SUCESSO
            else:
                self.log('❌ Falha ao verificar login', 'error')
                return StatusLogin.ERRO

        except NoAlertPresentException:
            # Alerta já tratado, verifica sucesso
            if self.verificar_login_bem_sucedido():
                self.log('✅ Login realizado com sucesso!', 'success')
                return StatusLogin.SUCESSO
            return StatusLogin.ERRO

    def verificar_login_bem_sucedido(self) -> bool:
        """
        Verifica se o login foi realmente bem-sucedido verificando
        a presença do elemento 'Controle de Processos'.

        Returns:
            bool: True se login bem-sucedido, False caso contrário
        """
        try:
            # Verifica se há página de erro
            try:
                erro_element = self.driver.find_element(
                    By.XPATH,
                    "//div[@id='divInfraBarraLocalizacao' and contains(text(), 'Erro')]"
                )
                if erro_element:
                    self.log('Página de erro detectada', 'warning')
                    return False
            except NoSuchElementException:
                pass  # Sem erro, continua verificação

            # Busca elemento que confirma login
            self.wait.until(EC.presence_of_element_located(
                (By.XPATH, "//img[@title='Controle de Processos']")
            ))
            return True

        except TimeoutException:
            self.log('Elemento de confirmação não encontrado', 'warning')
            return False

    # ===== UTILITÁRIOS =====
    def log(self, mensagem: str, nivel: str = "info") -> None:
        """
        Envia log via callback ou logging padrão.

        Args:
            mensagem: Mensagem a ser logada
            nivel: Nível do log (info, warning, error, success)
        """
        if self.callback_log:
            self.callback_log(mensagem, nivel)

        # Sempre loga no logger Python também
        if nivel == "error":
            self.logger.error(mensagem)
        elif nivel == "warning":
            self.logger.warning(mensagem)
        else:
            self.logger.info(mensagem)


# Função de conveniência para login rápido
def fazer_login_sei(navegador, usuario: str, senha: str, orgao: str = 'MGI',
                    callback_log: Optional[Callable] = None) -> StatusLogin:
    """
    Função de conveniência para fazer login no SEI rapidamente.

    Args:
        navegador: Instância do WebDriver
        usuario: Email do usuário
        senha: Senha
        orgao: Órgão (padrão: MGI)
        callback_log: Função opcional para logs

    Returns:
        StatusLogin: Status do login

    Exemplo:
        >>> from integra_nuvem.browser import criar_driver_headless
        >>> driver = criar_driver_headless()
        >>> status = fazer_login_sei(driver, "user@exemplo.com", "senha123")
        >>> if status == StatusLogin.SUCESSO:
        >>>     print("Logado com sucesso!")
    """
    login = LoginSei(navegador, usuario, senha, orgao, callback_log)
    return login.logar_sei()


def fazer_login_sei_completo(navegador, usuario: str, senha: str, orgao: str = 'MGI',
                             callback_log: Optional[Callable] = None) -> Dict[str, Any]:
    """
    Faz login no SEI e retorna informações completas incluindo unidade atual.

    Args:
        navegador: Instância do WebDriver
        usuario: Email do usuário
        senha: Senha
        orgao: Órgão (padrão: MGI)
        callback_log: Função opcional para logs

    Returns:
        Dicionário com:
            - sucesso: bool (True se login bem-sucedido)
            - status: StatusLogin
            - unidade: Dict com informações da unidade (sigla, nome, url_trocar)
                      ou None se login falhou

    Exemplo:
        >>> from integra_nuvem.browser import criar_driver_headless
        >>> driver = criar_driver_headless()
        >>> resultado = fazer_login_sei_completo(driver, "user@exemplo.com", "senha123")
        >>> if resultado['sucesso']:
        >>>     print(f"Logado na unidade: {resultado['unidade']['nome']}")
    """
    # Fazer login
    login = LoginSei(navegador, usuario, senha, orgao, callback_log)
    status = login.logar_sei()

    resultado = {
        'sucesso': status == StatusLogin.SUCESSO,
        'status': status,
        'unidade': None
    }

    # Se login bem-sucedido, identificar unidade
    if status == StatusLogin.SUCESSO:
        try:
            from .unidade import obter_unidade_atual_sei
            unidade = obter_unidade_atual_sei(navegador, callback_log)
            resultado['unidade'] = unidade
        except Exception as e:
            if callback_log:
                callback_log(f"⚠️ Erro ao identificar unidade: {e}", "warning")

    return resultado


# Exemplo de uso
if __name__ == "__main__":
    print("=== Teste do Módulo de Login INTEGRA-NUVEM ===\n")
    print("Este módulo foi adaptado para uso headless/cloud.")
    print("\nUso:")
    print("  from integra_nuvem.sei import LoginSei, fazer_login_sei")
    print("  from integra_nuvem.browser import criar_driver_headless")
    print()
    print("  driver = criar_driver_headless()")
    print("  status = fazer_login_sei(driver, 'usuario@exemplo.com', 'senha')")
    print("\n" + "="*60)
