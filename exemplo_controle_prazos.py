# -*- coding: utf-8 -*-
"""
Exemplo de uso do módulo ControlePrazosSei.
"""
from selenium import webdriver
from selenium.webdriver.chrome.options import Options

# Imports da estrutura organizada
from integra.sei import ControlePrazosSei


def exemplo_definir_prazo(driver, dias: str = "30"):
    """
    Define um prazo em dias para um processo.
    
    Args:
        driver: Instância do WebDriver já autenticado no SEI
        dias: Número de dias do prazo (use "0" para excluir)
    """
    # Criar instância do controlador de prazos
    controlador = ControlePrazosSei(
        navegador=driver,
        prazo=dias
    )
    
    # Validar prazo antes de inserir
    if not controlador.validar_prazo():
        print("Prazo inválido: {}".format(dias))
        return False
    
    # Mostrar operação a ser realizada
    print("Operação: {}".format(controlador.obter_status_operacao()))
    
    # Inserir ou excluir prazo
    if controlador.inserir_prazo():
        print("Prazo processado com sucesso!")
        return True
    else:
        print("Erro ao processar prazo")
        return False


def exemplo_excluir_prazo(driver):
    """Exemplo para excluir um prazo existente."""
    return exemplo_definir_prazo(driver, "0")


def exemplo_prazo_urgente(driver):
    """Define um prazo urgente de 5 dias."""
    return exemplo_definir_prazo(driver, "5")


def exemplo_prazo_padrao(driver):
    """Define um prazo padrão de 30 dias."""
    return exemplo_definir_prazo(driver, "30")


def exemplo_com_validacao(driver, prazo_usuario: str):
    """
    Exemplo com validação completa do prazo.
    
    Args:
        driver: WebDriver autenticado
        prazo_usuario: Prazo informado pelo usuário
    """
    controlador = ControlePrazosSei(driver, prazo_usuario)
    
    # Usar método com validação integrada
    if controlador.definir_prazo_com_validacao():
        print("Sucesso: {}".format(controlador.obter_status_operacao()))
    else:
        print("Falha ao processar prazo")


if __name__ == "__main__":
    print("Exemplos de uso do ControlePrazosSei:")
    print("1. Definir prazo: ControlePrazosSei(driver, '30').inserir_prazo()")
    print("2. Excluir prazo: ControlePrazosSei(driver, '0').inserir_prazo()")
    print("3. Com validação: ControlePrazosSei(driver, '30').definir_prazo_com_validacao()")