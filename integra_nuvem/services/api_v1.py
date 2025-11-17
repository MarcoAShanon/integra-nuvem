"""
API REST para controle das automações SEI
Permite executar automações via requisições HTTP
"""
from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from typing import Optional, Dict, Any
import sys
import os
import asyncio
from datetime import datetime

sys.path.append('/root/integra-nuvem')

from src.drivers.selenium_config import SeleniumConfig
from src.core.sei_login import LoginSEI, StatusLogin

# Criar aplicação FastAPI
app = FastAPI(
    title="INTEGRA-NUVEM API",
    description="API para automação do SEI em cloud",
    version="1.0.0"
)

# Armazenar sessões ativas
sessoes_ativas = {}

# Modelos de requisição/resposta
class LoginRequest(BaseModel):
    usuario: Optional[str] = None
    senha: Optional[str] = None
    usar_env: bool = True

class LoginResponse(BaseModel):
    sucesso: bool
    sessao_id: str
    mensagem: str
    url: Optional[str] = None

# Rotas da API
@app.get("/")
async def root():
    """Rota principal - informações da API"""
    return {
        "api": "INTEGRA-NUVEM",
        "versao": "1.0.0",
        "status": "online",
        "endpoints": [
            "/docs - Documentação interativa",
            "/login - Realizar login no SEI",
            "/status/{sessao_id} - Verificar status da sessão",
            "/logout/{sessao_id} - Encerrar sessão"
        ]
    }

@app.post("/login", response_model=LoginResponse)
async def login_sei(request: LoginRequest):
    """Realiza login no SEI e retorna ID da sessão"""
    try:
        # Criar driver
        config = SeleniumConfig()
        driver = config.criar_driver()
        
        # Configurar credenciais
        if not request.usar_env:
            if request.usuario and request.senha:
                os.environ['SEI_USUARIO'] = request.usuario
                os.environ['SEI_SENHA'] = request.senha
        
        # Realizar login
        login = LoginSEI(driver)
        status = login.logar()
        
        if status == StatusLogin.SUCESSO:
            # Gerar ID da sessão
            sessao_id = f"sei_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            
            # Armazenar sessão
            sessoes_ativas[sessao_id] = {
                'driver': driver,
                'login_time': datetime.now(),
                'url': driver.current_url
            }
            
            return LoginResponse(
                sucesso=True,
                sessao_id=sessao_id,
                mensagem="Login realizado com sucesso",
                url=driver.current_url
            )
        else:
            driver.quit()
            raise HTTPException(
                status_code=401,
                detail=f"Falha no login: {status.value}"
            )
            
    except Exception as e:
        if 'driver' in locals():
            driver.quit()
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/status/{sessao_id}")
async def verificar_sessao(sessao_id: str):
    """Verifica status de uma sessão ativa"""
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
    """Encerra uma sessão ativa"""
    if sessao_id not in sessoes_ativas:
        raise HTTPException(status_code=404, detail="Sessão não encontrada")
    
    sessao = sessoes_ativas[sessao_id]
    sessao['driver'].quit()
    del sessoes_ativas[sessao_id]
    
    return {"mensagem": f"Sessão {sessao_id} encerrada com sucesso"}

@app.get("/sessoes")
async def listar_sessoes():
    """Lista todas as sessões ativas"""
    return {
        "total": len(sessoes_ativas),
        "sessoes": list(sessoes_ativas.keys())
    }

# Evento de shutdown - fechar todas as sessões
@app.on_event("shutdown")
async def shutdown_event():
    """Fecha todas as sessões ao desligar a API"""
    for sessao_id, sessao in sessoes_ativas.items():
        try:
            sessao['driver'].quit()
        except:
            pass
    sessoes_ativas.clear()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)
