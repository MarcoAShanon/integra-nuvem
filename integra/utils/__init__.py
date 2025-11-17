#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Módulo de utilitários do pacote INTEGRA.
"""

from .recursos import (
    GerenciadorRecursos,
    get_resource_path,
    get_data_path,
    verificar_recurso,
    listar_arquivos,
    debug_paths
)

from .credenciais import (
    CredencialManager,
    criar_gerenciador
)

from .threads import (
    AutomacaoThreadBase,
    AutomacaoThreadComIntegrador,
    AutomacaoThreadSimples,
    AutomacaoThread,
    criar_thread_automacao
)

from .formatadores import (
    NormalizadorTexto,
    FormatadorMonetario,
    FormatadorTempo,
    FormatadorCPF,
    FormatadorCNPJ,
    ExtratorNumerais,
    # Funções de conveniência
    normalizar_texto,
    formatar_moeda,
    normalizar_moeda,
    formatar_tempo,
    formatar_cpf,
    validar_cpf,
    formatar_cnpj,
    validar_cnpj
)

from .datas import (
    ExtratorAnoMes,
    AnalisadorPeriodo,
    ValidadorSequenciaMesAno,
    CalculadorPeriodo,
    ExtratorDados,
    ConversorMesAnoData,
    # Funções de conveniência
    extrair_ano_mes,
    validar_sequencia_mes_ano,
    calcular_periodo
)

from .FormatadorValoresSiape import FormatadorValoresSiape

__all__ = [
    # Recursos
    'GerenciadorRecursos', 'get_resource_path', 'get_data_path',
    'verificar_recurso', 'listar_arquivos', 'debug_paths',

    # Credenciais
    'CredencialManager', 'criar_gerenciador',

    # Threads
    'AutomacaoThreadBase', 'AutomacaoThreadComIntegrador',
    'AutomacaoThreadSimples', 'AutomacaoThread', 'criar_thread_automacao',

    # Formatadores
    'NormalizadorTexto', 'FormatadorMonetario', 'FormatadorTempo',
    'FormatadorCPF', 'FormatadorCNPJ', 'ExtratorNumerais',
    'normalizar_texto', 'formatar_moeda', 'normalizar_moeda',
    'formatar_tempo', 'formatar_cpf', 'validar_cpf',
    'formatar_cnpj', 'validar_cnpj', 'FormatadorValoresSiape',

    # Datas
    'ExtratorAnoMes', 'AnalisadorPeriodo', 'ValidadorSequenciaMesAno',
    'CalculadorPeriodo', 'ExtratorDados', 'ConversorMesAnoData',
    'extrair_ano_mes', 'validar_sequencia_mes_ano', 'calcular_periodo',
]