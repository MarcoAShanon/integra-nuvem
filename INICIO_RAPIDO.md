# INTEGRA-NUVEM - Início Rápido 🚀

## ⚡ Testar Localmente AGORA

```bash
# 1. Ativar ambiente virtual
cd /root/integra-nuvem
source venv/bin/activate

# 2. Executar servidor
python web/app.py

# 3. Acessar no navegador
# http://localhost:8001
# http://localhost:8001/dashboard
```

## 🌐 Publicar no Domínio

### Passo 1: Configurar DNS na Hostinger

1. Acesse: https://hpanel.hostinger.com
2. Domínios → **theleducacao.com.br** → **DNS/Nameservers**
3. Adicione registro:
   - **Tipo:** A
   - **Nome:** integra
   - **Aponta para:** 145.223.95.35
   - **TTL:** 3600

### Passo 2: Aguardar Propagação (10-30 min)

Verificar:
```bash
nslookup integra.theleducacao.com.br
```

### Passo 3: Iniciar Serviço

```bash
sudo systemctl start integra-nuvem
sudo systemctl status integra-nuvem
```

### Passo 4: Acessar

- http://integra.theleducacao.com.br
- http://integra.theleducacao.com.br/dashboard

## 📝 Configurações Já Realizadas

✅ Nginx configurado (porta 8001)
✅ Systemd service criado
✅ Auto-start habilitado

## 🔧 Gerenciar Serviço

```bash
sudo systemctl start integra-nuvem      # Iniciar
sudo systemctl stop integra-nuvem       # Parar
sudo systemctl restart integra-nuvem    # Reiniciar
sudo systemctl status integra-nuvem     # Ver status
sudo journalctl -u integra-nuvem -f     # Ver logs
```

## 🔒 Próximo: Configurar HTTPS

Ver: `CONFIGURACAO_DOMINIO.md`
