"""
INTEGRA-NUVEM
=============

Pacote de automação cloud/headless para sistemas governamentais brasileiros.

Adaptação do projeto INTEGRA desktop para operação em ambientes de nuvem/servidor.

Módulos principais:
- browser: Gerenciamento de navegadores headless (Selenium Chrome)
- comum: Módulos compartilhados entre sistemas
- documentos: Processamento de documentos e PDFs
- esiape: Automação do sistema eSIPE
- sei: Automação do Sistema SEI (Sistema Eletrônico de Informações)
- siape: Automação do sistema SIAPE
- services: APIs REST (FastAPI)
- utils: Utilitários gerais

Autor: Marco Aurélio da Silva (Mr. M)
Email: thelemarco@gmail.com
Versão: 0.1.0
"""

__version__ = "0.1.0"
__author__ = "Marco Aurélio da Silva (Mr. M)"
__email__ = "thelemarco@gmail.com"

# Importações principais que estarão disponíveis ao importar o pacote
# from integra_nuvem import ...

__all__ = [
    "__version__",
    "__author__",
    "__email__",
]
