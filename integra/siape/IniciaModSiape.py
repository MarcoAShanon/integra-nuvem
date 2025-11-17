"""
Módulo: IniciaModSiape
Descrição: Inicializa e conecta ao sistema SIAPE via navegador
Autor: INTEGRA Project
Data: 09/10/2025
Versão: 2.0 - Modularizado seguindo padrões INTEGRA
"""

import os
import time
import glob
import random
from typing import Optional, Callable

import keyboard as kb
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException
from pywinauto import Application
from pywinauto.findwindows import ElementNotFoundError

# Imports de módulos INTEGRA
from integra.esiape import GerenciadorCertificado  # ← eSIAPE (certificado é compartilhado)
from integra.comum import PrimeiroPlanoNavegador


class IniciaModSiape:
    """
    Classe para inicializar e conectar ao sistema SIAPE.

    Funcionalidades:
    - Acesso via certificado digital
    - Download e execução do módulo SIAPE desktop
    - Gerenciamento de janelas e processos
    - Conexão com Terminal 3270

    Exemplo:
        >>> iniciador = IniciaModSiape(
        ...     navegador=driver,
        ...     download_folder="C:/temp",
        ...     siape="senha123",
        ...     callback_log=print
        ... )
        >>> sucesso = iniciador.executar_siape()
    """

    # Constantes - URLs
    URL_LOGIN = "https://www1.siapenet.gov.br/orgao/Login.do?method=inicio"

    # Constantes - XPaths
    XPATHS = {
        'botao_certificado': '//*[@id="linkCD"]/img',
        'menu_siape': '//*[@id="menu"]/ul[3]/li[1]/a/span',
        'details_button': '//*[@id="details-button"]',
        'proceed_link': '//*[@id="proceed-link"]',
    }

    # Constantes - IDs
    IDS = {
        'iframe_confirmar': 'GB_frame',
        'botao_confirmar': 'btConfirmar',
    }

    # Constantes - Timeouts
    TIMEOUT_PADRAO = 10
    TIMEOUT_CERTIFICADO = 20
    TIMEOUT_IFRAME = 2
    TIMEOUT_DOWNLOAD = 5
    TIMEOUT_CONEXAO_APP = 100

    # Constantes - Aplicação
    TITULO_PAINEL = 'Painel de controle'
    TITULO_TERMINAL = "^Terminal 3270.*"
    ARQUIVO_PID = 'pid.txt'

    def __init__(
            self,
            navegador: webdriver.Chrome,
            download_folder: str,
            siape: str,
            abrir_nova_aba: bool = True,
            callback_log: Optional[Callable] = None
    ):
        """
        Inicializa o módulo de acesso ao SIAPE.

        Args:
            navegador: Instância do WebDriver Chrome
            download_folder: Pasta de downloads
            siape: Senha do token/certificado
            abrir_nova_aba: Se True, abre em nova aba
            callback_log: Função de callback para logs (opcional)
        """
        self.navegador = navegador
        self.download_folder = download_folder
        self.siape = siape
        self.abrir_nova_aba = abrir_nova_aba
        self.callback_log = callback_log

        # Inicializar gerenciador de certificado
        self.gerenciador_certificado = GerenciadorCertificado()

        # Variáveis de estado
        self.last_orgao: Optional[str] = None
        self.last_upag: Optional[str] = None

    def log(self, mensagem: str, nivel: str = "info"):
        """Registra mensagem no log se callback disponível."""
        if self.callback_log:
            self.callback_log(mensagem, nivel)
        else:
            print(f"[{nivel.upper()}] {mensagem}")

    def _tempo_aleatorio(self, min_sec: float = 0.5, max_sec: float = 1.5) -> float:
        """Gera tempo aleatório para simular comportamento humano."""
        return random.uniform(min_sec, max_sec)

    def _abrir_nova_aba_se_necessario(self) -> bool:
        """
        Abre nova aba no navegador se configurado.

        Returns:
            bool: True se operação bem-sucedida
        """
        if not self.abrir_nova_aba:
            self.log("Usando aba atual (não abrindo nova)")
            return True

        try:
            self.log("Abrindo nova aba...")
            self.navegador.execute_script("window.open('', '_blank');")
            self.navegador.switch_to.window(self.navegador.window_handles[-1])
            self.log("✅ Nova aba aberta")
            return True

        except Exception as e:
            self.log(f"❌ Erro ao abrir nova aba: {e}", "error")
            return False

    def _configurar_ignorar_ssl(self) -> bool:
        """
        Configura navegador para ignorar erros de certificado SSL.

        Returns:
            bool: True se configuração bem-sucedida
        """
        try:
            self.log("Configurando para ignorar erros SSL...")
            self.navegador.execute_cdp_cmd(
                'Security.setIgnoreCertificateErrors',
                {'ignore': True}
            )
            self.log("✅ Configuração SSL aplicada")
            return True

        except Exception as e:
            self.log(f"❌ Erro ao configurar SSL: {e}", "error")
            return False

    def _navegar_para_login(self) -> bool:
        """
        Navega para a página de login do SIAPE.

        Returns:
            bool: True se navegação bem-sucedida
        """
        try:
            self.log(f"Navegando para: {self.URL_LOGIN}")
            self.navegador.get(self.URL_LOGIN)

            time.sleep(self._tempo_aleatorio(1.0, 2.0))

            # Trazer navegador para primeiro plano
            PrimeiroPlanoNavegador(self.navegador, "Portal").enviar_primeiro_plano()

            self.log("✅ Página de login carregada")
            return True

        except Exception as e:
            self.log(f"❌ Erro ao navegar para login: {e}", "error")
            return False

    def _iniciar_processamento_certificado(self) -> bool:
        """
        Inicia thread de monitoramento do certificado digital.

        Returns:
            bool: True se thread iniciada com sucesso
        """
        try:
            self.log("🚀 Iniciando processamento de certificado...")
            senha_token = self.siape
            self.gerenciador_certificado.iniciar_thread_monitoramento(senha_token)
            self.log("✅ Thread de certificado iniciada")
            return True

        except Exception as e:
            self.log(f"❌ Erro ao iniciar thread de certificado: {e}", "error")
            return False

    def _clicar_certificado_digital(self) -> bool:
        """
        Clica no botão de certificado digital.

        Returns:
            bool: True se clique bem-sucedido
        """
        try:
            self.log("🖱️ Clicando no certificado digital...")
            wait = WebDriverWait(self.navegador, self.TIMEOUT_PADRAO)

            elemento = wait.until(
                EC.element_to_be_clickable((By.XPATH, self.XPATHS['botao_certificado']))
            )
            elemento.click()

            self.log("✅ Certificado digital clicado")
            return True

        except TimeoutException:
            self.log("❌ Timeout ao buscar botão de certificado", "error")
            return False
        except Exception as e:
            self.log(f"❌ Erro ao clicar em certificado: {e}", "error")
            return False

    def _aguardar_processamento_certificado(self) -> bool:
        """
        Aguarda processamento do certificado pela thread.

        Returns:
            bool: True se processamento concluído
        """
        self.log("⏳ Aguardando thread processar certificado...")

        tempo_maximo = self.TIMEOUT_CERTIFICADO
        tempo_decorrido = 0
        intervalo = 0.5  # Verifica a cada 500ms

        while not self.gerenciador_certificado.processamento_concluido and tempo_decorrido < tempo_maximo:
            time.sleep(intervalo)
            tempo_decorrido += intervalo

        if self.gerenciador_certificado.processamento_concluido:
            self.log(f"✅ Thread concluída em {tempo_decorrido:.2f}s")
            return True
        else:
            self.log(f"⚠️ Timeout após {tempo_maximo}s - continuando mesmo assim", "warning")
            return True  # Continua mesmo com timeout

    def _tratar_popup_confirmacao(self) -> bool:
        """
        Trata popup de confirmação se aparecer.

        Returns:
            bool: True se tratado ou não apareceu
        """
        try:
            wait = WebDriverWait(self.navegador, self.TIMEOUT_IFRAME)

            # Tentar entrar no iframe
            wait.until(
                EC.frame_to_be_available_and_switch_to_it(
                    (By.ID, self.IDS['iframe_confirmar'])
                )
            )

            # Clicar no botão confirmar
            botao = wait.until(
                EC.element_to_be_clickable((By.ID, self.IDS['botao_confirmar']))
            )
            botao.click()

            self.log("✅ Popup de confirmação tratado")
            time.sleep(self._tempo_aleatorio(3.0, 5.0))
            return True

        except TimeoutException:
            # Popup não apareceu - normal
            self.log("Popup de confirmação não apareceu")
            return True
        except Exception as e:
            self.log(f"⚠️ Erro ao tratar popup: {e}", "warning")
            return True  # Continua mesmo com erro

    def _pressionar_enter(self) -> bool:
        """
        Pressiona ENTER via teclado.

        Returns:
            bool: True se pressionado com sucesso
        """
        try:
            self.log("⌨️ Pressionando ENTER...")
            time.sleep(self._tempo_aleatorio(2.0, 3.0))
            kb.press_and_release('enter')
            self.log("✅ ENTER pressionado")
            return True

        except Exception as e:
            self.log(f"❌ Erro ao pressionar ENTER: {e}", "error")
            return False

    def _clicar_menu_siape(self) -> bool:
        """
        Clica no menu SIAPE para baixar módulo.

        Returns:
            bool: True se clique bem-sucedido
        """
        try:
            self.log("🖱️ Clicando no menu SIAPE...")
            wait = WebDriverWait(self.navegador, self.TIMEOUT_PADRAO)

            elemento = wait.until(
                EC.element_to_be_clickable((By.XPATH, self.XPATHS['menu_siape']))
            )
            elemento.click()

            self.log("✅ Menu SIAPE clicado")
            return True

        except TimeoutException:
            self.log("❌ Timeout ao buscar menu SIAPE", "error")
            return False
        except Exception as e:
            self.log(f"❌ Erro ao clicar no menu: {e}", "error")
            return False

    def _tratar_aviso_certificado_chrome(self) -> bool:
        """
        Trata aviso de certificado não seguro do Chrome.

        Returns:
            bool: True se tratado ou não apareceu
        """
        try:
            wait = WebDriverWait(self.navegador, self.TIMEOUT_IFRAME)

            details_button = wait.until(
                EC.element_to_be_clickable((By.XPATH, self.XPATHS['details_button']))
            )
            details_button.click()

            proceed_link = wait.until(
                EC.element_to_be_clickable((By.XPATH, self.XPATHS['proceed_link']))
            )
            proceed_link.click()

            self.log("✅ Aviso de certificado tratado")
            return True

        except TimeoutException:
            # Aviso não apareceu - normal
            self.log("Aviso de certificado não apareceu")
            return True
        except Exception as e:
            self.log(f"⚠️ Erro ao tratar aviso: {e}", "warning")
            return True  # Continua mesmo com erro

    def _obter_arquivo_baixado_mais_recente(self) -> Optional[str]:
        """
        Obtém o arquivo .jsp baixado mais recentemente.

        Returns:
            str: Caminho do arquivo ou None se não encontrado
        """
        try:
            self.log("🔍 Procurando arquivo baixado...")
            time.sleep(self.TIMEOUT_DOWNLOAD)

            pattern = os.path.join(self.download_folder, 'hodcivws*.jsp')
            arquivos = glob.glob(pattern)

            if not arquivos:
                self.log("❌ Nenhum arquivo .jsp encontrado", "error")
                return None

            arquivo_mais_recente = max(arquivos, key=os.path.getctime)
            self.log(f"✅ Arquivo encontrado: {os.path.basename(arquivo_mais_recente)}")
            return arquivo_mais_recente

        except Exception as e:
            self.log(f"❌ Erro ao buscar arquivo: {e}", "error")
            return None

    def _fechar_aba_se_necessario(self) -> bool:
        """
        Fecha aba atual se houver múltiplas abas e volta para a primeira.

        Returns:
            bool: True se operação bem-sucedida
        """
        try:
            if len(self.navegador.window_handles) > 1:
                self.log("Fechando aba atual e voltando para primeira...")
                # self.navegador.close()  # Comentado - mantém aba aberta
                self.navegador.switch_to.window(self.navegador.window_handles[0])
                self.log("✅ Alternado para primeira aba")
            else:
                self.log("Apenas uma aba aberta - mantendo")

            return True

        except Exception as e:
            self.log(f"❌ Erro ao gerenciar abas: {e}", "error")
            return False

    def _executar_arquivo_baixado(self, caminho_arquivo: str) -> bool:
        """
        Executa o arquivo .jsp baixado.

        Args:
            caminho_arquivo: Caminho completo do arquivo

        Returns:
            bool: True se execução iniciada
        """
        try:
            self.log(f"🚀 Executando arquivo: {os.path.basename(caminho_arquivo)}")
            os.system(f'"{caminho_arquivo}"')
            self.log("✅ Arquivo executado")
            return True

        except Exception as e:
            self.log(f"❌ Erro ao executar arquivo: {e}", "error")
            return False

    def _conectar_aplicacao(self, titulo: str, max_tentativas: int = None) -> Optional[Application]:
        """
        Conecta a uma aplicação pelo título da janela.

        Args:
            titulo: Título da janela
            max_tentativas: Número máximo de tentativas

        Returns:
            Application: Instância conectada ou None
        """
        if max_tentativas is None:
            max_tentativas = self.TIMEOUT_CONEXAO_APP

        self.log(f"🔌 Conectando à aplicação '{titulo}'...")
        tentativas = 0

        while tentativas < max_tentativas:
            try:
                app = Application().connect(title=titulo)
                self.log(f"✅ Conectado após {tentativas + 1} tentativa(s)")
                return app

            except Exception as e:
                tentativas += 1
                if tentativas % 10 == 0:  # Log a cada 10 tentativas
                    self.log(f"⏳ Tentativa {tentativas}/{max_tentativas}...")
                time.sleep(1)

        self.log(f"❌ Não foi possível conectar a '{titulo}'", "error")
        return None

    def _interagir_painel_controle(self, app: Application) -> bool:
        """
        Interage com o Painel de Controle do SIAPE.

        Args:
            app: Instância da aplicação conectada

        Returns:
            bool: True se interação bem-sucedida
        """
        try:
            self.log("🎮 Interagindo com Painel de Controle...")

            dlg = app[self.TITULO_PAINEL]
            dlg.set_focus()
            time.sleep(self._tempo_aleatorio(3.0, 4.0))

            # Pressionar TAB 5 vezes
            for i in range(5):
                dlg.type_keys('{TAB}')
                time.sleep(self._tempo_aleatorio(0.5, 0.7))

            # Pressionar ENTER
            dlg.type_keys('{ENTER}')

            self.log("✅ Painel de Controle configurado")
            return True

        except Exception as e:
            self.log(f"❌ Erro ao interagir com painel: {e}", "error")
            return False

    def _salvar_pid_janela(self, padrao_titulo: str) -> bool:
        """
        Salva PID da janela em arquivo.

        Args:
            padrao_titulo: Padrão regex do título da janela

        Returns:
            bool: True se PID salvo com sucesso
        """
        try:
            self.log(f"💾 Salvando PID da janela '{padrao_titulo}'...")

            app = Application().connect(title_re=padrao_titulo)
            app_conn = app.connect(title_re=padrao_titulo)
            pid = app_conn.process

            with open(self.ARQUIVO_PID, 'w') as f:
                f.write(str(pid))

            self.log(f"✅ PID {pid} salvo em {self.ARQUIVO_PID}")
            return True

        except ElementNotFoundError:
            self.log("❌ Janela não encontrada", "error")
            return False
        except Exception as e:
            self.log(f"❌ Erro ao salvar PID: {e}", "error")
            return False

    def navegar_e_autenticar(self) -> bool:
        """
        Executa navegação e autenticação no SIAPE web.

        Fluxo:
        1. Abrir nova aba (se configurado)
        2. Configurar SSL
        3. Navegar para login
        4. Processar certificado digital
        5. Tratar popups e avisos
        6. Clicar no menu SIAPE

        Returns:
            bool: True se autenticação bem-sucedida
        """
        try:
            self.log("=" * 60)
            self.log("INICIANDO AUTENTICAÇÃO NO SIAPE")
            self.log("=" * 60)

            # Passo 1: Abrir nova aba
            if not self._abrir_nova_aba_se_necessario():
                return False

            # Passo 2: Configurar SSL
            if not self._configurar_ignorar_ssl():
                return False

            # Passo 3: Navegar para login
            if not self._navegar_para_login():
                return False

            # Passo 4: Processar certificado
            if not self._iniciar_processamento_certificado():
                return False

            if not self._clicar_certificado_digital():
                return False

            if not self._aguardar_processamento_certificado():
                return False

            # Passo 5: Tratar popups
            if not self._tratar_popup_confirmacao():
                return False

            if not self._pressionar_enter():
                return False

            # Passo 6: Clicar menu SIAPE
            if not self._clicar_menu_siape():
                return False

            if not self._tratar_aviso_certificado_chrome():
                return False

            self.log("✅ Autenticação no SIAPE concluída com sucesso")
            return True

        except Exception as e:
            self.log(f"❌ Erro fatal na autenticação: {e}", "error")
            import traceback
            self.log(f"Stack trace: {traceback.format_exc()}", "error")
            return False

    def baixar_e_executar_modulo(self) -> bool:
        """
        Baixa e executa o módulo SIAPE desktop.

        Returns:
            bool: True se módulo executado
        """
        try:
            self.log("=" * 60)
            self.log("BAIXANDO E EXECUTANDO MÓDULO SIAPE")
            self.log("=" * 60)

            # Obter arquivo baixado
            arquivo = self._obter_arquivo_baixado_mais_recente()
            if not arquivo:
                return False

            # Gerenciar abas
            if not self._fechar_aba_se_necessario():
                return False

            # Executar arquivo
            if not self._executar_arquivo_baixado(arquivo):
                return False

            self.log("✅ Módulo SIAPE executado")
            return True

        except Exception as e:
            self.log(f"❌ Erro ao baixar/executar módulo: {e}", "error")
            return False

    def conectar_aplicacao_desktop(self) -> bool:
        """
        Conecta à aplicação desktop do SIAPE.

        Returns:
            bool: True se conexão bem-sucedida
        """
        try:
            self.log("=" * 60)
            self.log("CONECTANDO À APLICAÇÃO DESKTOP")
            self.log("=" * 60)

            # Conectar ao Painel de Controle
            app = self._conectar_aplicacao(self.TITULO_PAINEL)
            if not app:
                return False

            # Interagir com Painel
            if not self._interagir_painel_controle(app):
                return False

            # Salvar PID do Terminal
            if not self._salvar_pid_janela(self.TITULO_TERMINAL):
                return False

            self.log("✅ Aplicação desktop conectada")
            return True

        except Exception as e:
            self.log(f"❌ Erro ao conectar aplicação desktop: {e}", "error")
            return False

    def executar_siape(self) -> bool:
        """
        Executa o fluxo completo de inicialização do SIAPE.

        Fluxo:
        1. Navegar e autenticar no site
        2. Baixar e executar módulo desktop
        3. Conectar à aplicação desktop

        Returns:
            bool: True se execução completa com sucesso
        """
        try:
            self.log("=" * 60)
            self.log("INICIANDO FLUXO COMPLETO DO SIAPE")
            self.log("=" * 60)

            # Etapa 1: Autenticação web
            if not self.navegar_e_autenticar():
                self.log("❌ Falha na autenticação web", "error")
                return False

            # Etapa 2: Download e execução
            if not self.baixar_e_executar_modulo():
                self.log("❌ Falha ao executar módulo", "error")
                return False

            # Etapa 3: Conexão desktop
            if not self.conectar_aplicacao_desktop():
                self.log("❌ Falha ao conectar aplicação", "error")
                return False

            self.log("=" * 60)
            self.log("✅ SIAPE INICIALIZADO COM SUCESSO!")
            self.log("=" * 60)
            return True

        except Exception as e:
            self.log(f"❌ Erro fatal no fluxo SIAPE: {e}", "error")
            import traceback
            self.log(f"Stack trace: {traceback.format_exc()}", "error")
            return False