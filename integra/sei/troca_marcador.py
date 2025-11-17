"""
Módulo para troca de marcadores em processos do SEI.

Este módulo fornece funcionalidades para:
- Remover marcadores existentes
- Adicionar novos marcadores
- Inserir mensagens ao trocar marcadores
- Verificar se marcador foi aplicado corretamente
"""

import logging
import random
import time
from typing import Optional
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException
from selenium.webdriver.common.action_chains import ActionChains
from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_result,
    retry_if_exception_type
)

from .iframes import IframesSei
from .icones_barra_processo import IconesBarraProcessoSei
from integra.comum import PrimeiroPlanoNavegador


class TrocaMarcadorSei:
    """
    Classe para trocar marcadores em processos do SEI.

    Permite remover marcadores existentes e adicionar novos marcadores
    em um processo, com mensagem opcional.

    Args:
        navegador: Instância do WebDriver do Selenium
        mensagem: Mensagem a ser inserida ao adicionar marcador
        remover: Nome do marcador a ser removido (vazio para não remover)
        inserir: Nome do marcador a ser inserido (vazio para não inserir)
        retornar_controle_processos: Se deve retornar ao controle de processos ao final
        callback_log: Função de callback para logging (opcional)
    """

    def __init__(
            self,
            navegador,
            mensagem: str,
            remover: str = "",
            inserir: str = "",
            retornar_controle_processos: bool = True,
            callback_log: Optional[callable] = None
    ):
        self.driver = navegador
        self.mensagem = mensagem
        self.remover = remover
        self.inserir = inserir
        self.retornar_controle_processos = retornar_controle_processos
        self.callback_log = callback_log
        self.logger = logging.getLogger(__name__)

    def log(self, mensagem: str, tipo: str = "info"):
        """
        Loga uma mensagem através do callback ou logger padrão.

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

    def _tempo_aleatorio(self, min_sec: float = 0.5, max_sec: float = 1.5) -> float:
        """
        Gera um tempo aleatório para simular comportamento humano.

        Args:
            min_sec: Tempo mínimo em segundos
            max_sec: Tempo máximo em segundos

        Returns:
            Tempo aleatório em segundos
        """
        return random.uniform(min_sec, max_sec)

    @retry(
        retry=(retry_if_result(lambda x: x is False) | retry_if_exception_type(TimeoutException)),
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        reraise=True
    )
    def _verifica_marcador_inserido(self) -> bool:
        """
        Verifica se o marcador foi inserido corretamente.

        Usa retry automático para garantir que o marcador foi aplicado.

        Returns:
            True se marcador encontrado, False caso contrário
        """
        self.log(f"Verificando presença do marcador: {self.inserir}")
        wait = WebDriverWait(self.driver, 3)

        try:
            time.sleep(1)
            xpath_busca = f'//img[contains(@title, "{self.inserir}")]'
            elemento = wait.until(EC.presence_of_element_located((By.XPATH, xpath_busca)))
            self.log(f"Marcador '{self.inserir}' encontrado", "success")
            return True

        except TimeoutException:
            self.log(f"Marcador '{self.inserir}' não encontrado nesta tentativa", "warning")
            return False

    def trocar_marcador(self) -> bool:
        """
        Realiza a troca de marcador no sistema SEI.

        Executa o fluxo completo de remoção de marcador antigo (se especificado)
        e adição de novo marcador (se especificado).

        Returns:
            True se troca foi bem-sucedida, False caso contrário
        """
        self.log(f"Iniciando troca de marcador - Remover: '{self.remover}', Inserir: '{self.inserir}'")
        wait = WebDriverWait(self.driver, 3)

        # Navegação inicial
        try:
            PrimeiroPlanoNavegador(self.driver, "SEI", self.callback_log).enviar_primeiro_plano()
            IframesSei(self.driver, 'Arvore documentos', self.callback_log).navegar_iframes_sei()
            self.log("Navegação para iframe 'Arvore documentos' realizada")
        except Exception as e:
            self.log(f"Erro ao navegar para iframe: {str(e)}", "error")
            return False

        # Clicar no elemento da árvore
        try:
            wait.until(EC.element_to_be_clickable(
                (By.CSS_SELECTOR, '.infraArvoreNoSelecionado, .infraArvoreNo, .noVisitado')
            )).click()
            self.log("Elemento da árvore selecionado")
        except TimeoutException:
            self.log("Elemento da árvore não encontrado", "error")
            return False

        self.driver.switch_to.default_content()

        # Navegar para frame de documentos
        try:
            IframesSei(self.driver, 'Exibe frame documentos', self.callback_log).navegar_iframes_sei()
            self.log("Navegação para iframe 'Exibe frame documentos' realizada")
        except Exception as e:
            self.log(f"Erro ao navegar para iframe: {str(e)}", "error")
            return False

        # Abrir gerenciador de marcadores
        try:
            icone = IconesBarraProcessoSei(self.driver, "Gerenciar Marcador", self.callback_log)
            if not icone.clicar_icone_barra():
                self.log("Erro ao clicar em 'Gerenciar Marcador'", "error")
                return False
            self.log("Ícone 'Gerenciar Marcador' clicado")
        except Exception as e:
            self.log(f"Erro ao clicar no ícone: {str(e)}", "error")
            return False

        time.sleep(self._tempo_aleatorio())

        # Remover marcador existente se especificado
        if self.remover != "":
            try:
                table = wait.until(EC.presence_of_element_located((By.TAG_NAME, 'table')))
                rows = table.find_elements(By.TAG_NAME, "tr")
                self.log("Tabela de marcadores carregada")

                for row in rows[1:]:
                    try:
                        if row.find_element(By.XPATH, "td[2]").text.strip() == self.remover:
                            target_link = row.find_element(
                                By.XPATH,
                                "td[6]//a[img[@src='/infra_css/svg/remover.svg']]"
                            )
                            ActionChains(self.driver).move_to_element(target_link).click(target_link).perform()
                            self.log(f"Marcador '{self.remover}' removido", "success")

                            alert = wait.until(EC.alert_is_present())
                            alert.accept()

                            if self.inserir == "":
                                return True

                            time.sleep(self._tempo_aleatorio())
                            break
                    except Exception as e:
                        self.logger.debug(f"Erro ao processar linha: {str(e)}")
                        continue

            except TimeoutException:
                self.log("Tabela de marcadores não encontrada", "error")

        # Adicionar novo marcador se especificado
        if self.inserir != "":
            try:
                # Clicar no botão adicionar
                try:
                    wait.until(EC.element_to_be_clickable((By.XPATH, '//*[@id="btnAdicionar"]'))).click()
                    self.log("Botão 'Adicionar' clicado")
                except:
                    self.log("Botão 'Adicionar' não encontrado, continuando...", "warning")

                time.sleep(self._tempo_aleatorio())

                # Selecionar marcador no dropdown
                dropdown = wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, ".dd-select")))
                dropdown.click()
                self.log("Dropdown de marcadores aberto")

                items = wait.until(EC.presence_of_all_elements_located((By.CSS_SELECTOR, ".dd-option-text")))
                time.sleep(0.6)

                marcador_encontrado = False
                for item in items:
                    if item.text == self.inserir:
                        time.sleep(0.6)
                        item.click()
                        self.log(f"Marcador '{self.inserir}' selecionado", "success")
                        marcador_encontrado = True
                        break

                if not marcador_encontrado:
                    self.log(f"Marcador '{self.inserir}' não encontrado na lista", "error")
                    return False

            except TimeoutException:
                self.log("Erro ao adicionar novo marcador", "error")
                return False

            # Inserir mensagem e salvar
            try:
                time.sleep(self._tempo_aleatorio())
                wait.until(EC.element_to_be_clickable((By.XPATH, '//*[@id="txaTexto"]'))).send_keys(self.mensagem)
                self.log(f"Mensagem inserida: {self.mensagem}")

                wait.until(EC.element_to_be_clickable((By.XPATH, '//*[@id="sbmSalvar"]'))).click()
                self.log("Botão 'Salvar' clicado")
            except TimeoutException:
                self.log("Erro ao inserir mensagem ou salvar", "error")
                return False

        # Verificar se marcador foi inserido (com retry)
        try:
            IframesSei(self.driver, 'Arvore documentos', self.callback_log).navegar_iframes_sei()
            self.log("Navegação para verificação do marcador")
        except Exception as e:
            self.log(f"Erro ao navegar para verificação: {str(e)}", "error")
            return False

        # Verificar marcador com retry
        try:
            resultado = self._verifica_marcador_inserido()
            if not resultado:
                self.log("Falha ao verificar marcador após múltiplas tentativas", "error")
                return False
        except Exception as e:
            self.log(f"Erro ao verificar marcador: {str(e)}", "error")
            return False

        # Finalizar retornando ao controle de processos (condicional)
        if self.retornar_controle_processos:
            try:
                icone = IconesBarraProcessoSei(self.driver, "Controle de Processos", self.callback_log)
                icone.clicar_icone_barra()
                self.log("Retornado ao 'Controle de Processos'", "success")
                self.driver.switch_to.default_content()
            except Exception as e:
                self.log(f"Erro ao retornar ao controle: {str(e)}", "error")
                return False
        else:
            self.log("Retorno ao 'Controle de Processos' pulado conforme configuração")
            self.driver.switch_to.default_content()

        return True