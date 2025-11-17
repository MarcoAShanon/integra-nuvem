# -*- coding: utf-8 -*-
"""
Script de teste para verificar os novos módulos.
"""
from integra.sei.core import IniciaProcessos, TipoAcesso
from integra.utils.tempo import TempoAleatorio

print("OK - Imports realizados com sucesso!")
print("\nClasses disponíveis:")
print("  - IniciaProcessos")
print("  - TipoAcesso") 
print("  - TempoAleatorio")

# Verifica métodos disponíveis
print("\nMétodos de IniciaProcessos:")
for metodo in [m for m in dir(IniciaProcessos) if not m.startswith('_')]:
    print(f"  - {metodo}")

print("\nOK - Modulos prontos para uso!")
