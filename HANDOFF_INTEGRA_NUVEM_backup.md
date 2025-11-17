# INTEGRA-NUVEM - Handoff de Continuidade

## 📋 Contexto do Projeto
Migração do sistema **INTEGRA** (RPA desktop) para execução em cloud via Docker na VPS Hostinger. Sistema automatiza interações com SEI, SIAPE, eSIAPE e SIGEPE do governo brasileiro. Iniciando testes com SEI (100% web, sem certificado digital).

## 🖥️ Ambiente VPS Hostinger
- **OS:** Ubuntu 24.04.3 LTS
- **Recursos:** 3.8GB RAM | 48GB disco (32GB livre)
- **Python:** 3.12.3 + pip 24.0
- **Docker:** Instalado e funcional
- **Portas em uso:** 
  - 80 (nginx)
  - 8000 (sistema_agendamento Python) 
  - 8080 (evolution-api Node.js)
  - 5432 (PostgreSQL)
  - 6379 (Redis)
- **Portas livres sugeridas:** 8001, 8002, 3000, 5000

## 💻 Projeto Desktop Original
- **Path:** `C:\Users\Thelemarco\PycharmProjects\integra`
- **Estrutura:** Pacote Python maduro com módulos sei, siape, esiape, browser
- **Tecnologias:** Selenium 4.15 com anti-detecção, PyQt5 para GUI
- **Arquitetura:** Orientada a objetos, bem estruturada

## 📂 Estado Atual na VPS

### Localização e Ativação
```bash
ssh root@srv1004270
cd /root/integra-nuvem
source venv/bin/activate
```

### Estrutura Criada
```
/root/integra-nuvem/
├── venv/           # Ambiente virtual Python
├── src/
│   ├── core/       # Lógica principal
│   ├── services/   # Serviços e APIs
│   ├── drivers/    # Configuração Selenium
│   └── utils/      # Utilitários
├── tests/          # Testes
├── config/         # Configurações
├── logs/           # Logs
└── docker/         # Dockerfiles
```

### Bibliotecas Instaladas
- selenium==4.15.0
- requests==2.31.0  
- python-dotenv==1.0.0

## 🎯 Próximos Passos

1. **Configurar Chrome Headless Docker**
   - Criar Dockerfile com Chrome + ChromeDriver
   - Configurar para modo headless sem GUI

2. **Adaptar Módulo SEI**
   - Portar `integra.sei.login` removendo dependências desktop
   - Ajustar para execução headless

3. **Criar API REST**
   - FastAPI na porta 8001
   - Endpoints para controlar automações

4. **Adaptar SeleniumSetup**
   - Remover pyautogui, pywinauto, PyQt5
   - Focar em execução server-side

5. **Teste Inicial**
   - Login no SEI
   - Captura de processos
   - Validar em ambiente cloud

## 🔧 Comandos Úteis

```bash
# Ver logs do Python em execução
ps aux | grep python

# Verificar portas em uso
sudo netstat -tlnp | grep LISTEN

# Ver estrutura do projeto
tree -L 2 /root/integra-nuvem

# Logs do Docker
docker ps
docker logs [container_id]
```

## ⚠️ Observações Importantes

- **Preferência:** Código Python com abordagem OOP
- **Idioma:** Interações em português brasileiro
- **Economia:** Minimizar geração de documentação extensa
- **Foco:** Testes graduais das limitações cloud vs desktop
