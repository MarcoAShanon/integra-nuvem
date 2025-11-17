"""
Script de diagnóstico para entender a estrutura da página SEI
"""
import sys
sys.path.append('/root/integra-nuvem')

from src.drivers.selenium_config import SeleniumConfig
from src.core.sei_login import LoginSEI, StatusLogin
from selenium.webdriver.common.by import By
import time

def diagnosticar_sei():
    driver = None
    try:
        # Login
        print("🔐 Fazendo login...")
        config = SeleniumConfig()
        driver = config.criar_driver()
        
        login = LoginSEI(driver)
        status = login.logar()
        
        if status != StatusLogin.SUCESSO:
            print("❌ Falha no login")
            return
        
        print("✅ Login realizado")
        print(f"📍 URL: {driver.current_url}")
        
        # Aguardar página carregar
        time.sleep(2)
        
        # Diagnóstico 1: Título e URL
        print(f"\n📋 Título da página: {driver.title}")
        
        # Diagnóstico 2: Buscar tabelas
        print("\n🔍 Buscando tabelas...")
        tabelas = driver.find_elements(By.TAG_NAME, "table")
        print(f"Encontradas {len(tabelas)} tabelas")
        
        for i, tabela in enumerate(tabelas):
            classes = tabela.get_attribute("class")
            print(f"  Tabela {i}: classes='{classes}'")
        
        # Diagnóstico 3: Buscar infraTable especificamente
        print("\n🔍 Buscando classe 'infraTable'...")
        infra_tables = driver.find_elements(By.CLASS_NAME, "infraTable")
        print(f"Encontradas {len(infra_tables)} tabelas com classe 'infraTable'")
        
        # Diagnóstico 4: Buscar links com números de processo (formato comum)
        print("\n🔍 Buscando links que parecem processos...")
        links = driver.find_elements(By.TAG_NAME, "a")
        processos_encontrados = []
        
        for link in links:
            texto = link.text.strip()
            # Procurar padrão de processo (números com . ou /)
            if texto and ("." in texto or "/" in texto) and any(c.isdigit() for c in texto):
                if len(texto) > 10:  # Processos geralmente têm mais de 10 caracteres
                    processos_encontrados.append(texto)
        
        print(f"Possíveis processos encontrados: {len(processos_encontrados)}")
        if processos_encontrados:
            print("Primeiros 5 processos:")
            for proc in processos_encontrados[:5]:
                print(f"  - {proc}")
        
        # Diagnóstico 5: Verificar se está na tela de controle de processos
        print("\n🔍 Verificando elementos da tela...")
        
        # Buscar menu de controle
        controle = driver.find_elements(By.XPATH, "//img[@title='Controle de Processos']")
        if controle:
            print("✅ Está na tela de Controle de Processos")
        
        # Buscar filtros/opções
        filtros = driver.find_elements(By.ID, "selTipoProcedimento")
        if filtros:
            print("✅ Encontrado filtro de tipo de procedimento")
            
        # Diagnóstico 6: Capturar HTML de uma área específica para análise
        print("\n🔍 Buscando área principal do conteúdo...")
        areas = ["divInfraAreaTelaD", "divInfraAreaTela", "divConteudo", "frmProcedimentoControlar"]
        
        for area_id in areas:
            elementos = driver.find_elements(By.ID, area_id)
            if elementos:
                print(f"✅ Encontrada área: {area_id}")
                # Pegar primeiros 500 caracteres do HTML para análise
                html = elementos[0].get_attribute("innerHTML")[:500]
                print(f"   Início do HTML: {html[:200]}...")
        
    except Exception as e:
        print(f"❌ Erro: {e}")
        import traceback
        traceback.print_exc()
        
    finally:
        if driver:
            driver.quit()
            print("\n🔒 Driver fechado")

if __name__ == "__main__":
    diagnosticar_sei()
