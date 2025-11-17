#!/usr/bin/env python3
"""
Script de teste com suporte a tela de aviso
Processo: 00000.000001/2024-00
"""

import sys
import os
import time
sys.path.insert(0, os.path.dirname(__file__))

from src.core.sei_login import LoginSEI, StatusLogin
from src.core.tela_aviso import TelaAviso
from src.core.sei_processo_detalhes import ProcessoSEI
from src.core.sei_captor_documentos import CaptorDocumentosSEI
from src.drivers.selenium_config import SeleniumConfig
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Processo alvo
PROCESSO = os.getenv("SEI_PROCESSO_TESTE", "00000.000001/2024-00")

print(f"\n{'='*60}")
print(f"TESTE DO PROCESSO: {PROCESSO}")
print(f"{'='*60}\n")

driver = None
try:
    # 1. Criar driver
    print("1. Criando driver...")
    selenium_config = SeleniumConfig()
    driver = selenium_config.criar_driver()
    
    # 2. Login
    print("2. Fazendo login no SEI...")
    login = LoginSEI(driver)
    status_login = login.logar()
    
    if status_login != StatusLogin.SUCESSO:
        raise Exception(f"Falha no login: {status_login.value}")
    print("   ✓ Login realizado!")
    
    # 3. FECHAR TELA DE AVISO (NOVO!)
    print("3. Verificando telas de aviso...")
    tela_aviso = TelaAviso(driver)
    tela_aviso.fechar_tela_aviso_sei()
    
    # Aguardar a página carregar completamente
    time.sleep(2)
    
    # 4. Verificar se estamos na página correta
    url_atual = driver.current_url
    print(f"   URL atual: {url_atual}")
    
    # Se não estiver na página de controle, navegar para lá
    if "procedimento_controlar" not in url_atual:
        print("   Navegando para página de controle de processos...")
        driver.get("https://colaboragov.sei.gov.br/sei/controlador.php?acao=procedimento_controlar")
        time.sleep(2)
    
    # 5. Abrir processo
    print(f"4. Abrindo processo {PROCESSO}...")
    processo_sei = ProcessoSEI(driver)
    
    # Tentar abrir o processo
    if not processo_sei.abrir_processo(PROCESSO):
        print("   Tentando método alternativo...")
        # Tentar pesquisa direta pela URL
        driver.get(f"https://colaboragov.sei.gov.br/sei/controlador.php?acao=procedimento_trabalhar&acao_origem=procedimento_controlar&acao_retorno=procedimento_controlar&id_procedimento={PROCESSO}")
        time.sleep(2)
        
        # Se ainda não funcionou, tentar pela pesquisa rápida
        if "procedimento_trabalhar" not in driver.current_url:
            raise Exception(f"Processo {PROCESSO} não encontrado")
    
    print("   ✓ Processo aberto!")
    
    # 6. Extrair dados
    print("5. Extraindo dados do processo...")
    dados = processo_sei.extrair_dados_processo()
    print(f"   ✓ Tipo: {dados.get('tipo', 'N/A')}")
    print(f"   ✓ Especificação: {dados.get('especificacao', 'N/A')}")
    print(f"   ✓ Interessados: {', '.join(dados.get('interessados', [])) or 'N/A'}")
    
    # 7. Capturar documentos
    print("6. Capturando documentos...")
    captor = CaptorDocumentosSEI(driver)
    documentos = captor.capturar_documentos_processo()
    
    print(f"   ✓ Total de documentos: {len(documentos)}")
    
    if documentos:
        print("\nPrimeiros 5 documentos:")
        for doc in documentos[:5]:
            desc = doc.get('descricao', '')
            desc_curta = desc[:50] + '...' if len(desc) > 50 else desc
            print(f"   • {doc['indice']}. {doc['tipo']} - {desc_curta}")
    
    print(f"\n{'='*60}")
    print("✅ TESTE CONCLUÍDO COM SUCESSO!")
    print(f"{'='*60}\n")
    
except Exception as e:
    print(f"\n❌ ERRO: {e}\n")
    import traceback
    traceback.print_exc()
    
    # Tirar screenshot para debug
    if driver:
        try:
            driver.save_screenshot("/root/integra-nuvem/logs/erro_screenshot.png")
            print("Screenshot salvo em: /root/integra-nuvem/logs/erro_screenshot.png")
        except:
            pass
    
finally:
    if driver:
        driver.quit()
        print("Driver fechado.")
