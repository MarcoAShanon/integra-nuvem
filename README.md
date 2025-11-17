# INTEGRA

Pacote Python para automação e integração entre sistemas governamentais brasileiros.

## Descrição

O INTEGRA é um pacote core que centraliza funcionalidades comuns para automações de processos, integrando sistemas como SEI (Sistema Eletrônico de Informações), SIAPE, eSIAPE, SIGEPE e outros.

## Instalação

### Modo Desenvolvimento (recomendado durante desenvolvimento)
```bash
pip install -e .
Instalação Normal
bashpip install .
Uso Básico
pythonfrom integra import SEIGeral, ModSiape
from integra.comum import criar_logger

# Configurar logger
logger = criar_logger("minha_automacao")

# Usar seus módulos
# ... seu código aqui
Estrutura
integra/
├── sei_geral.py          # Automação SEI
├── mod_siape.py          # Integração SIAPE
└── comum/
    ├── logger.py         # Sistema de logs
    ├── integracao.py     # Base para integrações
    └── validacao.py      # Validadores
Versionamento
O projeto segue Semantic Versioning:

MAJOR: Mudanças incompatíveis na API
MINOR: Novas funcionalidades compatíveis
PATCH: Correções de bugs

Requisitos

Python >= 3.8
Dependências listadas em requirements.txt

Autor
Desenvolvido para automações internas
