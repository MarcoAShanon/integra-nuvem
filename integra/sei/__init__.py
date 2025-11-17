"""
Pacote de módulos para automação do Sistema Eletrônico de Informações (SEI).

Este pacote fornece classes e funcionalidades para:
- Login e autenticação
- Navegação entre unidades e iframes
- Manipulação de processos e documentos
- Gerenciamento de marcadores
- Captura de informações
"""

# Core
from .core.enums import StatusLogin, TipoDocumento
from .core.decorators import iframe_retry_decorator

# Módulos de navegação
from .iframes import IframesSei
from .paginador import PaginadorSEI

# Módulos de login e navegação
from .login import LoginSei
from .tela_aviso import TelaAviso
from .selecao_unidade import (
    SelecaoUnidade,
    SelecaoUnidadeDireta,
    JanelaSelecaoUnidade
)

# Módulos de manipulação de processos
from .marcador import MarcadorSei
from .visualizacao_detalhada import VisualizacaoDetalhada
from .numero_processo import NumeroProcesso

# Módulos de manipulação de documentos
from .expandir_pastas import ExpandirPastas
from .captor_documentos import CaptorDocumentos
from .documentos_arvore import DocumentosArvoreSei
from .icones_barra_processo import IconesBarraProcessoSei
from .edita_documento import EditaDocumentoSEI
from .dados_formulario import DadosFormulario
from .gerador_pdf_documento import GeradorPDFDocumento
# Módulos de marcadores
from .troca_marcador import TrocaMarcadorSei
from .marcador_arvore import MarcadorArvoreDocumentos
from .DocumentoExternoSei import DocumentoExternoSei, DadosDocumentoExterno
from .AnexoSei import AnexoSei, AnexoSeiComRetry
from .MemoriaCalculoPercapita import MemoriaCalculoPercapita
from .MemoriaCalculoPercapitaFPDF import MemoriaCalculoPercapitaFPDF
from .ProcessoSei import ProcessoSei
from .alerta_documento_assinado import AlertaDocumentoAssinado

from .incluir_documento_interno_sei import IncluirDocumentoInternoSei
from .incluir_documento_bloco import IncluirDocumentoBloco
from .iniciar_processo import IniciaProcessos
from .tipo_acesso import TipoAcesso
from .controle_prazos import ControlePrazosSei
from .sei_constantes import TipoDocumentoSei, HipoteseLegal, XPathsSei, ConfiguracoesSei
from .sei_exceptions import (
    SeiException,
    SeiNavegacaoException,
    SeiTimeoutException,
    SeiInclusaoDocumentoException
)

__all__ = [
    # Enums e Decorators
    'StatusLogin',
    'TipoDocumento',
    'iframe_retry_decorator',

    # Navegação
    'IframesSei',
    'PaginadorSEI',

    # Login e navegação
    'LoginSei',
    'TelaAviso',
    'SelecaoUnidade',
    'SelecaoUnidadeDireta',
    'JanelaSelecaoUnidade',
    'ProcessoSei',
    'AlertaDocumentoAssinado',

    # Processos
    'MarcadorSei',
    'TrocaMarcadorSei',
    'MarcadorArvoreDocumentos',
    'VisualizacaoDetalhada',
    'NumeroProcesso',

    # Documentos
    'ExpandirPastas',
    'CaptorDocumentos',
    'DocumentosArvoreSei',
    'IconesBarraProcessoSei',
    'EditaDocumentoSEI',
    'DadosFormulario',
    'DocumentoExternoSei',
    'DadosDocumentoExterno',
    'AnexoSei',
    'AnexoSeiComRetry',
    'MemoriaCalculoPercapita',
    'MemoriaCalculoPercapitaFPDF',
    'GeradorPDFDocumento',

    # Novos módulos
    'IncluirDocumentoInternoSei',
    'IncluirDocumentoBloco',
    'IniciaProcessos',
    'TipoAcesso',
    'ControlePrazosSei',
    'TipoDocumentoSei',
    'HipoteseLegal',
    'XPathsSei',
    'ConfiguracoesSei',
    'SeiException',
    'SeiNavegacaoException',
    'SeiTimeoutException',
    'SeiInclusaoDocumentoException',

]