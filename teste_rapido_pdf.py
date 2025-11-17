# -*- coding: utf-8 -*-
"""
Teste simples - MemoriaCalculoPercapita - Valida correções v3.2
"""

from pathlib import Path
from datetime import datetime

def callback_log(mensagem, nivel):
    print("[{0}] {1}".format(nivel.upper(), mensagem))

def main():
    print("\n" + "="*70)
    print("TESTE RÁPIDO: MemoriaCalculoPercapita v3.2")
    print("="*70 + "\n")
    
    # Criar dados sintéticos para teste
    dados_teste = {
        'fichas': [
            {
                'periodo': '2024 - 2º Semestre',
                'tipo_ficha': 'APOSENTADO',
                'totais': {
                    'bruto': {
                        'julho': 1000.0,
                        'agosto': 1000.0,
                        'setembro': 1000.0,
                        'outubro': 1000.0,
                        'novembro': 1000.0,
                        'dezembro': 1000.0
                    }
                },
                'rubricas': []
            }
        ]
    }
    
    # Configuração
    base_dir = Path.cwd()
    tabela_path = base_dir / "documentos" / "tabelas" / "tabela_unificada.csv"
    saida_dir = base_dir / "documentos" / "saida" / "teste"
    saida_dir.mkdir(parents=True, exist_ok=True)
    
    if not tabela_path.exists():
        print("ERRO: Tabela unificada não encontrada: {0}".format(tabela_path))
        print("Execute o teste real após configurar o ambiente.\n")
        return
    
    try:
        from integra.sei.MemoriaCalculoPercapita import MemoriaCalculoPercapita
        
        print("Criando gerador com dados sintéticos...")
        gerador = MemoriaCalculoPercapita(
            dados_entrada=dados_teste,
            numero_processo_sei="99999.999999/2024-99",
            data_nascimento="01/01/1960",
            data_inicio_pagamento="01/07/2024",
            data_final_pagamento="31/12/2024",
            caminho_tabela_unificada=str(tabela_path),
            diretorio_saida=str(saida_dir),
            nome_beneficiario="TESTE AUTOMATIZADO",
            siape="9999999",
            situacao_funcional="Aposentado",
            orgao="99999",
            upag="999999",
            caminho_brasao=None,  # Sem brasão para teste rápido
            callback_log=callback_log
        )
        
        print("\nGerando PDF...")
        resultado = gerador.gerar_memoria_calculo()
        
        print("\n" + "="*70)
        print("✅ SUCESSO!")
        print("="*70)
        print("\nPDF: {0}".format(resultado['caminho_pdf']))
        print("Total: R$ {0:,.2f}".format(resultado['total_calculado']))
        print("Período: {0}".format(resultado['periodo_apurado']))
        print("Registros: {0}".format(resultado['total_registros']))
        
        pdf_path = Path(resultado['caminho_pdf'])
        if pdf_path.exists():
            tamanho_kb = pdf_path.stat().st_size / 1024
            print("\nTamanho: {0:.2f} KB".format(tamanho_kb))
            print("\n🎉 PDF criado! Código funcionando corretamente.\n")
        
    except Exception as e:
        print("\n" + "="*70)
        print("❌ ERRO")
        print("="*70)
        print("\n{0}\n".format(str(e)))
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
