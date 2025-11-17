from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import time
import os
from dotenv import load_dotenv

# Configurar Chrome headless
def criar_driver_headless():
    options = Options()
    options.add_argument('--headless')
    options.add_argument('--no-sandbox')
    options.add_argument('--disable-dev-shm-usage')
    options.add_argument('--disable-gpu')
    options.add_argument('--window-size=1920,1080')
    options.add_argument('--disable-blink-features=AutomationControlled')
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    options.add_experimental_option('useAutomationExtension', False)
    
    service = Service('/usr/local/bin/chromedriver')
    return webdriver.Chrome(service=service, options=options)

# URL do SEI
URL_LOGIN_SEI = (
    'https://colaboragov.sei.gov.br/sip/modulos/MF/login_especial/'
    'login_especial.php?sigla_orgao_sistema=MGI&sigla_sistema=SEI'
)

print("🚀 Iniciando teste de login no SEI...")

try:
    driver = criar_driver_headless()
    print("✅ Chrome headless criado")
    
    print("📡 Acessando página de login do SEI...")
    driver.get(URL_LOGIN_SEI)
    
    # Verificar se a página carregou
    wait = WebDriverWait(driver, 10)
    
    # Aguardar campo de usuário aparecer
    campo_usuario = wait.until(
        EC.presence_of_element_located((By.ID, 'txtUsuario'))
    )
    
    print("✅ Página de login carregada!")
    print(f"📋 Título da página: {driver.title}")
    
    # Verificar elementos do formulário
    elementos = {
        'Campo usuário': driver.find_element(By.ID, 'txtUsuario'),
        'Campo senha': driver.find_element(By.ID, 'pwdSenha'),
        'Dropdown órgão': driver.find_element(By.ID, 'selOrgao'),
        'Botão acessar': driver.find_element(By.ID, 'Acessar')
    }
    
    for nome, elemento in elementos.items():
        if elemento:
            print(f"✅ {nome} encontrado")
    
    print("\n🎯 Sistema SEI acessível e pronto para automação!")
    
except Exception as e:
    print(f"❌ Erro: {e}")
    
finally:
    if 'driver' in locals():
        driver.quit()
        print("🔒 Driver fechado")
