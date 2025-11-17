#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Módulo de documentos do pacote INTEGRA.
Geração e manipulação de documentos oficiais em PDF.
Processamento de fichas financeiras SIAPE/eSIAPE.
"""

from .pdf import (
    GerenciadorPDF,
    AbrirArquivoDialogo,
    MescladorPDFAprimorado,
    mesclar_pdfs,
    abrir_arquivo_dialogo
)

from .geradores import (
    GeradorDocumentoBase,
    GeradorDeclaracaoNaoAjuizamento,
    GeradorTermoCiencia,
    gerar_declaracao_nao_ajuizamento,
    gerar_termo_ciencia
)

# Processador de Fichas Financeiras
from .ProcessadorFichasFinanceiras import (
    ProcessadorFichasFinanceiras,
    RubricaSIAPE,
    TotaisSIAPE,
    FichaSIAPE
)

__all__ = [
    # PDF
    'GerenciadorPDF',
    'AbrirArquivoDialogo',
    'MescladorPDFAprimorado',
    'mesclar_pdfs',
    'abrir_arquivo_dialogo',

    # Geradores
    'GeradorDocumentoBase',
    'GeradorDeclaracaoNaoAjuizamento',
    'GeradorTermoCiencia',
    'gerar_declaracao_nao_ajuizamento',
    'gerar_termo_ciencia',

    # Processador de Fichas
    'ProcessadorFichasFinanceiras',
    'RubricaSIAPE',
    'TotaisSIAPE',
    'FichaSIAPE',
]