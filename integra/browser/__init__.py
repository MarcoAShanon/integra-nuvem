"""
Módulo Selenium do INTEGRA
Configuração e gerenciamento de WebDriver para automações web
"""
from .setup import SeleniumSetup
from .AlternadorAbasSistemas import AlternadorAbasSistemas, SistemaIntegrado

__all__ = [
    'SeleniumSetup',
    'AlternadorAbasSistemas',
    'SistemaIntegrado',
]
__version__ = '1.0.0'