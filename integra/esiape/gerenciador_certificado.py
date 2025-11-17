"""
Módulo para gerenciamento automático de certificados digitais no eSIAPE.

Este módulo fornece funcionalidades para:
- Monitorar janelas de PIN de certificado
- Preencher automaticamente o PIN do token
- Gerenciar threads de monitoramento não-bloqueante
"""

import time
import threading
import logging
from typing import Optional

try:
    from pywinauto import Desktop
    from pywinauto.findwindows import ElementNotFoundError

    PYWINAUTO_DISPONIVEL = True
except ImportError:
    PYWINAUTO_DISPONIVEL = False

try:
    import pyautogui

    PYAUTOGUI_DISPONIVEL = True
except ImportError:
    PYAUTOGUI_DISPONIVEL = False


class GerenciadorCertificado:
    """
    Classe para gerenciar preenchimento automático de PIN de certificado digital.

    Monitora janelas de PIN do certificado digital e preenche automaticamente
    usando thread em background (não-bloqueante).

    Args:
        callback_log: Função de callback para logging (opcional)
    """

    def __init__(self, callback_log: Optional[callable] = None):
        self.processamento_iniciado = False
        self.processamento_concluido = False
        self.senha_token = None
        self.thread_monitoramento = None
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

    def iniciar_thread_monitoramento(self, senha_token: str) -> bool:
        """
        Inicia thread independente para monitoramento de janela PIN.

        Substitui subprocess por thread daemon que monitora janelas
        de PIN e preenche automaticamente quando detectada.

        Args:
            senha_token: PIN do token/certificado

        Returns:
            True se thread iniciada com sucesso
        """
        if not PYWINAUTO_DISPONIVEL:
            self.log("pywinauto não disponível. Instale: pip install pywinauto", "error")
            return False

        self.log("Iniciando thread de monitoramento de certificado")

        # Resetar flags
        self.processamento_concluido = False
        self.senha_token = senha_token
        self.processamento_iniciado = True

        # Criar e iniciar thread
        self.thread_monitoramento = threading.Thread(
            target=self._thread_worker,
            args=(senha_token,),
            daemon=True  # Thread morre com o processo principal
        )
        self.thread_monitoramento.start()

        self.log("Thread de monitoramento iniciada em background", "success")
        return True

    def _thread_worker(self, senha_token: str):
        """
        Worker da thread que monitora janelas PIN.

        Args:
            senha_token: PIN do token
        """
        self.log("[THREAD] Iniciando monitoramento de janelas PIN")

        while not self.processamento_concluido:
            try:
                janelas = self._buscar_janelas_pin()

                if janelas:
                    self.log("[THREAD] Janela PIN detectada! Preenchendo...", "success")
                    self._preencher_pin_na_janela(janelas[0], senha_token)
                    self.processamento_concluido = True
                    self.log("[THREAD] Processamento concluído!", "success")
                    break

            except Exception as e:
                self.log(f"[THREAD] Erro no monitoramento: {e}", "warning")

            time.sleep(0.05)  # Check rápido a cada 50ms

        self.log("[THREAD] Thread finalizada")

    def _buscar_janelas_pin(self) -> list:
        """
        Busca janelas PIN disponíveis.

        Returns:
            Lista de janelas encontradas
        """
        if not PYWINAUTO_DISPONIVEL:
            return []

        # Método 1: Título com regex
        try:
            desktop = Desktop(backend="uia")
            janela_pin = desktop.window(title_re=".*[Ii]ntroduzir.*PIN.*")

            if janela_pin.exists() and janela_pin.is_visible():
                return [janela_pin]
        except:
            pass

        # Método 2: Título exato como fallback
        try:
            desktop = Desktop(backend="uia")
            janela_pin = desktop.window(title="Introduzir PIN")

            if janela_pin.exists() and janela_pin.is_visible():
                return [janela_pin]
        except:
            pass

        return []

    def _preencher_pin_na_janela(self, janela, senha_token: str) -> bool:
        """
        Preenche o PIN na janela encontrada.

        Usa múltiplas estratégias:
        1. PyAutoGUI (mais rápido)
        2. PyWinAuto simplificado (fallback 1)
        3. Método super simples (fallback 2)

        Args:
            janela: Instância da janela pywinauto
            senha_token: PIN a ser preenchido

        Returns:
            True se preencheu com sucesso
        """
        self.log("Iniciando preenchimento do PIN")

        try:
            # Trazer janela para frente
            janela.set_focus()
            time.sleep(0.1)

            # Método 1: PyAutoGUI (mais rápido)
            if PYAUTOGUI_DISPONIVEL:
                try:
                    self.log("Usando método otimizado (PyAutoGUI)")

                    rect = janela.rectangle()
                    centro_x = rect.left + (rect.width() // 2)
                    centro_y = rect.top + (rect.height() // 2) - 20

                    pyautogui.click(centro_x, centro_y)
                    time.sleep(0.05)

                    # Limpar campo
                    pyautogui.hotkey('ctrl', 'a')
                    pyautogui.press('delete')

                    # Digitar senha
                    pyautogui.typewrite(senha_token, interval=0.02)
                    pyautogui.press('enter')

                    self.log("PIN preenchido via PyAutoGUI", "success")
                    return True

                except Exception as e:
                    self.log(f"Método PyAutoGUI falhou: {e}", "warning")

            # Fallback 1: PyWinAuto simplificado
            try:
                self.log("Tentando fallback 1: PyWinAuto simplificado")

                edit_controls = janela.children(control_type="Edit")

                if edit_controls:
                    edit_control = edit_controls[0]
                    edit_control.set_focus()
                    edit_control.type_keys(senha_token, with_spaces=True)
                    edit_control.type_keys("{ENTER}")

                    self.log("PIN preenchido via PyWinAuto", "success")
                    return True

            except Exception as e:
                self.log(f"Fallback 1 falhou: {e}", "warning")

            # Fallback 2: Método super simples
            try:
                self.log("Tentando fallback 2: Método super simples")

                janela.set_focus()
                janela.type_keys(senha_token)
                janela.type_keys("{ENTER}")

                self.log("PIN preenchido via método simples", "success")
                return True

            except Exception as e:
                self.log(f"Fallback 2 falhou: {e}", "warning")

            self.log("Todos os métodos de preenchimento falharam", "error")
            return False

        except Exception as e:
            self.log(f"Erro geral ao preencher PIN: {e}", "error")
            return False

    def verificar_status_processamento(self) -> bool:
        """
        Verifica se o processamento foi concluído (não-bloqueante).

        Returns:
            True se processamento concluído, False caso contrário
        """
        if not self.processamento_iniciado:
            return False

        if self.processamento_concluido:
            return True

        # Tentar preencher agora
        if self._tentar_preencher_pin_agora():
            self.processamento_concluido = True
            return True

        return False

    def _tentar_preencher_pin_agora(self) -> bool:
        """
        Tenta preencher o PIN imediatamente (não-bloqueante).

        Returns:
            True se preencheu com sucesso
        """
        try:
            janelas = self._buscar_janelas_pin()

            if janelas:
                self.log("Janela PIN encontrada, preenchendo imediatamente")
                return self._preencher_pin_na_janela(janelas[0], self.senha_token)

        except Exception:
            pass

        return False

    # Métodos mantidos para compatibilidade com código legado

    def iniciar_monitoramento_pin(self, senha_token: str) -> bool:
        """
        Método legado mantido para compatibilidade.
        Use iniciar_thread_monitoramento() em novos códigos.
        """
        self.log("Usando método legado. Considere migrar para iniciar_thread_monitoramento()", "warning")
        self.senha_token = senha_token
        self.processamento_iniciado = True
        self.processamento_concluido = False
        return True

    def processar_pin_sequencial(self, senha_token: str, timeout: int = 60) -> bool:
        """Método mantido para compatibilidade"""
        return self.iniciar_monitoramento_pin(senha_token)

    def preencher_token_automatico(self, senha_token: str) -> bool:
        """Método mantido para compatibilidade"""
        self.log("Usando método antigo. Considere migrar para iniciar_monitoramento_pin()", "warning")
        return self.iniciar_monitoramento_pin(senha_token)

    def aguardar_conclusao(self, timeout: int = 30) -> bool:
        """Método mantido para compatibilidade"""
        self.log("Método aguardar_conclusao() não é mais necessário na versão não-bloqueante", "warning")
        return True