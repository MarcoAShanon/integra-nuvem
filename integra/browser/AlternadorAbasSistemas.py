"""
Módulo: AlternadorAbasSistemas
Descrição: Gerencia alternância entre abas de diferentes sistemas integrados
Autor: INTEGRA Project
Data: 07/10/2025
"""

from enum import Enum
from typing import Optional, Dict, Callable
import time


class SistemaIntegrado(Enum):
    """Enumeração dos sistemas integrados suportados."""
    SEI = "sei"
    ESIAPE = "esiape"
    SIGEPE = "sigepe"
    SIGAC = "sigac"
    SIAPE = "siape"


class AlternadorAbasSistemas:
    """
    Gerencia alternância entre abas de diferentes sistemas integrados.

    Features:
    - Registro automático de abas por sistema
    - Busca inteligente por título/URL
    - Validação de estado das abas
    - Logging padronizado
    - Tolerante a falhas

    Exemplo de uso:
        alternador = AlternadorAbasSistemas(driver, callback_log=self.log)

        # Registrar aba do SEI
        alternador.registrar_aba(SistemaIntegrado.SEI)

        # Abrir eSIAPE em nova aba
        driver.switch_to.new_window('tab')
        # ... código para abrir eSIAPE
        alternador.registrar_aba(SistemaIntegrado.ESIAPE)

        # Alternar entre sistemas
        alternador.alternar_para(SistemaIntegrado.SEI)
        alternador.alternar_para(SistemaIntegrado.ESIAPE)
    """

    def __init__(self, driver, callback_log: Optional[Callable] = None):
        """
        Inicializa o alternador de abas.

        Args:
            driver: Instância do Selenium WebDriver
            callback_log: Função para logging (opcional)
        """
        self.driver = driver
        self.callback_log = callback_log
        self._abas_registradas: Dict[SistemaIntegrado, str] = {}
        self._sistema_atual: Optional[SistemaIntegrado] = None

    def log(self, mensagem: str, nivel: str = "info"):
        """Registra mensagem no log se callback disponível."""
        if self.callback_log:
            self.callback_log(mensagem, nivel)

    def registrar_aba(self, sistema: SistemaIntegrado, handle: Optional[str] = None) -> bool:
        """
        Registra a aba atual ou especificada para um sistema.

        Args:
            sistema: Sistema a ser registrado (enum SistemaIntegrado)
            handle: Handle da janela (opcional, usa current se None)

        Returns:
            bool: True se registrado com sucesso

        Example:
            alternador.registrar_aba(SistemaIntegrado.SEI)
            alternador.registrar_aba(SistemaIntegrado.ESIAPE, aba_esiape_handle)
        """
        try:
            if handle is None:
                handle = self.driver.current_window_handle

            self._abas_registradas[sistema] = handle
            self._sistema_atual = sistema

            self.log(f"Aba registrada: {sistema.value.upper()} (handle: {handle[:8]}...)", "success")
            return True

        except Exception as e:
            self.log(f"Erro ao registrar aba {sistema.value}: {str(e)}", "error")
            return False

    def alternar_para(self, sistema: SistemaIntegrado, validar: bool = True) -> bool:
        """
        Alterna para a aba do sistema especificado.

        Args:
            sistema: Sistema de destino (enum SistemaIntegrado)
            validar: Se True, valida se a aba ainda existe

        Returns:
            bool: True se alternância foi bem-sucedida

        Example:
            if alternador.alternar_para(SistemaIntegrado.SEI):
                # Fazer operações no SEI
                pass
        """
        # Verificar se sistema foi registrado
        if sistema not in self._abas_registradas:
            self.log(f"Sistema {sistema.value.upper()} não foi registrado. Use registrar_aba() primeiro.", "warning")
            return False

        handle = self._abas_registradas[sistema]

        # Validar se aba ainda existe
        if validar:
            abas_disponiveis = self.driver.window_handles
            if handle not in abas_disponiveis:
                self.log(f"Aba do {sistema.value.upper()} não está mais disponível (foi fechada?)", "error")
                # Remover do registro
                del self._abas_registradas[sistema]
                return False

        # Alternar para aba
        try:
            self.driver.switch_to.window(handle)
            self._sistema_atual = sistema
            self.log(f"Alternado para: {sistema.value.upper()}", "info")
            return True

        except Exception as e:
            self.log(f"Erro ao alternar para {sistema.value.upper()}: {str(e)}", "error")
            return False

    def obter_sistema_atual(self) -> Optional[SistemaIntegrado]:
        """
        Retorna o sistema da aba atual.

        Returns:
            SistemaIntegrado ou None se não identificado
        """
        return self._sistema_atual

    def validar_aba(self, sistema: SistemaIntegrado) -> bool:
        """
        Valida se a aba de um sistema ainda está disponível.

        Args:
            sistema: Sistema a ser validado

        Returns:
            bool: True se aba ainda existe e é válida
        """
        if sistema not in self._abas_registradas:
            return False

        handle = self._abas_registradas[sistema]
        abas_disponiveis = self.driver.window_handles

        return handle in abas_disponiveis

    def listar_sistemas_registrados(self) -> list[SistemaIntegrado]:
        """
        Lista todos os sistemas que têm abas registradas.

        Returns:
            Lista de sistemas registrados
        """
        return list(self._abas_registradas.keys())

    def limpar_registros(self):
        """Remove todos os registros de abas."""
        self._abas_registradas.clear()
        self._sistema_atual = None
        self.log("Registros de abas limpos", "info")

    def buscar_aba_por_titulo(self, texto_titulo: str) -> Optional[str]:
        """
        Busca uma aba pelo título da página.

        Args:
            texto_titulo: Texto que deve estar presente no título

        Returns:
            Handle da janela ou None se não encontrada
        """
        aba_original = self.driver.current_window_handle

        try:
            for handle in self.driver.window_handles:
                self.driver.switch_to.window(handle)
                if texto_titulo.lower() in self.driver.title.lower():
                    self.log(f"Aba encontrada por título: '{self.driver.title}'", "success")
                    return handle

            self.log(f"Nenhuma aba encontrada com título contendo: '{texto_titulo}'", "warning")
            return None

        finally:
            # Sempre retornar para aba original
            self.driver.switch_to.window(aba_original)

    def buscar_aba_por_url(self, texto_url: str) -> Optional[str]:
        """
        Busca uma aba pela URL da página.

        Args:
            texto_url: Texto que deve estar presente na URL

        Returns:
            Handle da janela ou None se não encontrada
        """
        aba_original = self.driver.current_window_handle

        try:
            for handle in self.driver.window_handles:
                self.driver.switch_to.window(handle)
                if texto_url.lower() in self.driver.current_url.lower():
                    self.log(f"Aba encontrada por URL: '{self.driver.current_url}'", "success")
                    return handle

            self.log(f"Nenhuma aba encontrada com URL contendo: '{texto_url}'", "warning")
            return None

        finally:
            # Sempre retornar para aba original
            self.driver.switch_to.window(aba_original)

    def registrar_automaticamente(self, sistema: SistemaIntegrado,
                                  criterio: str,
                                  tipo: str = "titulo") -> bool:
        """
        Busca e registra automaticamente uma aba baseado em critério.

        Args:
            sistema: Sistema a ser registrado
            criterio: Texto para busca (título ou URL)
            tipo: 'titulo' ou 'url'

        Returns:
            bool: True se encontrou e registrou

        Example:
            alternador.registrar_automaticamente(
                SistemaIntegrado.SEI,
                "SEI - Sistema Eletrônico de Informações",
                tipo="titulo"
            )
        """
        if tipo == "titulo":
            handle = self.buscar_aba_por_titulo(criterio)
        elif tipo == "url":
            handle = self.buscar_aba_por_url(criterio)
        else:
            self.log(f"Tipo de critério inválido: {tipo}. Use 'titulo' ou 'url'.", "error")
            return False

        if handle:
            return self.registrar_aba(sistema, handle)

        return False

    def fechar_aba(self, sistema: SistemaIntegrado,
                   voltar_para: Optional[SistemaIntegrado] = None) -> bool:
        """
        Fecha a aba de um sistema e opcionalmente alterna para outro.

        Args:
            sistema: Sistema cuja aba será fechada
            voltar_para: Sistema para alternar após fechar (opcional)

        Returns:
            bool: True se operação foi bem-sucedida
        """
        if sistema not in self._abas_registradas:
            self.log(f"Sistema {sistema.value.upper()} não está registrado", "warning")
            return False

        handle = self._abas_registradas[sistema]

        try:
            # Alternar para a aba antes de fechar
            self.driver.switch_to.window(handle)
            self.driver.close()

            # Remover do registro
            del self._abas_registradas[sistema]

            self.log(f"Aba do {sistema.value.upper()} fechada", "success")

            # Alternar para sistema especificado
            if voltar_para and voltar_para in self._abas_registradas:
                self.alternar_para(voltar_para)
            elif len(self._abas_registradas) > 0:
                # Alternar para primeira aba disponível
                primeiro_sistema = list(self._abas_registradas.keys())[0]
                self.alternar_para(primeiro_sistema)

            return True

        except Exception as e:
            self.log(f"Erro ao fechar aba do {sistema.value.upper()}: {str(e)}", "error")
            return False

    def __repr__(self) -> str:
        """Representação em string do alternador."""
        sistemas = ", ".join([s.value.upper() for s in self._abas_registradas.keys()])
        atual = self._sistema_atual.value.upper() if self._sistema_atual else "Nenhum"
        return f"<AlternadorAbasSistemas: Registrados=[{sistemas}], Atual={atual}>"