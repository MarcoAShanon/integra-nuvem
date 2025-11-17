#!/usr/bin/env python3
"""
Teste para listar todos os processos disponíveis no SEI
"""
import sys
import os
import time
import json
sys.path.insert(0, os.path.dirname(__file__))

from src.core.sei_login import LoginSEI, StatusLogin
from src.core.tela_aviso import TelaAviso
from src.core.sei_processos_v2 import ProcessosSEI
from src.drivers.selenium_config import SeleniumConfig
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

print(f"\n{'='*70}")
print(f"TESTE DE LISTAGEM DE PROCESSOS NO SEI")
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

    # 4. Capturar processos
    print("4️⃣  Capturando processos da tela...")
    processos_sei = ProcessosSEI(driver)
    processos = processos_sei.capturar_processos_tela()

    print(f"\n{'='*70}")
    print(f"📊 PROCESSOS ENCONTRADOS: {len(processos)}")
    print(f"{'='*70}\n")

    if processos:
        print("📋 LISTA DE PROCESSOS:\n")
        for i, proc in enumerate(processos, 1):
            print(f"{i}. Processo: {proc['numero']}")
            if proc.get('tipo'):
                print(f"   Tipo: {proc['tipo']}")
            if proc.get('especificacao'):
                print(f"   Especificação: {proc['especificacao']}")
            if proc.get('interessados'):
                print(f"   Interessados: {proc['interessados']}")
            if proc.get('data_autuacao'):
                print(f"   Data Autuação: {proc['data_autuacao']}")
            if proc.get('unidade'):
                print(f"   Unidade: {proc['unidade']}")
            print()

        # Salvar resultado em JSON
        resultado = {
            "total_processos": len(processos),
            "processos": processos
        }

        arquivo_saida = "/root/integra-nuvem/logs/lista_processos.json"
        with open(arquivo_saida, "w") as f:
            json.dump(resultado, f, ensure_ascii=False, indent=2)

        print(f"{'='*70}")
        print(f"✅ TESTE CONCLUÍDO COM SUCESSO!")
        print(f"📄 Resultado completo salvo em: logs/lista_processos.json")
        print(f"{'='*70}\n")
    else:
        print("⚠️  Nenhum processo encontrado na tela atual")

except Exception as e:
    print(f"\n❌ ERRO: {e}\n")
    import traceback
    traceback.print_exc()

finally:
    if driver:
        print("🔚 Fechando driver...")
        driver.quit()
        print("✓ Driver fechado\n")
