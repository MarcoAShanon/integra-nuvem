# -*- coding: utf-8 -*-
"""
Teste de Integracao - DadosPessoaisPensionista em lancamento_modulo.py
========================================================================
Valida o fluxo completo de integracao
"""

import sys
from pathlib import Path


def validar_integracao():
    """Valida a integracao no lancamento_modulo.py"""
    
    print("=" * 80)
    print("VALIDACAO DE INTEGRACAO - DadosPessoaisPensionista")
    print("=" * 80)
    print()
    
    # Caminho do arquivo
    arquivo = Path(r"C:\Users\Thelemarco\PycharmProjects\integra-exante\automacao\lancamento_modulo.py")
    
    if not arquivo.exists():
        print("[ERRO] Arquivo nao encontrado!")
        return False
    
    # Ler conteudo
    conteudo = arquivo.read_text(encoding='utf-8')
    
    # Validacoes
    validacoes = {
        "Import correto": "from integra.esiape import (" in conteudo and "DadosPessoaisPensionista" in conteudo,
        "Instanciacao correta": "extrator = DadosPessoaisPensionista(" in conteudo,
        "Parametro driver": "driver=self.driver," in conteudo,
        "Parametro matricula": "matricula=matricula_siape," in conteudo,
        "Parametro numero_processo": "numero_processo=numero," in conteudo,
        "Parametro callback_log": "callback_log=self.log" in conteudo,
        "Chamada extrair_dados": "dados_esiape = extrator.extrair_dados_pessoais()" in conteudo,
        "Obter PDF": "caminho_pdf = extrator.obter_caminho_pdf_gerado()" in conteudo,
        "Atualizar JSON": "gerenciador_dados.atualizar_esiape(dados_dict_esiape)" in conteudo,
    }
    
    print("Verificando integracao:\n")
    
    todos_ok = True
    for descricao, resultado in validacoes.items():
        status = "[OK]" if resultado else "[ERRO]"
        print("  {} - {}".format(status, descricao))
        if not resultado:
            todos_ok = False
    
    print()
    print("=" * 80)
    
    if todos_ok:
        print("[OK] Integracao validada com sucesso!")
        print()
        print("Fluxo de integracao:")
        print("  1. Import: DadosPessoaisPensionista")
        print("  2. Instanciar com (driver, matricula, numero_processo, callback_log)")
        print("  3. Extrair dados: extrair_dados_pessoais()")
        print("  4. Obter PDF: obter_caminho_pdf_gerado()")
        print("  5. Atualizar JSON com dados e caminho do PDF")
    else:
        print("[ERRO] Problemas encontrados na integracao!")
    
    print("=" * 80)
    
    return todos_ok


if __name__ == "__main__":
    sucesso = validar_integracao()
    sys.exit(0 if sucesso else 1)
