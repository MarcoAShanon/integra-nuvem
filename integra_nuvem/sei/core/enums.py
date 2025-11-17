#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Enumerações do Sistema SEI - INTEGRA-NUVEM
===========================================

Define enums utilizados em todo o módulo SEI.

Adaptado de: integra/sei/core/enums.py
"""

from enum import Enum


class StatusLogin(Enum):
    """
    Enum para representar os possíveis resultados do login no SEI.

    Attributes:
        SUCESSO: Login realizado com sucesso
        CREDENCIAIS_INVALIDAS: Usuário ou senha incorretos
        ERRO: Erro inesperado durante o login

    Exemplo:
        >>> status = login_sei.logar_sei()
        >>> if status == StatusLogin.SUCESSO:
        ...     print("Autenticado com sucesso")
        >>> elif status == StatusLogin.CREDENCIAIS_INVALIDAS:
        ...     print("Credenciais inválidas")
    """
    SUCESSO = 1
    CREDENCIAIS_INVALIDAS = 2
    ERRO = 0

    def __str__(self) -> str:
        """Representação em string do status"""
        return self.name

    def __repr__(self) -> str:
        """Representação técnica do status"""
        return f"StatusLogin.{self.name}"

    @property
    def descricao(self) -> str:
        """Retorna descrição amigável do status"""
        descricoes = {
            StatusLogin.SUCESSO: "Login realizado com sucesso",
            StatusLogin.CREDENCIAIS_INVALIDAS: "Usuário ou senha inválidos",
            StatusLogin.ERRO: "Erro durante tentativa de login"
        }
        return descricoes.get(self, "Status desconhecido")


class TipoDocumento(Enum):
    """
    Enum para representar os tipos de documentos identificáveis na árvore do SEI.

    Os valores correspondem aos nomes dos ícones no HTML do sistema SEI.

    Attributes:
        PDF: Documento em formato PDF
        INTERNO: Documento interno do SEI
        DESCONHECIDO: Tipo não identificado

    Exemplo:
        >>> tipo = obter_tipo_documento()
        >>> if tipo == TipoDocumento.PDF:
        ...     print("É um PDF")
        >>> elif tipo == TipoDocumento.INTERNO:
        ...     print("É documento interno")
    """
    PDF = "documento_pdf.svg"
    INTERNO = "documento_interno.svg"
    DESCONHECIDO = "desconhecido"

    def __str__(self) -> str:
        """Representação em string do tipo"""
        return self.name

    def __repr__(self) -> str:
        """Representação técnica do tipo"""
        return f"TipoDocumento.{self.name}"

    @property
    def descricao(self) -> str:
        """Retorna descrição amigável do tipo"""
        descricoes = {
            TipoDocumento.PDF: "Documento em formato PDF",
            TipoDocumento.INTERNO: "Documento interno do SEI",
            TipoDocumento.DESCONHECIDO: "Tipo de documento não identificado"
        }
        return descricoes.get(self, "Tipo desconhecido")
