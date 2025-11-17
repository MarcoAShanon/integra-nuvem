#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Script para debugar paginação do SEI
"""

import sys
sys.path.insert(0, '/root/integra-nuvem')

from integra_nuvem.sei import criar_driver_headless

# Obter sessão ativa
sessao_id = "sei_20251116_181310_1"

# Importar do app
import importlib.util
spec = importlib.util.spec_from_file_location("app", "/root/integra-nuvem/web/app.py")
app_module = importlib.util.module_from_spec(spec)

# Simular import para acessar sessoes_ativas
import sys
import os
sys.path.insert(0, '/root/integra-nuvem/web')

from app import sessoes_ativas

if sessao_id in sessoes_ativas:
    driver = sessoes_ativas[sessao_id]['driver']

    print("\n" + "="*70)
    print("🔍 INSPECIONANDO HTML DA PAGINAÇÃO DO SEI")
    print("="*70)

    # Procurar todos os elementos com "proxima", "próxima", "next", etc
    print("\n1. Procurando links com 'proxima' ou 'próxima':")
    try:
        links = driver.find_elements("xpath", "//a[contains(translate(@id, 'ABCDEFGHIJKLMNOPQRSTUVWXYZÀÁÂÃÉÊÍÓÔÕÚÇ', 'abcdefghijklmnopqrstuvwxyzaaaaeeiooouuc'), 'proxima')]")
        for link in links:
            print(f"   - ID: {link.get_attribute('id')}")
            print(f"     Texto: {link.text}")
            print(f"     onClick: {link.get_attribute('onclick')}")
            print()
    except Exception as e:
        print(f"   Erro: {e}")

    print("\n2. Procurando imgs dentro de links de navegação:")
    try:
        imgs = driver.find_elements("xpath", "//a[contains(@id, 'Infra') or contains(@id, 'infra')]//img")
        for img in imgs[:10]:  # Primeiros 10
            parent = img.find_element("xpath", "..")
            print(f"   - Parent ID: {parent.get_attribute('id')}")
            print(f"     IMG src: {img.get_attribute('src')}")
            print(f"     IMG title: {img.get_attribute('title')}")
            print()
    except Exception as e:
        print(f"   Erro: {e}")

    print("\n3. Procurando por 'Próxima' no HTML:")
    try:
        elementos = driver.find_elements("xpath", "//*[contains(text(), 'Próxima') or contains(text(), 'próxima') or contains(text(), 'Next')]")
        for elem in elementos[:5]:
            print(f"   - Tag: {elem.tag_name}")
            print(f"     ID: {elem.get_attribute('id')}")
            print(f"     Texto: {elem.text}")
            print()
    except Exception as e:
        print(f"   Erro: {e}")

    print("\n4. HTML completo da área de paginação:")
    try:
        # Tentar encontrar div ou área de paginação
        paginacao = driver.find_element("xpath", "//div[contains(@class, 'infraPaginacao') or contains(@id, 'Paginacao')]")
        print(f"   {paginacao.get_attribute('outerHTML')[:500]}")
    except:
        try:
            # Alternativa: procurar por divInfraPaginacao
            paginacao = driver.find_element("xpath", "//*[@id='divInfraPaginacao' or @id='divInfraPaginacaoSuperior']")
            print(f"   {paginacao.get_attribute('outerHTML')[:500]}")
        except Exception as e:
            print(f"   Não encontrado: {e}")

    print("\n" + "="*70)
    print("✅ INSPEÇÃO COMPLETA")
    print("="*70)
else:
    print(f"❌ Sessão {sessao_id} não encontrada em sessoes_ativas")
    print(f"Sessões disponíveis: {list(sessoes_ativas.keys())}")
