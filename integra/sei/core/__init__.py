"""
Core SEI - Componentes Fundamentais
====================================

Este módulo contém as classes e utilitários fundamentais
necessários para todas as operações do SEI.

Classes principais:
    - StatusLogin: Enum para status de autenticação
    - IframesSei: Gerenciador de navegação entre iframes
"""

from .enums import StatusLogin
from .iframes import IframesSei

__all__ = [
    'StatusLogin',
    'IframesSei',
]