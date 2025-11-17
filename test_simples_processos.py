#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Teste SIMPLES - Apenas Login + Listar Processos
"""

import sys
sys.path.insert(0, '/root/integra-nuvem')

from integra_nuvem.browser import criar_driver_headless
from integra_nuvem.sei.login import fazer_login_sei, StatusLogin
from integra_nuvem.sei import listar_processos
from integra_nuvem.utils import CredencialManager

print("="*70)
print("TESTE SIMPLES - Login + Listar Processos")
print("="*70)

# 1. Credenciais
print("\n1. Carregando credenciais...")
cred_manager = CredencialManager()
creds = cred_manager.load_credentials()
print(f"✅ Usuario: {creds['usuario']}")

# 2. Driver
print("\n2. Criando driver...")
driver = criar_driver_headless()
print("✅ Driver criado")

# 3. Login
print("\n3. Fazendo login...")
status = fazer_login_sei(driver, creds['usuario'], creds['senha'], creds.get('orgao', 'MGI'))

if status != StatusLogin.SUCESSO:
    print(f"❌ Login falhou: {status}")
    driver.quit()
    sys.exit(1)

print("✅ Login OK")
print(f"   URL: {driver.current_url}")

# 4. Listar processos
print("\n4. Listando processos...")
print("="*70)

processos = listar_processos(driver)

print("="*70)
print(f"\n✅ RESULTADO: {len(processos)} processos encontrados\n")

if processos:
    print("Primeiros 5 processos:")
    for i, p in enumerate(processos[:5], 1):
        print(f"  {i}. {p.get('numero', 'N/A')} - {p.get('tipo', 'N/A')[:50]}")
else:
    print("❌ NENHUM PROCESSO ENCONTRADO!")
    print("\nTirando screenshot para debug...")
    driver.save_screenshot("/root/integra-nuvem/test_simples_erro.png")
    print("Screenshot salvo: test_simples_erro.png")

# 5. Finalizar
driver.quit()
print("\n" + "="*70)
print("Teste concluído!")
print("="*70)
