"""
Módulo para manipulação de ícones da barra de processo do SEI.

Este módulo fornece funcionalidades para:
- Clicar em ícones da barra de ferramentas de processos
- Navegar entre iframes para acessar ícones

Changelog v2.2:
- ✅ REMOVIDO completamente o bloco finally
- ✅ REMOVIDO parâmetro auto_switch_default
- ✅ Gerenciamento de contexto é responsabilidade de cada módulo chamador
- ✅ Simplificação do método clicar_icone_barra()
"""

import logging
import random
import time
from typing import Optional, Callable
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException

from .iframes import IframesSei


class IconesBarraProcessoSei:
    """
    Classe para manipular ícones da barra de processo do SEI.

    Permite clicar em ícones da barra de ferramentas dos processos,
    como "Editar Conteúdo", "Incluir Documento", etc.

    Args:
        navegador: Instância do WebDriver do Selenium
        cod_icone: Título do ícone a ser clicado (ex: "Editar Conteúdo")
        callback_log: Função de callback para logging (opcional)
    """

    def __init__(
        self,
        navegador,
        cod_icone: str,
        callback_log: Optional[Callable[[str, str], None]] = None
    ):
        self.driver = navegador
        self.cod_icone = cod_icone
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

    def clicar_icone_barra(self) -> bool:
        """
        Clica no ícone da barra de processo do SEI.

        Navega pelos iframes necessários e clica no ícone especificado.

        IMPORTANTE: Este método NÃO retorna o contexto para default_content.
        O módulo chamador é responsável por gerenciar o contexto após o clique.

        Returns:
            True se clicou com sucesso, False caso contrário
        """
        self.log(f"Iniciando clique no ícone: {self.cod_icone}")
        time.sleep(2)

        try:
            # Etapa 1: Selecionar processo na árvore
            if not self._selecionar_processo_arvore():
                return False

            # Etapa 2: Navegar para frame de documentos
            if not self._navegar_frame_documentos():
                return False

            # Etapa 3: Clicar no ícone
            if not self._clicar_icone():
                return False

            self.log(f"Ícone '{self.cod_icone}' clicado com sucesso", "success")
            return True

        except Exception as e:
            self.log(f"Erro ao clicar no ícone: {str(e)}", "error")
            return False

    def _selecionar_processo_arvore(self) -> bool:
        """
        Seleciona o processo na árvore de documentos.

        Returns:
            True se selecionou com sucesso, False caso contrário
        """
        try:
            self.driver.switch_to.default_content()
            WebDriverWait(self.driver, 5).until(
                EC.frame_to_be_available_and_switch_to_it((By.NAME, 'ifrArvore'))
            )
            self.log("Switch para iframe ifrArvore realizado", "debug")

            process = WebDriverWait(self.driver, 5).until(
                EC.presence_of_element_located((By.CLASS_NAME, 'infraArvoreNoSelecionado'))
            )
            process.click()
            self.log("Processo na árvore selecionado", "debug")

            time.sleep(self._tempo_aleatorio())
            return True

        except TimeoutException:
            self.log("Elemento do processo não encontrado dentro do tempo limite", "error")
            return False
        except Exception as e:
            self.log(f"Erro ao selecionar processo: {str(e)}", "error")
            return False

    def _navegar_frame_documentos(self) -> bool:
        """
        Navega para o frame de exibição de documentos.

        Returns:
            True se navegou com sucesso, False caso contrário
        """
        try:
            self.log("Navegando para frame de documentos", "debug")
            IframesSei(self.driver, "Exibe frame documentos", self.callback_log).navegar_iframes_sei()
            self.log("Navegação para frame de documentos realizada", "debug")
            return True

        except Exception as e:
            self.log(f"Erro ao navegar para frame de documentos: {str(e)}", "error")
            return False

    def _clicar_icone(self) -> bool:
        """
        Clica no ícone especificado.

        Returns:
            True se clicou com sucesso, False caso contrário
        """
        try:
            WebDriverWait(self.driver, 10).until(
                EC.element_to_be_clickable((By.XPATH, f'//img[@title="{self.cod_icone}"]'))
            ).click()

            self.log(f"Ícone '{self.cod_icone}' clicado", "debug")
            time.sleep(self._tempo_aleatorio())
            return True

        except TimeoutException:
            self.log(f"Ícone '{self.cod_icone}' não encontrado ou não clicável", "error")
            return False
        except Exception as e:
            self.log(f"Erro ao clicar no ícone: {str(e)}", "error")
            return False