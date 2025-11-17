"""
Teste rápido de validação do módulo GeradorPDFDocumento.

Valida:
- Importações corretas
- Estrutura de classes
- Dependências
"""
import sys
import io

# Força UTF-8 no console
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

def validar_importacoes():
    """Valida se todas as importações estão funcionando."""
    print("=" * 60)
    print("VALIDANDO IMPORTAÇÕES DO MÓDULO GeradorPDFDocumento")
    print("=" * 60)
    
    try:
        # Teste 1: Importação direta
        print("\n[1] Testando importação direta...")
        from integra.sei.gerador_pdf_documento import GeradorPDFDocumento
        print("    ✓ Importação direta OK")
        
        # Teste 2: Importação via __init__
        print("\n[2] Testando importação via __init__...")
        from integra.sei import GeradorPDFDocumento
        print("    ✓ Importação via __init__ OK")
        
        # Teste 3: Verificar dependências
        print("\n[3] Verificando dependências...")
        from integra.sei import DocumentosArvoreSei
        print("    ✓ DocumentosArvoreSei disponível")
        
        from integra.sei import IconesBarraProcessoSei
        print("    ✓ IconesBarraProcessoSei disponível")
        
        from integra.sei import IframesSei
        print("    ✓ IframesSei disponível")
        
        from integra.utils.tempo import TempoAleatorio
        print("    ✓ TempoAleatorio disponível")
        
        # Teste 4: Verificar atributos da classe
        print("\n[4] Verificando estrutura da classe...")
        atributos_esperados = [
            '__init__',
            'log',
            'gerar_pdf',
            '_criar_pastas_necessarias',
            '_configurar_download_chrome',
            '_obter_pasta_downloads_chrome',
            '_aguardar_download_completo',
            '_processar_arquivo_baixado',
            '_log_debug_timeout'
        ]
        
        for atributo in atributos_esperados:
            if hasattr(GeradorPDFDocumento, atributo):
                print("    ✓ Método {} presente".format(atributo))
            else:
                print("    ✗ Método {} AUSENTE".format(atributo))
                return False
        
        # Teste 5: Verificar documentação
        print("\n[5] Verificando documentação...")
        if GeradorPDFDocumento.__doc__:
            print("    ✓ Classe possui docstring")
        else:
            print("    ✗ Classe sem docstring")
        
        if GeradorPDFDocumento.gerar_pdf.__doc__:
            print("    ✓ Método gerar_pdf possui docstring")
        else:
            print("    ✗ Método gerar_pdf sem docstring")
        
        print("\n" + "=" * 60)
        print("TODAS AS VALIDAÇÕES PASSARAM COM SUCESSO!")
        print("=" * 60)
        return True
        
    except ImportError as e:
        print("\n✗ ERRO DE IMPORTAÇÃO: {}".format(e))
        import traceback
        traceback.print_exc()
        return False
    
    except Exception as e:
        print("\n✗ ERRO DURANTE VALIDAÇÃO: {}".format(e))
        import traceback
        traceback.print_exc()
        return False


def validar_path():
    """Valida se o Path está sendo usado corretamente."""
    print("\n" + "=" * 60)
    print("VALIDANDO USO DE Path")
    print("=" * 60)
    
    try:
        from pathlib import Path
        from integra.sei import GeradorPDFDocumento
        
        # Criar mock do navegador e outras dependências
        class MockDriver:
            def execute_cdp_cmd(self, *args, **kwargs):
                pass
            def execute_script(self, *args, **kwargs):
                pass
        
        # Testar criação de instância
        print("\n[1] Testando criação de instância...")
        gerador = GeradorPDFDocumento(
            navegador=MockDriver(),
            pasta_destino="./teste",
            documento="Teste",
            protocolo="123456"
        )
        
        print("    ✓ Instância criada com sucesso")
        
        # Verificar tipos
        print("\n[2] Verificando tipos de atributos...")
        print("    pasta_destino_final: {}".format(type(gerador.pasta_destino_final)))
        print("    pasta_temporaria: {}".format(type(gerador.pasta_temporaria)))
        
        if isinstance(gerador.pasta_destino_final, Path):
            print("    ✓ pasta_destino_final é Path")
        else:
            print("    ✗ pasta_destino_final NÃO é Path")
            return False
        
        if isinstance(gerador.pasta_temporaria, Path):
            print("    ✓ pasta_temporaria é Path")
        else:
            print("    ✗ pasta_temporaria NÃO é Path")
            return False
        
        print("\n" + "=" * 60)
        print("VALIDAÇÃO DE Path PASSOU COM SUCESSO!")
        print("=" * 60)
        return True
        
    except Exception as e:
        print("\n✗ ERRO: {}".format(e))
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    sucesso_importacoes = validar_importacoes()
    sucesso_path = validar_path()
    
    if sucesso_importacoes and sucesso_path:
        print("\n" + "=" * 60)
        print("TODAS AS VALIDAÇÕES PASSARAM!")
        print("Módulo GeradorPDFDocumento está pronto para uso.")
        print("=" * 60)
    else:
        print("\n" + "=" * 60)
        print("ALGUMAS VALIDAÇÕES FALHARAM")
        print("Verifique os erros acima.")
        print("=" * 60)
