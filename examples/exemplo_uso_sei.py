"""
Exemplo de Uso do Pacote INTEGRA-NUVEM - SEI
============================================

Este exemplo demonstra como usar o pacote integra-nuvem para
automatizar operações no SEI (Sistema Eletrônico de Informações).
"""

import os
from dotenv import load_dotenv

# Carregar variáveis de ambiente
load_dotenv()

# Exemplo 1: Importar e usar módulos do SEI
# ==========================================
#
# NOTA: Os imports abaixo funcionarão quando o pacote estiver
# completamente estruturado e instalado.

def exemplo_basico():
    """Exemplo básico de login no SEI"""

    # from integra_nuvem.sei import login
    # from integra_nuvem.browser import chrome_config

    # Configurações
    usuario = os.getenv("SEI_USUARIO")
    senha = os.getenv("SEI_SENHA")
    orgao = os.getenv("SEI_ORGAO", "MGI")

    # Criar driver headless
    # driver = chrome_config.criar_driver_chrome()

    # Fazer login
    # resultado = login.fazer_login(driver, usuario, senha, orgao)

    # print(f"Login: {resultado}")

    pass


def exemplo_listar_processos():
    """Exemplo de listagem de processos"""

    # from integra_nuvem.sei import login, processos
    # from integra_nuvem.browser import chrome_config

    # driver = chrome_config.criar_driver_chrome()

    # Fazer login
    # login.fazer_login(driver, usuario, senha, orgao)

    # Listar processos
    # lista = processos.listar_processos(driver)
    #
    # for processo in lista:
    #     print(f"Processo: {processo['numero']}")
    #     print(f"  Tipo: {processo['tipo']}")
    #     print(f"  Especificação: {processo['especificacao']}")
    #     print()

    pass


def exemplo_controle_prazos():
    """Exemplo de controle de prazos"""

    # from integra_nuvem.sei import login, controle_prazos
    # from integra_nuvem.browser import chrome_config

    # driver = chrome_config.criar_driver_chrome()

    # Fazer login
    # login.fazer_login(driver, usuario, senha, orgao)

    # Definir prazo de 30 dias para um processo
    # numero_processo = "19975.120202/2023-82"
    # controle_prazos.definir_prazo(driver, numero_processo, prazo_dias=30)

    # Remover prazo
    # controle_prazos.remover_prazo(driver, numero_processo)

    pass


def exemplo_usando_api():
    """Exemplo de uso via API REST"""

    import requests

    # URL da API (supondo que está rodando localmente)
    base_url = "http://localhost:8000"

    # 1. Fazer login e obter sessão
    response = requests.post(f"{base_url}/login", json={
        "usuario": os.getenv("SEI_USUARIO"),
        "senha": os.getenv("SEI_SENHA"),
        "orgao": os.getenv("SEI_ORGAO", "MGI")
    })

    if response.status_code == 200:
        sessao_id = response.json()["sessao_id"]
        print(f"Sessão criada: {sessao_id}")

        # 2. Listar processos
        response = requests.get(f"{base_url}/processos/{sessao_id}")
        processos = response.json()["processos"]
        print(f"Encontrados {len(processos)} processos")

        # 3. Logout
        requests.post(f"{base_url}/logout/{sessao_id}")
        print("Sessão encerrada")


if __name__ == "__main__":
    print("=" * 60)
    print("INTEGRA-NUVEM - Exemplos de Uso")
    print("=" * 60)
    print()
    print("Este arquivo contém exemplos de como usar o pacote.")
    print("Descomente as linhas para executar os exemplos.")
    print()
    print("Certifique-se de configurar o arquivo .env com suas credenciais:")
    print("  SEI_USUARIO=seu_email@exemplo.com")
    print("  SEI_SENHA=sua_senha")
    print("  SEI_ORGAO=MGI")
    print()

    # Descomentar para executar
    # exemplo_basico()
    # exemplo_listar_processos()
    # exemplo_controle_prazos()
    # exemplo_usando_api()
