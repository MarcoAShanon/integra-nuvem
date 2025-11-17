"""
API REST v2 - Com funcionalidades de processos
"""
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional
import sys
import os
from datetime import datetime

sys.path.append('/root/integra-nuvem')

from src.drivers.selenium_config import SeleniumConfig
from src.core.sei_login import LoginSEI, StatusLogin
from src.core.sei_processos_v2 import ProcessosSEI

# Criar aplicação FastAPI
app = FastAPI(
    title="INTEGRA-NUVEM API v2",
    description="API para automação do SEI com gestão de processos",
    version="2.0.0"
)

# Armazenar sessões ativas
sessoes_ativas = {}

# Modelos
class LoginRequest(BaseModel):
    usuario: Optional[str] = None
    senha: Optional[str] = None
    usar_env: bool = True

# Rotas principais
@app.get("/")
async def root():
    return {
        "api": "INTEGRA-NUVEM",
        "versao": "2.0.0",
        "status": "online",
        "endpoints": {
            "autenticacao": [
                "POST /login - Realizar login",
                "POST /logout/{sessao_id} - Encerrar sessão"
            ],
            "sessoes": [
                "GET /sessoes - Listar sessões",
                "GET /status/{sessao_id} - Status da sessão"
            ],
            "processos": [
                "GET /processos/{sessao_id} - Capturar processos",
                "GET /processos/{sessao_id}/contar - Contar processos",
                "POST /processos/{sessao_id}/buscar/{numero} - Buscar processo"
            ]
        }
    }

@app.post("/login")
async def login_sei(request: LoginRequest):
    try:
        config = SeleniumConfig()
        driver = config.criar_driver()
        
        if not request.usar_env and request.usuario and request.senha:
            os.environ['SEI_USUARIO'] = request.usuario
            os.environ['SEI_SENHA'] = request.senha
        
        login = LoginSEI(driver)
        status = login.logar()
        
        if status == StatusLogin.SUCESSO:
            sessao_id = f"sei_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            sessoes_ativas[sessao_id] = {
                'driver': driver,
                'login_time': datetime.now(),
                'url': driver.current_url
            }
            
            return {
                "sucesso": True,
                "sessao_id": sessao_id,
                "mensagem": "Login realizado com sucesso",
                "url": driver.current_url
            }
        else:
            driver.quit()
            raise HTTPException(status_code=401, detail=f"Falha no login: {status.value}")
            
    except Exception as e:
        if 'driver' in locals():
            driver.quit()
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/processos/{sessao_id}")
async def capturar_processos(sessao_id: str):
    """Captura todos os processos visíveis"""
    if sessao_id not in sessoes_ativas:
        raise HTTPException(status_code=404, detail="Sessão não encontrada")
    
    try:
        driver = sessoes_ativas[sessao_id]['driver']
        processos_sei = ProcessosSEI(driver)
        processos = processos_sei.capturar_processos_tela()
        
        return {
            "sessao_id": sessao_id,
            "total": len(processos),
            "processos": processos
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/processos/{sessao_id}/contar")
async def contar_processos(sessao_id: str):
    """Conta processos atribuídos"""
    if sessao_id not in sessoes_ativas:
        raise HTTPException(status_code=404, detail="Sessão não encontrada")
    
    try:
        driver = sessoes_ativas[sessao_id]['driver']
        processos_sei = ProcessosSEI(driver)
        total = processos_sei.contar_processos_atribuidos()
        
        return {
            "sessao_id": sessao_id,
            "total_processos": total
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/processos/{sessao_id}/buscar/{numero_processo}")
async def buscar_processo(sessao_id: str, numero_processo: str):
    """Busca e abre um processo"""
    if sessao_id not in sessoes_ativas:
        raise HTTPException(status_code=404, detail="Sessão não encontrada")
    
    try:
        driver = sessoes_ativas[sessao_id]['driver']
        processos_sei = ProcessosSEI(driver)
        encontrado = processos_sei.buscar_processo(numero_processo)
        
        return {
            "sessao_id": sessao_id,
            "processo": numero_processo,
            "encontrado": encontrado,
            "url_atual": driver.current_url
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/status/{sessao_id}")
async def verificar_sessao(sessao_id: str):
    if sessao_id not in sessoes_ativas:
        raise HTTPException(status_code=404, detail="Sessão não encontrada")
    
    sessao = sessoes_ativas[sessao_id]
    tempo_ativo = (datetime.now() - sessao['login_time']).seconds
    
    return {
        "sessao_id": sessao_id,
        "ativa": True,
        "tempo_ativo_segundos": tempo_ativo,
        "url_atual": sessao['driver'].current_url
    }

@app.post("/logout/{sessao_id}")
async def logout_sei(sessao_id: str):
    if sessao_id not in sessoes_ativas:
        raise HTTPException(status_code=404, detail="Sessão não encontrada")
    
    sessao = sessoes_ativas[sessao_id]
    sessao['driver'].quit()
    del sessoes_ativas[sessao_id]
    
    return {"mensagem": f"Sessão {sessao_id} encerrada com sucesso"}

@app.get("/sessoes")
async def listar_sessoes():
    return {
        "total": len(sessoes_ativas),
        "sessoes": list(sessoes_ativas.keys())
    }

if __name__ == "__main__":
    import uvicorn
    print("🚀 Iniciando API v2 com gestão de processos...")
    uvicorn.run(app, host="0.0.0.0", port=8001)
