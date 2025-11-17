---
name: integra-nuvem-handoff
description: Skill para continuidade do projeto INTEGRA-NUVEM - Migração de RPA desktop para cloud na VPS Hostinger
---

# INTEGRA-NUVEM - Handoff de Continuidade v2
## Status: API v2 com captura de processos SEI funcionando

## 📋 Contexto do Projeto
Migração do sistema **INTEGRA** (RPA desktop) para execução em cloud via Docker na VPS Hostinger. Sistema automatiza interações com SEI, SIAPE, eSIAPE e SIGEPE do governo brasileiro. SEI com login e captura de processos funcionando.

## 🖥️ Ambiente VPS Hostinger
- **OS:** Ubuntu 24.04.3 LTS
- **Recursos:** 3.8GB RAM | 48GB disco 
- **Python:** 3.12.3 + pip 24.0
- **Chrome:** 142.0.7444.162 headless funcionando
- **ChromeDriver:** 142.0.7444.162 compatível
- **Portas:** 8001 (API INTEGRA), 8000 (outro projeto), 8080 (Evolution)

## ✅ Implementações Concluídas

### Estrutura do Projeto
```
/root/integra-nuvem/
├── venv/                    # Ambiente virtual Python
├── src/
│   ├── core/
│   │   ├── sei_login.py    # Login SEI ✅
│   │   └── sei_processos_v2.py # Captura processos ✅
│   ├── drivers/
│   │   └── selenium_config.py # Chrome headless ✅
│   └── services/
│       └── api_v2.py        # API REST FastAPI ✅
├── .env                     # Credenciais SEI
└── test_*.py               # Scripts de teste
```

### API REST Endpoints (porta 8001)
- `POST /login` - Login no SEI
- `GET /processos/{sessao_id}` - Capturar processos  
- `GET /status/{sessao_id}` - Status da sessão
- `POST /logout/{sessao_id}` - Encerrar sessão
- `GET /sessoes` - Listar sessões ativas

## 🚀 Como Retomar

### Terminal 1 - API
```bash
ssh root@srv1004270
cd /root/integra-nuvem
source venv/bin/activate
python src/services/api_v2.py
```

### Terminal 2 - Comandos
```bash
ssh root@srv1004270
cd /root/integra-nuvem
source venv/bin/activate

# Testar API
curl http://localhost:8001

# Fazer login
curl -X POST http://localhost:8001/login \
  -H "Content-Type: application/json" \
  -d '{"usar_env": true}'
```

## 📊 Diagnóstico Recente
- 127 processos encontrados no SEI
- Formato capturado: `XXXXX.XXXXXX/XXXX-XX`
- Módulo `sei_processos_v2.py` com regex funcionando

## 🎯 Próximas Implementações
1. Abrir processo específico e extrair dados
2. Gerar relatórios dos processos
3. Dockerfile para containerização
4. Filas de tarefas com Celery/Redis
5. Integração com outros sistemas (SIAPE)

## 💡 Informações Técnicas
- **Selenium:** 4.15.0 com Chrome headless
- **FastAPI:** 0.104.1 + Uvicorn 0.24.0
- **Projeto desktop:** `C:\Users\Thelemarco\PycharmProjects\integra`
- **Preferências:** Python OOP, português BR

## 🔧 Resolução de Problemas
```bash
# Se Chrome travar
pkill chrome
pkill chromedriver

# Ver processos Python
ps aux | grep python

# Logs da API em background
nohup python src/services/api_v2.py > api.log 2>&1 &
tail -f api.log

# Documentação interativa
http://[IP-VPS]:8001/docs
```