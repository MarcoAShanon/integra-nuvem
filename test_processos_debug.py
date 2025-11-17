#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Script de DEBUG - Testar extração de processos
"""

import sys
from integra_nuvem.browser import criar_driver_headless
from integra_nuvem.sei.login import fazer_login_sei, StatusLogin
from integra_nuvem.utils import CredencialManager

print("="*70)
print("DEBUG - Testando Extração de Processos do SEI")
print("="*70)

# 1. Carregar credenciais
print("\n1. Carregando credenciais...")
cred_manager = CredencialManager()
creds = cred_manager.load_credentials()
if not creds:
    print("❌ Nenhuma credencial encontrada!")
    sys.exit(1)

print(f"✅ Credenciais carregadas: {creds['usuario']}")

# 2. Criar driver
print("\n2. Criando navegador headless...")
driver = criar_driver_headless()
print(f"✅ Driver criado: Chrome {driver.capabilities['browserVersion']}")

# 3. Fazer login
print("\n3. Fazendo login no SEI...")
status = fazer_login_sei(driver, creds['usuario'], creds['senha'], creds.get('orgao', 'MGI'))

if status != StatusLogin.SUCESSO:
    print(f"❌ Login falhou: {status}")
    driver.quit()
    sys.exit(1)

print("✅ Login realizado com sucesso!")

# 4. Navegar para Controle de Processos
print("\n4. Navegando para Controle de Processos...")
url_controle = "https://colaboragov.sei.gov.br/sei/controlador.php?acao=procedimento_controlar"
driver.get(url_controle)

import time
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException

# Aguardar e aceitar alerta se aparecer
time.sleep(2)
try:
    alerta = WebDriverWait(driver, 3).until(EC.alert_is_present())
    texto = alerta.text
    print(f"  ⚠️ Alerta detectado: '{texto}' - Aceitando...")
    alerta.accept()
    time.sleep(1)
except TimeoutException:
    print("  ✓ Sem alertas")

time.sleep(3)  # Aguardar página carregar

print(f"✅ URL atual: {driver.current_url}")

# 5. Tirar screenshot
print("\n5. Salvando screenshot da página...")
driver.save_screenshot("/root/integra-nuvem/debug_processos.png")
print("✅ Screenshot salvo: /root/integra-nuvem/debug_processos.png")

# 6. Procurar tabela
print("\n6. Procurando tabela de processos...")
from selenium.webdriver.common.by import By

# Tentar vários XPaths
xpaths = [
    ('tblProcessosRecebidos ID', '//table[@id="tblProcessosRecebidos"]'),
    ('Linhas infraTr', '//table//tr[contains(@class, "infraTr")]'),
    ('Todas as tabelas', '//table'),
    ('Formulário', '//form'),
]

for nome, xpath in xpaths:
    try:
        elementos = driver.find_elements(By.XPATH, xpath)
        print(f"  {nome}: {len(elementos)} elemento(s) encontrado(s)")

        if len(elementos) > 0 and 'table' in nome.lower():
            # Tentar pegar HTML da primeira tabela
            html = elementos[0].get_attribute('outerHTML')[:500]
            print(f"    HTML início: {html}")
    except Exception as e:
        print(f"  {nome}: Erro - {e}")

# 7. Ver HTML da página
print("\n7. HTML da página (primeiros 2000 caracteres)...")
html_body = driver.find_element(By.TAG_NAME, 'body').get_attribute('outerHTML')
print(html_body[:2000])

# 8. Encerrar
print("\n8. Encerrando...")
driver.quit()
print("✅ Teste concluído!")
print("="*70)
