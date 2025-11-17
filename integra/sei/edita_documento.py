"""
Módulo para edição de documentos no SEI.

Este módulo fornece funcionalidades para:
- Abrir documento para edição em nova janela
- CLICAR VIA JAVASCRIPT (não via Selenium)
- TRAVAR confirm + alert + prompt
- Gerenciar janelas de edição
- Configurar locale para pt_BR

Changelog v2.16 (2025-10-10):
- 🎯 CLIQUE VIA JAVASCRIPT puro (não usa Selenium)
- 🔒 Trava confirm + alert + prompt ANTES
- ✅ Evita que Selenium intercepte e interrompa o clique
- ⚡ Clique direto no elemento via JavaScript
- 🏁 ÚLTIMA TENTATIVA - Se não funcionar, desistimos

Motivação v2.16:
- v2.15: Travou diálogos ✅, clicou ✅
- MAS: Selenium detectou "alerta" e INTERROMPEU clique ❌
- Erro: "no such alert" - não havia alerta, mas clique foi interrompido
- Descoberta: Selenium INTERROMPE clique ao detectar tentativa de alerta
- Solução: Clicar via JavaScript PURO (Selenium não intercepta)

Autor: Sistema INTEGRA
Data: 2025-10-10
"""

import logging
import locale
import random
import time
from typing import Optional, Callable
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException

from .icones_barra_processo import IconesBarraProcessoSei


class EditaDocumentoSEI:
    """
    Classe para editar documentos no SEI.

    v2.16 - CLIQUE VIA JAVASCRIPT

    Usa JavaScript puro para clicar no ícone, evitando que
    Selenium intercepte e interrompa o clique ao detectar alerta.

    Args:
        navegador: Instância do WebDriver do Selenium
        callback_log: Função de callback para logging (opcional)
                     Assinatura: callback_log(mensagem: str, tipo: str)
                     Tipos: "info", "success", "warning", "error", "debug"
    """

    # ===== CONSTANTES =====
    TIMEOUT_TENTATIVA_JANELA = 10  # Timeout por tentativa de aguardar janela
    MAX_TENTATIVAS = 3  # Máximo de tentativas para abrir janela

    # ===== CONSTRUTOR =====

    def __init__(
        self,
        navegador,
        callback_log: Optional[Callable[[str, str], None]] = None
    ):
        """
        Inicializa o editor de documentos SEI.

        Args:
            navegador: Instância do WebDriver do Selenium
            callback_log: Função de callback para logging (opcional)
        """
        self.driver = navegador
        self.callback_log = callback_log
        self.logger = logging.getLogger(__name__)

    # ===== MÉTODOS PÚBLICOS =====

    def editar_documento(self) -> Optional[str]:
        """
        Abre documento para edição em nova janela.

        v2.16 - ÚLTIMA TENTATIVA com JavaScript:
        1. Trava confirm + alert + prompt
        2. 🎯 CLICA via JAVASCRIPT (não Selenium)
        3. Aguarda janela abrir
        4. Configura janela

        Returns:
            Handle da janela original ou None em caso de erro

        Example:
            >>> editor = EditaDocumentoSEI(driver, callback_log=self.log)
            >>> janela_original = editor.editar_documento()
            >>> if janela_original:
            >>>     driver.switch_to.window(janela_original)
        """
        tempo_inicio = time.time()

        try:
            self.log("🏁 ÚLTIMA TENTATIVA - Iniciando edição...", "info")

            # Armazena contexto
            janela_original = self.driver.current_window_handle
            handles_antes = self.driver.window_handles.copy()

            self.log(
                f"📊 Estado INICIAL: {len(handles_antes)} janela(s)",
                "debug"
            )

            # 1. Trava diálogos
            self._travar_todos_dialogos()

            # 2. 🎯 CLICA VIA JAVASCRIPT (não Selenium!)
            if not self._clicar_via_javascript():
                return None

            # 3. Aguarda nova janela
            nova_janela = self._aguardar_nova_janela_com_retry(handles_antes)

            if not nova_janela:
                self.log("❌ Falha ao detectar nova janela", "error")
                self.log("💔 Provavelmente SEI bloqueia edição de docs assinados via automação", "error")
                return None

            # 4. Configura janela
            if not self._configurar_janela_edicao(nova_janela):
                return None

            tempo_total = time.time() - tempo_inicio
            self.log(
                f"🎉 SUCESSO! Documento aberto para edição ({tempo_total:.2f}s)",
                "success"
            )
            return janela_original

        except Exception as e:
            tempo_total = time.time() - tempo_inicio
            self.log(
                f"❌ Erro ao editar documento ({tempo_total:.2f}s): {str(e)}",
                "error"
            )
            return None

    def log(self, mensagem: str, tipo: str = "info") -> None:
        """
        Loga uma mensagem através do callback ou logger padrão.

        Args:
            mensagem: Mensagem a ser logada
            tipo: Tipo de log - 'info', 'success', 'warning', 'error', 'debug'
        """
        if self.callback_log:
            self.callback_log(mensagem, tipo)

        if tipo == "error":
            self.logger.error(mensagem)
        elif tipo == "warning":
            self.logger.warning(mensagem)
        else:
            self.logger.info(mensagem)

    # ===== GRUPO 1: TRAVAR DIÁLOGOS =====

    def _travar_todos_dialogos(self) -> bool:
        """
        TRAVA confirm + alert + prompt.

        v2.16 - Versão simplificada mas eficaz.

        Returns:
            True sempre (continua mesmo se falhar)
        """
        try:
            self.log("🔒 Travando diálogos nativos...", "debug")

            script = """
            // Trava confirm
            window.confirm = function() { return true; };
            
            // Trava alert  
            window.alert = function() { };
            
            // Trava prompt
            window.prompt = function(m, d) { return d || ''; };
            
            console.log('[INTEGRA] Diálogos travados');
            return true;
            """

            self.driver.execute_script(script)
            self.log("✅ Diálogos travados", "debug")
            return True

        except Exception as e:
            self.log(f"⚠️  Erro ao travar diálogos: {e}", "warning")
            return True  # Continua mesmo assim

    # ===== GRUPO 2: CLIQUE VIA JAVASCRIPT =====

    def _clicar_via_javascript(self) -> bool:
        """
        Clica no ícone "Editar Conteúdo" via JAVASCRIPT puro.

        v2.16 - CHAVE DA SOLUÇÃO:
        Não usa Selenium para clicar, usa JavaScript direto.
        Isso evita que Selenium intercepte e interrompa o clique.

        Returns:
            True se clicou com sucesso
        """
        try:
            self.log("🎯 Buscando ícone 'Editar Conteúdo'...", "info")

            # Primeiro, encontra o elemento (para validar que existe)
            icone_obj = IconesBarraProcessoSei(
                self.driver,
                "Editar Conteúdo",
                self.callback_log
            )

            # Pega o seletor que seria usado
            seletor = f"a[title='Editar Conteúdo']"

            self.log(f"   Seletor: {seletor}", "debug")

            # Aguarda elemento estar presente
            try:
                elemento = WebDriverWait(self.driver, 5).until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, seletor))
                )
                self.log("   ✅ Elemento encontrado", "debug")
            except TimeoutException:
                self.log("   ❌ Elemento não encontrado", "error")
                return False

            # 🎯 CLICA VIA JAVASCRIPT (não Selenium!)
            self.log("🖱️  Clicando via JAVASCRIPT puro...", "info")

            script_click = """
            var elemento = document.querySelector(arguments[0]);
            if (elemento) {
                console.log('[INTEGRA] Elemento encontrado, clicando via JS...');
                elemento.click();
                console.log('[INTEGRA] Click executado!');
                return true;
            } else {
                console.log('[INTEGRA] Elemento não encontrado!');
                return false;
            }
            """

            resultado = self.driver.execute_script(script_click, seletor)

            if resultado:
                self.log("✅ Click JavaScript executado!", "success")
                self.log("   → Selenium NÃO interceptou o clique", "success")
                time.sleep(1.0)  # Aguarda processar
                return True
            else:
                self.log("❌ Elemento não encontrado via JavaScript", "error")
                return False

        except Exception as e:
            self.log(f"❌ Erro ao clicar via JavaScript: {e}", "error")
            return False

    # ===== GRUPO 3: AGUARDAR NOVA JANELA =====

    def _aguardar_nova_janela_com_retry(
        self,
        handles_antes: list
    ) -> Optional[str]:
        """
        Aguarda nova janela abrir com retry automático.

        Args:
            handles_antes: Lista de handles antes de abrir janela

        Returns:
            Handle da nova janela ou None se falhar
        """
        for tentativa in range(1, self.MAX_TENTATIVAS + 1):
            tempo_inicio = time.time()

            try:
                self.log(
                    f"⏳ Aguardando janela (tentativa {tentativa}/{self.MAX_TENTATIVAS})...",
                    "info" if tentativa == 1 else "debug"
                )

                WebDriverWait(self.driver, self.TIMEOUT_TENTATIVA_JANELA).until(
                    lambda driver: len(set(driver.window_handles) - set(handles_antes)) > 0
                )

                tempo_espera = time.time() - tempo_inicio
                nova_janela = list(set(self.driver.window_handles) - set(handles_antes))[0]

                self.log(
                    f"🎉 JANELA ABRIU em {tempo_espera:.2f}s!",
                    "success"
                )
                return nova_janela

            except TimeoutException:
                tempo_falha = time.time() - tempo_inicio
                self.log(
                    f"⚠️  Timeout ({tempo_falha:.2f}s)",
                    "warning"
                )

                if tentativa == self.MAX_TENTATIVAS:
                    self.log("❌ Todas as tentativas falharam", "error")
                    self._debug_estado_janelas(handles_antes)
                    return None

                time.sleep(tentativa)

            except Exception as e:
                self.log(f"❌ Erro: {e}", "error")

                if tentativa == self.MAX_TENTATIVAS:
                    return None

                time.sleep(tentativa)

        return None

    # ===== GRUPO 4: CONFIGURAÇÃO DA JANELA =====

    def _configurar_janela_edicao(self, nova_janela: str) -> bool:
        """Alterna para nova janela e configura."""
        try:
            self.driver.switch_to.window(nova_janela)
            self.log("Alternado para janela de edição", "debug")

            try:
                self.driver.maximize_window()
            except Exception as e:
                self.log(f"Não foi possível maximizar: {e}", "warning")

            time.sleep(self._tempo_aleatorio(0.5, 1.0))
            self.driver.refresh()
            self.log("Página atualizada", "debug")
            time.sleep(self._tempo_aleatorio(0.5, 1.0))

            self._configurar_locale()
            return True

        except Exception as e:
            self.log(f"Erro ao configurar janela: {e}", "error")
            return False

    def _configurar_locale(self) -> None:
        """Configura locale para pt_BR."""
        try:
            locale.setlocale(locale.LC_TIME, 'pt_BR.UTF-8')
            self.log("Locale pt_BR.UTF-8 configurado", "debug")
        except locale.Error:
            try:
                locale.setlocale(locale.LC_TIME, 'pt_BR')
                self.log("Locale pt_BR configurado", "debug")
            except locale.Error:
                self.log("Locale pt_BR não disponível no sistema", "warning")

    # ===== GRUPO 5: DEBUG =====

    def _debug_estado_janelas(self, handles_antes: list) -> None:
        """Loga estado das janelas para debug."""
        try:
            handles_atuais = self.driver.window_handles

            self.log("=== DEBUG: Estado das Janelas ===", "debug")
            self.log(f"Handles ANTES: {len(handles_antes)}", "debug")
            self.log(f"Handles AGORA: {len(handles_atuais)}", "debug")
            self.log(f"Diferença: {len(handles_atuais) - len(handles_antes)}", "debug")

            if handles_atuais == handles_antes:
                self.log("", "debug")
                self.log("💔 CONCLUSÃO: SEI provavelmente bloqueia edição de", "error")
                self.log("   documentos assinados via automação", "error")
                self.log("", "debug")

            try:
                titulo = self.driver.title
                self.log(f"Título: '{titulo}'", "debug")
            except:
                pass

            self.log("=== FIM DEBUG ===", "debug")

        except Exception as e:
            self.log(f"Erro no debug: {e}", "debug")

    # ===== UTILITÁRIOS =====

    def _tempo_aleatorio(self, min_sec: float = 0.5, max_sec: float = 1.5) -> float:
        """Gera tempo aleatório."""
        return random.uniform(min_sec, max_sec)