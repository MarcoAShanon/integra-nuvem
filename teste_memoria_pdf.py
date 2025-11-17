# -*- coding: utf-8 -*-
"""
Script de teste para MemoriaCalculoPercapita - v3.2
Testa geração de PDF com correções de Stack Overflow
"""

from pathlib import Path
from integra.sei.MemoriaCalculoPercapita import MemoriaCalculoPercapita

def callback_log(mensagem, nivel):
    """Callback simples para logs"""
    print("[{0}] {1}".format(nivel.upper(), mensagem))

def main():
    print("\n" + "="*70)
    print("TESTE: MemoriaCalculoPercapita v3.2 - Correção Stack Overflow")
    print("="*70 + "\n")
    
    # Configuração
    base_dir = Path.cwd()
    dados_dir = base_dir / "documentos" / "controle"
    tabela_path = base_dir / "documentos" / "tabelas" / "tabela_unificada.csv"
    saida_dir = base_dir / "documentos" / "saida"
    brasao_path = base_dir / "recursos" / "img" / "brasao.png"
    
    # Dados de teste fictícios (Pensionista)
    json_teste = dados_dir / "00000.000002_2024-00_dados_unificados.json"
    
    if not json_teste.exists():
        print("ERRO: Arquivo de teste não encontrado: {0}".format(json_teste))
        return
    
    if not tabela_path.exists():
        print("ERRO: Tabela unificada não encontrada: {0}".format(tabela_path))
        return
    
    print("✅ Arquivos encontrados")
    print("   JSON: {0}".format(json_teste.name))
    print("   Tabela: {0}".format(tabela_path.name))
    print("   Saída: {0}\n".format(saida_dir))
    
    try:
        # Criar gerador
        print("Iniciando geração...")
        gerador = MemoriaCalculoPercapita(
            dados_entrada=str(json_teste),
            numero_processo_sei="00000.000002/2024-00",
            data_nascimento="01JAN1950",
            data_inicio_pagamento="27/05/2024",
            data_final_pagamento="31/12/2024",
            caminho_tabela_unificada=str(tabela_path),
            diretorio_saida=str(saida_dir),
            nome_beneficiario="FULANA DE TAL EXEMPLO FICTICIO",
            siape="01234567",
            situacao_funcional="Pensionista",
            orgao="20101",
            upag="987654",
            caminho_brasao=str(brasao_path) if brasao_path.exists() else None,
            callback_log=callback_log
        )
        
        print("\n" + "-"*70)
        print("GERANDO PDF...")
        print("-"*70 + "\n")
        
        # Gerar PDF
        resultado = gerador.gerar_memoria_calculo()
        
        print("\n" + "="*70)
        print("✅ SUCESSO!")
        print("="*70)
        print("\nPDF gerado: {0}".format(resultado['caminho_pdf']))
        print("Total calculado: R$ {0:,.2f}".format(resultado['total_calculado']))
        print("Período: {0}".format(resultado['periodo_apurado']))
        print("Registros: {0}".format(resultado['total_registros']))
        
        # Verificar arquivo
        pdf_path = Path(resultado['caminho_pdf'])
        if pdf_path.exists():
            tamanho_kb = pdf_path.stat().st_size / 1024
            print("\nArquivo: {0:.2f} KB".format(tamanho_kb))
            print("\n🎉 PDF criado com sucesso! Verifique o cabeçalho e brasão.\n")
        else:
            print("\n⚠️ AVISO: PDF não encontrado no caminho esperado\n")
        
    except Exception as e:
        print("\n" + "="*70)
        print("❌ ERRO")
        print("="*70)
        print("\n{0}\n".format(str(e)))
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
