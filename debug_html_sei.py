#!/usr/bin/env python3
"""
Debug: Verifica HTML da tela de Controle de Processos do SEI
"""
import sys
import os
import time

# Adicionar integra_nuvem ao path
sys.path.insert(0, '/root/integra-nuvem')

from integra_nuvem.browser import criar_driver_headless
from integra_nuvem.sei.login import LoginSei
from integra_nuvem.sei.core.enums import StatusLogin
from selenium.webdriver.common.by import By

def debug_html_sei():
    print("=== DEBUG: HTML do SEI ===\n")

    # Credenciais
    usuario = os.getenv('SEI_USUARIO')
    senha = os.getenv('SEI_SENHA')
    orgao = os.getenv('SEI_ORGAO', 'MGI')

    if not usuario or not senha:
        print("❌ Defina SEI_USUARIO e SEI_SENHA no ambiente")
        print(f"   SEI_USUARIO: {'✓' if usuario else '✗'}")
        print(f"   SEI_SENHA: {'✓' if senha else '✗'}")
        return

    print(f"   Usuário: {usuario}")
    print(f"   Órgão: {orgao}\n")

    print("1. Criando driver...")
    driver = criar_driver_headless()

    try:
        print("2. Fazendo login no SEI...")
        login = LoginSei(driver, usuario, senha, orgao)
        status = login.logar_sei()

        if status != StatusLogin.SUCESSO:
            print(f"❌ Erro no login: {status}")
            return

        print("✅ Login bem-sucedido!")
        print(f"   URL atual: {driver.current_url}\n")

        # Aguardar página carregar
        time.sleep(3)

        print("3. Analisando estrutura HTML...\n")

        # Verificar se há tabela de processos
        try:
            tabela = driver.find_element(By.ID, 'tblProcessosRecebidos')
            print("✅ Tabela 'tblProcessosRecebidos' encontrada!")

            # Pegar HTML da tabela
            html_tabela = tabela.get_attribute('outerHTML')

            # Salvar HTML em arquivo
            with open('/root/integra-nuvem/debug_tabela_sei.html', 'w', encoding='utf-8') as f:
                f.write(html_tabela)
            print("   📄 HTML salvo em: debug_tabela_sei.html\n")

            # Analisar estrutura
            linhas = tabela.find_elements(By.TAG_NAME, 'tr')
            print(f"   📊 Total de linhas (tr): {len(linhas)}\n")

            # Listar classes das primeiras linhas
            print("   Classes das primeiras 10 linhas:")
            for i, linha in enumerate(linhas[:10]):
                classes = linha.get_attribute('class')
                id_linha = linha.get_attribute('id')
                print(f"     Linha {i+1}: class='{classes}' id='{id_linha}'")

                # Pegar primeira célula para ver estrutura
                try:
                    colunas = linha.find_elements(By.TAG_NAME, 'td')
                    if colunas:
                        print(f"       ↳ {len(colunas)} colunas (td)")
                except:
                    colunas = linha.find_elements(By.TAG_NAME, 'th')
                    if colunas:
                        print(f"       ↳ {len(colunas)} cabeçalhos (th)")

            print("\n" + "="*60)

            # Verificar botão de visualização detalhada
            print("\n4. Procurando botão de visualização detalhada...\n")

            xpaths_testar = [
                '//a[contains(@onclick, "trocarVisualizacao")]',
                '//a[contains(text(), "Visualização detalhada")]',
                '//a[contains(text(), "detalhada")]',
                '/html/body/div[1]/div/div[2]/form/div/div[4]/div[1]/a'
            ]

            for xpath in xpaths_testar:
                try:
                    elemento = driver.find_element(By.XPATH, xpath)
                    print(f"✅ Encontrado: {xpath}")
                    print(f"   Texto: '{elemento.text}'")
                    print(f"   onclick: {elemento.get_attribute('onclick')}")
                except:
                    print(f"❌ Não encontrado: {xpath}")

            print("\n" + "="*60)

            # Verificar unidade atual
            print("\n5. Verificando unidade logada...\n")

            try:
                link_unidade = driver.find_element(By.ID, 'lnkInfraUnidade')
                titulo_unidade = link_unidade.get_attribute('title')
                texto_unidade = link_unidade.text

                print(f"✅ Unidade encontrada!")
                print(f"   ID: lnkInfraUnidade")
                print(f"   Título: {titulo_unidade}")
                print(f"   Sigla: {texto_unidade}\n")
            except Exception as e:
                print(f"❌ Erro ao buscar unidade: {e}\n")

            # Salvar screenshot
            driver.save_screenshot('/root/integra-nuvem/debug_controle_processos.png')
            print("📸 Screenshot salvo: debug_controle_processos.png")

        except Exception as e:
            print(f"❌ Erro ao buscar tabela: {e}")

            # Salvar HTML completo da página
            html_completo = driver.page_source
            with open('/root/integra-nuvem/debug_pagina_completa.html', 'w', encoding='utf-8') as f:
                f.write(html_completo)
            print("   📄 HTML completo salvo em: debug_pagina_completa.html")

            driver.save_screenshot('/root/integra-nuvem/debug_erro.png')
            print("   📸 Screenshot salvo: debug_erro.png")

    finally:
        print("\n6. Fechando driver...")
        driver.quit()
        print("✅ Concluído!")


if __name__ == '__main__':
    debug_html_sei()
