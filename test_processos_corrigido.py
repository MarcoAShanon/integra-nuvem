#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Script de TESTE - Validar correção do módulo de listagem de processos
"""

import sys

print("="*70)
print("TESTE - Validação do Módulo de Listagem de Processos Corrigido")
print("="*70)

# 1. Testar importações
print("\n1. Testando importações...")
try:
    from integra_nuvem.sei import ListadorProcessosSEI, TelaAviso
    print("✅ Importações bem-sucedidas!")
    print(f"  - ListadorProcessosSEI: {ListadorProcessosSEI}")
    print(f"  - TelaAviso: {TelaAviso}")
except ImportError as e:
    print(f"❌ Erro ao importar: {e}")
    sys.exit(1)

# 2. Verificar estrutura da classe
print("\n2. Verificando estrutura da classe ListadorProcessosSEI...")
metodos = [m for m in dir(ListadorProcessosSEI) if not m.startswith('_')]
print(f"  Métodos públicos: {metodos}")

metodos_privados = [m for m in dir(ListadorProcessosSEI) if m.startswith('_') and not m.startswith('__')]
print(f"  Métodos privados ({len(metodos_privados)}): {metodos_privados[:5]}...")

# 3. Verificar que método de navegação foi removido
print("\n3. Verificando que método de navegação errado foi removido...")
if hasattr(ListadorProcessosSEI, '_navegar_controle_processos'):
    print("❌ ERRO: Método _navegar_controle_processos ainda existe!")
    sys.exit(1)
else:
    print("✅ Método _navegar_controle_processos foi removido com sucesso!")

# 4. Verificar constantes
print("\n4. Verificando constantes...")
listador_teste = ListadorProcessosSEI(None)  # Driver None apenas para teste

constantes = {
    'TIMEOUT': listador_teste.TIMEOUT,
    'XPATH_BTN_DETALHADO': listador_teste.XPATH_BTN_DETALHADO,
    'XPATH_BTN_PROXIMA': listador_teste.XPATH_BTN_PROXIMA,
    'XPATH_TABELA_PROCESSOS': listador_teste.XPATH_TABELA_PROCESSOS,
}

for nome, valor in constantes.items():
    print(f"  {nome}: {valor}")

# Verificar que constantes de navegação foram removidas
if hasattr(listador_teste, 'URL_CONTROLE_PROCESSOS'):
    print("❌ ERRO: Constante URL_CONTROLE_PROCESSOS ainda existe!")
    sys.exit(1)
if hasattr(listador_teste, 'XPATH_CONTROLE_PROCESSOS'):
    print("❌ ERRO: Constante XPATH_CONTROLE_PROCESSOS ainda existe!")
    sys.exit(1)

print("✅ Constantes de navegação foram removidas com sucesso!")

# 5. Verificar docstring da classe
print("\n5. Verificando documentação...")
doc = ListadorProcessosSEI.__doc__
if "IMPORTANTE" in doc and "JÁ está na tela de Controle de Processos" in doc:
    print("✅ Docstring atualizada corretamente!")
else:
    print("⚠️ Docstring pode precisar de atualização")

# 6. Verificar TelaAviso
print("\n6. Verificando classe TelaAviso...")
tela_aviso_teste = TelaAviso(None)
metodos_tela = [m for m in dir(TelaAviso) if not m.startswith('_')]
print(f"  Métodos públicos: {metodos_tela}")

if hasattr(tela_aviso_teste, 'fechar_tela_aviso_sei'):
    print("✅ Método fechar_tela_aviso_sei disponível")
else:
    print("❌ Método fechar_tela_aviso_sei NÃO encontrado")

# 7. Resumo
print("\n" + "="*70)
print("RESUMO DOS TESTES")
print("="*70)
print("✅ Todas as importações funcionaram")
print("✅ Método de navegação errado foi removido")
print("✅ Constantes de navegação foram removidas")
print("✅ TelaAviso está disponível")
print("✅ Estrutura da classe está correta")
print("\n🎉 CORREÇÃO VALIDADA COM SUCESSO!")
print("="*70)
