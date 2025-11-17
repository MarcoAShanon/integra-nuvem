"""
Teste rápido - MemoriaCalculoPercapitaFPDF
==========================================
Testa a nova versão com FPDF
"""

import sys
from pathlib import Path

# Path do projeto integra-exante (aplicação consumidora)
projeto_path = Path(__file__).parent.parent / "integra-exante"

# Adicionar path do pacote integra
integra_path = Path(__file__).parent
sys.path.insert(0, str(integra_path))

from integra.sei.MemoriaCalculoPercapitaFPDF import MemoriaCalculoPercapitaFPDF

def teste_fpdf():
    """Teste básico de geração de PDF com FPDF"""
    
    print("\n" + "="*60)
    print("TESTE: MemoriaCalculoPercapitaFPDF")
    print("="*60)
    
    # Caminho do JSON de teste (no integra-exante/documentos/controle)
    json_test = projeto_path / "documentos" / "controle" / "19975.023423_2024-94" / "dados_processo.json"
    
    if not json_test.exists():
        print(f"ERRO: JSON não encontrado: {json_test}")
        print(f"\nVerificando projeto_path: {projeto_path}")
        print(f"Existe? {projeto_path.exists()}")
        return False
    
    print(f"\nJSON de teste: {json_test}")
    
    # Diretório de saída (em saida, não controle)
    dir_saida = projeto_path / "documentos" / "saida" / "19975.023423_2024-94"
    print(f"Saída: {dir_saida}")
    
    try:
        # Criar instância usando factory method
        print("\nCriando instância com from_json()...")
        memoria = MemoriaCalculoPercapitaFPDF.from_json(
            caminho_json=json_test,
            diretorio_saida=dir_saida
        )
        
        # Gerar PDF (processamento já foi feito no __init__)
        print("Gerando PDF com FPDF...")
        resultado = memoria.gerar_memoria_calculo()
        
        print("\n" + "="*60)
        print("SUCESSO!")
        print("="*60)
        print(f"PDF: {resultado['caminho_pdf']}")
        print(f"Total: R$ {resultado['total_calculado']:,.2f}")
        print(f"Período: {resultado['periodo_apurado']}")
        print(f"Registros: {resultado['total_registros']}")
        print("="*60)
        
        return True
        
    except Exception as e:
        print(f"\nERRO: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    sucesso = teste_fpdf()
    sys.exit(0 if sucesso else 1)
