"""
Módulo para geração de PDFs de documentos no sistema SEI.

Este módulo fornece funcionalidades para:
- Gerar PDFs de documentos do SEI
- Gerenciar downloads do Chrome
- Aguardar downloads com monitoramento inteligente
- Processar e renomear arquivos baixados
"""

import os
import glob
import shutil
import time
import logging
from datetime import datetime
from typing import Optional, Callable
from pathlib import Path

from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

from .documentos_arvore import DocumentosArvoreSei
from .icones_barra_processo import IconesBarraProcessoSei
from .iframes import IframesSei
from ..utils.tempo import TempoAleatorio


class GeradorPDFDocumento:
    """
    Classe para gerar PDFs de documentos no sistema SEI.

    Gerencia todo o processo de geração de PDF, incluindo:
    - Navegação e clique no documento
    - Acionamento da funcionalidade de geração de PDF
    - Monitoramento e aguardo do download
    - Processamento e renomeação do arquivo final

    Args:
        navegador: Instância do WebDriver do Selenium
        pasta_destino: Pasta onde o PDF final será salvo
        documento: Nome do documento para localização na árvore
        protocolo: Número de protocolo para nomeação do arquivo
        callback_log: Função de callback para logging (opcional)
    """

    def __init__(
        self,
        navegador,
        pasta_destino: str,
        documento: str,
        protocolo: str,
        callback_log: Optional[Callable[[str, str], None]] = None
    ):
        self.driver = navegador
        self.documento = documento
        self.protocolo = protocolo
        self.callback_log = callback_log
        self.logger = logging.getLogger(__name__)

        # Resolver caminhos
        self.pasta_destino_final = Path(pasta_destino) if pasta_destino else Path.cwd()
        self.pasta_temporaria = Path.cwd() / 'temp_downloads'

        # Criar pastas necessárias
        self._criar_pastas_necessarias()

        # Configurar download do Chrome
        self._configurar_download_chrome()

    def log(self, mensagem: str, tipo: str = "info"):
        """
        Loga mensagem através do callback ou logger padrão.

        Args:
            mensagem: Mensagem a ser logada
            tipo: Tipo de log - 'info', 'success', 'warning', 'error'
        """
        if self.callback_log:
            self.callback_log(mensagem, tipo)

        if tipo == "error":
            self.logger.error(mensagem)
        elif tipo == "warning":
            self.logger.warning(mensagem)
        else:
            self.logger.info(mensagem)

    def _criar_pastas_necessarias(self):
        """Cria as pastas necessárias se não existirem."""
        pastas = [self.pasta_destino_final, self.pasta_temporaria]

        for pasta in pastas:
            try:
                if not pasta.exists():
                    pasta.mkdir(parents=True, exist_ok=True)
                    self.log("[OK] Pasta criada: {}".format(pasta))
                else:
                    self.log("[OK] Pasta existente: {}".format(pasta))
            except Exception as e:
                self.log("[ERRO] Ao criar pasta {}: {}".format(pasta, str(e)), "error")
                raise

    def _configurar_download_chrome(self):
        """
        Configura o Chrome para baixar arquivos na pasta temporária.
        CRÍTICO para o funcionamento correto.
        """
        try:
            download_path = str(self.pasta_temporaria.absolute())
            self.log("Configurando Chrome para baixar em: {}".format(download_path))

            # Via CDP (Chrome DevTools Protocol)
            try:
                self.driver.execute_cdp_cmd('Page.setDownloadBehavior', {
                    'behavior': 'allow',
                    'downloadPath': download_path
                })
                self.log("[OK] Pasta de download configurada via CDP")
            except Exception as e:
                self.log("[AVISO] CDP não disponível: {}".format(e), "warning")

                # Fallback via JavaScript
                try:
                    js_path = download_path.replace('\\', '/')
                    self.driver.execute_script("""
                        var prefs = {{
                            'download.default_directory': '{0}',
                            'download.prompt_for_download': false,
                            'download.directory_upgrade': true
                        }};
                        console.log('Download path configured to: {0}');
                    """.format(js_path))
                    self.log("[OK] Configuração via JavaScript executada")
                except Exception as e2:
                    self.log("[ERRO] Falha em ambos métodos: {}".format(e2), "error")
                    self.log("ATENÇÃO: Chrome pode não estar baixando na pasta correta!", "warning")

        except Exception as e:
            self.log("[ERRO] Ao configurar download: {}".format(e), "error")

    def _obter_pasta_downloads_chrome(self):
        """
        Retorna lista de pastas possíveis onde o Chrome pode estar baixando.

        Returns:
            Lista de paths para monitoramento
        """
        # Lista de pastas possíveis
        pastas_possiveis = [
            self.pasta_temporaria,
            Path.home() / 'Downloads',
            Path.home() / 'downloads',
        ]

        self.log("Pastas de monitoramento:")
        pastas_validas = []
        for pasta in pastas_possiveis:
            if pasta.exists():
                self.log("  [OK] {}".format(pasta))
                pastas_validas.append(pasta)
            else:
                self.log("  [X] {} (não existe)".format(pasta))

        return pastas_validas if pastas_validas else [self.pasta_temporaria]

    def _aguardar_download_completo(self, timeout: int = 45) -> Optional[Path]:
        """
        Aguarda download em MÚLTIPLAS pastas possíveis.

        Args:
            timeout: Tempo máximo de espera em segundos

        Returns:
            Path do arquivo baixado ou None se timeout
        """
        pastas_monitoramento = self._obter_pasta_downloads_chrome()
        self.log("Monitorando {} pasta(s)".format(len(pastas_monitoramento)))

        # Timestamp com margem de segurança
        timestamp_inicio = datetime.now().timestamp() - 5
        tempo_decorrido = 0

        while tempo_decorrido < timeout:
            for pasta in pastas_monitoramento:
                # Verificar arquivos em download
                arquivos_downloading = list(pasta.glob('*.crdownload'))
                arquivos_downloading.extend(pasta.glob('*.tmp'))

                # Verificar arquivos PDF
                arquivos_pdf = list(pasta.glob('*.pdf'))

                for arquivo in arquivos_pdf:
                    try:
                        mtime = arquivo.stat().st_mtime

                        if mtime > timestamp_inicio:
                            downloads_nesta_pasta = [
                                d for d in arquivos_downloading
                                if d.parent == pasta
                            ]

                            if not downloads_nesta_pasta:
                                self.log("[OK] Arquivo encontrado: {}".format(arquivo.name))

                                # Se não está na pasta temporária, copiar
                                if pasta != self.pasta_temporaria:
                                    self.log("Copiando para pasta temporária...")
                                    destino = self.pasta_temporaria / arquivo.name
                                    shutil.copy2(str(arquivo), str(destino))
                                    return destino

                                return arquivo
                    except Exception as e:
                        self.log("Erro ao verificar {}: {}".format(arquivo, e), "warning")

            if tempo_decorrido % 5 == 0:
                self.log("Aguardando download... ({}s)".format(tempo_decorrido))

            time.sleep(1)
            tempo_decorrido += 1

        self._log_debug_timeout(pastas_monitoramento, timestamp_inicio)
        return None

    def _log_debug_timeout(self, pastas, timestamp_inicio):
        """
        Registra informações detalhadas quando ocorre timeout.

        Args:
            pastas: Lista de pastas monitoradas
            timestamp_inicio: Timestamp inicial do monitoramento
        """
        self.log("[ERRO] Timeout ao aguardar download", "error")

        for pasta in pastas:
            try:
                arquivos = list(pasta.iterdir())
                pdfs = [f for f in arquivos if f.suffix == '.pdf']

                self.log("\nPasta: {}".format(pasta))
                self.log("  Total de arquivos: {}".format(len(arquivos)))
                self.log("  PDFs encontrados: {}".format(len(pdfs)))

                for pdf in pdfs[:5]:
                    mtime = pdf.stat().st_mtime
                    diferenca = mtime - timestamp_inicio

                    self.log("    {}".format(pdf.name))
                    self.log("      Timestamp: {}".format(mtime))
                    self.log("      Diferença: {:.2f}s".format(diferenca))
            except Exception as e:
                self.log("Erro ao listar {}: {}".format(pasta, e), "error")

    def gerar_pdf(self) -> Optional[Path]:
        """
        Gera o PDF do documento SEI e retorna o caminho do arquivo processado.

        Returns:
            Path do arquivo final processado ou None se falhar
        """
        try:
            wait = WebDriverWait(self.driver, 10)

            self.log("\n{}".format("=" * 50))
            self.log("INICIANDO GERAÇÃO DE PDF")
            self.log("{}".format("=" * 50))
            self.log("Documento: {}".format(self.documento))
            self.log("Protocolo: {}".format(self.protocolo))
            self.log("Pasta temporária: {}".format(self.pasta_temporaria))
            self.log("Pasta destino: {}".format(self.pasta_destino_final))

            # Navegar e gerar o PDF
            self.log("Clicando no documento...")
            DocumentosArvoreSei(
                self.driver,
                self.documento,
                self.callback_log
            ).clicar_no_documento()

            self.log("Clicando em 'Gerar Arquivo PDF'...")
            IconesBarraProcessoSei(
                self.driver,
                "Gerar Arquivo PDF do Documento",
                self.callback_log
            ).clicar_icone_barra()

            self.log("Navegando para iframe...")
            IframesSei(
                self.driver,
                "Exibe frame documentos",
                self.callback_log
            ).navegar_iframes_sei()

            self.log("Aguardando botão 'Gerar'...")
            botao = wait.until(
                EC.element_to_be_clickable((By.XPATH, '//*[@name="btnGerar"]'))
            )
            botao.click()
            self.log("[OK] Botão 'Gerar' clicado")

            self.log("Voltando para árvore de documentos...")
            IframesSei(
                self.driver,
                "Arvore documentos",
                self.callback_log
            ).navegar_iframes_sei()

            # Aguardar tempo aleatório
            tempo_espera = TempoAleatorio().tempo_aleatorio()
            self.log("Aguardando tempo aleatório: {}s".format(tempo_espera))
            time.sleep(tempo_espera)

            # Aguardar download
            self.log("Aguardando conclusão do download...")
            arquivo_baixado = self._aguardar_download_completo(timeout=45)

            if not arquivo_baixado:
                raise Exception("Timeout esperando download do PDF")

            self.log("[OK] Arquivo baixado: {}".format(arquivo_baixado.name))

            # Processar arquivo
            caminho_final = self._processar_arquivo_baixado(arquivo_baixado)

            self.log("[OK] PDF gerado com sucesso!")
            self.log("Arquivo final: {}".format(caminho_final))
            self.log("{}\n".format("=" * 50))

            return caminho_final

        except Exception as e:
            self.log("\n{}".format("=" * 50))
            self.log("ERRO AO GERAR PDF")
            self.log("{}".format("=" * 50))
            self.log("Erro: {}".format(str(e)), "error")
            import traceback
            self.log("Traceback:\n{}".format(traceback.format_exc()), "error")
            self.log("{}\n".format("=" * 50))
            raise

    def _processar_arquivo_baixado(self, arquivo_baixado: Path) -> Path:
        """
        Renomeia e move o arquivo baixado para o destino final.

        Args:
            arquivo_baixado: Path do arquivo baixado

        Returns:
            Path do arquivo final processado
        """
        # Renomear para protocolo
        nome_novo = "{}.pdf".format(self.protocolo)
        caminho_renomeado = arquivo_baixado.parent / nome_novo

        self.log("Renomeando para: {}".format(nome_novo))
        if caminho_renomeado.exists():
            caminho_renomeado.unlink()
        arquivo_baixado.rename(caminho_renomeado)

        # Mover para destino final
        caminho_final = self.pasta_destino_final / nome_novo
        self.log("Movendo para: {}".format(self.pasta_destino_final))

        if caminho_final.exists():
            caminho_final.unlink()
        shutil.move(str(caminho_renomeado), str(caminho_final))

        if not caminho_final.exists():
            raise Exception(
                "Arquivo não foi movido corretamente para: {}".format(caminho_final)
            )

        return caminho_final
