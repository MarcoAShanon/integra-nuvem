"""
Módulo Utils - Utilitários Gerais
==================================

Funções utilitárias usadas em todo o projeto.

Módulos:
- tempo: Delays aleatórios e gerenciamento de tempo
- datas: Formatação e manipulação de datas
- formatadores: Formatação de valores (SIAPE, CPF, etc.)
- credenciais: Gerenciamento seguro de credenciais (criptografado)

Adaptado de: integra/utils/
"""

from .credenciais import CredencialManager, criar_gerenciador

__all__ = [
    "CredencialManager",
    "criar_gerenciador",
    # Adicionar conforme módulos forem adaptados
    # "delay_aleatorio",
    # "formatar_data",
    # "formatar_cpf",
]
