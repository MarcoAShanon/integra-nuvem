#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Script de DEBUG - Testar extração de processos PASSO A PASSO
"""

import sys
import time
from integra_nuvem.browser import criar_driver_headless
from integra_nuvem.sei.login import fazer_login_sei, StatusLogin
from integra_nuvem.utils import CredencialManager
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

print("="*70)
print("DEBUG V2 - Testando Extração de Processos do SEI")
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
print(f"   URL após login: {driver.current_url}")

# 4. Fechar avisos
print("\n4. Fechando telas de aviso...")
from integra_nuvem.sei.tela_aviso import TelaAviso
tela_aviso = TelaAviso(driver)
avisos = 0
for i in range(3):
    if tela_aviso.fechar_tela_aviso_sei():
        avisos += 1
        time.sleep(0.5)
    else:
        break
print(f"   {avisos} aviso(s) fechado(s)")
time.sleep(2)

# 5. Verificar se precisa navegar
print("\n5. Verificando necessidade de navegação...")
url_atual = driver.current_url
print(f"   URL atual: {url_atual}")

if 'procedimento_controlar' in url_atual:
    print("   ✅ JÁ estamos em Controle de Processos!")
else:
    print("   ⚠️ NÃO estamos em Controle de Processos - vou clicar no ícone")

    try:
        # Procurar ícone
        print("   🔍 Procurando ícone...")
        icone = WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.XPATH, '//img[@title="Controle de Processos"]'))
        )
        print(f"   ✓ Ícone encontrado: {icone.get_attribute('outerHTML')[:100]}")

        # Clicar
        print("   🖱️ Clicando...")
        driver.execute_script("arguments[0].click();", icone)
        time.sleep(4)

        url_nova = driver.current_url
        print(f"   URL após clique: {url_nova}")

        if 'procedimento_controlar' in url_nova:
            print("   ✅ Navegação bem-sucedida!")
        else:
            print(f"   ❌ ERRO: Ainda não estamos na página certa!")
            print(f"   Salvando screenshot...")
            driver.save_screenshot("/root/integra-nuvem/debug_nav_erro.png")

    except Exception as e:
        print(f"   ❌ Erro ao navegar: {e}")
        driver.save_screenshot("/root/integra-nuvem/debug_nav_erro.png")

# 6. Procurar tabela
print("\n6. Procurando tabela de processos...")
time.sleep(2)

# Tirar screenshot
driver.save_screenshot("/root/integra-nuvem/debug_antes_tabela.png")
print("   Screenshot salvo: debug_antes_tabela.png")

# Tentar XPaths
xpaths_tentar = [
    ('Principal', '//table[@id="tblProcessosRecebidos"]//tr[contains(@class, "infraTrClara") or contains(@class, "infraTrEscura")]'),
    ('Alternativo 1', '//table[@id="tblProcessosRecebidos"]//tr[@class="infraTrClara"]'),
    ('Alternativo 2', '//table[@id="tblProcessosRecebidos"]//tr[@class="infraTrEscura"]'),
    ('Alternativo 3', '//table//tr[contains(@class, "infraTr")]'),
    ('Genérico', '//form//table//tr[td]'),
]

for nome, xpath in xpaths_tentar:
    try:
        linhas = driver.find_elements(By.XPATH, xpath)
        print(f"   {nome}: {len(linhas)} linha(s)")

        if len(linhas) > 0:
            print(f"      Primeira linha HTML: {linhas[0].get_attribute('outerHTML')[:200]}")

            # Tentar extrair dados
            colunas = linhas[0].find_elements(By.TAG_NAME, 'td')
            print(f"      Colunas: {len(colunas)}")

            if len(colunas) >= 4:
                print(f"      Coluna 1: '{colunas[1].text[:50] if len(colunas) > 1 else ''}'")
                print(f"      Coluna 2: '{colunas[2].text[:50] if len(colunas) > 2 else ''}'")
                print(f"      Coluna 3: '{colunas[3].text[:50] if len(colunas) > 3 else ''}'")

    except Exception as e:
        print(f"   {nome}: Erro - {e}")

# 7. Verificar se botão de visualização detalhada existe
print("\n7. Verificando botão de visualização detalhada...")
xpath_btn = '/html/body/div[1]/div/div[2]/form/div/div[4]/div[1]/a'
try:
    btn = driver.find_element(By.XPATH, xpath_btn)
    print(f"   ✅ Botão encontrado: {btn.get_attribute('outerHTML')[:100]}")
except Exception as e:
    print(f"   ❌ Botão NÃO encontrado: {e}")

    # Tentar alternativas
    print("   Procurando botões alternativos...")
    botoes_alt = driver.find_elements(By.XPATH, '//a[contains(@title, "Visualiza")]')
    print(f"   Botões com 'Visualiza' no título: {len(botoes_alt)}")

# 8. HTML da página
print("\n8. Verificando HTML da página...")
html_body = driver.find_element(By.TAG_NAME, 'body').get_attribute('outerHTML')
print(f"   Tamanho do HTML: {len(html_body)} caracteres")

# Procurar por palavras-chave
palavras = ['tblProcessosRecebidos', 'infraTrClara', 'infraTrEscura', 'Nenhum processo', 'processo']
for palavra in palavras:
    count = html_body.lower().count(palavra.lower())
    print(f"   '{palavra}': {count} ocorrência(s)")

# Salvar HTML completo
with open('/root/integra-nuvem/debug_pagina.html', 'w', encoding='utf-8') as f:
    f.write(html_body)
print("   HTML completo salvo: debug_pagina.html")

# 9. Testar módulo de listagem
print("\n9. Testando módulo de listagem...")
try:
    from integra_nuvem.sei import listar_processos

    print("   Chamando listar_processos()...")
    processos = listar_processos(driver)

    print(f"   ✅ Retornou: {len(processos)} processos")

    if processos:
        print(f"   Primeiro processo: {processos[0]}")
    else:
        print("   ⚠️ Lista vazia!")

except Exception as e:
    print(f"   ❌ Erro: {e}")
    import traceback
    traceback.print_exc()

# 10. Encerrar
print("\n10. Encerrando...")
driver.quit()
print("✅ Debug concluído!")
print("="*70)
print("\nArquivos gerados:")
print("  - debug_antes_tabela.png")
print("  - debug_pagina.html")
print("  - debug_nav_erro.png (se houve erro de navegação)")
print("="*70)
