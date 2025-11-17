# -*- coding: utf-8 -*-
"""
Teste Focado - Salvamento de PDF do eSIAPE
===========================================
Testa APENAS o fluxo de impressao e salvamento do PDF
"""

import time
import re
from pathlib import Path
from pywinauto.application import Application


def testar_salvamento_pdf_manual():
    """
    Script para testar manualmente o salvamento do PDF.
    
    INSTRUCOES:
    1. Acesse o eSIAPE manualmente
    2. Va ate a tela de dados do pensionista (CDCOPSBENE)
    3. Clique no botao IMPRIMIR
    4. Execute este script IMEDIATAMENTE apos o clique
    """
    
    print("=" * 80)
    print("TESTE DE SALVAMENTO DE PDF - eSIAPE")
    print("=" * 80)
    print()
    print("AGUARDE... Tentando conectar a janela do PDF...")
    print()
    
    time.sleep(2)
    
    try:
        # Tentar conectar a janela
        print("[1/6] Buscando janela do popup...")
        titulo_pattern = re.compile(r".*popup.*", re.IGNORECASE)
        
        app = Application(backend="uia").connect(title_re=titulo_pattern, timeout=10)
        janela = app.window(title_re=titulo_pattern)
        
        print("[OK] Janela encontrada!")
        print("      Titulo: {}".format(janela.window_text()))
        print()
        
        # Focar janela
        print("[2/6] Focando janela...")
        janela.set_focus()
        time.sleep(0.5)
        print("[OK]")
        print()
        
        # Navegar com TABs
        print("[3/6] Navegando com TABs...")
        for i in range(9):
            print("      TAB {}...".format(i + 1))
            janela.type_keys("{TAB}")
            time.sleep(0.15)
        print("[OK]")
        print()
        
        # Pressionar ENTER
        print("[4/6] Pressionando ENTER para baixar...")
        janela.type_keys("{ENTER}")
        time.sleep(3)
        print("[OK]")
        print()
        
        # Verificar download
        print("[5/6] Verificando download...")
        pasta_temp = Path.cwd() / "documentos" / "temp"
        pasta_temp.mkdir(parents=True, exist_ok=True)
        
        timeout = 15
        inicio = time.time()
        arquivo_pdf = None
        
        while (time.time() - inicio) < timeout:
            # Procurar PDF
            arquivos = list(pasta_temp.glob("*.pdf"))
            if arquivos:
                arquivos.sort(key=lambda x: x.stat().st_mtime, reverse=True)
                arquivo_pdf = arquivos[0]
                print("[OK] PDF encontrado: {}".format(arquivo_pdf.name))
                break
            time.sleep(0.5)
        
        if not arquivo_pdf:
            print("[ERRO] PDF nao foi baixado!")
            return False
        print()
        
        # Fechar janela
        print("[6/6] Fechando janela...")
        try:
            janela.close()
            print("[OK]")
        except:
            print("[AVISO] Janela ja foi fechada")
        print()
        
        print("=" * 80)
        print("SUCESSO! PDF salvo em:")
        print("  {}".format(arquivo_pdf))
        print("=" * 80)
        
        return True
        
    except Exception as e:
        print()
        print("[ERRO] Falha: {}".format(str(e)))
        print()
        print("DIAGNOSTICO:")
        print("  1. A janela popup esta aberta?")
        print("  2. O titulo contem 'popup'?")
        print("  3. Tente executar novamente logo apos clicar em IMPRIMIR")
        print()
        return False


if __name__ == "__main__":
    print()
    print("IMPORTANTE: Este script deve ser executado APOS clicar em IMPRIMIR no eSIAPE")
    print()
    input("Pressione ENTER quando estiver pronto...")
    print()
    
    sucesso = testar_salvamento_pdf_manual()
    
    print()
