# -*- coding: utf-8 -*-
"""Constantes e configurações para o sistema SEI."""

from enum import Enum


class TipoDocumentoSei(Enum):
    """Tipos de documentos disponíveis no SEI."""
    DESPACHO = "Despacho"
    OFICIO = "Ofício"
    MEMORANDO = "Memorando"
    DECLARACAO = "Declaração"


class HipoteseLegal(Enum):
    """Hipóteses legais de restrição de acesso no SEI."""
    INFORMACAO_PESSOAL = "Informação Pessoal (Art. 31 da Lei nº 12.527/2011)"
    SIGILO_FISCAL = "Sigilo Fiscal (Art. 198 da Lei nº 5.172/1966)"


class XPathsSei:
    """XPaths utilizados no SEI."""
    FILTRO_TIPO_DOCUMENTO = '//*[@id="txtFiltro"]'
    OPCAO_PROTOCOLO_BASE = '//*[@id="divOptProtocoloDocumentoTextoBase"]/div/label'
    CAMPO_PROTOCOLO_BASE = '//*[@id="txtProtocoloDocumentoTextoBase"]'
    CAMPO_NOME_ARVORE = '//*[@id="txtNomeArvore"]'
    OPCAO_RESTRITO = '//*[@id="divOptRestrito"]/div/label'
    SELECT_HIPOTESE_LEGAL = '//*[@id="selHipoteseLegal"]'
    BOTAO_SALVAR = '//*[@id="btnSalvar"]'


class ConfiguracoesSei:
    """Configurações padrão para automação do SEI."""
    TIMEOUT_ELEMENTO = 10
    TIMEOUT_NOVA_JANELA = 15
    IMPLICIT_WAIT = 5
    MAX_TENTATIVAS_CLICK = 3