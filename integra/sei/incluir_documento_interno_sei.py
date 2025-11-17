# -*- coding: utf-8 -*-
"""
Módulo para inclusão de documentos internos no sistema SEI.
"""

import logging
import random
import time
from typing import Optional, Callable
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait, Select
from selenium.webdriver.support import expected_conditions as EC

from .icones_barra_processo import IconesBarraProcessoSei


class IncluirDocumentoInternoSei:
    """
    Gerencia a inclusão de documentos internos no sistema SEI.

    Args:
        driver: Instância do WebDriver
        tipo_documento: Tipo do documento (ex: "Despacho")
        protocolo_base: Protocolo do documento base
        nome_arvore: Nome na árvore de processos
        callback_log: Função callback para logging (opcional)
    """

    def __init__(
            self,
            driver,
            tipo_documento: str,
            protocolo_base: str,
            nome_arvore: str,
            callback_log: Optional[Callable[[str, str], None]] = None
    ):
        self.driver = driver
        self.tipo_documento = tipo_documento
        self.protocolo_base = protocolo_base
        self.nome_arvore = nome_arvore
        self.callback_log = callback_log
        self.logger = logging.getLogger(__name__)
        self._janela_original: Optional[str] = None

    def log(self, mensagem: str, tipo: str = "info"):
        """Loga mensagem via callback ou logger padrão."""
        if self.callback_log:
            self.callback_log(mensagem, tipo)

        if tipo == "error":
            self.logger.error(mensagem)
        elif tipo == "warning":
            self.logger.warning(mensagem)
        else:
            self.logger.info(mensagem)

    def _tempo_aleatorio(self, min_sec: float = 0.5, max_sec: float = 1.5) -> float:
        """Gera tempo aleatório para simular comportamento humano."""
        return random.uniform(min_sec, max_sec)

    def incluir_documento(self) -> Optional[str]:
        """
        Executa fluxo completo de inclusão de documento interno no SEI.

        Returns:
            Handle da janela original ou None em caso de erro
        """
        self.log("Iniciando inclusão de documento: Tipo '{}', Protocolo '{}'.".format(
            self.tipo_documento, self.protocolo_base
        ))

        self.driver.implicitly_wait(5)

        try:
            # Navega para frame e clica em incluir
            self.driver.switch_to.default_content()
            self.driver.switch_to.frame('ifrArvore')
            time.sleep(self._tempo_aleatorio())

            IconesBarraProcessoSei(self.driver, "Incluir Documento", self.callback_log).clicar_icone_barra()
            self.log("Ícone 'Incluir Documento' clicado")
            time.sleep(self._tempo_aleatorio())

            # Filtra tipo documento
            self.driver.find_element(By.XPATH, '//*[@id="txtFiltro"]').send_keys(
                self.tipo_documento, Keys.TAB, Keys.ENTER
            )
            self.log("Documento tipo '{}' filtrado".format(self.tipo_documento))
            time.sleep(self._tempo_aleatorio())

            # Configura protocolo base
            self.driver.find_element(
                By.XPATH, '//*[@id="divOptProtocoloDocumentoTextoBase"]/div/label'
            ).click()
            time.sleep(self._tempo_aleatorio())

            self.driver.find_element(
                By.XPATH, '//*[@id="txtProtocoloDocumentoTextoBase"]'
            ).send_keys(self.protocolo_base)
            self.log("Protocolo '{}' inserido".format(self.protocolo_base))
            time.sleep(self._tempo_aleatorio())

            # Configura nome árvore
            self.driver.find_element(By.ID, 'txtNomeArvore').send_keys(self.nome_arvore)
            self.log("Nome árvore '{}' inserido".format(self.nome_arvore))
            time.sleep(self._tempo_aleatorio())

            # Configura restrição
            self.driver.find_element(By.XPATH, '//*[@id="divOptRestrito"]/div/label').click()
            time.sleep(self._tempo_aleatorio())

            drop = Select(self.driver.find_element(By.XPATH, '//*[@id="selHipoteseLegal"]'))
            drop.select_by_visible_text("Informação Pessoal (Art. 31 da Lei nº 12.527/2011)")
            self.log("Hipótese legal selecionada")
            time.sleep(self._tempo_aleatorio())

            # Salva e obtém nova janela
            self._janela_original = self.driver.current_window_handle
            handles_antes = self.driver.window_handles.copy()

            self.driver.find_element(By.XPATH, '//*[@id="btnSalvar"]').click()
            self.log("Documento salvo")

            # Aguarda nova janela
            WebDriverWait(self.driver, 10).until(
                lambda d: len(set(d.window_handles) - set(handles_antes)) == 1
            )

            nova_janela = list(set(self.driver.window_handles) - set(handles_antes))[0]

            # Prepara janela de edição
            self.driver.switch_to.window(nova_janela)
            self.driver.maximize_window()
            time.sleep(self._tempo_aleatorio())
            self.driver.refresh()
            time.sleep(self._tempo_aleatorio())

            try:
                import locale
                locale.setlocale(locale.LC_TIME, 'pt_BR.UTF-8')
            except:
                self.log("Locale pt_BR.UTF-8 não disponível", "warning")

            self.log("Documento incluído com sucesso", "success")
            return self._janela_original

        except Exception as e:
            self.log("Erro ao incluir documento: {}".format(str(e)), "error")
            return None

    def restaurar_janela_original(self):
        """Restaura foco para janela original do SEI."""
        if self._janela_original:
            self.driver.switch_to.window(self._janela_original)
            self.log("Janela original restaurada")