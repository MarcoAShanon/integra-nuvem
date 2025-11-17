"""
Gerenciamento de Iframes do SEI
================================

Classes para navegação segura entre os diferentes iframes
do sistema SEI.
"""

import logging
from typing import Optional
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, StaleElementReferenceException
from tenacity import retry, stop_after_attempt, wait_fixed, retry_if_exception_type


class IframesSei:
    """
    Classe para navegação entre iframes do sistema SEI.

    O SEI utiliza uma estrutura de iframes para organizar seu conteúdo.
    Esta classe facilita a navegação entre eles de forma segura e consistente.

    Iframes disponíveis:
        - "Arvore documentos": Árvore lateral com lista de documentos (ifrArvore)
        - "Exibe frame documentos": Frame principal de visualização (ifrVisualizacao)
        - "Exibe documentos": Frame aninhado para conteúdo HTML (ifrArvoreHtml)

    Attributes:
        driver: Instância do WebDriver do Selenium
        iframe (str): Nome identificador do iframe destino
        timeout (int): Tempo máximo de espera em segundos
        logger: Logger para registro de operações

    Exemplo:
        >>> iframe_manager = IframesSei(driver, "Arvore documentos")
        >>> if iframe_manager.navegar_iframes_sei():
        ...     print("Navegação bem-sucedida")
    """

    # Mapeamento de nomes amigáveis para identificadores técnicos
    IFRAME_MAP = {
        "Arvore documentos": {"type": "name", "value": "ifrArvore"},
        "Exibe frame documentos": {"type": "name", "value": "ifrVisualizacao"},
        "Exibe documentos": {"type": "id", "value": "ifrArvoreHtml"},
    }

    # Configurações de retry
    MAX_TENTATIVAS = 3
    INTERVALO_RETRY = 2  # segundos

    def __init__(self, driver, iframe: str, timeout: int = 10):
        """
        Inicializa o gerenciador de iframes.

        Args:
            driver: Instância do WebDriver
            iframe: Nome do iframe destino (usar nomes do IFRAME_MAP)
            timeout: Tempo máximo de espera em segundos

        Raises:
            ValueError: Se o nome do iframe não for reconhecido
        """
        self.driver = driver
        self.iframe = iframe
        self.timeout = timeout
        self.logger = logging.getLogger(self.__class__.__name__)

        # Valida se o iframe é conhecido
        if iframe not in self.IFRAME_MAP:
            iframes_disponiveis = ", ".join(self.IFRAME_MAP.keys())
            raise ValueError(
                f"Iframe '{iframe}' não reconhecido. "
                f"Iframes disponíveis: {iframes_disponiveis}"
            )

    @retry(
        stop=stop_after_attempt(MAX_TENTATIVAS),
        wait=wait_fixed(INTERVALO_RETRY),
        retry=retry_if_exception_type((TimeoutException, StaleElementReferenceException)),
        reraise=True
    )
    def navegar_iframes_sei(self) -> bool:
        """
        Navega para o iframe especificado com retry automático.

        Sempre retorna ao contexto padrão antes de navegar para o iframe.
        Utiliza retry automático em caso de erros temporários.

        Returns:
            bool: True se navegação foi bem-sucedida, False caso contrário

        Raises:
            TimeoutException: Se não conseguir acessar iframe após todas as tentativas

        Exemplo:
            >>> iframe_manager = IframesSei(driver, "Arvore documentos")
            >>> sucesso = iframe_manager.navegar_iframes_sei()
        """
        try:
            self.logger.info(f'Iniciando navegação para iframe: {self.iframe}')

            # Sempre volta ao contexto padrão primeiro
            self.driver.switch_to.default_content()

            # Obtém configuração do iframe
            config = self.IFRAME_MAP[self.iframe]

            # Navega baseado no tipo de iframe
            if self.iframe == "Arvore documentos":
                return self._navegar_arvore_documentos(config)

            elif self.iframe == "Exibe frame documentos":
                return self._navegar_exibe_frame_documentos(config)

            elif self.iframe == "Exibe documentos":
                return self._navegar_exibe_documentos(config)

            return False

        except Exception as e:
            self.logger.error(f'Erro ao navegar para iframe "{self.iframe}": {str(e)}')
            # Tenta voltar ao contexto padrão em caso de erro
            try:
                self.driver.switch_to.default_content()
            except:
                pass
            raise

    def _navegar_arvore_documentos(self, config: dict) -> bool:
        """
        Navega para o iframe da árvore de documentos (lateral esquerda).

        Args:
            config: Configuração do iframe

        Returns:
            bool: True se navegação foi bem-sucedida
        """
        wait = WebDriverWait(self.driver, self.timeout)
        wait.until(EC.frame_to_be_available_and_switch_to_it((By.NAME, config['value'])))
        self.logger.info('Switch para iframe "Arvore documentos" realizado com sucesso')
        return True

    def _navegar_exibe_frame_documentos(self, config: dict) -> bool:
        """
        Navega para o iframe principal de visualização.

        Args:
            config: Configuração do iframe

        Returns:
            bool: True se navegação foi bem-sucedida
        """
        wait = WebDriverWait(self.driver, self.timeout)
        wait.until(EC.frame_to_be_available_and_switch_to_it((By.NAME, config['value'])))
        self.logger.info('Switch para iframe "Exibe frame documentos" realizado com sucesso')
        return True

    def _navegar_exibe_documentos(self, config: dict) -> bool:
        """
        Navega para o iframe aninhado de conteúdo HTML.
        Requer passar primeiro pelo iframe de visualização.

        Args:
            config: Configuração do iframe

        Returns:
            bool: True se navegação foi bem-sucedida
        """
        wait = WebDriverWait(self.driver, self.timeout)

        # Primeiro vai para o iframe de visualização
        wait.until(EC.frame_to_be_available_and_switch_to_it((By.NAME, 'ifrVisualizacao')))
        self.logger.info('Switch para iframe intermediário realizado')

        # Pequena pausa para garantir carregamento
        import time
        time.sleep(0.5)

        # Depois vai para o iframe HTML aninhado
        wait.until(EC.frame_to_be_available_and_switch_to_it((By.ID, config['value'])))
        self.logger.info('Switch para iframe "Exibe documentos" realizado com sucesso')
        return True

    def voltar_contexto_padrao(self) -> None:
        """
        Volta ao contexto padrão (sai de todos os iframes).

        Útil para garantir um estado limpo antes de nova navegação.

        Exemplo:
            >>> iframe_manager.voltar_contexto_padrao()
        """
        try:
            self.driver.switch_to.default_content()
            self.logger.debug('Retornado ao contexto padrão')
        except Exception as e:
            self.logger.warning(f'Erro ao retornar ao contexto padrão: {str(e)}')

    @classmethod
    def listar_iframes_disponiveis(cls) -> list[str]:
        """
        Retorna lista de nomes de iframes disponíveis.

        Returns:
            list[str]: Lista com nomes dos iframes

        Exemplo:
            >>> iframes = IframesSei.listar_iframes_disponiveis()
            >>> print(iframes)
            ['Arvore documentos', 'Exibe frame documentos', 'Exibe documentos']
        """
        return list(cls.IFRAME_MAP.keys())