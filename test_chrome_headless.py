from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from webdriver_manager.chrome import ChromeDriverManager
import time

# Configurar Chrome headless
options = Options()
options.add_argument('--headless')
options.add_argument('--no-sandbox')
options.add_argument('--disable-dev-shm-usage')
options.add_argument('--disable-gpu')
options.add_argument('--window-size=1920,1080')

try:
    print("Iniciando Chrome headless...")
    driver = webdriver.Chrome(
        service=Service(ChromeDriverManager().install()),
        options=options
    )
    
    print("Acessando Google...")
    driver.get("https://www.google.com")
    
    print(f"Título da página: {driver.title}")
    print("✅ Teste bem-sucedido!")
    
    driver.quit()
    
except Exception as e:
    print(f"❌ Erro: {e}")
