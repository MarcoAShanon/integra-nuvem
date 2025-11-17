"""
SEI Core - Módulos Fundamentais
================================

Módulos fundamentais para operação do SEI.

Módulos:
- iframes: Navegação entre iframes do SEI
- decorators: Decoradores para tratamento de erros e retries
- enums: Enumerações e constantes do SEI ✅ ADAPTADO

Adaptado de: integra/sei/core/
"""

# Módulos já adaptados
from .enums import StatusLogin, TipoDocumento

__all__ = [
    # Enums (adaptado)
    "StatusLogin",
    "TipoDocumento",

    # Adicionar conforme módulos forem adaptados
    # "navegar_iframe",
    # "voltar_iframe_principal",
]
