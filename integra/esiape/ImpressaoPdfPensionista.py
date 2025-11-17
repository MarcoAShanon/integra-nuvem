# -*- coding: utf-8 -*-
"""
Modulo: ImpressaoPdfPensionista
Versao adaptada da classe GeraPdfDadosBeneficio que FUNCIONA
Usa o padrao: 8 TABs + janela "Salvar como"
"""

import time
import re
import sys
from pathlib import Path
from pywinauto.application import Application


class ImpressaoPdfPensionista:
    """Gera PDF de dados de pensionista usando pywinauto com janela Salvar como"""
    
    def __init__(self, driver, matricula, numero_processo, callback_log=None):
        """
        Args:
            driver: Instancia do WebDriver
            matricula: Matricula do pensionista
            numero_processo: Numero do processo (para nome do arquivo)
            callback_log: Funcao de callback para logs
        """
        self.driver = driver
        self.matricula = matricula
        self.numero_processo = numero_processo
        self.callback_log = callback_log
        self.caminho_pdf_gerado = None
    
    def log(self, mensagem, nivel="info"):
        """Helper para log"""
        if self.callback_log:
            self.callback_log(mensagem, nivel)
        else:
            print("[{}] {}".format(nivel.upper(), mensagem))
    
    def gerar_pdf(self):
        """
        Gera o PDF dos dados do pensionista.
        NOVA ABORDAGEM: Trabalha com nova aba (nao popup)
        
        Returns:
            str: Caminho do PDF gerado ou None se falhar
        """
        
        try:
            self.log("=" * 60)
            self.log("INICIANDO GERACAO DE PDF - NOVA ABA")
            self.log("=" * 60)
            
            # PASSO 1: Capturar handles antes
            self.log("Passo 1/6: Capturando handles atuais...")
            handles_antes = self.driver.window_handles
            handle_principal = self.driver.current_window_handle
            self.log("   Handles antes: {}".format(len(handles_antes)))
            
            # PASSO 2: Aguardar popup/janela abrir
            self.log("Passo 2/6: Aguardando popup/janela abrir...")
            time.sleep(3)
            
            # PASSO 3: Verificar se abriu nova aba Selenium OU janela Windows
            self.log("Passo 3/6: Verificando tipo de janela...")
            handles_depois = self.driver.window_handles
            self.log("   Handles Selenium depois: {}".format(len(handles_depois)))
            
            nova_aba_selenium = len(handles_depois) > len(handles_antes)
            
            if nova_aba_selenium:
                self.log("   [DETECTADO] Nova aba do Selenium!")
                nova_aba = [h for h in handles_depois if h not in handles_antes][0]
                self.driver.switch_to.window(nova_aba)
                time.sleep(2)
            else:
                self.log("   [DETECTADO] Janela Windows nativa (nao aba Selenium)")
                # Nao precisa trocar de aba
            
            # PASSO 4: Usar pywinauto para conectar a janela (aba ou popup)
            self.log("Passo 4/6: Conectando via pywinauto...")
            
            # Usar padrao do codigo que FUNCIONA: popupdbquerypdf
            titulo_pattern = re.compile(r"esiape\.sigepe\.gov\.br.*popupdbquerypdf", re.IGNORECASE)
            
            try:
                app = Application(backend="uia").connect(title_re=titulo_pattern, timeout=10)
                janela = app.window(title_re=titulo_pattern)
            except Exception as e:
                self.log("   Falha com padrao especifico, tentando generico...", "warning")
                titulo_pattern = re.compile(r"esiape\.sigepe\.gov\.br.*", re.IGNORECASE)
                app = Application(backend="uia").connect(title_re=titulo_pattern, timeout=10)
                janela = app.window(title_re=titulo_pattern)
            
            self.log("   [OK] Janela encontrada!")
            self.log("   Titulo: {}".format(janela.window_text()[:80]))
            
            janela.set_focus()
            time.sleep(1)
            
            # PASSO 5: Clicar no botao "Abrir" via Selenium (pagina intermediaria ChromeDriver)
            self.log("Passo 5/8: Detectando botao 'Abrir' na pagina...")
            
            # Verificar se ainda temos handles Selenium disponiveis
            if nova_aba_selenium:
                self.log("   Tentando clicar no botao via Selenium...")
                try:
                    from selenium.webdriver.common.by import By
                    from selenium.webdriver.support.ui import WebDriverWait
                    from selenium.webdriver.support import expected_conditions as EC
                    
                    # Procurar botao "Abrir"
                    botao_abrir = WebDriverWait(self.driver, 5).until(
                        EC.element_to_be_clickable((By.XPATH, "//button[contains(text(), 'Abrir')]"))
                    )
                    botao_abrir.click()
                    self.log("   Botao 'Abrir' clicado via Selenium!")
                    time.sleep(3)  # Aguardar PDF carregar
                except Exception as e:
                    self.log("   Botao nao encontrado via Selenium: {}".format(str(e)[:80]), "warning")
                    self.log("   Tentando via keyboard...", "warning")
            
            # Fallback: usar keyboard se Selenium falhar
            self.log("Passo 6/8: Navegando com keyboard...")
            
            import keyboard
            
            # Garantir foco na janela
            janela.set_focus()
            time.sleep(0.5)
            
            # Pressionar ENTER para clicar no botao "Abrir" (se ainda estiver visivel)
            keyboard.press_and_release('enter')
            self.log("   ENTER enviado (botao Abrir)...")
            time.sleep(3)  # Aguardar PDF carregar
            
            # PASSO 7: Navegar com TABs no visualizador de PDF
            self.log("Passo 7/8: Navegando com 10 TABs...")
            
            # Enviar TABs (10 para pensionistas = botao Imprimir com download automatico)
            for i in range(10):
                keyboard.press_and_release('tab')
                time.sleep(0.15)
            
            self.log("   Pressionando ENTER para download...")
            time.sleep(0.3)
            keyboard.press_and_release('enter')
            self.log("   ENTER enviado!")
            
            # PASSO 8: Aguardar DOWNLOAD COMPLETAR antes de fechar janela
            self.log("Passo 8/8: Aguardando download automatico...")
            
            # Aguardar arquivo aparecer e download completar
            self.log("   Aguardando arquivo em temporario/...")
            
            # Pasta temporario do SeleniumSetup
            if getattr(sys, 'frozen', False):
                base_path = Path(sys.executable).parent
            else:
                base_path = Path.cwd()
            
            pasta_temp = base_path / "temporario"
            arquivo_temp = pasta_temp / "StartDynamicContent.pdf"
            
            # DEBUG: Mostrar caminho esperado
            self.log("   Caminho esperado: {}".format(arquivo_temp))
            self.log("   Pasta temporario existe: {}".format(pasta_temp.exists()))
            
            # Listar arquivos na pasta temporario antes
            if pasta_temp.exists():
                arquivos_antes = list(pasta_temp.glob("*"))
                self.log("   Arquivos na pasta ANTES: {}".format(len(arquivos_antes)))
                for arq in arquivos_antes:
                    self.log("      - {}".format(arq.name))
            
            # Aguardar ate 20s pelo arquivo (aumentado de 15s)
            timeout = 20
            inicio = time.time()
            arquivo_encontrado = False
            while (time.time() - inicio) < timeout:
                if arquivo_temp.exists():
                    self.log("   [OK] PDF encontrado em {:.1f}s!".format(time.time() - inicio))
                    arquivo_encontrado = True
                    break
                time.sleep(0.5)
            
            # DEBUG: Listar arquivos na pasta temporario depois
            if pasta_temp.exists():
                arquivos_depois = list(pasta_temp.glob("*"))
                self.log("   Arquivos na pasta DEPOIS: {}".format(len(arquivos_depois)))
                for arq in arquivos_depois:
                    self.log("      - {}".format(arq.name))
            
            # DEBUG: Verificar outras possiveis localizacoes de download
            self.log("   Verificando outras localizacoes possiveis...")
            
            # Downloads do usuario
            downloads_usuario = Path.home() / "Downloads"
            if downloads_usuario.exists():
                pdfs_downloads = list(downloads_usuario.glob("StartDynamicContent*.pdf"))
                if pdfs_downloads:
                    self.log("   ENCONTRADO em Downloads do usuario: {}".format(len(pdfs_downloads)))
                    for pdf in pdfs_downloads:
                        self.log("      - {} ({:.1f}s atras)".format(
                            pdf.name,
                            time.time() - pdf.stat().st_mtime
                        ))
            
            # Desktop
            desktop = Path.home() / "Desktop"
            if desktop.exists():
                pdfs_desktop = list(desktop.glob("StartDynamicContent*.pdf"))
                if pdfs_desktop:
                    self.log("   ENCONTRADO no Desktop: {}".format(len(pdfs_desktop)))
                    for pdf in pdfs_desktop:
                        self.log("      - {}".format(pdf.name))
            
            # Fechar janela APENAS APOS confirmar arquivo existe
            self.log("   Fechando janela popup...")
            try:
                janela.set_focus()
                janela.close()
            except Exception as e:
                self.log("   Aviso ao fechar: {}".format(str(e)[:80]), "warning")
            
            if nova_aba_selenium:
                try:
                    self.driver.switch_to.window(handle_principal)
                except:
                    pass
            
            if not arquivo_encontrado:
                self.log("PDF nao foi baixado apos {}s!".format(timeout), "error")
                return None
            
            # Aguardar download finalizar (tamanho estavel)
            self.log("   Verificando download completo...")
            tamanho_anterior = 0
            for _ in range(10):
                tamanho_atual = arquivo_temp.stat().st_size
                if tamanho_atual == tamanho_anterior and tamanho_atual > 0:
                    break
                tamanho_anterior = tamanho_atual
                time.sleep(0.5)
            
            # Mover para pasta de destino
            if self.numero_processo:
                numero_normalizado = self.numero_processo.replace('/', '_')
                pasta_destino = base_path / "documentos" / "saida" / numero_normalizado
            else:
                pasta_destino = base_path / "documentos" / "saida" / "sem_processo"
            
            pasta_destino.mkdir(parents=True, exist_ok=True)
            
            arquivo_nome = "dados_pensionista_{}.pdf".format(self.matricula)
            caminho_completo = pasta_destino / arquivo_nome
            
            self.log("   Movendo para: {}".format(caminho_completo))
            
            import shutil
            shutil.move(str(arquivo_temp), str(caminho_completo))
            
            # Verificar arquivo final
            if caminho_completo.exists():
                tamanho_kb = caminho_completo.stat().st_size / 1024
                self.log("=" * 60)
                self.log("SUCESSO! PDF GERADO", "success")
                self.log("  Arquivo: {}".format(arquivo_nome))
                self.log("  Tamanho: {:.2f} KB".format(tamanho_kb))
                self.log("=" * 60)
                
                self.caminho_pdf_gerado = str(caminho_completo)
                return str(caminho_completo)
            else:
                self.log("Arquivo nao foi movido!", "error")
                return None
                
        except Exception as e:
            self.log("=" * 60, "error")
            self.log("ERRO AO GERAR PDF", "error")
            self.log("  Erro: {}".format(str(e)), "error")
            self.log("=" * 60, "error")
            
            # Tentar voltar para aba principal
            try:
                if self.driver and handle_principal:
                    self.driver.switch_to.window(handle_principal)
            except:
                pass
            
            return None
    
    def obter_caminho_pdf_gerado(self):
        """Retorna o caminho do PDF gerado"""
        return self.caminho_pdf_gerado
