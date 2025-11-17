# -*- coding: utf-8 -*-
"""
Teste Simplificado - ImpressaoPdfPensionista
=============================================
Testa APENAS a impressao do PDF usando a classe nova
que segue o padrao que FUNCIONA
"""

import sys
from pathlib import Path

# Adicionar integra ao path
integra_path = Path(__file__).parent
sys.path.insert(0, str(integra_path))

from integra.esiape.ImpressaoPdfPensionista import ImpressaoPdfPensionista


def teste_manual():
    """
    Teste manual da classe ImpressaoPdfPensionista
    
    IMPORTANTE:
    1. Acesse o eSIAPE manualmente
    2. Va ate CDCOPSBENE
    3. Preencha a matricula
    4. Clique em CONSULTAR
    5. Clique em IMPRIMIR
    6. Execute este script IMEDIATAMENTE
    """
    
    print("=" * 80)
    print("TESTE - ImpressaoPdfPensionista")
    print("=" * 80)
    print()
    print("IMPORTANTE:")
    print("  Este teste usa APENAS pywinauto (sem Selenium)")
    print("  Voce deve ter clicado em IMPRIMIR no eSIAPE")
    print()
    input("Pressione ENTER quando a janela do PDF estiver aberta...")
    print()
    
    # Criar instancia (sem driver pois nao vamos usar)
    impressora = ImpressaoPdfPensionista(
        driver=None,  # Nao precisa para este teste
        matricula="1234567",
        numero_processo="14022.014588/2024-11",
        callback_log=None
    )
    
    # Tentar gerar PDF
    caminho_pdf = impressora.gerar_pdf()
    
    print()
    if caminho_pdf:
        print("=" * 80)
        print("TESTE BEM-SUCEDIDO!")
        print("=" * 80)
        print()
        print("PDF salvo em:")
        print("  {}".format(caminho_pdf))
        print()
        return True
    else:
        print("=" * 80)
        print("TESTE FALHOU!")
        print("=" * 80)
        print()
        print("DIAGNOSTICO:")
        print("  1. A janela popup estava aberta?")
        print("  2. Voce executou logo apos clicar IMPRIMIR?")
        print("  3. Verifique os logs acima para detalhes")
        print()
        return False


if __name__ == "__main__":
    sucesso = teste_manual()
    sys.exit(0 if sucesso else 1)
