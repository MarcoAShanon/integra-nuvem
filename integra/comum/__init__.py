"""
Subpacote comum com módulos base reutilizáveis

Módulos:
- logger: Sistema de logging padronizado
- integracao: Classe base para integrações HTTP
- validacao: Validadores de dados brasileiros
"""

from .logger import ConfigurarLogger, criar_logger
from .integracao import IntegradorSistemas
from .validacao import Validador, validar
from .verificador_sistemas import VerificadorSistemas, ResultadoVerificacao
from .primeiro_plano import PrimeiroPlanoNavegador
from .GerenciadorEstadoProcesso import GerenciadorEstadoProcesso, EtapaProcesso
from .gerenciador_dados_processo import GerenciadorDadosProcesso
from .gerenciador_caminhos import GerenciadorCaminhos
from .LogManager import LogManager

__all__ = [
    'ConfigurarLogger',
    'criar_logger',
    'IntegradorSistemas',
    'Validador',
    'validar',
    'VerificadorSistemas',
    'ResultadoVerificacao',
    'PrimeiroPlanoNavegador',
    'GerenciadorEstadoProcesso',
    'EtapaProcesso',
    'GerenciadorDadosProcesso',
    'GerenciadorCaminhos',
    'LogManager',
]