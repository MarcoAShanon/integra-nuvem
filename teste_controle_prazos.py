# -*- coding: utf-8 -*-
"""
Teste unitário do módulo ControlePrazosSei.
"""
from integra.sei import ControlePrazosSei


def testar_validacao_prazos():
    """Testa a validação de diferentes prazos."""
    
    class MockDriver:
        """Driver mock para testes."""
        pass
    
    driver = MockDriver()
    
    # Testes de validação
    testes = [
        ("30", True, "Prazo válido de 30 dias"),
        ("0", True, "Exclusão de prazo (0)"),
        ("9999", True, "Prazo máximo permitido"),
        ("10000", False, "Prazo acima do máximo"),
        ("-1", False, "Prazo negativo"),
        ("abc", False, "Prazo não numérico"),
        ("", False, "Prazo vazio"),
    ]
    
    print("Testando validação de prazos:")
    print("-" * 40)
    
    for prazo, esperado, descricao in testes:
        controlador = ControlePrazosSei(driver, prazo)
        resultado = controlador.validar_prazo()
        status = "OK" if resultado == esperado else "ERRO"
        print("{} {} - {}".format(status, descricao, prazo))
    
    print("-" * 40)
    
    # Teste de descrição de operação
    print("\nTestando descrições de operação:")
    print("-" * 40)
    
    controlador_excluir = ControlePrazosSei(driver, "0")
    print("Prazo '0': {}".format(controlador_excluir.obter_status_operacao()))
    
    controlador_definir = ControlePrazosSei(driver, "15")
    print("Prazo '15': {}".format(controlador_definir.obter_status_operacao()))
    
    print("-" * 40)
    print("Testes concluídos!")


if __name__ == "__main__":
    testar_validacao_prazos()