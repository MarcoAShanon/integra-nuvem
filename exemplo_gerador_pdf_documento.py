"""
Exemplo de uso do módulo GeradorPDFDocumento.

Este script demonstra como usar a classe GeradorPDFDocumento
para gerar PDFs de documentos do sistema SEI.
"""

from integra.sei import GeradorPDFDocumento, LoginSei
from integra.browser.setup import configurar_chrome


def callback_log(mensagem: str, tipo: str = "info"):
    """
    Callback simples para logging.
    
    Args:
        mensagem: Mensagem a ser exibida
        tipo: Tipo da mensagem (info, success, warning, error)
    """
    prefixo = {
        "info": "[INFO]",
        "success": "[OK]",
        "warning": "[AVISO]",
        "error": "[ERRO]"
    }.get(tipo, "[INFO]")
    
    print("{} {}".format(prefixo, mensagem))


def main():
    """Exemplo de uso do GeradorPDFDocumento."""
    
    # Configurar navegador
    driver = configurar_chrome()
    
    try:
        # 1. Fazer login no SEI
        callback_log("Iniciando login no SEI...")
        login = LoginSei(driver, callback_log=callback_log)
        
        if not login.fazer_login():
            callback_log("Falha no login", "error")
            return
        
        callback_log("Login realizado com sucesso!", "success")
        
        # 2. Navegar até o processo (implementar navegação conforme necessário)
        # ... código de navegação ...
        
        # 3. Gerar PDF do documento
        callback_log("\nIniciando geração de PDF...")
        
        gerador = GeradorPDFDocumento(
            navegador=driver,
            pasta_destino="./pdfs_gerados",  # Pasta onde será salvo
            documento="Nota Técnica",  # Texto parcial do documento
            protocolo="1234567",  # Protocolo para nomeação
            callback_log=callback_log
        )
        
        # Gerar o PDF
        arquivo_final = gerador.gerar_pdf()
        
        if arquivo_final:
            callback_log("\nPDF gerado com sucesso!", "success")
            callback_log("Arquivo: {}".format(arquivo_final))
        else:
            callback_log("\nFalha ao gerar PDF", "error")
    
    except Exception as e:
        callback_log("Erro durante execução: {}".format(e), "error")
        import traceback
        traceback.print_exc()
    
    finally:
        # Aguardar antes de fechar
        input("\nPressione ENTER para fechar o navegador...")
        driver.quit()


if __name__ == "__main__":
    main()
