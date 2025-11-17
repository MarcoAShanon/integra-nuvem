#!/usr/bin/env python3
"""
Script simplificado para testar acesso ao processo 00000.000001/2024-00
"""

import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

from src.core.sei_login import LoginSEI, StatusLogin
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
    status_login = login.logar()  # Método correto!
    
    if status_login != StatusLogin.SUCESSO:
        raise Exception(f"Falha no login: {status_login.value}")
    print("   ✓ Login realizado!")
    
    # 3. Abrir processo
    print(f"3. Abrindo processo {PROCESSO}...")
    processo_sei = ProcessoSEI(driver)
    if not processo_sei.abrir_processo(PROCESSO):
        raise Exception(f"Processo {PROCESSO} não encontrado")
    print("   ✓ Processo aberto!")
    
    # 4. Extrair dados
    print("4. Extraindo dados do processo...")
    dados = processo_sei.extrair_dados_processo()
    print(f"   ✓ Tipo: {dados.get('tipo', 'N/A')}")
    print(f"   ✓ Especificação: {dados.get('especificacao', 'N/A')}")
    print(f"   ✓ Interessados: {', '.join(dados.get('interessados', [])) or 'N/A'}")
    
    # 5. Capturar documentos
    print("5. Capturando documentos...")
    captor = CaptorDocumentosSEI(driver)
    documentos = captor.capturar_documentos_processo()
    
    print(f"   ✓ Total de documentos: {len(documentos)}")
    
    if documentos:
        print("\nPrimeiros 5 documentos:")
        for doc in documentos[:5]:
            print(f"   • {doc['indice']}. {doc['tipo']} - {doc['descricao'][:50]}...")
    
    print(f"\n{'='*60}")
    print("✅ TESTE CONCLUÍDO COM SUCESSO!")
    print(f"{'='*60}\n")
    
except Exception as e:
    print(f"\n❌ ERRO: {e}\n")
    import traceback
    traceback.print_exc()
    
finally:
    if driver:
        driver.quit()
        print("Driver fechado.")
