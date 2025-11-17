#!/usr/bin/env python3
"""
Teste: Login com identificação automática de unidade
"""
import sys
import os
sys.path.insert(0, '/root/integra-nuvem')

from integra_nuvem.browser import criar_driver_headless
from integra_nuvem.sei.login import fazer_login_sei_completo

def main():
    print("=== TESTE: Login com Identificação de Unidade ===\n")

    # Credenciais
    usuario = os.getenv('SEI_USUARIO')
    senha = os.getenv('SEI_SENHA')
    orgao = os.getenv('SEI_ORGAO', 'MGI')

    if not usuario or not senha:
        print("❌ Defina SEI_USUARIO e SEI_SENHA no ambiente")
        return

    # Criar driver
    print("1. Criando driver headless...")
    driver = criar_driver_headless()

    try:
        # Fazer login completo
        print("2. Fazendo login no SEI...\n")
        resultado = fazer_login_sei_completo(driver, usuario, senha, orgao)

        if resultado['sucesso']:
            print("✅ Login bem-sucedido!\n")

            if resultado['unidade']:
                print("📋 Informações da Unidade:")
                print(f"   Nome: {resultado['unidade']['nome']}")
                print(f"   Sigla: {resultado['unidade']['sigla']}")
                print(f"   URL Trocar: {resultado['unidade']['url_trocar'][:60]}...")
            else:
                print("⚠️ Não foi possível identificar a unidade")
        else:
            print(f"❌ Falha no login: {resultado['status']}")

    finally:
        print("\n3. Fechando driver...")
        driver.quit()
        print("✅ Teste concluído!")


if __name__ == '__main__':
    main()
