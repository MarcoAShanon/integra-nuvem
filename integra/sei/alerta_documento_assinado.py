"""
AlertaDocumentoAssinado - v1.0
===============================
Módulo para tratamento de alertas de documentos assinados no SEI.

Funcionalidades:
- Detectar alertas de documento assinado
- Aceitar ou cancelar alertas
- Capturar mensagens de alerta
- Timeout configurável

Padrões INTEGRA:
- Callback de log
- Type hints completos
- Retornos bool consistentes
- Métodos privados organizados

Autor: Sistema INTEGRA
Data: 2025-10-12
"""

import time
from typing import Optional, Callable, Tuple
from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import (
    TimeoutException,
    NoAlertPresentException,
    UnexpectedAlertPresentException
)


class AlertaDocumentoAssinado:
    """
    Gerencia alertas de documentos assinados no SEI.

    Quando um documento já assinado é editado, o SEI exibe um alerta
    informando que a assinatura será perdida. Este módulo trata esse alerta.

    Exemplo de uso:
        >>> tratador = AlertaDocumentoAssinado(driver, callback_log)
        >>> aceito, mensagem = tratador.tratar_alerta_edicao()
        >>> if aceito:
        >>>     print("Alerta aceito, pode editar")
    """

    # ===== CONSTANTES =====

    TIMEOUT_PADRAO = 5  # Segundos para aguardar alerta
    TEMPO_APOS_ACEITAR = 2  # Segundos para aguardar após aceitar

    # Palavras-chave que identificam alerta de documento assinado
    KEYWORDS_ASSINADO = [
        'assinado',
        'assinatura',
        'assinar novamente',
        'perderá a assinatura'
    ]

    # ===== CONSTRUTOR =====

    def __init__(
            self,
            navegador: WebDriver,
            callback_log: Optional[Callable[[str, str], None]] = None,
            timeout: int = TIMEOUT_PADRAO
    ):
        """
        Inicializa o tratador de alertas.

        Args:
            navegador: Instância do Selenium WebDriver
            callback_log: Função de callback para logging (mensagem, nivel)
            timeout: Tempo máximo de espera pelo alerta (padrão: 5s)
        """
        self.driver = navegador
        self.callback_log = callback_log
        self.timeout = timeout

    # ===== MÉTODOS PÚBLICOS =====

    def tratar_alerta_edicao(
            self,
            aceitar: bool = True,
            aguardar_apos: float = TEMPO_APOS_ACEITAR
    ) -> Tuple[bool, Optional[str]]:
        """
        Trata alerta de documento assinado ao tentar editar.

        Args:
            aceitar: Se True, aceita o alerta (OK). Se False, cancela.
            aguardar_apos: Tempo para aguardar após aceitar/cancelar

        Returns:
            Tupla (sucesso, mensagem_alerta):
            - sucesso: True se tratou alerta, False se não havia alerta ou erro
            - mensagem_alerta: Texto do alerta ou None
        """
        try:
            self.log("Verificando presença de alerta...", "info")

            # Aguarda alerta aparecer
            alerta = WebDriverWait(self.driver, self.timeout).until(
                EC.alert_is_present()
            )

            # Captura mensagem
            mensagem = alerta.text
            self.log(f"Alerta detectado!", "warning")
            self.log(f"Mensagem: {mensagem}", "info")

            # Verifica se é alerta de documento assinado
            if self._e_alerta_documento_assinado(mensagem):
                self.log("Tipo: Documento assinado", "info")
            else:
                self.log("Tipo: Alerta genérico (não é documento assinado)", "warning")

            # Aceitar ou cancelar
            if aceitar:
                self.log("Aceitando alerta...", "info")
                alerta.accept()
                self.log("Alerta aceito com sucesso", "success")
            else:
                self.log("Cancelando alerta...", "info")
                alerta.dismiss()
                self.log("Alerta cancelado", "success")

            # Aguarda após ação
            if aguardar_apos > 0:
                time.sleep(aguardar_apos)

            return True, mensagem

        except TimeoutException:
            # Não havia alerta
            self.log("Nenhum alerta detectado", "info")
            return False, None

        except NoAlertPresentException:
            # Alerta não está mais presente
            self.log("Alerta não encontrado ou já foi fechado", "info")
            return False, None

        except Exception as e:
            self.log(f"Erro ao tratar alerta: {str(e)}", "error")
            return False, None

    def verificar_alerta_presente(self) -> bool:
        """
        Verifica se há um alerta presente sem interagir com ele.

        Returns:
            True se há alerta presente, False caso contrário
        """
        try:
            WebDriverWait(self.driver, 1).until(EC.alert_is_present())
            return True
        except (TimeoutException, NoAlertPresentException):
            return False

    def obter_mensagem_alerta(self) -> Optional[str]:
        """
        Obtém mensagem do alerta sem aceitar ou cancelar.

        Returns:
            Texto do alerta ou None se não houver alerta
        """
        try:
            alerta = self.driver.switch_to.alert
            return alerta.text
        except NoAlertPresentException:
            return None

    # ===== MÉTODOS PRIVADOS =====

    def _e_alerta_documento_assinado(self, mensagem: str) -> bool:
        """
        Verifica se a mensagem do alerta é sobre documento assinado.

        Args:
            mensagem: Texto do alerta

        Returns:
            True se for alerta de documento assinado, False caso contrário
        """
        if not mensagem:
            return False

        mensagem_lower = mensagem.lower()

        for keyword in self.KEYWORDS_ASSINADO:
            if keyword in mensagem_lower:
                return True

        return False

    # ===== UTILITÁRIOS =====

    def log(self, mensagem: str, nivel: str = "info") -> None:
        """
        Registra log via callback ou print.

        Args:
            mensagem: Mensagem a registrar
            nivel: Nível do log (info, success, warning, error, debug)
        """
        if self.callback_log:
            self.callback_log(mensagem, nivel)
        else:
            prefixo = {
                "info": "ℹ️",
                "success": "✅",
                "warning": "⚠️",
                "error": "❌",
                "debug": "🔍"
            }.get(nivel, "🔍")
            print(f"{prefixo} [{nivel.upper()}] {mensagem}")


# ============================================================================
# EXEMPLO DE USO
# ============================================================================

if __name__ == "__main__":
    from selenium import webdriver

    # Inicializar driver
    driver = webdriver.Chrome()

    # Exemplo 1: Aceitar alerta
    print("\n" + "=" * 60)
    print("EXEMPLO 1: Aceitar alerta de documento assinado")
    print("=" * 60)

    tratador = AlertaDocumentoAssinado(driver)
    sucesso, mensagem = tratador.tratar_alerta_edicao(aceitar=True)

    if sucesso:
        print(f"✅ Alerta tratado: {mensagem}")
    else:
        print("ℹ️ Não havia alerta")

    # Exemplo 2: Cancelar alerta
    print("\n" + "=" * 60)
    print("EXEMPLO 2: Cancelar alerta")
    print("=" * 60)

    tratador2 = AlertaDocumentoAssinado(driver, timeout=3)
    sucesso, mensagem = tratador2.tratar_alerta_edicao(aceitar=False)

    if sucesso:
        print(f"❌ Alerta cancelado: {mensagem}")
    else:
        print("ℹ️ Não havia alerta")

    # Exemplo 3: Apenas verificar
    print("\n" + "=" * 60)
    print("EXEMPLO 3: Verificar presença de alerta")
    print("=" * 60)

    tratador3 = AlertaDocumentoAssinado(driver)
    if tratador3.verificar_alerta_presente():
        mensagem = tratador3.obter_mensagem_alerta()
        print(f"⚠️ Alerta presente: {mensagem}")
    else:
        print("✅ Nenhum alerta presente")

    driver.quit()