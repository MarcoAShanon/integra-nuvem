"""
Módulo para trazer janela do navegador para primeiro plano.

Módulo genérico que funciona com qualquer sistema (SEI, SIAPE, eSIAPE, SIGEPE, etc).

Este módulo fornece funcionalidades para:
- Ativar janela específica do navegador
- Maximizar janela do navegador
"""

import re
import logging
from typing import Optional

try:
    import pygetwindow as gw

    PYGETWINDOW_DISPONIVEL = True
except ImportError:
    PYGETWINDOW_DISPONIVEL = False


class PrimeiroPlanoNavegador:
    """
    Classe para trazer janela do navegador para primeiro plano.

    Utiliza pygetwindow para ativar a janela correta quando há
    múltiplas janelas abertas. Funciona com qualquer sistema.

    Args:
        navegador: Instância do WebDriver do Selenium
        title_pattern: Padrão regex do título da janela (ex: "SEI", "SIAPE")
        callback_log: Função de callback para logging (opcional)
    """

    def __init__(self, navegador, title_pattern: str, callback_log: Optional[callable] = None):
        self.driver = navegador
        self.title_pattern = title_pattern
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

    def enviar_primeiro_plano(self) -> bool:
        """
        Traz a janela do navegador para primeiro plano e maximiza.

        Busca por janelas que correspondam ao padrão de título e
        tenta ativá-las. Em seguida, maximiza a janela do navegador.

        Returns:
            True se conseguiu trazer para primeiro plano, False caso contrário
        """
        if not PYGETWINDOW_DISPONIVEL:
            self.log(
                "pygetwindow não disponível. Apenas maximizando janela.",
                "warning"
            )
            try:
                self.driver.maximize_window()
                return True
            except Exception as e:
                self.log(f"Erro ao maximizar janela: {str(e)}", "error")
                return False

        try:
            # Obtém todas as janelas abertas
            todas_janelas = gw.getAllWindows()

            # Filtra janelas que correspondem ao padrão
            janelas_correspondentes = [
                janela for janela in todas_janelas
                if re.search(self.title_pattern, janela.title)
            ]

            if janelas_correspondentes:
                for window in janelas_correspondentes:
                    try:
                        window.activate()
                        self.log(f"Janela ativada: {window.title}", "success")
                        break
                    except Exception as e:
                        self.log(f"Não foi possível ativar janela: {e}", "warning")
                        continue
            else:
                self.log(
                    f"Nenhuma janela encontrada com padrão: {self.title_pattern}",
                    "warning"
                )

            # Maximiza a janela do navegador
            self.driver.maximize_window()
            self.log("Janela maximizada", "success")

            return True

        except Exception as e:
            self.log(f"Erro ao enviar janela para primeiro plano: {str(e)}", "error")
            # Tenta maximizar mesmo se falhar ao ativar
            try:
                self.driver.maximize_window()
            except:
                pass
            return False