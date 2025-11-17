# Configuração do Subdomínio integra.theleducacao.com.br

## 📋 Passo a Passo - Configuração na Hostinger

### 1. Acessar o Painel DNS da Hostinger

1. Faça login no painel da Hostinger: https://hpanel.hostinger.com
2. Vá em **Domínios** → Selecione **theleducacao.com.br**
3. Clique em **DNS / Nameservers**

### 2. Adicionar Registro DNS Tipo A

Adicione um novo registro DNS com as seguintes informações:

```
Tipo:     A
Nome:     integra
Aponta para: [IP DO SEU VPS]
TTL:      3600 (ou deixe padrão)
```

**Como encontrar o IP do VPS:**
```bash
curl ifconfig.me
```

### 3. Aguardar Propagação DNS

A propagação DNS pode levar de alguns minutos até 48 horas (geralmente 10-30 minutos).

**Verificar propagação:**
```bash
# No terminal
nslookup integra.theleducacao.com.br

# Ou online
# https://dnschecker.org
```

## 🚀 Ativação do Serviço

Após configurar o DNS, ative o serviço:

### 1. Recarregar o Nginx

```bash
sudo systemctl reload nginx
```

### 2. Iniciar o serviço INTEGRA-NUVEM

```bash
# Iniciar
sudo systemctl start integra-nuvem

# Verificar status
sudo systemctl status integra-nuvem

# Ver logs
sudo journalctl -u integra-nuvem -f
```

### 3. Testar Localmente

Antes de testar o domínio, teste localmente:

```bash
# Testar se o serviço está respondendo
curl http://localhost:8001

# Testar se o Nginx está proxy passando
curl -H "Host: integra.theleducacao.com.br" http://localhost
```

## ✅ Verificação

Após a propagação DNS, acesse:

- **Landing Page:** http://integra.theleducacao.com.br
- **Dashboard:** http://integra.theleducacao.com.br/dashboard
- **API Docs:** http://integra.theleducacao.com.br/docs

## 🔒 Configurar SSL/HTTPS (Recomendado)

### Opção 1: Certbot (Let's Encrypt - Gratuito)

```bash
# Instalar Certbot
sudo apt install certbot python3-certbot-nginx -y

# Obter certificado SSL
sudo certbot --nginx -d integra.theleducacao.com.br

# Renovação automática já está configurada
sudo certbot renew --dry-run
```

### Opção 2: SSL da Hostinger

Se tiver SSL da Hostinger, configure manualmente:

1. Baixe os certificados do painel da Hostinger
2. Coloque em `/etc/ssl/certs/integra.theleducacao.com.br/`
3. Atualize o Nginx:

```nginx
server {
    listen 443 ssl;
    server_name integra.theleducacao.com.br;

    ssl_certificate /etc/ssl/certs/integra.theleducacao.com.br/certificate.crt;
    ssl_certificate_key /etc/ssl/certs/integra.theleducacao.com.br/private.key;

    location / {
        proxy_pass http://localhost:8001;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection 'upgrade';
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_cache_bypass $http_upgrade;
    }
}

server {
    listen 80;
    server_name integra.theleducacao.com.br;
    return 301 https://$server_name$request_uri;
}
```

## 🛠️ Comandos Úteis

```bash
# Gerenciar serviço integra-nuvem
sudo systemctl start integra-nuvem      # Iniciar
sudo systemctl stop integra-nuvem       # Parar
sudo systemctl restart integra-nuvem    # Reiniciar
sudo systemctl status integra-nuvem     # Ver status

# Ver logs em tempo real
sudo journalctl -u integra-nuvem -f

# Ver últimas 100 linhas de log
sudo journalctl -u integra-nuvem -n 100

# Testar configuração do Nginx
sudo nginx -t

# Recarregar Nginx
sudo systemctl reload nginx

# Verificar portas em uso
sudo lsof -i :8001
sudo netstat -tulpn | grep 8001
```

## 🔍 Troubleshooting

### Problema: Domínio não resolve

```bash
# Verificar DNS
nslookup integra.theleducacao.com.br
dig integra.theleducacao.com.br

# Verificar se está apontando para o IP correto
ping integra.theleducacao.com.br
```

### Problema: Erro 502 Bad Gateway

```bash
# Verificar se o serviço está rodando
sudo systemctl status integra-nuvem

# Ver logs de erro
sudo journalctl -u integra-nuvem -n 50

# Verificar se a porta 8001 está em uso
sudo lsof -i :8001
```

### Problema: Erro 404

```bash
# Verificar configuração do Nginx
sudo nginx -t

# Ver configuração ativa
cat /etc/nginx/sites-enabled/integra.theleducacao.com.br

# Recarregar Nginx
sudo systemctl reload nginx
```

### Problema: Serviço não inicia

```bash
# Ver erro detalhado
sudo journalctl -u integra-nuvem -n 50 --no-pager

# Verificar permissões
ls -la /root/integra-nuvem/web/app.py

# Testar execução manual
cd /root/integra-nuvem
source venv/bin/activate
python web/app.py
```

## 📊 Estrutura Atual

```
Navegador
    ↓
integra.theleducacao.com.br (DNS)
    ↓
Nginx (porta 80/443)
    ↓
Proxy Pass → localhost:8001
    ↓
INTEGRA-NUVEM FastAPI (porta 8001)
    ↓
Pacote integra_nuvem
```

## 📝 Resumo de Portas

| Serviço | Porta | Domínio |
|---------|-------|---------|
| Pro-Saude | 8000 | prosaude.theleducacao.com.br |
| INTEGRA-NUVEM | 8001 | integra.theleducacao.com.br |

## 🎯 Próximos Passos

1. ✅ Configurar DNS na Hostinger
2. ✅ Aguardar propagação (10-30 min)
3. ✅ Iniciar serviço
4. ✅ Testar acesso
5. 🔒 Configurar SSL/HTTPS
6. 🔐 Implementar autenticação (opcional)
