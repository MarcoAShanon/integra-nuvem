# -*- coding: utf-8 -*-
"""
Teste Alternativo - Salvamento PDF via Ctrl+S
==============================================
Usa Ctrl+S para salvar o PDF ao inves de navegar com TABs
"""

import time
import pyautogui
from pathlib import Path


def salvar_pdf_ctrl_s():
    """
    Metodo alternativo: Usa Ctrl+S para salvar PDF
    
    INSTRUCOES:
    1. Acesse o eSIAPE e clique em IMPRIMIR
    2. Aguarde a janela do PDF abrir
    3. Execute este script
    """
    
    print("=" * 80)
    print("SALVAMENTO PDF - METODO CTRL+S")
    print("=" * 80)
    print()
    
    # Preparar pasta destino
    pasta_destino = Path.cwd() / "documentos" / "temp"
    pasta_destino.mkdir(parents=True, exist_ok=True)
    
    arquivo_destino = pasta_destino / "dados_pensionista.pdf"
    
    print("[1/5] Aguardando 2 segundos...")
    time.sleep(2)
    print("[OK]")
    print()
    
    # Pressionar Ctrl+S
    print("[2/5] Pressionando Ctrl+S...")
    pyautogui.hotkey('ctrl', 's')
    time.sleep(1)
    print("[OK]")
    print()
    
    # Digitar nome do arquivo
    print("[3/5] Digitando caminho do arquivo...")
    pyautogui.write(str(arquivo_destino), interval=0.05)
    time.sleep(0.5)
    print("[OK]")
    print()
    
    # Pressionar ENTER para confirmar
    print("[4/5] Confirmando salvamento (ENTER)...")
    pyautogui.press('enter')
    time.sleep(2)
    print("[OK]")
    print()
    
    # Verificar arquivo
    print("[5/5] Verificando arquivo salvo...")
    if arquivo_destino.exists():
        tamanho = arquivo_destino.stat().st_size
        print("[OK] Arquivo salvo!")
        print("      Caminho: {}".format(arquivo_destino))
        print("      Tamanho: {} bytes".format(tamanho))
        print()
        print("=" * 80)
        print("SUCESSO!")
        print("=" * 80)
        return True
    else:
        print("[ERRO] Arquivo nao foi salvo!")
        return False


if __name__ == "__main__":
    print()
    print("IMPORTANTE:")
    print("  1. Abra o eSIAPE e clique em IMPRIMIR")
    print("  2. Aguarde a janela do PDF abrir")
    print("  3. Deixe o foco na janela do PDF")
    print()
    input("Pressione ENTER quando estiver pronto...")
    print()
    
    sucesso = salvar_pdf_ctrl_s()
    
    print()
