"""
Módulo Services - APIs REST
============================

APIs REST construídas com FastAPI para acesso remoto às funcionalidades
de automação.

Versões da API:
- api_v1: API básica com gerenciamento de sessões
- api_v2: API completa com endpoints de processos

Routers:
- routers.sei: Endpoints relacionados ao SEI
- routers.esiape: Endpoints relacionados ao eSIPE
- routers.siape: Endpoints relacionados ao SIAPE

Endpoints principais (v2):
- POST /login - Autenticação
- GET /status/{sessao_id} - Status da sessão
- GET /processos/{sessao_id} - Listar processos
- POST /processos/{sessao_id}/buscar/{numero} - Buscar processo
- POST /logout/{sessao_id} - Encerrar sessão
"""

__all__ = [
    # Adicionar APIs conforme forem criadas
    # "app_v1",
    # "app_v2",
]
