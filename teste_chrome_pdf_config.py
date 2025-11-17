# -*- coding: utf-8 -*-
"""
Teste com Configuracao Chrome - Print to PDF
=============================================
Configura Chrome para salvar PDF automaticamente
"""

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from pathlib import Path
import time


def configurar_chrome_para_pdf():
    """Configura Chrome com download automatico de PDF"""
    
    # Pasta de download
    pasta_download = Path.cwd() / "documentos" / "temp"
    pasta_download.mkdir(parents=True, exist_ok=True)
    
    chrome_options = Options()
    
    # Configuracoes de download
    prefs = {
        "download.default_directory": str(pasta_download.absolute()),
        "download.prompt_for_download": False,
        "download.directory_upgrade": True,
        "plugins.always_open_pdf_externally": True,
        "profile.default_content_settings.popups": 0,
        "profile.default_content_setting_values.automatic_downloads": 1,
    }
    
    chrome_options.add_experimental_option("prefs", prefs)
    chrome_options.add_argument("--disable-popup-blocking")
    chrome_options.add_argument("--kiosk-printing")  # Print sem dialogo
    
    return chrome_options


def testar_configuracao():
    """Testa se a configuracao funciona"""
    
    print("=" * 80)
    print("TESTE DE CONFIGURACAO CHROME - PDF AUTOMATICO")
    print("=" * 80)
    print()
    
    print("[1/3] Configurando Chrome...")
    chrome_options = configurar_chrome_para_pdf()
    print("[OK]")
    print()
    
    print("[2/3] Iniciando Chrome...")
    driver = webdriver.Chrome(options=chrome_options)
    print("[OK]")
    print()
    
    print("[3/3] Testando com PDF de exemplo...")
    driver.get("https://www.w3.org/WAI/ER/tests/xhtml/testfiles/resources/pdf/dummy.pdf")
    
    print()
    print("AGUARDE 10 segundos para o download...")
    time.sleep(10)
    
    # Verificar download
    pasta_download = Path.cwd() / "documentos" / "temp"
    arquivos_pdf = list(pasta_download.glob("*.pdf"))
    
    driver.quit()
    
    print()
    if arquivos_pdf:
        print("=" * 80)
        print("SUCESSO! Configuracao funcionando!")
        print("=" * 80)
        print()
        print("PDFs encontrados:")
        for pdf in arquivos_pdf:
            print("  - {}".format(pdf.name))
        return True
    else:
        print("=" * 80)
        print("ERRO! Nenhum PDF foi baixado")
        print("=" * 80)
        return False


if __name__ == "__main__":
    testar_configuracao()
