"""
Módulo SEI - Automação do Sistema SEI
======================================

Automação headless do SEI (Sistema Eletrônico de Informações) do Governo Federal.

URL: https://colaboragov.sei.gov.br

Módulos principais:
- login: Autenticação no SEI
- selecao_unidade: Seleção de unidade de trabalho ✅ ADAPTADO
- processos: Listagem e busca de processos
- processo_detalhes: Extração detalhada de informações de processos
- captor_documentos: Captura de documentos de processos
- controle_prazos: Gerenciamento de prazos
- icones_barra_processo: Manipulação de ícones da barra
- tela_aviso: Tratamento de avisos e alertas
- visualizacao_detalhada: Visualização detalhada de processos
- marcador: Gerenciamento de marcadores
- incluir_documento_bloco: Inclusão de documentos em blocos
- iniciar_processo: Inicialização de novos processos

Submódulo core:
- iframes: Navegação em iframes do SEI
- decorators: Decoradores auxiliares
- enums: Enumerações e constantes

Adaptado de: integra/sei/
"""

# Importar funções principais quando os módulos estiverem prontos
# from .login import fazer_login
# from .processos import listar_processos, buscar_processo
# from .controle_prazos import definir_prazo, remover_prazo

# Módulos já adaptados
from .selecao_unidade import (
    ListadorUnidades,
    SelecaoUnidadeDireta,
    listar_unidades,
    selecionar_unidade
)

from .listar_processos import (
    ListadorProcessosSEI,
    listar_processos
)

from .tela_aviso import (
    TelaAviso
)

from .unidade import (
    IdentificadorUnidadeSEI,
    obter_unidade_atual_sei
)

__all__ = [
    # Seleção de unidade (adaptado)
    "ListadorUnidades",
    "SelecaoUnidadeDireta",
    "listar_unidades",
    "selecionar_unidade",

    # Listagem de processos (adaptado)
    "ListadorProcessosSEI",
    "listar_processos",

    # Tela de aviso (adaptado)
    "TelaAviso",

    # Identificação de unidade (adaptado)
    "IdentificadorUnidadeSEI",
    "obter_unidade_atual_sei",

    # Adicionar conforme módulos forem adaptados
    # "fazer_login",
    # "buscar_processo",
    # "definir_prazo",
    # "remover_prazo",
]
