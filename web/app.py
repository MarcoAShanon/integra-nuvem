"""
INTEGRA-NUVEM - Aplicação Web Completa
=======================================

Servidor web que integra:
- API REST do pacote integra_nuvem
- Interface web (frontend)
- Servir arquivos estáticos

Para executar:
    python web/app.py

Acesse:
    http://localhost:8000 - Landing page
    http://localhost:8000/dashboard - Dashboard
    http://localhost:8000/docs - API Docs
"""

import os
import sys
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo

# Adicionar o diretório raiz ao Python path
ROOT_DIR = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT_DIR))

from fastapi import FastAPI, HTTPException, Request
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, FileResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware

# Timezone do Brasil (Brasília)
TIMEZONE_BRASILIA = ZoneInfo("America/Sao_Paulo")

def agora_brasilia():
    """Retorna datetime atual no horário de Brasília"""
    return datetime.now(TIMEZONE_BRASILIA)

def formatar_datetime_br(dt):
    """Formata datetime para padrão brasileiro"""
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=TIMEZONE_BRASILIA)
    return dt.strftime("%d/%m/%Y %H:%M:%S")
from pydantic import BaseModel, EmailStr
import uvicorn
import traceback

# Importar módulos do integra_nuvem
from integra_nuvem.utils import CredencialManager
from integra_nuvem.browser import criar_driver_headless
from integra_nuvem.sei.login import fazer_login_sei, fazer_login_sei_completo, StatusLogin
from integra_nuvem.sei.selecao_unidade import listar_unidades, selecionar_unidade
from integra_nuvem.sei.listar_processos import listar_processos

app = FastAPI(
    title="INTEGRA-NUVEM",
    description="Sistema de Automação Cloud para Sistemas Governamentais Brasileiros",
    version="0.1.0"
)

# Configurar CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Exception handler global para garantir sempre retornar JSON
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Garantir que SEMPRE retornamos JSON, nunca HTML"""
    error_detail = str(exc)
    error_type = type(exc).__name__

    # Log do erro
    print(f"❌ Erro não tratado: {error_type}: {error_detail}")
    traceback.print_exc()

    return JSONResponse(
        status_code=500,
        content={
            "detail": f"Erro interno: {error_detail}",
            "type": error_type,
            "path": str(request.url.path)
        }
    )

# Diretórios
WEB_DIR = Path(__file__).parent
STATIC_DIR = WEB_DIR / "static"
TEMPLATES_DIR = WEB_DIR / "templates"

# Montar arquivos estáticos
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

# =============================================================================
# MODELOS PYDANTIC
# =============================================================================

class CredenciaisSEI(BaseModel):
    """Modelo para credenciais do SEI"""
    usuario: str
    senha: str
    orgao: str = "MGI"

    class Config:
        json_schema_extra = {
            "example": {
                "usuario": "usuario@exemplo.com",
                "senha": "senha_segura",
                "orgao": "MGI"
            }
        }


class CredenciaisResponse(BaseModel):
    """Modelo de resposta de credenciais (sem senha)"""
    usuario: str
    orgao: str
    has_credentials: bool


# Instância global do gerenciador de credenciais
credencial_manager = CredencialManager()


# =============================================================================
# API REST - GERENCIAMENTO DE CREDENCIAIS
# =============================================================================

@app.get("/api/credenciais/status")
async def verificar_credenciais():
    """
    Verifica se existem credenciais salvas

    Returns:
        dict: Status das credenciais
    """
    has_creds = credencial_manager.has_credentials()

    if has_creds:
        creds = credencial_manager.load_credentials()
        if creds:
            return {
                "has_credentials": True,
                "usuario": creds.get("usuario"),
                "orgao": creds.get("orgao"),
                "is_valid": credencial_manager.validate_credentials(["usuario", "senha", "orgao"])
            }

    return {
        "has_credentials": False,
        "usuario": None,
        "orgao": None,
        "is_valid": False
    }


@app.post("/api/credenciais")
async def salvar_credenciais(credenciais: CredenciaisSEI):
    """
    Salva credenciais do SEI de forma criptografada

    Args:
        credenciais: Credenciais do usuário (usuario, senha, orgao)

    Returns:
        dict: Status da operação
    """
    try:
        # Salvar credenciais
        sucesso = credencial_manager.save_credentials({
            "usuario": credenciais.usuario,
            "senha": credenciais.senha,
            "orgao": credenciais.orgao
        })

        if sucesso:
            return {
                "status": "sucesso",
                "mensagem": "Credenciais salvas com segurança",
                "usuario": credenciais.usuario,
                "orgao": credenciais.orgao
            }
        else:
            raise HTTPException(status_code=500, detail="Erro ao salvar credenciais")

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erro: {str(e)}")


@app.put("/api/credenciais")
async def atualizar_credenciais(credenciais: CredenciaisSEI):
    """
    Atualiza credenciais existentes

    Args:
        credenciais: Novas credenciais

    Returns:
        dict: Status da operação
    """
    try:
        sucesso = credencial_manager.update_credentials({
            "usuario": credenciais.usuario,
            "senha": credenciais.senha,
            "orgao": credenciais.orgao
        })

        if sucesso:
            return {
                "status": "sucesso",
                "mensagem": "Credenciais atualizadas",
                "usuario": credenciais.usuario
            }
        else:
            raise HTTPException(status_code=500, detail="Erro ao atualizar credenciais")

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erro: {str(e)}")


@app.delete("/api/credenciais")
async def limpar_credenciais():
    """
    Remove todas as credenciais salvas

    Returns:
        dict: Status da operação
    """
    try:
        sucesso = credencial_manager.clear_credentials()

        if sucesso:
            return {
                "status": "sucesso",
                "mensagem": "Credenciais removidas"
            }
        else:
            return {
                "status": "info",
                "mensagem": "Nenhuma credencial para remover"
            }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erro: {str(e)}")


@app.get("/api/credenciais/validar")
async def validar_credenciais():
    """
    Valida se as credenciais salvas estão completas

    Returns:
        dict: Status de validação
    """
    campos_obrigatorios = ["usuario", "senha", "orgao"]
    is_valid = credencial_manager.validate_credentials(campos_obrigatorios)

    return {
        "is_valid": is_valid,
        "campos_obrigatorios": campos_obrigatorios,
        "has_credentials": credencial_manager.has_credentials()
    }


# =============================================================================
# ROTAS HTML
# =============================================================================

@app.get("/", response_class=HTMLResponse)
async def index():
    """Landing page"""
    with open(TEMPLATES_DIR / "index.html", "r", encoding="utf-8") as f:
        return f.read()


@app.get("/dashboard", response_class=HTMLResponse)
async def dashboard():
    """Dashboard"""
    with open(TEMPLATES_DIR / "dashboard.html", "r", encoding="utf-8") as f:
        return f.read()


# =============================================================================
# API REST - ENDPOINTS BÁSICOS
# =============================================================================

# Armazenamento temporário em memória (substituir por integração real)
sessoes_ativas = {}
contador_sessoes = 0

# Cache de estatísticas de processos por sessão
# Estrutura: {sessao_id: {estatisticas, data_hora_extracao}}
cache_estatisticas = {}


@app.get("/api/health")
async def health_check():
    """Check de saúde da API"""
    return {"status": "online", "version": "0.1.0"}


@app.get("/sessoes")
async def listar_sessoes():
    """Listar todas as sessões ativas"""
    sessoes = [
        {
            "sessao_id": sessao_id,
            "horario_login": dados.get("horario_login"),
            "url_atual": dados.get("url_atual"),
            "unidade": dados.get("unidade"),  # Incluir informações da unidade
            "usuario": dados.get("usuario"),
            "orgao": dados.get("orgao"),
        }
        for sessao_id, dados in sessoes_ativas.items()
    ]

    return {
        "sessoes": sessoes,
        "sessoes_ativas": len(sessoes),
    }


@app.post("/login")
async def fazer_login(credentials: dict = None):
    """
    Fazer login no SEI usando credenciais salvas ou fornecidas

    Body (opcional - usa credenciais salvas se não fornecido):
        {
            "usuario": "email@exemplo.com",
            "senha": "senha",
            "orgao": "MGI"
        }
    """
    global contador_sessoes
    from datetime import datetime
    import logging

    logger = logging.getLogger(__name__)

    try:
        # Se não forneceu credenciais, tentar usar as salvas
        if not credentials:
            logger.info("Nenhuma credencial fornecida, tentando usar credenciais salvas...")
            if not credencial_manager.has_credentials():
                raise HTTPException(
                    status_code=400,
                    detail="Nenhuma credencial salva encontrada. Salve as credenciais primeiro."
                )
            credentials = credencial_manager.load_credentials()

        usuario = credentials.get("usuario")
        senha = credentials.get("senha")
        orgao = credentials.get("orgao", "MGI")

        if not usuario or not senha:
            raise HTTPException(status_code=400, detail="Usuário e senha são obrigatórios")

        logger.info(f"🔐 Iniciando login real no SEI para usuário: {usuario}")

        # Criar driver headless
        logger.info("🌐 Criando navegador headless Chrome...")
        driver = criar_driver_headless()

        # Realizar login real no SEI com identificação de unidade
        logger.info("🔑 Autenticando no SEI...")
        resultado_login = fazer_login_sei_completo(
            navegador=driver,
            usuario=usuario,
            senha=senha,
            orgao=orgao
        )

        # Verificar resultado do login
        if resultado_login['sucesso']:
            contador_sessoes += 1
            agora = agora_brasilia()
            sessao_id = f"sei_{agora.strftime('%Y%m%d_%H%M%S')}_{contador_sessoes}"

            # Extrair informações da unidade
            unidade_info = resultado_login.get('unidade', {}) or {}
            nome_unidade = unidade_info.get('nome', 'Desconhecida')
            sigla_unidade = unidade_info.get('sigla', '')

            # Armazenar sessão com driver ativo
            sessoes_ativas[sessao_id] = {
                "horario_login": agora.isoformat(),
                "horario_login_formatado": formatar_datetime_br(agora),
                "usuario": usuario,
                "orgao": orgao,
                "driver": driver,  # Driver Selenium ativo
                "url_atual": driver.current_url,
                "unidade": unidade_info  # Adicionar informações da unidade
            }

            logger.info(f"✅ Login realizado com sucesso! Sessão: {sessao_id}")
            logger.info(f"🏢 Unidade: {nome_unidade} ({sigla_unidade})")

            return {
                "status": "SUCESSO",
                "sessao_id": sessao_id,
                "mensagem": "Login realizado com sucesso no SEI",
                "usuario": usuario,
                "orgao": orgao,
                "unidade": {
                    "nome": nome_unidade,
                    "sigla": sigla_unidade
                }
            }

        elif resultado_login['status'] == StatusLogin.CREDENCIAIS_INVALIDAS:
            # Fechar driver se login falhou
            driver.quit()
            logger.warning("⚠️ Credenciais inválidas")
            raise HTTPException(
                status_code=401,
                detail="Credenciais inválidas. Verifique usuário e senha."
            )

        else:  # StatusLogin.ERRO
            # Fechar driver se login falhou
            driver.quit()
            logger.error("❌ Erro durante login")
            raise HTTPException(
                status_code=500,
                detail="Erro ao realizar login no SEI"
            )

    except HTTPException:
        raise  # Re-raise HTTP exceptions
    except Exception as e:
        logger.error(f"❌ Erro inesperado durante login: {e}")
        raise HTTPException(status_code=500, detail=f"Erro inesperado: {str(e)}")


@app.get("/status/{sessao_id}")
async def get_status(sessao_id: str):
    """Obter status de uma sessão"""
    if sessao_id not in sessoes_ativas:
        raise HTTPException(status_code=404, detail="Sessão não encontrada")

    sessao = sessoes_ativas[sessao_id]

    # Retornar dados serializáveis (sem o driver)
    return {
        "sessao_id": sessao_id,
        "status": "ativa",
        "horario_login": sessao.get("horario_login"),
        "usuario": sessao.get("usuario"),
        "orgao": sessao.get("orgao"),
        "url_atual": sessao.get("url_atual"),
        "unidade": sessao.get("unidade")
    }


@app.get("/processos/{sessao_id}")
async def listar_processos_endpoint(sessao_id: str):
    """
    Listar processos da primeira página (dados reais do SEI)

    Args:
        sessao_id: ID da sessão ativa

    Returns:
        Lista de processos da primeira página (até 100)
    """
    import logging
    logger = logging.getLogger(__name__)

    if sessao_id not in sessoes_ativas:
        raise HTTPException(status_code=404, detail="Sessão não encontrada")

    try:
        # Obter driver da sessão ativa
        driver = sessoes_ativas[sessao_id].get('driver')

        if not driver:
            raise HTTPException(
                status_code=400,
                detail="Sessão não possui driver ativo. Faça login novamente."
            )

        logger.info(f"📋 Listando processos da primeira página do SEI para sessão {sessao_id}...")

        # Criar listador e pegar APENAS a primeira página
        from integra_nuvem.sei.listar_processos import ListadorProcessosSEI
        listador = ListadorProcessosSEI(driver)

        # Verificar se está em Controle de Processos
        if not listador._verificar_e_navegar_controle_processos():
            raise HTTPException(
                status_code=400,
                detail="Não está na página de Controle de Processos"
            )

        # Extrair apenas primeira página (sem loop de paginação)
        processos_reais = listador._extrair_processos_pagina_atual()

        logger.info(f"✅ {len(processos_reais)} processos encontrados na primeira página")

        return {
            "sessao_id": sessao_id,
            "processos": processos_reais,
            "total": len(processos_reais),
            "fonte": "SEI (primeira página - sem paginação)"
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Erro ao listar processos: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(
            status_code=500,
            detail=f"Erro ao listar processos do SEI: {str(e)}"
        )


@app.get("/processos/{sessao_id}/estatisticas")
async def obter_estatisticas_processos(sessao_id: str, force_refresh: bool = False):
    """
    Obtém estatísticas agregadas dos processos com cache inteligente

    Args:
        sessao_id: ID da sessão ativa
        force_refresh: Se True, força recálculo mesmo com cache válido

    Returns:
        dict: Estatísticas agregadas (total, por tipo, por atribuição, etc) + timestamp
    """
    import logging
    from collections import Counter
    logger = logging.getLogger(__name__)

    if sessao_id not in sessoes_ativas:
        raise HTTPException(status_code=404, detail="Sessão não encontrada")

    # Verificar se há cache válido e não é refresh forçado
    if not force_refresh and sessao_id in cache_estatisticas:
        cache = cache_estatisticas[sessao_id]
        logger.info(f"📦 Retornando estatísticas do cache para sessão {sessao_id}")
        logger.info(f"   Coletadas em: {cache['data_hora_extracao_formatada']}")

        # Marcar que veio do cache
        estatisticas_cache = cache['estatisticas'].copy()
        estatisticas_cache['cache'] = True

        return estatisticas_cache

    try:
        # Obter driver da sessão ativa
        driver = sessoes_ativas[sessao_id].get('driver')

        if not driver:
            raise HTTPException(
                status_code=400,
                detail="Sessão não possui driver ativo. Faça login novamente."
            )

        logger.info(f"📊 Gerando estatísticas de processos para sessão {sessao_id}...")

        # Criar listador e pegar processos da primeira página
        from integra_nuvem.sei.listar_processos import ListadorProcessosSEI
        listador = ListadorProcessosSEI(driver)

        # Verificar se está em Controle de Processos
        if not listador._verificar_e_navegar_controle_processos():
            raise HTTPException(
                status_code=400,
                detail="Não está na página de Controle de Processos"
            )

        # Inicializar contadores
        tipos = Counter()
        atribuicoes = Counter()
        especificacoes = Counter()
        total = 0

        # Extrair processos de TODAS as páginas e agregar
        print(f"\n{'='*70}")
        print(f"🔄 INICIANDO EXTRAÇÃO DE TODAS AS PÁGINAS")
        print(f"   Sessão: {sessao_id}")
        print(f"   URL atual: {driver.current_url}")
        print(f"{'='*70}\n")

        pagina_atual = 1
        max_paginas = 100  # Limite de segurança

        while pagina_atual <= max_paginas:
            print(f"📄 Processando página {pagina_atual}...")

            # Extrair processos da página atual
            processos_pagina = listador._extrair_processos_pagina_atual()

            if not processos_pagina:
                print(f"⚠️  Página {pagina_atual} retornou 0 processos - verificando se é fim ou erro")
                break

            # Agregar dados desta página
            for p in processos_pagina:
                total += 1
                tipos[p.get('tipo', 'Não especificado')] += 1
                atribuicoes[p.get('atribuicao', 'Não atribuído')] += 1
                especificacoes[p.get('especificacao', 'Sem especificação')] += 1

            print(f"✓ Página {pagina_atual}: {len(processos_pagina)} processos (total acumulado: {total})")

            # Verificar se tem próxima página antes de tentar navegar
            tem_proxima = listador._tem_proxima_pagina()
            print(f"   Tem próxima página? {tem_proxima}")

            if not tem_proxima:
                print(f"✅ Não há botão de próxima página - finalizando na página {pagina_atual}")
                break

            # Tentar ir para próxima página
            print(f"   Tentando navegar para página {pagina_atual + 1}...")
            if not listador._navegar_proxima_pagina():
                print(f"❌ Falha ao navegar para página {pagina_atual + 1}")
                break

            pagina_atual += 1
            print(f"   ✅ Navegou para página {pagina_atual}")

        print(f"\n{'='*70}")
        print(f"🎉 EXTRAÇÃO COMPLETA: {total} processos em {pagina_atual} página(s)")
        print(f"{'='*70}\n")

        # Timestamp da extração
        data_hora_extracao = agora_brasilia()
        data_hora_formatada = formatar_datetime_br(data_hora_extracao)

        # Preparar resposta
        estatisticas = {
            "sessao_id": sessao_id,
            "total_processos": total,
            "total_paginas": pagina_atual,
            "por_tipo": dict(tipos.most_common()),
            "por_atribuicao": dict(atribuicoes.most_common()),
            "por_especificacao": dict(especificacoes.most_common(10)),  # Top 10 especificações
            "top_tipos": [
                {"nome": tipo, "quantidade": qtd}
                for tipo, qtd in tipos.most_common(5)
            ],
            "top_atribuicoes": [
                {"nome": atrib, "quantidade": qtd}
                for atrib, qtd in atribuicoes.most_common(5)
            ],
            "resumo": {
                "total_tipos": len(tipos),
                "total_atribuicoes": len(atribuicoes),
                "total_especificacoes": len(especificacoes)
            },
            "data_hora_extracao": data_hora_extracao.isoformat(),
            "data_hora_extracao_formatada": data_hora_formatada,
            "fonte": f"SEI (Todas as páginas - {pagina_atual} página(s))",
            "cache": False  # Indica que são dados recém-extraídos
        }

        logger.info(f"✅ Estatísticas geradas: {total} processos em {pagina_atual} página(s), {len(tipos)} tipos, {len(atribuicoes)} atribuições")
        logger.info(f"📅 Data/Hora da extração: {data_hora_formatada}")

        # Armazenar no cache
        cache_estatisticas[sessao_id] = {
            "estatisticas": estatisticas,
            "data_hora_extracao": data_hora_extracao,
            "data_hora_extracao_formatada": data_hora_formatada
        }

        return estatisticas

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Erro ao gerar estatísticas: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(
            status_code=500,
            detail=f"Erro ao gerar estatísticas: {str(e)}"
        )


@app.get("/processos/{sessao_id}/contar")
async def contar_processos(sessao_id: str):
    """Contar processos de uma sessão (usa endpoint de estatísticas)"""
    if sessao_id not in sessoes_ativas:
        raise HTTPException(status_code=404, detail="Sessão não encontrada")

    # Redirecionar para endpoint de estatísticas
    stats = await obter_estatisticas_processos(sessao_id)

    return {
        "sessao_id": sessao_id,
        "total_processos": stats.get("total_processos", 0)
    }


@app.get("/debug/paginacao/{sessao_id}")
async def debug_paginacao(sessao_id: str):
    """DEBUG: Inspecionar HTML de paginação"""
    if sessao_id not in sessoes_ativas:
        raise HTTPException(status_code=404, detail="Sessão não encontrada")

    driver = sessoes_ativas[sessao_id].get('driver')
    if not driver:
        raise HTTPException(status_code=400, detail="Driver não encontrado")

    from selenium.webdriver.common.by import By
    from selenium.common.exceptions import NoSuchElementException

    resultado = {
        "sessao_id": sessao_id,
        "url_atual": driver.current_url,
        "links_proxima": [],
        "imgs_navegacao": [],
        "divs_paginacao": []
    }

    # 1. Procurar links com "proxima"
    try:
        links = driver.find_elements(By.XPATH, "//a[contains(@id, 'roxima') or contains(@id, 'roximo')]")
        for link in links[:5]:
            resultado["links_proxima"].append({
                "id": link.get_attribute('id'),
                "texto": link.text,
                "onclick": link.get_attribute('onclick'),
                "href": link.get_attribute('href')
            })
    except: pass

    # 2. Procurar imgs de navegação
    try:
        imgs = driver.find_elements(By.XPATH, "//a[contains(@id, 'Infra')]//img")
        for img in imgs[:10]:
            parent = img.find_element(By.XPATH, "..")
            resultado["imgs_navegacao"].append({
                "parent_id": parent.get_attribute('id'),
                "img_src": img.get_attribute('src'),
                "img_title": img.get_attribute('title')
            })
    except: pass

    # 3. Procurar divs de paginação
    try:
        div = driver.find_element(By.XPATH, "//*[contains(@id, 'aginacao')]")
        resultado["divs_paginacao"].append({
            "id": div.get_attribute('id'),
            "html": div.get_attribute('outerHTML')[:500]
        })
    except: pass

    return resultado


@app.post("/processos/{sessao_id}/buscar/{numero_processo}")
async def buscar_processo(sessao_id: str, numero_processo: str):
    """Buscar processo específico"""
    if sessao_id not in sessoes_ativas:
        raise HTTPException(status_code=404, detail="Sessão não encontrada")

    # TODO: Integrar com integra_nuvem.sei.processos
    return {
        "sessao_id": sessao_id,
        "numero_processo": numero_processo,
        "status": "nao_implementado",
        "mensagem": "Funcionalidade em desenvolvimento",
        "dados": None
    }


@app.get("/unidades/{sessao_id}")
async def listar_unidades_endpoint(sessao_id: str, orgao: str = "MGI"):
    """
    Listar TODAS as unidades disponíveis para a sessão (dados reais do SEI)

    Args:
        sessao_id: ID da sessão ativa
        orgao: Órgão a filtrar (padrão: MGI)

    Returns:
        Lista completa de unidades reais do SEI
    """
    import logging
    logger = logging.getLogger(__name__)

    if sessao_id not in sessoes_ativas:
        raise HTTPException(status_code=404, detail="Sessão não encontrada")

    try:
        # Obter driver da sessão ativa
        driver = sessoes_ativas[sessao_id].get('driver')

        if not driver:
            raise HTTPException(
                status_code=400,
                detail="Sessão não possui driver ativo. Faça login novamente."
            )

        logger.info(f"📋 Listando unidades reais do SEI para sessão {sessao_id}...")

        # Listar unidades reais do SEI
        unidades_reais = listar_unidades(driver, orgao)

        logger.info(f"✅ {len(unidades_reais)} unidades encontradas no SEI")

        return {
            "sessao_id": sessao_id,
            "orgao": orgao,
            "unidades": unidades_reais,
            "total": len(unidades_reais),
            "fonte": "SEI (dados reais)"
        }

    except Exception as e:
        logger.error(f"❌ Erro ao listar unidades: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Erro ao listar unidades do SEI: {str(e)}"
        )


@app.post("/unidades/{sessao_id}/selecionar")
async def selecionar_unidade_endpoint(sessao_id: str, dados: dict):
    """
    Seleciona uma unidade específica no SEI (operação real)

    Args:
        sessao_id: ID da sessão ativa
        dados: {"unidade": "NOME DA UNIDADE", "orgao": "MGI"}

    Returns:
        Status da seleção
    """
    import logging
    logger = logging.getLogger(__name__)

    if sessao_id not in sessoes_ativas:
        raise HTTPException(status_code=404, detail="Sessão não encontrada")

    unidade = dados.get("unidade")
    orgao = dados.get("orgao", "MGI")

    if not unidade:
        raise HTTPException(status_code=400, detail="Campo 'unidade' é obrigatório")

    try:
        # Obter driver da sessão ativa
        driver = sessoes_ativas[sessao_id].get('driver')

        if not driver:
            raise HTTPException(
                status_code=400,
                detail="Sessão não possui driver ativo. Faça login novamente."
            )

        logger.info(f"🎯 Selecionando unidade '{unidade}' no SEI...")

        # Selecionar unidade real no SEI
        sucesso = selecionar_unidade(driver, unidade, orgao)

        if sucesso:
            # Atualizar informações da sessão
            sessoes_ativas[sessao_id]["unidade"] = unidade
            sessoes_ativas[sessao_id]["orgao"] = orgao
            sessoes_ativas[sessao_id]["url_atual"] = driver.current_url

            logger.info(f"✅ Unidade '{unidade}' selecionada com sucesso")

            return {
                "status": "sucesso",
                "mensagem": f"Unidade '{unidade}' selecionada no SEI",
                "sessao_id": sessao_id,
                "unidade": unidade,
                "orgao": orgao,
                "fonte": "SEI (operação real)"
            }
        else:
            logger.error(f"❌ Falha ao selecionar unidade '{unidade}'")
            raise HTTPException(
                status_code=400,
                detail=f"Erro ao selecionar unidade '{unidade}' no SEI"
            )

    except HTTPException:
        raise  # Re-raise HTTP exceptions
    except Exception as e:
        logger.error(f"❌ Erro inesperado ao selecionar unidade: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Erro ao selecionar unidade: {str(e)}"
        )


@app.get("/unidades/{sessao_id}/atual")
async def obter_unidade_atual(sessao_id: str):
    """
    Obtém a unidade atualmente selecionada na sessão

    Args:
        sessao_id: ID da sessão ativa

    Returns:
        Informações da unidade atual
    """
    if sessao_id not in sessoes_ativas:
        raise HTTPException(status_code=404, detail="Sessão não encontrada")

    sessao = sessoes_ativas[sessao_id]
    unidade = sessao.get("unidade")
    orgao = sessao.get("orgao", "MGI")

    return {
        "sessao_id": sessao_id,
        "unidade": unidade,
        "orgao": orgao,
        "tem_unidade_selecionada": unidade is not None
    }


@app.post("/logout/{sessao_id}")
async def fazer_logout(sessao_id: str):
    """
    Encerrar sessão e fechar driver Selenium

    Args:
        sessao_id: ID da sessão a ser encerrada

    Returns:
        Status da operação
    """
    import logging
    logger = logging.getLogger(__name__)

    if sessao_id not in sessoes_ativas:
        raise HTTPException(status_code=404, detail="Sessão não encontrada")

    try:
        # Fechar driver Selenium se existir
        driver = sessoes_ativas[sessao_id].get('driver')
        if driver:
            logger.info(f"🔒 Fechando navegador da sessão {sessao_id}...")
            driver.quit()
            logger.info("✅ Navegador fechado com sucesso")

        # Remover sessão
        del sessoes_ativas[sessao_id]

        return {
            "status": "sucesso",
            "mensagem": f"Sessão {sessao_id} encerrada com sucesso",
        }

    except Exception as e:
        logger.error(f"❌ Erro ao encerrar sessão: {e}")
        # Mesmo com erro, tentar remover a sessão
        if sessao_id in sessoes_ativas:
            del sessoes_ativas[sessao_id]

        raise HTTPException(
            status_code=500,
            detail=f"Erro ao encerrar sessão: {str(e)}"
        )


# =============================================================================
# INICIALIZAÇÃO
# =============================================================================

if __name__ == "__main__":
    print("=" * 70)
    print("INTEGRA-NUVEM - Servidor Web Iniciando")
    print("=" * 70)
    print()
    print("Acesse:")
    print("  🌐 Landing Page:  http://localhost:8001")
    print("  📊 Dashboard:     http://localhost:8001/dashboard")
    print("  📖 API Docs:      http://localhost:8001/docs")
    print()
    print("  🌍 Produção:      http://integra.theleducacao.com.br")
    print()
    print("=" * 70)
    print()

    uvicorn.run(
        "app:app",
        host="0.0.0.0",
        port=8001,
        reload=True,
        log_level="info",
    )
