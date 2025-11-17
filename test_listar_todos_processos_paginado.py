#!/usr/bin/env python3
"""
Teste para listar TODOS os processos do SEI com paginação
Percorre todas as páginas até o final
"""
import sys
import os
import time
import json
sys.path.insert(0, os.path.dirname(__file__))

from src.core.sei_login import LoginSEI, StatusLogin
from src.core.tela_aviso import TelaAviso
from src.drivers.selenium_config import SeleniumConfig
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import re
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def capturar_processos_pagina_atual(driver):
    """Captura processos da página atual"""
    processos = []

    try:
        # Padrão de número de processo do SEI
        padrao_processo = re.compile(r'\d{5}\.\d{6}/\d{4}-\d{2}')

        # Buscar todos os links que parecem processos
        links = driver.find_elements(By.TAG_NAME, "a")

        for link in links:
            texto = link.text.strip()

            if padrao_processo.match(texto):
                processo_info = {
                    'numero': texto,
                    'link': link.get_attribute('href'),
                    'tipo': '',
                    'especificacao': '',
                    'interessados': '',
                    'data_autuacao': '',
                    'unidade': ''
                }

                # Tentar extrair informações da linha da tabela
                try:
                    linha = link.find_element(By.XPATH, "./ancestor::tr")
                    colunas = linha.find_elements(By.TAG_NAME, "td")

                    # Extrair dados das colunas disponíveis
                    if len(colunas) > 3:
                        processo_info['tipo'] = colunas[3].text.strip()
                    if len(colunas) > 4:
                        processo_info['especificacao'] = colunas[4].text.strip()
                    if len(colunas) > 5:
                        processo_info['interessados'] = colunas[5].text.strip()
                    if len(colunas) > 6:
                        processo_info['data_autuacao'] = colunas[6].text.strip()
                    if len(colunas) > 7:
                        processo_info['unidade'] = colunas[7].text.strip()
                except:
                    pass

                processos.append(processo_info)

        # Remover duplicatas (mesmo processo pode aparecer múltiplas vezes)
        processos_unicos = []
        numeros_vistos = set()

        for proc in processos:
            if proc['numero'] not in numeros_vistos:
                numeros_vistos.add(proc['numero'])
                processos_unicos.append(proc)

        return processos_unicos

    except Exception as e:
        print(f"❌ Erro ao capturar processos: {e}")
        return []

def verificar_proxima_pagina(driver):
    """Verifica se existe botão de próxima página"""
    try:
        # Procurar por vários padrões de botão de próxima página
        padroes = [
            "//a[contains(@title, 'Próxima página')]",
            "//a[contains(@title, 'próxima')]",
            "//a[contains(text(), 'Próxima')]",
            "//a[contains(text(), '›')]",
            "//a[contains(text(), '»')]",
            "//a[contains(@class, 'proximaPagina')]",
            "//img[@title='Próxima Página']/..",
            "//img[@alt='Próxima Página']/.."
        ]

        for padrao in padroes:
            try:
                botoes = driver.find_elements(By.XPATH, padrao)
                for botao in botoes:
                    # Verificar se o botão está habilitado
                    if botao.is_displayed() and botao.is_enabled():
                        classe = botao.get_attribute("class") or ""
                        # Não clicar em botões desabilitados
                        if "disabled" not in classe.lower():
                            return botao
            except:
                continue

        return None

    except Exception as e:
        print(f"⚠️ Erro ao verificar próxima página: {e}")
        return None

def ir_proxima_pagina(driver, botao):
    """Navega para a próxima página"""
    try:
        print("   📄 Indo para próxima página...")

        # Scroll até o botão
        driver.execute_script("arguments[0].scrollIntoView(true);", botao)
        time.sleep(1)

        # Clicar no botão
        botao.click()

        # Aguardar página carregar
        time.sleep(3)

        return True

    except Exception as e:
        print(f"❌ Erro ao ir para próxima página: {e}")
        return False

print(f"\n{'='*70}")
print(f"TESTE DE LISTAGEM COMPLETA DE PROCESSOS COM PAGINAÇÃO")
print(f"{'='*70}\n")

driver = None
try:
    # 1. Criar driver
    print("1️⃣  Criando driver Chrome headless...")
    selenium_config = SeleniumConfig()
    driver = selenium_config.criar_driver()
    print("   ✓ Driver criado\n")

    # 2. Login
    print("2️⃣  Fazendo login no SEI...")
    login = LoginSEI(driver)
    status_login = login.logar()

    if status_login != StatusLogin.SUCESSO:
        raise Exception(f"Falha no login: {status_login.value}")
    print("   ✓ Login realizado com sucesso!\n")

    # 3. Fechar avisos
    print("3️⃣  Verificando telas de aviso...")
    tela_aviso = TelaAviso(driver)
    tela_aviso.fechar_tela_aviso_sei()
    time.sleep(2)
    print("   ✓ Avisos tratados\n")

    # 4. Capturar processos de todas as páginas
    print("4️⃣  Capturando processos de TODAS as páginas...\n")

    todos_processos = []
    pagina_atual = 1

    while True:
        print(f"   📄 Processando página {pagina_atual}...")

        # Capturar processos da página atual
        processos_pagina = capturar_processos_pagina_atual(driver)

        if processos_pagina:
            print(f"   ✅ {len(processos_pagina)} processos encontrados na página {pagina_atual}")
            todos_processos.extend(processos_pagina)
        else:
            print(f"   ⚠️  Nenhum processo encontrado na página {pagina_atual}")

        # Verificar se existe próxima página
        botao_proxima = verificar_proxima_pagina(driver)

        if botao_proxima:
            if not ir_proxima_pagina(driver, botao_proxima):
                print("   ⚠️  Não foi possível ir para próxima página, encerrando...")
                break
            pagina_atual += 1
        else:
            print(f"   ℹ️  Não há mais páginas. Total de {pagina_atual} página(s) processada(s)")
            break

        # Limite de segurança (evitar loops infinitos)
        if pagina_atual > 50:
            print("   ⚠️  Limite de 50 páginas atingido, encerrando...")
            break

    print(f"\n{'='*70}")
    print(f"📊 RESULTADO FINAL")
    print(f"{'='*70}")
    print(f"✅ Total de páginas processadas: {pagina_atual}")
    print(f"✅ Total de processos encontrados: {len(todos_processos)}")
    print(f"{'='*70}\n")

    if todos_processos:
        print("📋 PRIMEIROS 10 PROCESSOS:\n")
        for i, proc in enumerate(todos_processos[:10], 1):
            print(f"{i}. Processo: {proc['numero']}")
            if proc.get('tipo'):
                print(f"   Tipo: {proc['tipo']}")
            if proc.get('interessados'):
                print(f"   Interessados: {proc['interessados']}")
            print()

        print(f"\n{'='*70}")
        print("📋 ÚLTIMOS 10 PROCESSOS:\n")
        for i, proc in enumerate(todos_processos[-10:], len(todos_processos)-9):
            print(f"{i}. Processo: {proc['numero']}")
            if proc.get('tipo'):
                print(f"   Tipo: {proc['tipo']}")
            if proc.get('interessados'):
                print(f"   Interessados: {proc['interessados']}")
            print()

        # Salvar resultado em JSON
        resultado = {
            "total_paginas": pagina_atual,
            "total_processos": len(todos_processos),
            "processos": todos_processos
        }

        arquivo_saida = "/root/integra-nuvem/logs/todos_processos_completo.json"
        with open(arquivo_saida, "w") as f:
            json.dump(resultado, f, ensure_ascii=False, indent=2)

        print(f"{'='*70}")
        print(f"✅ TESTE CONCLUÍDO COM SUCESSO!")
        print(f"📄 Resultado completo salvo em: logs/todos_processos_completo.json")
        print(f"{'='*70}\n")
    else:
        print("⚠️  Nenhum processo encontrado")

except Exception as e:
    print(f"\n❌ ERRO: {e}\n")
    import traceback
    traceback.print_exc()

finally:
    if driver:
        print("🔚 Fechando driver...")
        driver.quit()
        print("✓ Driver fechado\n")
