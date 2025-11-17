"""
Módulo Browser - Gerenciamento de Navegadores Headless
========================================================

Gerenciamento de navegadores headless para automação web.

Módulos:
- chrome_config: Configuração do Chrome headless (Selenium) ✅ ADAPTADO
- session_manager: Gerenciador de sessões WebDriver

Adaptado de: integra/browser/
"""

# Módulos já adaptados
from .chrome_config import (
    ChromeConfig,
    criar_driver_headless,
    criar_driver_visivel
)

__all__ = [
    # Chrome Config (adaptado)
    "ChromeConfig",
    "criar_driver_headless",
    "criar_driver_visivel",

    # Adicionar conforme módulos forem criados
    # "SessionManager",
]
