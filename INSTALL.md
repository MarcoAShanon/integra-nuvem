# Guia de Instalação - INTEGRA-NUVEM

## 📋 Pré-requisitos

- Python 3.8 ou superior
- Google Chrome instalado
- ChromeDriver (incluído no projeto)
- Acesso aos sistemas governamentais (SEI, eSIPE, SIAPE)

## 🚀 Instalação

### Opção 1: Instalação em Modo de Desenvolvimento

Ideal para desenvolvimento e testes:

```bash
# 1. Clone ou navegue até o diretório do projeto
cd /root/integra-nuvem

# 2. Crie e ative o ambiente virtual (se ainda não existir)
python3 -m venv venv
source venv/bin/activate

# 3. Instale o pacote em modo editável
pip install -e .

# 4. Para desenvolvimento, instale também as dependências de dev
pip install -r requirements-dev.txt
```

### Opção 2: Instalação via pip (futuro)

Quando publicado no PyPI:

```bash
pip install integra-nuvem
```

### Opção 3: Instalação a partir do código fonte

```bash
# 1. Clone o repositório
git clone https://github.com/thelemarco/integra-nuvem.git
cd integra-nuvem

# 2. Instale
pip install .
```

## ⚙️ Configuração

### 1. Arquivo .env

Crie um arquivo `.env` na raiz do projeto:

```env
# Credenciais SEI
SEI_USUARIO=seu_email@exemplo.com
SEI_SENHA=sua_senha_segura
SEI_ORGAO=MGI

# Configurações do Sistema
HEADLESS_MODE=true
WINDOW_WIDTH=1920
WINDOW_HEIGHT=1080
TIMEOUT_PADRAO=10
```

### 2. ChromeDriver

O ChromeDriver deve estar em `/usr/local/bin/chromedriver`. Se não estiver:

```bash
# Extrair ChromeDriver incluído no projeto
cd /root/integra-nuvem
unzip chromedriver-v142.zip -d /usr/local/bin/
chmod +x /usr/local/bin/chromedriver
```

## ✅ Verificar Instalação

```bash
# Ativar ambiente virtual
source venv/bin/activate

# Testar importação
python -c "import integra_nuvem; print(integra_nuvem.__version__)"

# Verificar módulos
python -c "from integra_nuvem.sei import login; print('Módulo SEI OK')"
```

## 🧪 Executar Testes

```bash
# Testes individuais existentes
python test_sei_login.py
python test_controle_prazo.py

# Com pytest (após organizar testes)
pytest tests/
```

## 📚 Uso Básico

### Importar e usar o pacote:

```python
from integra_nuvem.sei import login, processos
from integra_nuvem.browser import chrome_config
import os

# Criar driver headless
driver = chrome_config.criar_driver_chrome()

# Fazer login
usuario = os.getenv("SEI_USUARIO")
senha = os.getenv("SEI_SENHA")
orgao = os.getenv("SEI_ORGAO")

resultado = login.fazer_login(driver, usuario, senha, orgao)

if resultado == "SUCESSO":
    # Listar processos
    lista = processos.listar_processos(driver)
    print(f"Encontrados {len(lista)} processos")
```

### Iniciar API REST:

```bash
# API v2.0.0 (recomendada)
python integra_nuvem/services/api_v2.py

# Acessar documentação interativa
# http://localhost:8000/docs
```

## 🐛 Solução de Problemas

### Erro: "chromedriver not found"
```bash
sudo cp chromedriver-linux64/chromedriver /usr/local/bin/
sudo chmod +x /usr/local/bin/chromedriver
```

### Erro: "Module not found"
```bash
# Reinstalar em modo editável
pip install -e .
```

### Erro: "Permission denied"
```bash
# Ajustar permissões
chmod +x /usr/local/bin/chromedriver
```

## 📖 Documentação

- **README.md**: Visão geral e estratégia de modularização
- **examples/**: Exemplos práticos de uso
- **API Docs**: http://localhost:8000/docs (quando API estiver rodando)

## 🤝 Contribuindo

1. Fork o projeto
2. Crie uma branch para sua feature
3. Faça commit das mudanças
4. Push para a branch
5. Abra um Pull Request

## 📧 Suporte

- **Email**: thelemarco@gmail.com
- **Issues**: GitHub Issues (quando disponível)
