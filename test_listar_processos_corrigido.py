#!/usr/bin/env python3
"""
Teste: Listar processos do SEI com XPaths corrigidos
"""
import sys
import os
sys.path.insert(0, '/root/integra-nuvem')

from integra_nuvem.browser import criar_driver_headless
from integra_nuvem.sei.login import LoginSei
from integra_nuvem.sei.core.enums import StatusLogin
from integra_nuvem.sei.listar_processos import ListadorProcessosSEI

def callback_log(mensagem, nivel):
    """Callback para logs"""
    prefixo = {
        'info': '📝',
        'warning': '⚠️',
        'error': '❌'
    }.get(nivel, '📝')
    print(f"{prefixo} {mensagem}")

def main():
    print("=== TESTE: Listagem de Processos SEI (Corrigido) ===\n")

    # Credenciais
    usuario = os.getenv('SEI_USUARIO')
    senha = os.getenv('SEI_SENHA')
    orgao = os.getenv('SEI_ORGAO', 'MGI')

    if not usuario or not senha:
        print("❌ Defina SEI_USUARIO e SEI_SENHA no ambiente")
        return

    print(f"Usuário: {usuario}")
    print(f"Órgão: {orgao}\n")

    # 1. Criar driver
    print("1. Criando driver headless...")
    driver = criar_driver_headless()

    try:
        # 2. Fazer login
        print("2. Fazendo login no SEI...")
        login = LoginSei(driver, usuario, senha, orgao, callback_log=callback_log)
        status = login.logar_sei()

        if status != StatusLogin.SUCESSO:
            print(f"❌ Erro no login: {status}")
            return

        print("✅ Login bem-sucedido!\n")

        # 3. Listar processos (apenas primeira página para teste)
        print("3. Listando processos da primeira página...\n")
        listador = ListadorProcessosSEI(driver, callback_log=callback_log)

        # Modificar para listar apenas primeira página
        processos = []

        # Verificar se está em Controle de Processos
        if not listador._verificar_e_navegar_controle_processos():
            print("❌ Não está em Controle de Processos")
            return

        # Ativar visualização detalhada
        if listador._ativar_visualizacao_detalhada():
            print("✅ Visualização detalhada ativada\n")
        else:
            print("⚠️ Não foi possível ativar visualização detalhada\n")

        # Extrair processos da primeira página
        processos = listador._extrair_processos_pagina_atual()

        if processos:
            print(f"\n✅ {len(processos)} processos encontrados!\n")
            print("Primeiros 5 processos:")
            for i, p in enumerate(processos[:5], 1):
                print(f"  {i}. {p.get('numero', 'N/A')}")
                print(f"     Tipo: {p.get('tipo', 'N/A')}")
                print(f"     Especificação: {p.get('especificacao', 'N/A')}")
                print(f"     Interessados: {p.get('interessados', 'N/A')}")
                print()
        else:
            print("❌ Nenhum processo encontrado")

        # Screenshot
        driver.save_screenshot('/root/integra-nuvem/test_listagem_corrigida.png')
        print("📸 Screenshot salvo: test_listagem_corrigida.png")

    finally:
        print("\nFechando driver...")
        driver.quit()
        print("✅ Teste concluído!")


if __name__ == '__main__':
    main()
