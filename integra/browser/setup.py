# -*- coding: utf-8 -*-
"""
Módulo de configuração e gerenciamento do Selenium WebDriver
Versão 2.5 - UX MELHORADA: Chrome invisível até validação completa
✅ Chrome criado INVISÍVEL (fora da tela)
✅ Validação antes de exibir ao usuário
✅ Usuário só vê Chrome FUNCIONANDO
✅ Experiência profissional e suave
✅ Retry inteligente (2 tentativas)
✅ Espera estendida para Windows (4-5s)
✅ Timeout aumentado (20s)
"""
import logging
import os
import sys
import glob
import json
import time
import subprocess
import tempfile
import shutil
import psutil
from contextlib import contextmanager
from pathlib import Path
from typing import Dict, Any, Optional, List

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.support.ui import WebDriverWait
from webdriver_manager.chrome import ChromeDriverManager

from integra.utils import get_resource_path, get_data_path


class SeleniumSetup:
    """
    Classe responsável por configurar e gerenciar o ambiente Selenium para automação web.

    v2.5 - UX MELHORADA:
    - ✅ Chrome criado invisível (posição -2400,-2400)
    - ✅ Validação completa antes de exibir
    - ✅ Usuário só vê Chrome quando está funcionando
    - ✅ Tentativas falhadas fechadas silenciosamente
    - ✅ Experiência profissional sem "flicker"

    v2.5 - CORREÇÕES TÉCNICAS:
    - ✅ Removido chamada a método inexistente _limpar_user_data_dir_temporario()
    - ✅ Retry inteligente (2 tentativas com limpeza profunda)
    - ✅ Espera estendida: 2s→4s, 3s→5s para Windows liberar locks
    - ✅ Timeout aumentado: 15s→20s para processos terminarem

    v2.4 - MELHORIAS ANTERIORES:
    - Chrome gerencia user-data-dir automaticamente
    - Sem conflitos de lock
    - Mais rápido e confiável

    v2.3 - MELHORIAS ANTERIORES:
    - Espera ativa até processos Chrome/ChromeDriver terminarem (psutil)
    - Verificação de locks no sistema de arquivos
    - Limpeza sequencial validada
    """

    def __init__(self, download_folder: Optional[str] = None, custom_file_name: Optional[str] = None):
        """
        Inicializa a configuração do Selenium.

        Args:
            download_folder: Pasta para downloads (padrão: temporario/ via get_data_path)
            custom_file_name: Nome customizado para arquivos impressos em PDF
        """
        self.logger = logging.getLogger(__name__)
        self.driver_path = None

        # Configurar pasta de downloads
        if download_folder:
            self.download_folder = download_folder
        else:
            self.download_folder = get_data_path("temporario")

        self.custom_file_name = custom_file_name

        try:
            if not os.path.exists(self.download_folder):
                os.makedirs(self.download_folder)
                self.logger.info("Pasta de downloads criada: {}".format(self.download_folder))
            else:
                self.logger.info("Pasta de downloads: {}".format(self.download_folder))

            self.limpar_downloads()
        except Exception as e:
            self.logger.error("Erro ao configurar pasta de downloads: {}".format(str(e)))
            raise

    @property
    def get_download_folder(self) -> str:
        """Retorna o caminho da pasta de downloads"""
        return self.download_folder

    def limpar_downloads(self, padroes: Optional[List[str]] = None) -> None:
        """
        Remove arquivos com padrões específicos da pasta de downloads.

        Args:
            padroes: Lista de padrões glob para arquivos a remover
        """
        if padroes is None:
            padroes = ['hodcivws*.jsp']

        self.logger.info("Limpando pasta de downloads: {}".format(self.download_folder))
        try:
            for padrao in padroes:
                arquivos = glob.glob(os.path.join(self.download_folder, padrao))
                for arquivo in arquivos:
                    os.remove(arquivo)
                    self.logger.debug("Arquivo removido: {}".format(arquivo))
            self.logger.info("Pasta de downloads limpa com sucesso")
        except Exception as e:
            self.logger.error("Erro ao limpar downloads: {}".format(str(e)))
            raise

    def _aguardar_processos_chrome_terminarem(self, timeout: int = 20) -> bool:
        """
        v2.5: Espera ativa até que TODOS os processos Chrome/ChromeDriver terminem.
        Usa psutil para verificação precisa.
        TIMEOUT AUMENTADO: 15s → 20s

        Args:
            timeout: Tempo máximo de espera em segundos

        Returns:
            bool: True se processos terminaram, False se timeout
        """
        print("[SETUP v2.5] Aguardando processos Chrome terminarem...")
        inicio = time.time()

        while (time.time() - inicio) < timeout:
            processos_ativos = []

            try:
                for proc in psutil.process_iter(['name']):
                    nome = proc.info['name'].lower()
                    if 'chrome.exe' in nome or 'chromedriver.exe' in nome:
                        processos_ativos.append(proc.info['name'])
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue

            if not processos_ativos:
                tempo_espera = time.time() - inicio
                print("[SETUP v2.5] Todos os processos Chrome terminaram ({:.1f}s)".format(tempo_espera))
                return True

            # Ainda há processos ativos
            if len(processos_ativos) <= 3:  # Poucos processos restantes
                print("[SETUP v2.5] Aguardando {} processos terminarem...".format(len(processos_ativos)))

            time.sleep(0.5)

        # Timeout
        print("[SETUP v2.5] AVISO: Timeout ao aguardar processos (alguns podem ainda estar ativos)")
        return False

    def _limpar_processos_chrome(self) -> None:
        """
        v2.5: Limpa processos e AGUARDA com tempo estendido para Windows.
        ESPERA ESTENDIDA: 2s→4s, 3s→5s
        """
        try:
            if os.name == 'nt':  # Windows
                print("[SETUP v2.5] Encerrando processos Chrome...")

                # Matar processos chrome.exe e chromedriver.exe
                subprocess.run(
                    ['taskkill', '/F', '/IM', 'chrome.exe'],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    timeout=5
                )
                subprocess.run(
                    ['taskkill', '/F', '/IM', 'chromedriver.exe'],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    timeout=5
                )

                # v2.5: Aguardar ativamente até processos terminarem
                if self._aguardar_processos_chrome_terminarem(timeout=20):
                    # ✅ Aumentar espera para Windows liberar locks: 2→4s
                    print("[SETUP v2.5] Aguardando Windows liberar locks do sistema...")
                    time.sleep(4)
                    print("[SETUP v2.5] Processos Chrome finalizados e locks liberados")
                else:
                    # ✅ Mesmo com timeout, dar 5s para Windows liberar locks
                    print("[SETUP v2.5] Forçando aguardo adicional de 5s...")
                    time.sleep(5)

        except Exception as e:
            self.logger.warning("Aviso ao limpar processos: {}".format(e))

    def _limpar_user_data_dirs_antigos(self) -> None:
        """
        v2.5: Limpa user-data-dirs antigos de versões anteriores (>5min).
        Mantido para limpeza de lixo de versões antigas.
        """
        try:
            temp_base = tempfile.gettempdir()
            tempo_agora = time.time()
            tempo_limite = 5 * 60  # 5 minutos

            # Buscar todas as pastas chrome_profile_* antigas
            padrao = os.path.join(temp_base, "chrome_profile_*")
            pastas_removidas = 0

            for pasta in glob.glob(padrao):
                try:
                    idade = tempo_agora - os.path.getmtime(pasta)

                    if idade > tempo_limite:
                        shutil.rmtree(pasta, ignore_errors=True)

                        if not os.path.exists(pasta):
                            pastas_removidas += 1

                except Exception:
                    continue

            if pastas_removidas > 0:
                print("[SETUP v2.5] {} user-data-dirs antigos removidos".format(pastas_removidas))

        except Exception as e:
            self.logger.warning("Aviso ao limpar user-data-dirs antigos: {}".format(e))

    def _limpar_pasta_temp_chrome(self) -> None:
        """
        v2.5: Limpa pastas temporárias do Chrome incluindo DevToolsActivePort.
        """
        try:
            temp_base = tempfile.gettempdir()

            # 1. Remove pastas scoped_dir antigas
            for pasta in glob.glob(os.path.join(temp_base, "scoped_dir*")):
                try:
                    shutil.rmtree(pasta, ignore_errors=True)
                except:
                    pass

            # 2. Limpar pasta .com.google.Chrome específica
            chrome_temp = os.path.join(temp_base, ".com.google.Chrome*")
            for pasta in glob.glob(chrome_temp):
                try:
                    shutil.rmtree(pasta, ignore_errors=True)
                except:
                    pass

            # 3. Limpar DevToolsActivePort diretamente
            user_data_temp = os.path.join(temp_base, "Temp", "scoped_dir*")
            for pasta in glob.glob(user_data_temp):
                devtools_file = os.path.join(pasta, "DevToolsActivePort")
                if os.path.exists(devtools_file):
                    try:
                        os.remove(devtools_file)
                    except:
                        pass

            print("[SETUP v2.5] Pasta temp do Chrome limpa")

        except Exception as e:
            self.logger.warning("Aviso ao limpar pasta temp: {}".format(e))

    def _get_chromedriver_path(self) -> Optional[str]:
        """
        Busca o ChromeDriver de forma inteligente e portátil.

        Returns:
            str: Caminho do ChromeDriver ou None se não encontrado
        """
        # 1. Detectar se está rodando como PyInstaller
        if getattr(sys, 'frozen', False):
            if hasattr(sys, '_MEIPASS'):
                base_path = Path(sys._MEIPASS)
            else:
                base_path = Path(sys.executable).parent

            driver_path = base_path / 'drivers' / 'chromedriver.exe'

            if driver_path.exists():
                self.logger.info("ChromeDriver encontrado (PyInstaller): {}".format(driver_path))
                return str(driver_path)

        # 2. Ambiente de desenvolvimento: buscar em ~/.wdm/
        wdm_base = Path.home() / '.wdm' / 'drivers' / 'chromedriver' / 'win64'

        if wdm_base.exists():
            drivers = list(wdm_base.rglob('chromedriver.exe'))

            if drivers:
                driver_path = max(drivers, key=lambda p: p.stat().st_mtime)
                self.logger.info("ChromeDriver encontrado (.wdm): {}".format(driver_path))
                return str(driver_path)

        self.logger.warning("ChromeDriver nao encontrado em cache local")
        return None

    def verificar_driver(self) -> str:
        """
        Verifica e instala o ChromeDriver se necessário.

        Returns:
            str: Caminho do ChromeDriver instalado
        """
        try:
            driver_path = self._get_chromedriver_path()

            if driver_path:
                self.driver_path = driver_path
                self.logger.info("ChromeDriver verificado: {}".format(driver_path))
                return driver_path

            if not getattr(sys, 'frozen', False):
                self.logger.info("Baixando ChromeDriver via ChromeDriverManager...")
                self.driver_path = ChromeDriverManager().install()
                self.logger.info("ChromeDriver instalado: {}".format(self.driver_path))
                return self.driver_path
            else:
                raise FileNotFoundError(
                    "ChromeDriver nao encontrado no executavel. "
                    "Certifique-se de distribuir o chromedriver.exe na pasta 'drivers/'"
                )

        except Exception as e:
            self.logger.error("Erro ao verificar ChromeDriver: {}".format(str(e)))
            raise Exception("Erro ao verificar ChromeDriver: {}".format(str(e)))

    def _configurar_opcoes_chrome(self, options: Options) -> None:
        """
        v2.5: Configura opções do Chrome de forma otimizada.

        Args:
            options: Objeto Options do Selenium Chrome
        """
        # Configurações de impressão PDF
        settings = {
            "recentDestinations": [{
                "id": "Save as PDF",
                "origin": "local",
                "account": ""
            }],
            "selectedDestinationId": "Save as PDF",
            "version": 2
        }

        if self.custom_file_name:
            settings["recentDestinations"][0]["customName"] = self.custom_file_name

        # Preferências do Chrome
        prefs = {
            "download.default_directory": self.download_folder,
            "download.prompt_for_download": False,
            "download.directory_upgrade": True,
            "safebrowsing.enabled": True,
            # DESABILITADO: Causa pagina intermediaria "Abrir" no ChromeDriver para PDFs
            # "plugins.always_open_pdf_externally": True,
            "plugins.plugins_disabled": ["Chrome PDF Viewer"],
            "profile.default_content_settings.popups": 0,
            "profile.default_content_setting_values.automatic_downloads": 1,
            "credentials_enable_service": False,
            "password_manager_enabled": False,
            "printing.print_preview_sticky_settings.appState": json.dumps(settings),
            "savefile.default_directory": self.download_folder,
            "profile.default_content_setting_values.notifications": 2,
        }

        if self.custom_file_name:
            prefs["printing.default_destination_selection_rules"] = json.dumps({
                "kind": "local",
                "namePattern": self.custom_file_name
            })

        options.add_experimental_option("prefs", prefs)

        # Opções essenciais para ocultar automação
        options.add_experimental_option("excludeSwitches", ["enable-automation", "enable-logging"])
        options.add_experimental_option("useAutomationExtension", False)

        # Argumentos otimizados
        argumentos = [
            "--disable-popup-blocking",
            "--kiosk-printing",
            "--disable-infobars",
            "--ignore-certificate-errors",
            "--allow-running-insecure-content",
            "--ignore-ssl-errors",
            "--allow-insecure-localhost",
            "--disable-web-security",
            "--window-size=1366,768",
            "--disable-blink-features=AutomationControlled",
            "--disable-gpu",
            "--disable-dev-shm-usage",
            "--no-sandbox",
            "--disable-features=VizDisplayCompositor",
            "--disable-software-rasterizer",
            "--remote-debugging-port=0",
            "--disable-background-networking",
            "--disable-sync",
            "--metrics-recording-only",
            "--mute-audio",
            "--disable-crash-reporter",
            "--disable-extensions",
            "--disable-background-timer-throttling",
            "--disable-renderer-backgrounding",
            "--disable-backgrounding-occluded-windows",
            "--disable-breakpad",
            "--disable-component-extensions-with-background-pages",
            "--disable-ipc-flooding-protection",
            "--disable-logging",
            "--log-level=3",
            "--silent",
            "--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        ]

        # v2.5: Chrome gerencia user-data-dir automaticamente (sem customização)

        for arg in argumentos:
            options.add_argument(arg)

        options.page_load_strategy = 'eager'

    def _aplicar_scripts_antideteccao(self, navegador: webdriver.Chrome) -> None:
        """
        Aplica scripts para mascarar automação.

        Args:
            navegador: Instância do WebDriver Chrome
        """
        scripts = [
            "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})",
            "window.navigator.chrome = { runtime: {} };",
            "Object.defineProperty(navigator, 'languages', { get: () => ['pt-BR', 'pt', 'en-US', 'en'] });",
            "Object.defineProperty(navigator, 'plugins', { get: () => [1, 2, 3, 4, 5] });",
        ]

        for script in scripts:
            try:
                navegador.execute_script(script)
            except Exception as e:
                self.logger.warning("Erro ao executar script anti-deteccao: {}".format(e))

    def _validar_driver_responsivo(self, navegador: webdriver.Chrome) -> bool:
        """
        v2.5: Valida se o Chrome está realmente responsivo após criação.

        Args:
            navegador: Instância do WebDriver

        Returns:
            bool: True se driver está responsivo
        """
        try:
            result = navegador.execute_script("return 'ok';")

            if result == "ok":
                print("[SETUP v2.5] Chrome validado e responsivo")
                return True
            else:
                return False

        except Exception as e:
            self.logger.warning("Chrome NAO esta responsivo: {}".format(e))
            return False

    def setup_driver(self, opcoes_extras: Optional[Dict[str, Any]] = None) -> webdriver.Chrome:
        """
        v2.5: Configura Chrome WebDriver com RETRY INTELIGENTE + UX MELHORADA.

        MELHORIAS DE UX (NOVA!):
        - ✅ Chrome criado INVISÍVEL primeiro (posição -2400,-2400)
        - ✅ Validação completa antes de mostrar ao usuário
        - ✅ Apenas Chrome FUNCIONAL é exibido
        - ✅ Usuário não vê tentativas falhadas
        - ✅ Experiência suave e profissional

        CORREÇÕES TÉCNICAS:
        - ✅ Removido chamada a _limpar_user_data_dir_temporario() inexistente
        - ✅ Retry inteligente (2 tentativas)
        - ✅ Limpeza profunda entre tentativas
        - ✅ Espera estendida (4-5s para Windows)
        - ✅ Timeout aumentado (20s)

        Args:
            opcoes_extras: Opções extras para configuração

        Returns:
            webdriver.Chrome: Instância configurada do driver
        """
        print("\n" + "=" * 60)
        print("[SETUP v2.5] Inicializando Chrome (Invisivel ate validacao)")
        print("=" * 60)
        inicio = time.time()

        # Tentativa com até 2 iterações
        for tentativa in range(1, 3):
            navegador = None

            try:
                if tentativa > 1:
                    print("\n[SETUP v2.5] === TENTATIVA {} DE 2 (INVISIVEL) ===".format(tentativa))
                    print("[SETUP v2.5] Limpeza profunda do ambiente...")

                    # Limpeza PROFUNDA na segunda tentativa
                    self._limpar_user_data_dirs_antigos()
                    self._limpar_pasta_temp_chrome()
                    self._limpar_processos_chrome()

                    # Aguardar EXTRA para garantir
                    print("[SETUP v2.5] Aguardando 3s extras para estabilizar...")
                    time.sleep(3)
                else:
                    print("[SETUP v2.5] === TENTATIVA 1 DE 2 (INVISIVEL) ===")
                    # Limpeza normal na primeira tentativa
                    self._limpar_user_data_dirs_antigos()
                    self._limpar_pasta_temp_chrome()
                    self._limpar_processos_chrome()

                print("[SETUP v2.5] Ambiente preparado - criando Chrome INVISIVEL...")

                options = Options()
                self._configurar_opcoes_chrome(options)

                # Adiciona opções extras se fornecidas
                if opcoes_extras:
                    for metodo, args in opcoes_extras.items():
                        if isinstance(args, list):
                            getattr(options, metodo)(*args)
                        else:
                            getattr(options, metodo)(args)

                # Usar driver_path verificado
                if not self.driver_path:
                    driver_path = self._get_chromedriver_path()

                    if not driver_path:
                        raise FileNotFoundError(
                            "ChromeDriver nao encontrado. Execute verificar_driver() primeiro."
                        )

                    self.driver_path = driver_path

                service = Service(executable_path=self.driver_path)
                service.log_path = os.devnull

                # ✅ CRIAR CHROME INVISÍVEL (fora da tela)
                print("[SETUP v2.5] Criando Chrome invisivel para validacao...")

                # Adicionar argumentos para janela fora da tela
                options.add_argument("--window-position=-2400,-2400")
                # ✅ CORREÇÃO: NÃO sobrescrever window-size (usar padrão 1366x768 da linha 152)
                # REMOVIDO: options.add_argument("--window-size=1,1")

                navegador = webdriver.Chrome(service=service, options=options)

                print("[SETUP v2.5] Chrome criado (ainda invisivel)")

                tempo_criacao = time.time() - inicio
                self.logger.info("Chrome WebDriver criado em {:.2f}s (invisivel)".format(tempo_criacao))

                # Timeouts estendidos
                navegador.set_page_load_timeout(60)
                navegador.set_script_timeout(45)
                navegador.implicitly_wait(15)

                # Anti-detecção
                self._aplicar_scripts_antideteccao(navegador)

                # ✅ NOVO: Redimensionar ANTES de validar (previne problemas com popups)
                print("[SETUP v2.5] Ajustando tamanho da janela (ainda invisivel)...")
                try:
                    navegador.set_window_size(1366, 768)
                    print("[SETUP v2.5] Tamanho ajustado: 1366x768 (invisivel)")
                except Exception as e:
                    self.logger.warning("Aviso ao redimensionar: {}".format(e))

                # ✅ VALIDAR RESPONSIVIDADE (ainda invisível)
                print("[SETUP v2.5] Validando Chrome (invisivel)...")
                if not self._validar_driver_responsivo(navegador):
                    raise Exception("Chrome nao esta responsivo")

                # ✅ TUDO OK! AGORA SIM MOSTRAR PARA O USUÁRIO
                print("[SETUP v2.5] Chrome validado! Exibindo para o usuario...")

                try:
                    # Mover para posição visível e maximizar
                    navegador.set_window_position(0, 0)
                    navegador.maximize_window()
                    print("[SETUP v2.5] Chrome agora visivel e maximizado")
                except Exception as e:
                    self.logger.warning("Aviso ao maximizar janela: {}".format(e))

                tempo_total = time.time() - inicio
                print("=" * 60)
                print("[SETUP v2.5] SUCESSO na tentativa {}! Tempo: {:.2f}s".format(tentativa, tempo_total))
                print("[SETUP v2.5] Chrome exibido apenas apos validacao bem-sucedida")
                print("=" * 60 + "\n")
                self.logger.info("Chrome WebDriver configurado em {:.2f}s".format(tempo_total))

                return navegador

            except Exception as e:
                print("\n" + "=" * 60)
                print("[SETUP v2.5] ERRO na tentativa {} (invisivel)".format(tentativa))
                print("Tipo: {}".format(type(e).__name__))
                print("Mensagem: {}".format(str(e)))
                print("=" * 60 + "\n")

                # ✅ FECHAR CHROME SILENCIOSAMENTE (usuário não vê)
                if navegador:
                    try:
                        print("[SETUP v2.5] Fechando Chrome com falha (usuario nao viu)...")
                        navegador.quit()
                        print("[SETUP v2.5] Chrome com falha fechado silenciosamente")
                    except:
                        pass

                # Se é a última tentativa, propagar erro
                if tentativa == 2:
                    print("[SETUP v2.5] Todas as tentativas falharam")
                    self.logger.error("Erro ao inicializar Chrome WebDriver apos 2 tentativas: {}".format(str(e)))
                    raise

                # Senão, aguardar antes de próxima tentativa
                print("[SETUP v2.5] Aguardando 3s antes de nova tentativa (invisivel)...")
                time.sleep(3)

        # Nunca deve chegar aqui, mas por segurança
        raise Exception("Falha ao criar Chrome WebDriver apos todas as tentativas")

    def fechar_popup_impressao(self, driver: Optional[webdriver.Chrome] = None, tempo_espera: int = 5) -> bool:
        """
        Fecha o popup de impressão após a conclusão da impressão.

        Args:
            driver: Instância do WebDriver
            tempo_espera: Tempo de espera antes de fechar (segundos)

        Returns:
            bool: True se fechou com sucesso
        """
        driver = driver or getattr(self, 'driver', None)

        if not driver:
            self.logger.error("Nenhum driver fornecido")
            return False

        try:
            janela_principal = driver.current_window_handle

            WebDriverWait(driver, 10).until(
                lambda d: len(d.window_handles) > 1
            )

            janelas = driver.window_handles
            driver.switch_to.window(janelas[-1])
            time.sleep(tempo_espera)
            driver.close()
            driver.switch_to.window(janela_principal)

            self.logger.info("Popup de impressao fechado com sucesso")
            return True
        except Exception as e:
            self.logger.error("Erro ao fechar popup de impressao: {}".format(str(e)))
            try:
                driver.switch_to.window(janela_principal)
            except:
                pass
            return False

    @contextmanager
    def get_driver(self, opcoes_extras: Optional[Dict[str, Any]] = None):
        """
        Context manager para criar e gerenciar o driver de forma segura.
        v2.5: Chrome gerencia limpeza automaticamente

        Args:
            opcoes_extras: Opções extras para o driver

        Yields:
            webdriver.Chrome: Driver configurado
        """
        driver = None
        try:
            driver = self.setup_driver(opcoes_extras)
            self.logger.info("Driver criado e pronto para uso")
            yield driver
        finally:
            if driver:
                self.logger.info("Encerrando driver")
                driver.quit()
            # v2.5: Chrome limpa diretórios temporários automaticamente