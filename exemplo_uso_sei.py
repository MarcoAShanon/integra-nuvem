# -*- coding: utf-8 -*-
"""
Exemplo de uso do módulo IniciaProcessos com a nova estrutura.
"""
from selenium import webdriver
from selenium.webdriver.chrome.options import Options

# Imports da nova estrutura organizad
from integra.sei import IniciaProcessos, TipoAcesso
from integra.utils.tempo import TempoAleatorio


def exemplo_criar_processo():
    """Exemplo de criação de processo no SEI."""
    
    # Configuração do navegador
    chrome_options = Options()
    chrome_options.add_argument('--disable-blink-features=AutomationControlled')
    chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
    chrome_options.add_experimental_option('useAutomationExtension', False)
    
    # Inicializa o navegador
    driver = webdriver.Chrome(options=chrome_options)
    
    try:
        # Navegar para o SEI (ajuste a URL conforme necessário)
        # driver.get("https://sei.exemplo.gov.br")
        
        # Criar instância do iniciador de processos
        iniciador = IniciaProcessos(
            navegador=driver,
            especificacao="Processo de Teste - Integração Automatizada",
            classificacao="100.01 - Administração Geral",
            interessado="João da Silva",
            observacao="Processo criado via automação INTEGRA v3.7+",
            tipo="Arrecadação: Cobrança"
        )
        
        # Iniciar o processo
        sucesso = iniciador.iniciar_processo()
        
        if sucesso:
            print("Processo criado com sucesso!")
        else:
            print("Erro ao criar processo")
            
    finally:
        # driver.quit()
        pass


# Exemplo de uso direto do TipoAcesso
def exemplo_tipo_acesso(driver):
    """Exemplo de configuração de tipo de acesso."""
    configurador = TipoAcesso(driver)
    
    # Configura acesso restrito
    if configurador.escolher_acesso("Informação Pessoal (Art. 31 da Lei nº 12.527/2011)"):
        print("Tipo de acesso configurado!")
    else:
        print("Erro ao configurar tipo de acesso")


if __name__ == "__main__":
    # exemplo_criar_processo()
    print("Exemplos prontos para uso!")
    print("\nNova estrutura de imports:")
    print("  from integra.sei import IniciaProcessos, TipoAcesso")
    print("  from integra.utils.tempo import TempoAleatorio")