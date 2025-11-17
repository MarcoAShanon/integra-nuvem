# Exemplos de Uso - INTEGRA-NUVEM

Esta pasta contém exemplos práticos de como usar o pacote `integra-nuvem`.

## Arquivos Disponíveis

### exemplo_uso_sei.py
Demonstra o uso básico das funcionalidades de automação do SEI:
- Login no sistema
- Listagem de processos
- Controle de prazos
- Uso via API REST

## Como Executar

1. Configure o arquivo `.env` na raiz do projeto:
```env
SEI_USUARIO=seu_email@exemplo.com
SEI_SENHA=sua_senha
SEI_ORGAO=MGI
```

2. Instale o pacote em modo de desenvolvimento:
```bash
pip install -e .
```

3. Execute os exemplos:
```bash
python examples/exemplo_uso_sei.py
```

## Estrutura Recomendada

Ao usar o pacote em seus próprios projetos:

```python
from integra_nuvem.sei import login, processos, controle_prazos
from integra_nuvem.browser import chrome_config
from integra_nuvem.utils import tempo

# Criar driver
driver = chrome_config.criar_driver_chrome()

# Fazer login
login.fazer_login(driver, usuario, senha, orgao)

# Usar funcionalidades
lista = processos.listar_processos(driver)
```

## Contribuindo com Exemplos

Para adicionar novos exemplos:
1. Crie um arquivo `exemplo_*.py`
2. Documente claramente o propósito
3. Inclua comentários explicativos
4. Atualize este README
