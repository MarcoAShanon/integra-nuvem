# INTEGRA-NUVEM - Interface Web

Interface web para gerenciamento de automações do INTEGRA-NUVEM.

## 📁 Estrutura

```
web/
├── app.py                  # Servidor FastAPI principal
├── static/                 # Arquivos estáticos
│   ├── css/
│   │   ├── style.css       # Estilos globais
│   │   └── dashboard.css   # Estilos do dashboard
│   ├── js/
│   │   ├── api.js          # Cliente da API REST
│   │   ├── main.js         # Funções principais
│   │   └── dashboard.js    # Lógica do dashboard
│   └── img/                # Imagens
└── templates/              # Templates HTML
    ├── index.html          # Landing page
    └── dashboard.html      # Dashboard de controle
```

## 🚀 Como Executar

### 1. Ativar ambiente virtual

```bash
cd /root/integra-nuvem
source venv/bin/activate
```

### 2. Instalar dependências (se necessário)

```bash
pip install fastapi uvicorn python-multipart
```

### 3. Executar servidor

```bash
python web/app.py
```

### 4. Acessar no navegador

- **Landing Page:** http://localhost:8000
- **Dashboard:** http://localhost:8000/dashboard
- **API Docs:** http://localhost:8000/docs

## 🌐 Publicação no Domínio

### Opção 1: Nginx como Reverse Proxy

```nginx
server {
    listen 80;
    server_name integra.theleeducacao.com.br;

    location / {
        proxy_pass http://localhost:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

### Opção 2: Executar com domínio público

```bash
# Configurar para aceitar conexões externas
python web/app.py --host 0.0.0.0 --port 8000
```

### Opção 3: Systemd Service

Criar `/etc/systemd/system/integra-nuvem.service`:

```ini
[Unit]
Description=INTEGRA-NUVEM Web Service
After=network.target

[Service]
Type=simple
User=root
WorkingDirectory=/root/integra-nuvem/web
Environment="PATH=/root/integra-nuvem/venv/bin"
ExecStart=/root/integra-nuvem/venv/bin/python app.py
Restart=always

[Install]
WantedBy=multi-user.target
```

Ativar:
```bash
sudo systemctl daemon-reload
sudo systemctl enable integra-nuvem
sudo systemctl start integra-nuvem
sudo systemctl status integra-nuvem
```

## 📊 Funcionalidades

### Landing Page
- Apresentação do projeto
- Estatísticas em tempo real
- Documentação dos sistemas suportados
- Exemplos de uso da API

### Dashboard
- **Sessões:** Gerenciar sessões de login no SEI
- **Processos:** Listar e buscar processos
- **Prazos:** Definir e remover prazos
- **Documentos:** Capturar documentos (em desenvolvimento)
- **Configurações:** Configurações do sistema

## 🔧 Integração com o Pacote

O arquivo `web/app.py` atualmente usa dados simulados. Para integrar com o pacote real:

```python
# Substituir imports no app.py
from integra_nuvem.sei import login, processos, controle_prazos
from integra_nuvem.browser import chrome_config

# Usar funções reais ao invés de simuladas
driver = chrome_config.criar_driver_chrome()
resultado = login.fazer_login(driver, usuario, senha, orgao)
```

## 🎨 Personalização

### Cores
Editar `static/css/style.css`:
```css
:root {
    --primary-color: #0066cc;    /* Cor principal */
    --secondary-color: #28a745;  /* Cor secundária */
    /* ... */
}
```

### Logo
Adicionar logo em `static/img/logo.png` e atualizar HTML

## 📝 Notas

- A API está configurada para aceitar requisições de qualquer origem (CORS)
- Dados de sessão são armazenados em memória (será perdido ao reiniciar)
- Para produção, implementar autenticação de usuários
- Para produção, usar banco de dados para persistência

## 🔐 Segurança

**IMPORTANTE para produção:**
1. Implementar autenticação de usuários
2. Usar HTTPS (SSL/TLS)
3. Configurar CORS adequadamente
4. Implementar rate limiting
5. Validar todas as entradas
6. Usar variáveis de ambiente para credenciais

## 🐛 Troubleshooting

### Erro: "Address already in use"
```bash
# Verificar qual processo está usando a porta 8000
lsof -i :8000
# Matar o processo
kill -9 <PID>
```

### Erro: "Module not found"
```bash
# Garantir que está no ambiente virtual
source venv/bin/activate
# Reinstalar dependências
pip install -r requirements.txt
```

### Página não carrega
```bash
# Verificar se o servidor está rodando
curl http://localhost:8000
# Ver logs do servidor
```
