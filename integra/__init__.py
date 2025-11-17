"""
INTEGRA - Pacote Core para Automações e Integração de Sistemas

Módulos disponíveis:
- comum: Módulos base (logger, integracao, validacao)

Adicione seus scripts de automação (sei_geral.py, mod_siape.py, etc)
na pasta integra/ e importe-os aqui.

Exemplo de uso:
    from integra.comum import ConfigurarLogger, Validador

    logger = ConfigurarLogger("minha_automacao")
    validador = Validador()
"""

__version__ = "0.1.0"
__author__ = "Marco Aurélio da Silva (Mr. M)"
__email__ = "thelemarco@gmail.com"

# Importar do subpacote comum
from .comum.logger import ConfigurarLogger, criar_logger
from .comum.integracao import IntegradorSistemas
from .comum.validacao import Validador, validar

# Quando você adicionar seus scripts (sei_geral.py, mod_siape.py, etc),
# importe-os aqui. Exemplo:
# from .sei_geral import SEIGeral
# from .mod_siape import ModSiape

# Definir o que é exportado com "from integra import *"
__all__ = [
    # Módulos comuns
    'ConfigurarLogger',
    'criar_logger',
    'IntegradorSistemas',
    'Validador',
    'validar',

    # Metadados
    '__version__',
]


def info():
    """Exibe informações sobre o pacote INTEGRA"""
    print(f"""
    ╔═══════════════════════════════════════════════════════╗
    ║              INTEGRA - Pacote de Automações           ║
    ╠═══════════════════════════════════════════════════════╣
    ║  Versão: {__version__}                                ║
    ║  Autor:  {__author__}                                 ║
    ╠═══════════════════════════════════════════════════════╣
    ║  Módulos Comuns Disponíveis:                          ║
    ║    • ConfigurarLogger  - Sistema de logs              ║
    ║    • IntegradorSistemas - Base para integrações HTTP  ║
    ║    • Validador         - Validações de dados          ║
    ╠═══════════════════════════════════════════════════════╣
    ║  Próximos Passos:                                     ║
    ║    1. Adicione seus scripts na pasta integra/         ║
    ║    2. Importe-os no __init__.py                       ║
    ║    3. Use em seus projetos!                           ║
    ╚═══════════════════════════════════════════════════════╝
    """)