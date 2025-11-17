#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Exemplo de Uso - Seleção de Unidade SEI
========================================

Este exemplo demonstra como usar o módulo de seleção de unidade do integra-nuvem
para listar e selecionar unidades no SEI de forma headless/cloud.

IMPORTANTE: Este módulo foi adaptado da versão desktop (PyQt5) para funcionar
em ambiente cloud sem interface gráfica.
"""

from integra_nuvem.sei import (
    ListadorUnidades,
    SelecaoUnidadeDireta,
    listar_unidades,
    selecionar_unidade
)


def exemplo_listar_unidades():
    """
    Exemplo 1: Listar todas as unidades disponíveis

    NOTA: Requer navegador já autenticado no SEI
    """
    print("=" * 70)
    print("EXEMPLO 1: Listar Unidades Disponíveis")
    print("=" * 70)
    print()

    # Supondo que você já tem um driver autenticado
    # driver = ... (instância do Selenium WebDriver após login)

    # FORMA 1: Usando a classe ListadorUnidades
    print("FORMA 1: Usando classe ListadorUnidades")
    # listador = ListadorUnidades(driver)
    # unidades = listador.obter_unidades_disponiveis(orgao='MGI')
    #
    # print(f"✓ Encontradas {len(unidades)} unidades:")
    # for i, unidade in enumerate(unidades, 1):
    #     print(f"  {i}. {unidade}")

    print("(Requer driver autenticado)")
    print()

    # FORMA 2: Usando função de conveniência
    print("FORMA 2: Usando função de conveniência")
    # unidades = listar_unidades(driver, orgao='MGI')
    # print(f"✓ {len(unidades)} unidades disponíveis")

    print("(Requer driver autenticado)")
    print()


def exemplo_listar_com_detalhes():
    """
    Exemplo 2: Listar unidades com informações detalhadas

    Inclui: nome, índice, se está selecionada, órgão
    """
    print("=" * 70)
    print("EXEMPLO 2: Listar Unidades com Detalhes")
    print("=" * 70)
    print()

    # listador = ListadorUnidades(driver)
    # unidades = listador.obter_unidades_com_detalhes(orgao='MGI')
    #
    # print(f"✓ Encontradas {len(unidades)} unidades com detalhes:")
    # for unidade in unidades:
    #     status = "⭐ ATUAL" if unidade['selecionada'] else ""
    #     print(f"  {unidade['index']}. {unidade['nome']} {status}")
    #     print(f"     Órgão: {unidade['orgao']}")
    #     print()

    print("(Requer driver autenticado)")
    print()


def exemplo_selecionar_unidade():
    """
    Exemplo 3: Selecionar uma unidade específica
    """
    print("=" * 70)
    print("EXEMPLO 3: Selecionar Unidade Específica")
    print("=" * 70)
    print()

    # Nome da unidade desejada
    unidade_desejada = "MINHA UNIDADE DE TRABALHO"

    # FORMA 1: Usando a classe SelecaoUnidadeDireta
    print("FORMA 1: Usando classe SelecaoUnidadeDireta")
    # selecionador = SelecaoUnidadeDireta(driver, unidade_desejada, orgao='MGI')
    # sucesso = selecionador.selecionar_unidade_sei()
    #
    # if sucesso:
    #     print(f"✓ Unidade '{unidade_desejada}' selecionada com sucesso!")
    # else:
    #     print(f"✗ Erro ao selecionar unidade '{unidade_desejada}'")

    print("(Requer driver autenticado)")
    print()

    # FORMA 2: Usando função de conveniência
    print("FORMA 2: Usando função de conveniência")
    # sucesso = selecionar_unidade(driver, unidade_desejada, orgao='MGI')
    # print(f"Resultado: {'✓ Sucesso' if sucesso else '✗ Erro'}")

    print("(Requer driver autenticado)")
    print()


def exemplo_fluxo_completo():
    """
    Exemplo 4: Fluxo completo - Listar e Selecionar

    Este é o fluxo típico que seria usado em uma API:
    1. Listar unidades disponíveis
    2. Retornar para o usuário escolher
    3. Selecionar a unidade escolhida
    """
    print("=" * 70)
    print("EXEMPLO 4: Fluxo Completo de Seleção")
    print("=" * 70)
    print()

    print("Fluxo típico para API:")
    print()
    print("1. ENDPOINT: GET /api/unidades")
    print("   - Lista todas as unidades disponíveis")
    print("   - Retorna JSON com array de unidades")
    print()

    # Passo 1: Listar unidades
    # listador = ListadorUnidades(driver)
    # unidades = listador.obter_unidades_disponiveis(orgao='MGI')
    # # Retorna ao frontend: {"unidades": unidades}

    print("2. USUÁRIO: Escolhe uma unidade na interface web")
    print()

    print("3. ENDPOINT: POST /api/unidades/selecionar")
    print("   - Body: {\"unidade\": \"UNIDADE ESCOLHIDA\", \"orgao\": \"MGI\"}")
    print("   - Seleciona a unidade no SEI")
    print()

    # Passo 2: Selecionar unidade (após escolha do usuário)
    # unidade_escolhida = "UNIDADE ESCOLHIDA"  # Vem do frontend
    # selecionador = SelecaoUnidadeDireta(driver, unidade_escolhida, orgao='MGI')
    # sucesso = selecionador.selecionar_unidade_sei()
    # # Retorna ao frontend: {"status": "sucesso" if sucesso else "erro"}

    print("(Implementação completa nos endpoints da API)")
    print()


def exemplo_uso_em_api():
    """
    Exemplo 5: Como seria usado em uma rota FastAPI
    """
    print("=" * 70)
    print("EXEMPLO 5: Uso em Endpoint FastAPI")
    print("=" * 70)
    print()

    exemplo_codigo = '''
# Em web/app.py

from integra_nuvem.sei import listar_unidades, selecionar_unidade

# Endpoint para listar unidades
@app.get("/api/unidades/{sessao_id}")
async def listar_unidades_endpoint(sessao_id: str):
    """Lista todas as unidades disponíveis para a sessão"""

    # Obter driver da sessão
    driver = sessoes_ativas[sessao_id]['driver']

    # Listar unidades
    unidades = listar_unidades(driver, orgao='MGI')

    return {
        "sessao_id": sessao_id,
        "unidades": unidades,
        "total": len(unidades)
    }


# Endpoint para selecionar unidade
@app.post("/api/unidades/{sessao_id}/selecionar")
async def selecionar_unidade_endpoint(sessao_id: str, dados: dict):
    """Seleciona uma unidade específica"""

    # Obter driver e unidade desejada
    driver = sessoes_ativas[sessao_id]['driver']
    unidade = dados.get('unidade')
    orgao = dados.get('orgao', 'MGI')

    # Selecionar unidade
    sucesso = selecionar_unidade(driver, unidade, orgao)

    if sucesso:
        # Atualizar sessão
        sessoes_ativas[sessao_id]['unidade'] = unidade

        return {
            "status": "sucesso",
            "mensagem": f"Unidade '{unidade}' selecionada",
            "sessao_id": sessao_id
        }
    else:
        raise HTTPException(
            status_code=400,
            detail=f"Erro ao selecionar unidade '{unidade}'"
        )
'''

    print(exemplo_codigo)
    print()


if __name__ == "__main__":
    print()
    print("╔══════════════════════════════════════════════════════════════════════╗")
    print("║                                                                      ║")
    print("║        EXEMPLOS DE USO - SELEÇÃO DE UNIDADE SEI                     ║")
    print("║                   INTEGRA-NUVEM (Headless)                           ║")
    print("║                                                                      ║")
    print("╚══════════════════════════════════════════════════════════════════════╝")
    print()

    # Executar exemplos
    exemplo_listar_unidades()
    exemplo_listar_com_detalhes()
    exemplo_selecionar_unidade()
    exemplo_fluxo_completo()
    exemplo_uso_em_api()

    print("=" * 70)
    print("RESUMO:")
    print("=" * 70)
    print()
    print("Classes principais:")
    print("  1. ListadorUnidades - Lista unidades disponíveis")
    print("  2. SelecaoUnidadeDireta - Seleciona unidade automaticamente")
    print()
    print("Funções de conveniência:")
    print("  1. listar_unidades(driver, orgao) - Atalho para listar")
    print("  2. selecionar_unidade(driver, unidade, orgao) - Atalho para selecionar")
    print()
    print("Diferenças da versão desktop:")
    print("  ✗ Removido: JanelaSelecaoUnidade (PyQt5)")
    print("  ✗ Removido: Interface gráfica de seleção")
    print("  ✓ Mantido: Todas as funções de automação headless")
    print("  ✓ Adicionado: Método obter_unidades_com_detalhes()")
    print("  ✓ Adicionado: Funções de conveniência para uso em APIs")
    print()
    print("=" * 70)
    print()
