#!/usr/bin/env python3
"""
Script de teste FINAL usando os módulos adaptados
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
print(f"Usando módulos adaptados do INTEGRA")
print(f"{'='*60}\n")

driver = None
try:
    # 1. Criar driver
    print("1. Criando driver Chrome headless...")
    selenium_config = SeleniumConfig()
    driver = selenium_config.criar_driver()
    print("   ✓ Driver criado")
    
    # 2. Login usando módulo LoginSEI
    print("\n2. Fazendo login no SEI...")
    login = LoginSEI(driver)
    status_login = login.logar()
    
    if status_login != StatusLogin.SUCESSO:
        raise Exception(f"Falha no login: {status_login.value}")
    print("   ✓ Login realizado com sucesso!")
    
    # 3. Fechar tela de aviso usando módulo TelaAviso
    print("\n3. Verificando telas de aviso...")
    tela_aviso = TelaAviso(driver)
    tela_aviso.fechar_tela_aviso_sei()
    time.sleep(2)
    
    # 4. Abrir processo usando módulo ProcessoSEI
    print(f"\n4. Abrindo processo {PROCESSO}...")
    processo_sei = ProcessoSEI(driver)
    
    if not processo_sei.abrir_processo(PROCESSO):
        raise Exception(f"Não foi possível abrir o processo {PROCESSO}")
    
    print("   ✓ Processo aberto com sucesso!")
    
    # 5. Extrair dados do processo
    print("\n5. Extraindo dados do processo...")
    dados = processo_sei.extrair_dados_processo()
    
    if dados["numero"]:
        print(f"   ✓ Número: {dados['numero']}")
    if dados["tipo"]:
        print(f"   ✓ Tipo: {dados['tipo']}")
    if dados["especificacao"]:
        print(f"   ✓ Especificação: {dados['especificacao']}")
    if dados["interessados"]:
        print(f"   ✓ Interessados: {', '.join(dados['interessados'])}")
    if dados["data_abertura"]:
        print(f"   ✓ Data Autuação: {dados['data_abertura']}")
    
    # 6. Capturar documentos usando módulo CaptorDocumentosSEI
    print("\n6. Capturando documentos do processo...")
    captor = CaptorDocumentosSEI(driver)
    documentos = captor.capturar_documentos_processo()
    
    print(f"   ✓ Total de documentos encontrados: {len(documentos)}")
    
    if documentos:
        print("\n   Primeiros 5 documentos:")
        for doc in documentos[:5]:
            desc = doc.get('descricao', '')[:50]
            print(f"   • {doc['indice']}. {doc['tipo']} - {desc}...")
    
    # 7. Salvar resultado
    import json
    resultado = {
        "processo": PROCESSO,
        "dados": dados,
        "total_documentos": len(documentos),
        "documentos": documentos[:5]  # Salvar apenas primeiros 5
    }
    
    with open("/root/integra-nuvem/logs/resultado_teste.json", "w") as f:
        json.dump(resultado, f, ensure_ascii=False, indent=2)
    
    print(f"\n{'='*60}")
    print("✅ TESTE CONCLUÍDO COM SUCESSO!")
    print("📄 Resultado salvo em: logs/resultado_teste.json")
    print(f"{'='*60}\n")
    
except Exception as e:
    print(f"\n❌ ERRO: {e}\n")
    import traceback
    traceback.print_exc()
    
finally:
    if driver:
        driver.quit()
        print("Driver fechado.")
