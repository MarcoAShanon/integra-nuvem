"""
Decorators para operações com SEI.

Este módulo fornece decorators para funcionalidades como retry em iframes.
"""

import logging
from tenacity import (
    retry,
    stop_after_attempt,
    wait_fixed,
    retry_if_exception_type
)
from selenium.common.exceptions import TimeoutException, StaleElementReferenceException


def iframe_retry_decorator(max_tentativas: int = 3, delay_segundos: int = 2):
    """
    Decorator que utiliza o Tenacity para implementar retry em operações com iframes.
    Em caso de falha, recarrega a página antes de tentar novamente.

    Args:
        max_tentativas: Número máximo de tentativas
        delay_segundos: Tempo de espera entre tentativas em segundos

    Returns:
        Decorator configurado para retry de operações com iframes

    Example:
        ```python
        @iframe_retry_decorator(max_tentativas=3, delay_segundos=2)
        def navegar_iframe(self):
            # código que acessa iframe
            pass
        ```
    """

    def decorator(func):
        @retry(
            stop=stop_after_attempt(max_tentativas),
            wait=wait_fixed(delay_segundos),
            retry=retry_if_exception_type((TimeoutException, StaleElementReferenceException)),
            before_sleep=lambda retry_state: _before_retry(retry_state, func.__name__)
        )
        def wrapper(self, *args, **kwargs):
            try:
                return func(self, *args, **kwargs)
            except (TimeoutException, StaleElementReferenceException) as e:
                logging.warning(f"Erro ao acessar iframe '{self.iframe}': {str(e)}")
                self.driver.refresh()
                raise  # Re-lança a exceção para o Tenacity gerenciar o retry

        return wrapper

    return decorator


def _before_retry(retry_state, method_name: str):
    """
    Função executada antes de cada nova tentativa de retry.

    Args:
        retry_state: Estado atual do retry do Tenacity
        method_name: Nome do método sendo executado
    """
    exception = retry_state.outcome.exception()
    attempt = retry_state.attempt_number
    logging.info(
        f"Tentativa {attempt} falhou para o método '{method_name}'. "
        f"Próxima tentativa em {retry_state.next_action.sleep} segundos."
    )