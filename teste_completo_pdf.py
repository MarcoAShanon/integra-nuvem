# -*- coding: utf-8 -*-
"""
Teste Completo - ImpressaoPdfPensionista com Selenium
======================================================
Testa com ChromeDriver e configuracoes reais
"""

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from integra.browser.setup import SeleniumSetup
from integra.esiape import AcessarEsiape
from integra.esiape.ImpressaoPdfPensionista import ImpressaoPdfPensionista


def teste_completo_selenium():
    """Teste completo usando Selenium + ChromeDriver"""
    
    print("=" * 80)
    print("TESTE COMPLETO - ImpressaoPdfPensionista + Selenium")
    print("=" * 80)
    print()
    
    # Dados de teste
    matricula = input("Digite a matricula do pensionista: ")
    numero_processo = input("Digite o numero do processo (ex: 14022.014588/2024-11): ")
    
    print()
    print("Iniciando teste...")
    print()
    
    driver = None
    
    try:
        # 1. Configurar Chrome
        print("[1/6] Configurando Chrome...")
        selenium_setup = SeleniumSetup()
        selenium_setup.verificar_driver()
        driver = selenium_setup.setup_driver()
        print("[OK]")
        print()
        
        # 2. Acessar eSIAPE
        print("[2/6] Acessando eSIAPE...")
        print("      IMPORTANTE: Faca login com certificado digital!")
        acessar = AcessarEsiape(driver, callback_log=print)
        
        if not acessar.acessar_esiape():
            print("[ERRO] Falha ao acessar eSIAPE")
            return False
        
        print("[OK]")
        print()
        
        # 3. Buscar transacao CDCOPSBENE
        print("[3/6] Buscando transacao CDCOPSBENE...")
        driver.switch_to.default_content()
        
        from integra.esiape import BuscaTransacao
        busca = BuscaTransacao(driver, callback_log=print)
        
        if not busca.buscar_transacao("CDCOPSBENE"):
            print("[ERRO] Falha ao buscar transacao")
            return False
        
        print("[OK]")
        print()
        
        # 4. Preencher matricula
        print("[4/6] Preenchendo matricula {}...".format(matricula))
        driver.switch_to.default_content()
        
        from selenium.webdriver.common.by import By
        from selenium.webdriver.support.ui import WebDriverWait
        from selenium.webdriver.support import expected_conditions as EC
        
        iframe = WebDriverWait(driver, 10).until(
            EC.frame_to_be_available_and_switch_to_it((By.NAME, "WA0"))
        )
        
        campo = WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.ID, "w_matr_infor_alfa"))
        )
        campo.clear()
        campo.send_keys(matricula)
        
        btn_consultar = driver.find_element(By.ID, "bBI006")
        btn_consultar.click()
        
        time.sleep(2)
        driver.switch_to.default_content()
        
        print("[OK]")
        print()
        
        # 5. Clicar em IMPRIMIR
        print("[5/6] Clicando em IMPRIMIR...")
        
        from integra.esiape import LocalizadorElementoIframe
        localizador = LocalizadorElementoIframe(driver, 'Image6', timeout=10)
        iframe, botao = localizador.localizar_elemento()
        driver.execute_script("arguments[0].click();", botao)
        driver.switch_to.default_content()
        
        print("[OK]")
        print()
        
        # 6. Gerar PDF com pywinauto
        print("[6/6] Gerando PDF com pywinauto...")
        
        impressora = ImpressaoPdfPensionista(
            driver=driver,
            matricula=matricula,
            numero_processo=numero_processo,
            callback_log=lambda msg, nivel="info": print("    [PDF] {}".format(msg))
        )
        
        caminho_pdf = impressora.gerar_pdf()
        
        if caminho_pdf:
            print()
            print("=" * 80)
            print("SUCESSO!")
            print("=" * 80)
            print()
            print("PDF salvo em:")
            print("  {}".format(caminho_pdf))
            print()
            return True
        else:
            print()
            print("=" * 80)
            print("FALHA!")
            print("=" * 80)
            return False
            
    except Exception as e:
        print()
        print("ERRO: {}".format(str(e)))
        import traceback
        traceback.print_exc()
        return False
        
    finally:
        if driver:
            print()
            input("Pressione ENTER para fechar o navegador...")
            driver.quit()


if __name__ == "__main__":
    sucesso = teste_completo_selenium()
    sys.exit(0 if sucesso else 1)
