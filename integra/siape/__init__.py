"""
Módulo: siape
Descrição: Módulos para integração com o sistema SIAPE (DESKTOP)
Autor: INTEGRA Project
Versão: 4.1
"""

# Classes de inicialização SIAPE Desktop
from .IniciaModSiape import IniciaModSiape
from .Terminal3270Connection import Terminal3270Connection
from .ControleTerminal3270 import ControleTerminal3270, Janela3270, JanelaPrint
from .TrocaHabilitacao import TrocaHabilitacao

# Classes de extração de dados
from .FichaAnualPensionista import FichaAnualPensionista
from .GriaproAdm import GriaproAdm
from .grinbenef import GrinbenefSiape
from .Comprovantelancamentomodulo import ComprovanteLancamentoModulo
from .AutomacaoImpressao import AutomacaoImpressao

# Gerenciamento de sessão
from .gerenciador_sessao_impressao import GerenciadorSessaoImpressao

# Exports públicos
__all__ = [
    # Inicialização
    'IniciaModSiape',
    'Terminal3270Connection',

    # Controle Terminal
    'ControleTerminal3270',
    'TrocaHabilitacao',

    # Extração de Dados
    'FichaAnualPensionista',
    'ComprovanteLancamentoModulo',
    'AutomacaoImpressao',

    # Inclusão de Dados
    'GriaproAdm',
    'GrinbenefSiape',

    # Gerenciamento de Sessão
    'GerenciadorSessaoImpressao',

    # Retrocompatibilidade (DEPRECATED)
    'Janela3270',
    'JanelaPrint',
]