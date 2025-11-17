"""
Teste completo de login no SEI usando as credenciais reais
"""
import sys
import os
sys.path.append('/root/integra-nuvem')

from src.drivers.selenium_config import SeleniumConfig
from src.core.sei_login import LoginSEI, StatusLogin
from dotenv import load_dotenv

load_dotenv()

def testar_login_sei():
    """Testa o login completo no SEI com credenciais reais"""
    driver = None
    
    try:
        # Verificar credenciais
        usuario = os.getenv('SEI_USUARIO')
        if usuario == 'seu_usuario_aqui':
            print("⚠️ Por favor, configure suas credenciais no arquivo .env")
            return False
            
        print("=" * 60)
        print("TESTE DE LOGIN NO SEI - AMBIENTE CLOUD")
        print("=" * 60)
        
        # Criar driver
        print("\n🚗 Criando driver Chrome headless...")
        config = SeleniumConfig()
        driver = config.criar_driver()
        print("✅ Driver criado com sucesso")
        
        # Realizar login
        print("\n🔐 Iniciando processo de login...")
        login = LoginSEI(driver)
        status = login.logar()
        
        # Verificar resultado
        print("\n" + "=" * 60)
        if status == StatusLogin.SUCESSO:
            print("🎉 LOGIN BEM SUCEDIDO!")
            print(f"📍 URL atual: {login.obter_url_inicial()}")
            
            # Capturar informações da página inicial
            try:
                # Tentar capturar nome do usuário logado
                elementos_usuario = driver.find_elements(By.XPATH, "//*[contains(@class, 'usuario')]")
                if elementos_usuario:
                    print(f"👤 Usuário: {elementos_usuario[0].text}")
            except:
                pass
                
            return True
        elif status == StatusLogin.CREDENCIAIS_INVALIDAS:
            print("❌ CREDENCIAIS INVÁLIDAS")
            print("Verifique seu usuário e senha no arquivo .env")
            return False
        else:
            print("❌ ERRO NO LOGIN")
            return False
            
    except Exception as e:
        print(f"\n❌ Erro durante teste: {e}")
        import traceback
        traceback.print_exc()
        return False
        
    finally:
        if driver:
            print("\n🔒 Fechando driver...")
            driver.quit()
            print("✅ Driver fechado")
        print("=" * 60)

if __name__ == "__main__":
    sucesso = testar_login_sei()
    sys.exit(0 if sucesso else 1)
