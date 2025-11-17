"""
Pacote de módulos para automação do sistema eSIAPE (Sistema Web).

Este pacote fornece classes e funcionalidades para:
- Acesso ao eSIAPE com certificado digital
- Gerenciamento automático de PIN
- Navegação pela interface
- Extração de dados pessoais
- Geração de fichas financeiras
- Busca de transações

Versão: 3.0
"""

# Acesso e Autenticação
from .gerenciador_certificado import GerenciadorCertificado
from .acesso import AcessarEsiape

# Localização e Navegação
from .LocalizadorElementoIframe import LocalizadorElementoIframe
from .BuscaTransacao import BuscaTransacao

# Extração de Dados
from .DadosPessoaisAposentado import DadosPessoaisAposentado, DadosAposentado
from .DadosPessoaisPensionista import DadosPessoaisPensionista, DadosPensionista
from .FichaAnoServidorInstituidor import FichaAnoServidorInstituidor

__all__ = [
    # Acesso e Autenticação
    'GerenciadorCertificado',
    'AcessarEsiape',

    # Localização e Navegação
    'LocalizadorElementoIframe',
    'BuscaTransacao',

    # Extração de Dados
    'DadosAposentado',
    'DadosPessoaisAposentado',
    'DadosPensionista',
    'DadosPessoaisPensionista',
    'FichaAnoServidorInstituidor',
]