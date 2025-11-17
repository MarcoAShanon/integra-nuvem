"""
Módulo: DocumentoExternoSei
Descrição: Inclui documentos externos no sistema SEI
Autor: INTEGRA Project
Data: 08/10/2025
Versão: 2.1 - Adicionado filtro "Externo"
"""

import os
import time
import random
from datetime import datetime
from typing import Optional, Callable, Tuple
from dataclasses import dataclass

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait, Select
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException


# Imports de módulos SEI (assumindo que existam)
from .iframes import IframesSei
from .icones_barra_processo import IconesBarraProcessoSei
from .AnexoSei import AnexoSei


@dataclass
class DadosDocumentoExterno:
    """Estrutura de dados para documento externo no SEI."""
    tipo_serie: str
    nome_arvore: str
    arquivo_path: str
    data_elaboracao: Optional[str] = None
    documento_nato: bool = True
    restrito: bool = True
    hipotese_legal: str = "Informação Pessoal (Art. 31 da Lei nº 12.527/2011)"

    def __post_init__(self):
        """Define data de elaboração como hoje se não fornecida."""
        if self.data_elaboracao is None:
            self.data_elaboracao = datetime.now().strftime('%d/%m/%Y')


class DocumentoExternoSei:
    """
    Classe para incluir documentos externos no sistema SEI.

    Funcionalidades:
    - Navegação automática pelos iframes do SEI
    - Preenchimento de formulário de documento externo
    - Upload de arquivo com confirmação
    - Validação de cada etapa do processo

    Exemplo:
        >>> dados = DadosDocumentoExterno(
        ...     tipo_serie="Certidão",
        ...     nome_arvore="Certidão de Óbito",
        ...     arquivo_path="C:/docs/certidao.pdf"
        ... )
        >>> doc = DocumentoExternoSei(driver, dados, callback_log=print)
        >>> sucesso = doc.incluir_documento_externo()
    """

    # XPaths organizados
    XPATHS = {
        'arvore_documentos': '.infraArvoreNoSelecionado, .infraArvoreNo, .noVisitado',
        'filtro_tipo': '//*[@id="txtFiltro"]',
        'selecionar_serie': '//*[@id="tblSeries"]/tbody/tr[1]/td/a[2]',
        'campo_serie': '//*[@id="selSerie"]',
        'campo_data_elaboracao': '//*[@id="txtDataElaboracao"]',
        'campo_nome_arvore': '//*[@id="txtNomeArvore"]',
        'radio_nato': '//*[@id="divOptNato"]/div/label',
        'radio_restrito': '//*[@id="divOptRestrito"]/div/label',
        'campo_hipotese_legal': '//*[@id="selHipoteseLegal"]',
        'botao_arquivo': '//*[@id="lblArquivo"]',
        'botao_salvar': '//*[@id="btnSalvar"]',
    }

    # Class names
    CLASS_NAMES = {
        'confirmacao_td': 'infraTd',
        'nome_arquivo': 'infraSpanNomeArquivo',
    }

    # IDs
    IDS = {
        'confirmacao_arvore': 'divArvoreInformacao',
    }

    def __init__(
            self,
            driver: webdriver.Chrome,
            dados: DadosDocumentoExterno,
            callback_log: Optional[Callable] = None
    ):
        """
        Inicializa o módulo de inclusão de documentos externos.

        Args:
            driver: Instância do WebDriver Chrome
            dados: Dados do documento a ser incluído
            callback_log: Função de callback para logs (opcional)
        """
        self.driver = driver
        self.dados = dados
        self.callback_log = callback_log

    def log(self, mensagem: str, nivel: str = "info"):
        """Registra mensagem no log se callback disponível."""
        if self.callback_log:
            self.callback_log(mensagem, nivel)

    def _tempo_aleatorio(self, min_sec: float = 0.5, max_sec: float = 1.5) -> float:
        """Gera tempo aleatório para simular comportamento humano."""
        return random.uniform(min_sec, max_sec)

    def _navegar_iframe_arvore_documentos(self) -> bool:
        """
        Navega para o iframe da árvore de documentos.

        Returns:
            bool: True se navegação bem-sucedida
        """
        try:
            self.log("Navegando para iframe 'Arvore documentos'...")
            IframesSei(self.driver, 'Arvore documentos').navegar_iframes_sei()
            self.log("✅ Navegação para iframe 'Arvore documentos' concluída")
            return True
        except Exception as e:
            self.log(f"❌ Erro ao navegar para iframe: {e}", "error")
            return False

    def _clicar_arvore_documentos(self) -> bool:
        """
        Clica no elemento da árvore de documentos.

        Returns:
            bool: True se clique bem-sucedido
        """
        try:
            self.log("Clicando em elemento da árvore de documentos...")

            wait = WebDriverWait(self.driver, 10)
            elemento = wait.until(
                EC.element_to_be_clickable((By.CSS_SELECTOR, self.XPATHS['arvore_documentos']))
            )
            elemento.click()

            self.log("✅ Elemento da árvore clicado com sucesso")
            return True

        except TimeoutException:
            self.log("❌ Elemento da árvore não encontrado no tempo limite", "error")
            return False
        except Exception as e:
            self.log(f"❌ Erro ao clicar na árvore: {e}", "error")
            return False

    def _navegar_iframe_documentos(self) -> bool:
        """
        Navega para o iframe de exibição de documentos.

        Returns:
            bool: True se navegação bem-sucedida
        """
        try:
            self.driver.switch_to.default_content()

            self.log("Navegando para iframe 'Exibe frame documentos'...")
            IframesSei(self.driver, 'Exibe frame documentos').navegar_iframes_sei()
            self.log("✅ Navegação para iframe de documentos concluída")
            return True

        except Exception as e:
            self.log(f"❌ Erro ao navegar para iframe de documentos: {e}", "error")
            return False

    def _clicar_incluir_documento(self) -> bool:
        """
        Clica no ícone 'Incluir Documento' na barra de ferramentas.

        Returns:
            bool: True se clique bem-sucedido
        """
        try:
            self.log("Clicando em 'Incluir Documento'...")
            IconesBarraProcessoSei(self.driver, "Incluir Documento").clicar_icone_barra()

            time.sleep(self._tempo_aleatorio())
            self.log("✅ Ícone 'Incluir Documento' clicado")
            return True

        except Exception as e:
            self.log(f"❌ Erro ao clicar em 'Incluir Documento': {e}", "error")
            return False

    def _filtrar_tipo_externo(self) -> bool:
        """
        Aplica filtro 'Externo' na seleção de tipos de documento.

        Returns:
            bool: True se filtro aplicado com sucesso
        """
        try:
            self.log("Aplicando filtro 'Externo'...")
            wait = WebDriverWait(self.driver, 30)

            time.sleep(self._tempo_aleatorio(1, 3))

            # Localizar campo de filtro e aplicar
            elemento = wait.until(
                EC.presence_of_element_located((By.XPATH, self.XPATHS['filtro_tipo']))
            )
            elemento.send_keys('Externo')

            time.sleep(self._tempo_aleatorio(0.2, 0.4))

            # Pressionar TAB e ENTER
            elemento.send_keys(Keys.TAB)
            elemento.send_keys(Keys.ENTER)

            self.log("✅ Filtro 'Externo' aplicado com sucesso")
            return True

        except Exception as e:
            self.log(f"❌ Erro ao aplicar filtro 'Externo': {e}", "error")
            return False

    def _selecionar_tipo_documento(self) -> bool:
        """
        Seleciona o tipo/série do documento.

        Returns:
            bool: True se seleção bem-sucedida
        """
        try:
            self.log(f"Selecionando tipo de documento: {self.dados.tipo_serie}...")
            wait = WebDriverWait(self.driver, 30)

            # Clicar para abrir seleção de série
            elemento = wait.until(
                EC.element_to_be_clickable((By.XPATH, self.XPATHS['selecionar_serie']))
            )
            elemento.click()

            time.sleep(self._tempo_aleatorio(0.3, 0.6))

            # Selecionar tipo de série
            elemento = wait.until(
                EC.presence_of_element_located((By.XPATH, self.XPATHS['campo_serie']))
            )
            elemento.send_keys(self.dados.tipo_serie)

            self.log(f"✅ Tipo '{self.dados.tipo_serie}' selecionado")
            return True

        except Exception as e:
            self.log(f"❌ Erro ao selecionar tipo de documento: {e}", "error")
            return False

    def _preencher_data_elaboracao(self) -> bool:
        """
        Preenche a data de elaboração do documento.

        Returns:
            bool: True se preenchimento bem-sucedido
        """
        try:
            self.log(f"Preenchendo data de elaboração: {self.dados.data_elaboracao}...")
            wait = WebDriverWait(self.driver, 30)

            time.sleep(self._tempo_aleatorio(0.3, 0.6))

            elemento = wait.until(
                EC.presence_of_element_located((By.XPATH, self.XPATHS['campo_data_elaboracao']))
            )
            elemento.send_keys(self.dados.data_elaboracao)

            self.log("✅ Data de elaboração preenchida")
            return True

        except Exception as e:
            self.log(f"❌ Erro ao preencher data: {e}", "error")
            return False

    def _preencher_nome_arvore(self) -> bool:
        """
        Preenche o nome da árvore do documento.

        Returns:
            bool: True se preenchimento bem-sucedido
        """
        try:
            self.log(f"Preenchendo nome da árvore: {self.dados.nome_arvore}...")
            wait = WebDriverWait(self.driver, 30)

            time.sleep(self._tempo_aleatorio(0.3, 0.6))

            elemento = wait.until(
                EC.presence_of_element_located((By.XPATH, self.XPATHS['campo_nome_arvore']))
            )
            elemento.send_keys(self.dados.nome_arvore)

            self.log("✅ Nome da árvore preenchido")
            return True

        except Exception as e:
            self.log(f"❌ Erro ao preencher nome da árvore: {e}", "error")
            return False

    def _selecionar_documento_nato(self) -> bool:
        """
        Marca a opção 'Documento nato' se configurado.

        Returns:
            bool: True se seleção bem-sucedida
        """
        if not self.dados.documento_nato:
            return True

        try:
            self.log("Selecionando 'Documento nato'...")
            wait = WebDriverWait(self.driver, 30)

            time.sleep(self._tempo_aleatorio(0.3, 0.6))

            elemento = wait.until(
                EC.element_to_be_clickable((By.XPATH, self.XPATHS['radio_nato']))
            )
            elemento.click()

            self.log("✅ 'Documento nato' selecionado")
            return True

        except Exception as e:
            self.log(f"❌ Erro ao selecionar documento nato: {e}", "error")
            return False

    def _selecionar_restricao(self) -> bool:
        """
        Marca a opção de restrição e seleciona hipótese legal.

        Returns:
            bool: True se configuração bem-sucedida
        """
        if not self.dados.restrito:
            return True

        try:
            self.log("Configurando restrição do documento...")
            wait = WebDriverWait(self.driver, 30)

            time.sleep(self._tempo_aleatorio(0.3, 0.6))

            # Marcar como restrito
            elemento = wait.until(
                EC.element_to_be_clickable((By.XPATH, self.XPATHS['radio_restrito']))
            )
            elemento.click()

            time.sleep(self._tempo_aleatorio())

            # Selecionar hipótese legal
            elemento = wait.until(
                EC.presence_of_element_located((By.XPATH, self.XPATHS['campo_hipotese_legal']))
            )
            drop = Select(elemento)
            drop.select_by_visible_text(self.dados.hipotese_legal)

            self.log(f"✅ Restrição configurada: {self.dados.hipotese_legal}")
            return True

        except Exception as e:
            self.log(f"❌ Erro ao configurar restrição: {e}", "error")
            return False

    def _anexar_arquivo(self) -> bool:
        """
        Anexa o arquivo ao documento.

        Returns:
            bool: True se upload bem-sucedido
        """
        try:
            self.log(f"Anexando arquivo: {os.path.basename(self.dados.arquivo_path)}...")

            # Clicar no botão de incluir arquivo
            self.driver.find_element(By.XPATH, self.XPATHS['botao_arquivo']).click()
            time.sleep(self._tempo_aleatorio())

            # Usar AnexoSei para fazer upload
            inclui_arquivo = AnexoSei(self.dados.arquivo_path)
            inclui_arquivo.inserir_anexo()

            # Aguardar confirmação de upload
            nome_arquivo = os.path.basename(self.dados.arquivo_path)
            sucesso = self._aguardar_upload_arquivo(nome_arquivo)

            if sucesso:
                self.log("✅ Arquivo anexado com sucesso")
                return True
            else:
                self.log("❌ Falha ao confirmar upload do arquivo", "error")
                return False

        except Exception as e:
            self.log(f"❌ Erro ao anexar arquivo: {e}", "error")
            return False

    def _aguardar_upload_arquivo(self, nome_arquivo: str, timeout: int = 60) -> bool:
        """
        Aguarda a confirmação do upload do arquivo no SEI.

        Args:
            nome_arquivo: Nome do arquivo enviado
            timeout: Tempo limite em segundos

        Returns:
            bool: True se upload confirmado
        """
        self.log(f"Aguardando confirmação de upload: {nome_arquivo}...")
        nome_arquivo_base = os.path.basename(nome_arquivo)

        def elemento_com_texto_presente(driver):
            """Condição customizada para aguardar elemento com texto."""
            try:
                elementos = driver.find_elements(By.CLASS_NAME, self.CLASS_NAMES['nome_arquivo'])
                for elemento in elementos:
                    texto = elemento.text.strip()
                    if texto and nome_arquivo_base.lower() in texto.lower():
                        return elemento
                return False
            except:
                return False

        try:
            wait = WebDriverWait(self.driver, timeout)
            elemento_arquivo = wait.until(elemento_com_texto_presente)

            texto_elemento = elemento_arquivo.text.strip()
            self.log(f"✅ Upload confirmado: {texto_elemento}")
            return True

        except TimeoutException:
            # Tentar diagnosticar o problema
            try:
                elementos = self.driver.find_elements(By.CLASS_NAME, self.CLASS_NAMES['nome_arquivo'])
                if elementos:
                    textos = [elem.text.strip() for elem in elementos]
                    self.log(f"⚠️ Timeout: Esperado '{nome_arquivo_base}', encontrados: {textos}", "warning")
                else:
                    self.log(f"⚠️ Timeout: Nenhum elemento de confirmação encontrado", "warning")
            except:
                pass
            return False

        except Exception as e:
            self.log(f"❌ Erro ao aguardar upload: {e}", "error")
            return False

    def _salvar_documento(self) -> bool:
        """
        Salva o documento externo no SEI.

        Returns:
            bool: True se salvamento bem-sucedido
        """
        try:
            self.log("Salvando documento...")
            wait = WebDriverWait(self.driver, 30)

            # Aguardar elemento de confirmação aparecer
            elemento = wait.until(
                EC.presence_of_element_located((By.CLASS_NAME, self.CLASS_NAMES['confirmacao_td']))
            )
            self.log("Elemento de confirmação encontrado, clicando em 'Salvar'...")

            time.sleep(self._tempo_aleatorio())

            # Clicar no botão salvar
            self.driver.find_element(By.XPATH, self.XPATHS['botao_salvar']).click()

            time.sleep(self._tempo_aleatorio())

            # Aguardar confirmação final na árvore
            wait_final = WebDriverWait(self.driver, 60)
            elemento = wait_final.until(
                EC.presence_of_element_located((By.ID, self.IDS['confirmacao_arvore']))
            )

            self.log("✅ Documento salvo com sucesso")
            return True

        except TimeoutException:
            self.log("❌ Timeout ao salvar documento", "error")
            return False
        except Exception as e:
            self.log(f"❌ Erro ao salvar documento: {e}", "error")
            return False

    def incluir_documento_externo(self) -> bool:
        """
        Executa o fluxo completo de inclusão de documento externo no SEI.

        Fluxo:
        1. Navegar para árvore de documentos
        2. Clicar na árvore
        3. Navegar para frame de documentos
        4. Clicar em 'Incluir Documento'
        5. Filtrar por tipo "Externo"
        6. Preencher formulário
        7. Anexar arquivo
        8. Salvar documento

        Returns:
            bool: True se documento incluído com sucesso
        """
        try:
            self.log("=" * 60)
            self.log(f"INICIANDO INCLUSÃO DE DOCUMENTO: {self.dados.nome_arvore}")
            self.log("=" * 60)

            # Passo 1: Navegar para árvore de documentos
            self.log("Passo 1/8: Navegando para árvore de documentos...")
            if not self._navegar_iframe_arvore_documentos():
                return False

            # Passo 2: Clicar na árvore
            self.log("Passo 2/8: Clicando na árvore de documentos...")
            if not self._clicar_arvore_documentos():
                return False

            # Passo 3: Navegar para frame de documentos
            self.log("Passo 3/8: Navegando para frame de documentos...")
            if not self._navegar_iframe_documentos():
                return False

            # Passo 4: Clicar em incluir documento
            self.log("Passo 4/8: Clicando em 'Incluir Documento'...")
            if not self._clicar_incluir_documento():
                return False

            self.log("Passo 3/8: Navegando para frame de documentos...")
            if not self._navegar_iframe_documentos():
                return False

            # Passo 5: Filtrar por tipo "Externo"
            self.log("Passo 5/8: Aplicando filtro 'Externo'...")
            if not self._filtrar_tipo_externo():
                return False

            # Passo 6: Preencher formulário
            self.log("Passo 6/8: Preenchendo formulário...")

            if not self._selecionar_tipo_documento():
                return False

            if not self._preencher_data_elaboracao():
                return False

            if not self._preencher_nome_arvore():
                return False

            if not self._selecionar_documento_nato():
                return False

            if not self._selecionar_restricao():
                return False

            # Passo 7: Anexar arquivo
            self.log("Passo 7/8: Anexando arquivo...")
            if not self._anexar_arquivo():
                return False

            # Passo 8: Salvar documento
            self.log("Passo 8/8: Salvando documento...")
            if not self._salvar_documento():
                return False

            self.log("=" * 60)
            self.log("✅ DOCUMENTO INCLUÍDO COM SUCESSO!")
            self.log("=" * 60)

            return True

        except Exception as e:
            self.log(f"❌ Erro fatal durante inclusão: {e}", "error")
            import traceback
            self.log(f"Stack trace: {traceback.format_exc()}", "error")
            return False

    def aguardar_upload_arquivo_generico(self, timeout: int = 60) -> Tuple[bool, str]:
        """
        Aguarda confirmação de upload de qualquer arquivo.
        Útil quando não se tem controle sobre o nome específico.

        Args:
            timeout: Tempo limite em segundos

        Returns:
            tuple: (sucesso, nome_arquivo_encontrado)
        """
        self.log("Aguardando confirmação de upload (modo genérico)...")

        try:
            wait = WebDriverWait(self.driver, timeout)
            elemento_arquivo = wait.until(
                EC.presence_of_element_located((By.CLASS_NAME, self.CLASS_NAMES['nome_arquivo']))
            )

            nome_arquivo = elemento_arquivo.text.strip()
            self.log(f"✅ Upload confirmado: {nome_arquivo}")
            return True, nome_arquivo

        except TimeoutException:
            self.log(f"⚠️ Timeout: Nenhum arquivo detectado em {timeout}s", "warning")
            return False, ""
        except Exception as e:
            self.log(f"❌ Erro ao aguardar upload: {e}", "error")
            return False, ""