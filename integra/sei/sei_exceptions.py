# -*- coding: utf-8 -*-
"""Exceções customizadas para automação do sistema SEI."""


class SeiException(Exception):
    """Exceção base para erros relacionados ao SEI."""

    def __init__(self, mensagem: str, detalhes: str = None):
        self.mensagem = mensagem
        self.detalhes = detalhes
        super().__init__(self.mensagem)

    def __str__(self) -> str:
        if self.detalhes:
            return "{} - Detalhes: {}".format(self.mensagem, self.detalhes)
        return self.mensagem


class SeiNavegacaoException(SeiException):
    """Erro ao navegar entre páginas ou frames do SEI."""
    pass


class SeiTimeoutException(SeiException):
    """Timeout ao aguardar elemento ou ação."""
    pass


class SeiInclusaoDocumentoException(SeiException):
    """Erro ao incluir documento no processo."""
    pass