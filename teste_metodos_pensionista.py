# -*- coding: utf-8 -*-
"""
Teste de Validação - DadosPessoaisPensionista
==============================================
Valida assinaturas dos métodos de impressão PDF
"""

import inspect
from integra.esiape import DadosPessoaisPensionista


def main():
    print("=" * 80)
    print("VALIDAÇÃO DE ASSINATURAS - DadosPessoaisPensionista")
    print("=" * 80)
    print()
    
    # Métodos a validar
    metodos = [
        '_clicar_botao_imprimir',
        '_imprimir_relatorio',
        '_aguardar_e_mover_pdf'
    ]
    
    print("Verificando assinaturas dos métodos:\n")
    
    for nome_metodo in metodos:
        if hasattr(DadosPessoaisPensionista, nome_metodo):
            metodo = getattr(DadosPessoaisPensionista, nome_metodo)
            sig = inspect.signature(metodo)
            params = list(sig.parameters.keys())
            
            # Verificar se só tem 'self'
            if params == ['self']:
                status = "[OK] CORRETO"
            else:
                status = "[ERRO]"
            
            print("  {} - {}".format(nome_metodo, status))
            print("     Parametros: {}".format(params))
            print()
        else:
            print("  {} - [ERRO] METODO NAO ENCONTRADO".format(nome_metodo))
            print()
    
    print("=" * 80)
    print("[OK] Validacao concluida!")
    print("=" * 80)


if __name__ == "__main__":
    main()
