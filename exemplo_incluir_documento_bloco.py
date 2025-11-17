# -*- coding: utf-8 -*-
"""
Exemplo de uso do módulo IncluirDocumentoBloco.

Este script demonstra como incluir documentos em blocos de assinatura no SEI.
"""

from selenium import webdriver
from integra.sei import IncluirDocumentoBloco


def exemplo_inclusao_bloco():
    """Exemplo de uso básico do IncluirDocumentoBloco."""
    
    # Configurar WebDriver (exemplo com Chrome)
    driver = webdriver.Chrome()
    
    try:
        # Dados de exemplo
        protocolos = [
            '14022.014588/2024-11',
            '14022.014589/2024-11',
            '14022.014590/2024-11'
        ]
        documento = 'Nota Técnica 12345678'
        bloco = '123'  # ID do bloco de assinatura
        
        # Função callback para logging
        def meu_log(mensagem, tipo):
            print("[{}] {}".format(tipo.upper(), mensagem))
        
        # Criar instância do inclusor
        inclusor = IncluirDocumentoBloco(
            driver=driver,
            protocolos=protocolos,
            documento=documento,
            bloco=bloco,
            callback_log=meu_log
        )
        
        # Executar inclusão
        sucesso = inclusor.incluir_documento_bloco()
        
        if sucesso:
            print("✅ Documentos incluídos no bloco com sucesso!")
        else:
            print("❌ Erro ao incluir documentos no bloco")
            
    finally:
        driver.quit()


def exemplo_integracao_automacao():
    """Exemplo de integração com sistema de automação."""
    
    # Simulação de integração com LancamentoModulo ou ExanteAutomacao
    class MinhaAutomacao:
        def __init__(self, driver):
            self.driver = driver
            
        def log(self, mensagem, tipo):
            """Método de log da automação."""
            print("[AUTOMACAO] [{}] {}".format(tipo, mensagem))
        
        def incluir_em_bloco(self, protocolos, documento, bloco):
            """Inclui documentos em bloco usando o módulo."""
            inclusor = IncluirDocumentoBloco(
                driver=self.driver,
                protocolos=protocolos,
                documento=documento,
                bloco=bloco,
                callback_log=self.log  # Usa o log da automação
            )
            
            return inclusor.incluir_documento_bloco()
    
    # Uso
    driver = webdriver.Chrome()
    try:
        automacao = MinhaAutomacao(driver)
        sucesso = automacao.incluir_em_bloco(
            protocolos=['14022.014588/2024-11'],
            documento='Nota Técnica 12345678',
            bloco='123'
        )
        return sucesso
    finally:
        driver.quit()


if __name__ == '__main__':
    # Executar exemplo básico
    exemplo_inclusao_bloco()
