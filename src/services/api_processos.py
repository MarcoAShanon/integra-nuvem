"""
Extensão da API com endpoints para gerenciar processos
"""
from fastapi import HTTPException
from typing import List, Dict
import sys
sys.path.append('/root/integra-nuvem')

from src.core.sei_processos import ProcessosSEI

def adicionar_rotas_processos(app, sessoes_ativas):
    """Adiciona rotas de processos à API principal"""
    
    @app.get("/processos/{sessao_id}")
    async def capturar_processos(sessao_id: str):
        """Captura todos os processos visíveis na sessão"""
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
        """Conta processos atribuídos ao usuário"""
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
        """Busca e abre um processo específico"""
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
