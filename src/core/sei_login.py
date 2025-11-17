"""
Módulo de autenticação no SEI - Versão Cloud
Adaptado do projeto INTEGRA para execução em servidor
"""
import os
import time
from enum import Enum
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoAlertPresentException
from dotenv import load_dotenv

load_dotenv()

class StatusLogin(Enum):
    """Status possíveis do login"""
    SUCESSO = "sucesso"
    CREDENCIAIS_INVALIDAS = "credenciais_invalidas"
    ERRO = "erro"

class LoginSEI:
    """Classe responsável por realizar login no SEI em ambiente cloud"""
    
    URL_LOGIN = (
        'https://colaboragov.sei.gov.br/sip/modulos/MF/login_especial/'
        'login_especial.php?sigla_orgao_sistema=MGI&sigla_sistema=SEI'
    )
    
    def __init__(self, driver):
        """
        Inicializa o módulo de login
        
        Args:
            driver: Instância do WebDriver
        """
        self.driver = driver
        self.usuario = os.getenv('SEI_USUARIO')
        self.senha = os.getenv('SEI_SENHA')
        self.orgao = os.getenv('SEI_ORGAO', 'MGI')
        self.wait = WebDriverWait(self.driver, 10)
        
    def logar(self):
        """
        Realiza o processo de login no SEI
        
        Returns:
            StatusLogin: Status do resultado do login
        """
        print("🔐 Iniciando processo de login no SEI...")
        
        try:
            # Acessar página de login
            self._acessar_pagina_login()
            
            # Preencher formulário
            self._preencher_formulario()
            
            # Verificar resultado
            return self._verificar_resultado()
            
        except Exception as e:
            print(f"❌ Erro durante login: {e}")
            return StatusLogin.ERRO
    
    def _acessar_pagina_login(self):
        """Acessa a página de login do SEI"""
        print("📡 Acessando página de login...")
        self.driver.get(self.URL_LOGIN)
        
    def _preencher_formulario(self):
        """Preenche e submete o formulário de login"""
        print("📝 Preenchendo formulário...")
        
        # Campo usuário
        campo_usuario = self.wait.until(
            EC.element_to_be_clickable((By.ID, 'txtUsuario'))
        )
        campo_usuario.clear()
        campo_usuario.send_keys(self.usuario)
        
        # Campo senha
        campo_senha = self.driver.find_element(By.ID, 'pwdSenha')
        campo_senha.clear()
        campo_senha.send_keys(self.senha)
        
        # Dropdown órgão
        dropdown_orgao = self.driver.find_element(By.ID, 'selOrgao')
        dropdown_orgao.send_keys(self.orgao)
        
        # Botão acessar
        print("🚀 Efetuando login...")
        botao_acessar = self.driver.find_element(By.ID, 'Acessar')
        botao_acessar.click()
        
    def _verificar_resultado(self):
        """Verifica o resultado do login"""
        try:
            # Aguardar possível alerta de erro (1s)
            WebDriverWait(self.driver, 1).until(EC.alert_is_present())
            alerta = self.driver.switch_to.alert
            mensagem = alerta.text
            alerta.accept()
            print(f"⚠️ Alerta: {mensagem}")
            return StatusLogin.CREDENCIAIS_INVALIDAS
            
        except TimeoutException:
            # Sem alerta - verificar se login foi bem sucedido
            if self._verificar_login_sucesso():
                print("✅ Login realizado com sucesso!")
                return StatusLogin.SUCESSO
            else:
                print("❌ Falha ao verificar login")
                return StatusLogin.ERRO
                
    def _verificar_login_sucesso(self):
        """Verifica se o login foi bem sucedido"""
        try:
            # Buscar elemento que confirma login
            self.wait.until(
                EC.presence_of_element_located(
                    (By.XPATH, "//img[@title='Controle de Processos']")
                )
            )
            return True
        except TimeoutException:
            return False
    
    def obter_url_inicial(self):
        """Retorna a URL após login bem sucedido"""
        return self.driver.current_url
