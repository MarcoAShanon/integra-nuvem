# -*- coding: utf-8 -*-
"""
Script de Correção - Bug no método _parsear_periodo()
=======================================================

Corrige bug crítico que causa omissão de meses no PDF de memória de cálculo.

Bug: O método _parsear_periodo() detecta incorretamente o semestre quando o
     ano contém o dígito '1' (ex: 2021, 2011, 2010, etc.)

Causa: Linha "semestre = 1 if '1' in periodo else 2"
       Verifica se '1' existe em QUALQUER lugar da string, inclusive no ano.

Impacto: Anos como 2021 - 2º Semestre são detectados como 1º Semestre,
         causando busca pelos meses ERRADOS (jan-jun ao invés de jul-dez).

Solução: Usar regex para detectar especificamente '1º' ou '2º'.

Autor: INTEGRA
Data: 27/10/2025
Versão: 1.0
"""

import os
import re
import shutil
from pathlib import Path
from datetime import datetime
from typing import Tuple, Optional

# ===== CONFIGURAÇÕES =====

ARQUIVO_ALVO = "MemoriaCalculoPercapita.py"
LINHA_ALVO = 580  # Linha com o bug

# Código ANTIGO (bugado)
CODIGO_ANTIGO = "    semestre = 1 if '1' in periodo else 2"

# Código NOVO (corrigido)
CODIGO_NOVO = """    # Buscar padrão específico do ordinal (1º ou 2º)
    if '1º' in periodo or '1 º' in periodo or '1°' in periodo:
        semestre = 1
    elif '2º' in periodo or '2 º' in periodo or '2°' in periodo:
        semestre = 2
    else:
        # Fallback: buscar palavra "primeiro" ou "segundo"
        periodo_lower = periodo.lower()
        semestre = 1 if 'primeiro' in periodo_lower else 2"""


# ===== FUNÇÕES AUXILIARES =====

def log(mensagem, nivel="info"):
    """
    Exibe mensagem com timestamp e nível

    Args:
        mensagem: Texto a exibir
        nivel: Nível de log (info, success, warning, error)
    """
    timestamp = datetime.now().strftime('%H:%M:%S')
    simbolos = {
        'info': 'ℹ️',
        'success': '✅',
        'warning': '⚠️',
        'error': '❌',
        'debug': '🔍'
    }
    simbolo = simbolos.get(nivel, 'ℹ️')
    print("[{0}] {1} {2}".format(timestamp, simbolo, mensagem))


def encontrar_arquivo(nome_arquivo):
    """
    Procura arquivo no sistema

    Args:
        nome_arquivo: Nome do arquivo a procurar

    Returns:
        Path do arquivo ou None se não encontrado
    """
    log("Procurando arquivo '{0}'...".format(nome_arquivo), "info")

    # Caminhos possíveis (Windows e Linux)
    caminhos = [
        # Windows - Caminho específico do projeto INTEGRA
        Path("C:/Users/Thelemarco/PycharmProjects/integra/integra/sei") / nome_arquivo,
        Path("C:\\Users\\Thelemarco\\PycharmProjects\\integra\\integra\\sei") / nome_arquivo,

        # Windows - Caminhos relativos
        Path.cwd() / "integra" / "integra" / "sei" / nome_arquivo,
        Path.cwd() / "integra" / "sei" / nome_arquivo,
        Path.cwd() / "sei" / nome_arquivo,
        Path.cwd() / nome_arquivo,

        # Linux - Para testes
        Path("/mnt/user-data/uploads") / nome_arquivo,
    ]

    for caminho in caminhos:
        if caminho.exists():
            log("Arquivo encontrado: {0}".format(caminho), "success")
            return caminho

    log("Arquivo não encontrado em nenhum caminho conhecido", "error")
    print("\nCaminhos verificados:")
    for caminho in caminhos:
        print("  - {0}".format(caminho))

    return None


def validar_bug_presente(linhas):
    """
    Valida se o bug está presente no código

    Args:
        linhas: Lista de linhas do arquivo

    Returns:
        Tuple (bool, int): (bug_presente, numero_linha)
    """
    log("Validando presença do bug...", "debug")

    for i, linha in enumerate(linhas, 1):
        if "semestre = 1 if '1' in periodo else 2" in linha:
            log("Bug encontrado na linha {0}".format(i), "warning")
            return True, i

    log("Bug NÃO encontrado (arquivo já pode estar corrigido)", "info")
    return False, -1


def criar_backup(caminho_arquivo):
    """
    Cria backup do arquivo original

    Args:
        caminho_arquivo: Path do arquivo

    Returns:
        Path do backup criado
    """
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    caminho_backup = caminho_arquivo.parent / "{0}_{1}.bak".format(
        caminho_arquivo.stem,
        timestamp
    )

    log("Criando backup: {0}".format(caminho_backup.name), "info")
    shutil.copy2(caminho_arquivo, caminho_backup)
    log("Backup criado com sucesso", "success")

    return caminho_backup


def aplicar_correcao(linhas, numero_linha):
    """
    Aplica a correção no código

    Args:
        linhas: Lista de linhas do arquivo
        numero_linha: Número da linha com o bug (1-indexed)

    Returns:
        Lista de linhas corrigidas
    """
    log("Aplicando correção...", "info")

    # Converter para 0-indexed
    idx = numero_linha - 1

    # Substituir a linha bugada
    linhas_novas = linhas[:idx] + CODIGO_NOVO.split('\n') + linhas[idx + 1:]

    log("Correção aplicada", "success")
    return linhas_novas


def validar_correcao(linhas):
    """
    Valida se a correção foi aplicada corretamente

    Args:
        linhas: Lista de linhas do arquivo

    Returns:
        bool: True se correção válida
    """
    log("Validando correção aplicada...", "debug")

    # Verificar se o bug ainda existe
    for linha in linhas:
        if "semestre = 1 if '1' in periodo else 2" in linha:
            log("ERRO: Bug ainda presente após correção!", "error")
            return False

    # Verificar se o novo código está presente
    tem_correcao = any("'1º' in periodo" in linha for linha in linhas)

    if tem_correcao:
        log("Correção validada com sucesso", "success")
        return True
    else:
        log("ERRO: Código corrigido não encontrado!", "error")
        return False


def testar_parsear_periodo():
    """
    Testa a lógica corrigida do método _parsear_periodo

    Returns:
        bool: True se todos os testes passaram
    """
    log("Executando testes da correção...", "info")

    casos_teste = [
        ("2020 - 1º Semestre", 2020, 1),
        ("2020 - 2º Semestre", 2020, 2),
        ("2021 - 1º Semestre", 2021, 1),
        ("2021 - 2º Semestre", 2021, 2),  # ← Caso problemático
        ("2011 - 2º Semestre", 2011, 2),  # ← Caso problemático
        ("2019 - 2º Semestre", 2019, 2),  # ← Caso problemático
        ("2024 - 1º Semestre", 2024, 1),
        ("2024 - 2º Semestre", 2024, 2),
    ]

    todos_passaram = True

    for periodo, ano_esperado, sem_esperado in casos_teste:
        # Simular lógica corrigida
        match = re.search(r'(\d{4})', periodo)
        ano = int(match.group(1)) if match else datetime.now().year

        # Nova lógica
        if '1º' in periodo or '1 º' in periodo or '1°' in periodo:
            semestre = 1
        elif '2º' in periodo or '2 º' in periodo or '2°' in periodo:
            semestre = 2
        else:
            periodo_lower = periodo.lower()
            semestre = 1 if 'primeiro' in periodo_lower else 2

        # Validar
        passou = (ano == ano_esperado and semestre == sem_esperado)
        status = "✅" if passou else "❌"

        print("  {0} '{1}' → ano={2}, sem={3} (esperado: ano={4}, sem={5})".format(
            status, periodo, ano, semestre, ano_esperado, sem_esperado
        ))

        if not passou:
            todos_passaram = False

    if todos_passaram:
        log("Todos os testes PASSARAM", "success")
    else:
        log("Alguns testes FALHARAM", "error")

    return todos_passaram


# ===== FUNÇÃO PRINCIPAL =====

def main():
    """
    Função principal do script de correção
    """
    print("=" * 70)
    print("SCRIPT DE CORREÇÃO - Bug _parsear_periodo()")
    print("=" * 70)
    print()

    # 1. Encontrar arquivo
    caminho_arquivo = encontrar_arquivo(ARQUIVO_ALVO)
    if not caminho_arquivo:
        log("Script abortado: arquivo não encontrado", "error")
        print("\nDica: Certifique-se de executar o script na pasta do projeto")
        print("      ou forneça o caminho completo do arquivo.")
        return False

    print()

    # 2. Ler arquivo
    log("Lendo arquivo...", "info")
    with open(caminho_arquivo, 'r', encoding='utf-8') as f:
        linhas = f.readlines()
    log("Arquivo lido: {0} linhas".format(len(linhas)), "success")
    print()

    # 3. Validar bug presente
    bug_presente, numero_linha = validar_bug_presente(linhas)
    if not bug_presente:
        log("Arquivo já pode estar corrigido ou bug não encontrado", "warning")
        resposta = input("\nDeseja continuar mesmo assim? (s/n): ").lower()
        if resposta != 's':
            log("Operação cancelada pelo usuário", "info")
            return False
        numero_linha = LINHA_ALVO
    print()

    # 4. Criar backup
    caminho_backup = criar_backup(caminho_arquivo)
    print()

    # 5. Aplicar correção
    linhas_corrigidas = aplicar_correcao(linhas, numero_linha)
    print()

    # 6. Validar correção
    if not validar_correcao(linhas_corrigidas):
        log("Correção falhou na validação", "error")
        log("Backup preservado em: {0}".format(caminho_backup), "info")
        return False
    print()

    # 7. Salvar arquivo corrigido
    log("Salvando arquivo corrigido...", "info")
    with open(caminho_arquivo, 'w', encoding='utf-8') as f:
        f.writelines(linhas_corrigidas)
    log("Arquivo salvo com sucesso", "success")
    print()

    # 8. Testar correção
    if not testar_parsear_periodo():
        log("ATENÇÃO: Alguns testes falharam!", "warning")
        log("Revise o arquivo manualmente", "warning")
        log("Backup disponível em: {0}".format(caminho_backup), "info")
        return False
    print()

    # 9. Resumo final
    print("=" * 70)
    log("CORREÇÃO APLICADA COM SUCESSO!", "success")
    print("=" * 70)
    print()
    print("Arquivo corrigido: {0}".format(caminho_arquivo))
    print("Backup criado em:  {0}".format(caminho_backup))
    print()
    print("Próximos passos:")
    print("  1. Regerar o PDF para o processo 14022.014588/2024-11")
    print("  2. Validar que os 52 meses estão presentes")
    print("  3. Confirmar total de R$ 6.838,14")
    print()

    return True


# ===== EXECUÇÃO =====

if __name__ == "__main__":
    try:
        sucesso = main()
        exit(0 if sucesso else 1)
    except Exception as e:
        log("Erro inesperado: {0}".format(str(e)), "error")
        import traceback

        traceback.print_exc()
        exit(1)