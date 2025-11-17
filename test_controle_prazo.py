#!/usr/bin/env python3
"""
Teste de Controle de Prazos no SEI
Processo: 00000.000001/2024-00
Prazo: 30 dias
"""

import sys
import os
import time
sys.path.insert(0, os.path.dirname(__file__))

from src.core.sei_login import LoginSEI, StatusLogin
from src.core.tela_aviso import TelaAviso
from src.core.sei_processo_detalhes import ProcessoSEI
from src.core.controle_prazos import ControlePrazosSei
from src.drivers.selenium_config import SeleniumConfig
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Configurações
PROCESSO = os.getenv("SEI_PROCESSO_TESTE", "00000.000001/2024-00")
PRAZO_DIAS = "30"

print(f"\n{'='*70}")
print(f"TESTE DE CONTROLE DE PRAZOS NO SEI")
print(f"Processo: {PROCESSO}")
print(f"Prazo: {PRAZO_DIAS} dias")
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

    # 4. Abrir processo
    print(f"4️⃣  Abrindo processo {PROCESSO}...")
    processo_sei = ProcessoSEI(driver)

    if not processo_sei.abrir_processo(PROCESSO):
        raise Exception(f"Não foi possível abrir o processo {PROCESSO}")

    print("   ✓ Processo aberto com sucesso!\n")
    time.sleep(2)

    # 5. Inserir controle de prazo
    print(f"5️⃣  Inserindo controle de prazo de {PRAZO_DIAS} dias...")
    controle_prazo = ControlePrazosSei(driver, PRAZO_DIAS)

    # Validar prazo
    if not controle_prazo.validar_prazo():
        raise Exception("Prazo inválido!")

    print(f"   ℹ️  Operação: {controle_prazo.obter_status_operacao()}")

    # Executar inserção
    if controle_prazo.inserir_prazo():
        print(f"   ✅ Prazo de {PRAZO_DIAS} dias inserido com sucesso!")
    else:
        raise Exception("Falha ao inserir prazo")

    print(f"\n{'='*70}")
    print("✅ TESTE CONCLUÍDO COM SUCESSO!")
    print(f"✓ Prazo de {PRAZO_DIAS} dias definido no processo {PROCESSO}")
    print(f"{'='*70}\n")

    # Aguardar alguns segundos para visualizar
    print("⏳ Aguardando 5 segundos antes de fechar...")
    time.sleep(5)

except Exception as e:
    print(f"\n❌ ERRO: {e}\n")
    import traceback
    traceback.print_exc()

finally:
    if driver:
        driver.quit()
        print("\n🔚 Driver fechado.")
