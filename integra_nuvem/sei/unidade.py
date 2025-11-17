#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Módulo para identificação de unidade no SEI - INTEGRA-NUVEM
===========================================================

Identifica a unidade atualmente logada no SEI.

Autor: Projeto INTEGRA-NUVEM
"""

import logging
from typing import Optional, Dict, Callable

from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import (
    TimeoutException,
    NoSuchElementException
)


class IdentificadorUnidadeSEI:
    """
    Identifica a unidade atualmente selecionada no SEI.

    Após o login, o SEI sempre acessa a última unidade utilizada.
    Esta classe extrai as informações da unidade atual.
    """

    # ===== CONSTANTES =====
    TIMEOUT = 10

    # XPath do link de unidade
    XPATH_LINK_UNIDADE = '//a[@id="lnkInfraUnidade"]'

    def __init__(self, navegador, callback_log: Optional[Callable[[str, str], None]] = None):
        """
        Inicializa o identificador de unidade.

        Args:
            navegador: Instância do WebDriver (Selenium)
            callback_log: Função opcional para enviar logs (mensagem, nivel)
        """
        self.driver = navegador
        self.callback_log = callback_log
        self.logger = logging.getLogger(__name__)

    def log(self, mensagem: str, nivel: str = "info"):
        """Envia log via callback ou logging padrão"""
        if self.callback_log:
            self.callback_log(mensagem, nivel)

        if nivel == "error":
            self.logger.error(mensagem)
        elif nivel == "warning":
            self.logger.warning(mensagem)
        else:
            self.logger.info(mensagem)

    def obter_unidade_atual(self) -> Optional[Dict[str, str]]:
        """
        Obtém informações da unidade atualmente selecionada.

        Returns:
            Dicionário com:
                - sigla: Sigla da unidade (ex: "MGI-SGP-DECIPEX-CGPAG")
                - nome: Nome completo (ex: "Coordenação-Geral de Pagamentos")
                - url_trocar: URL para trocar de unidade

            None se não conseguir identificar

        Exemplo:
            >>> identificador = IdentificadorUnidadeSEI(driver)
            >>> unidade = identificador.obter_unidade_atual()
            >>> print(f"Unidade: {unidade['nome']} ({unidade['sigla']})")
        """
        try:
            self.log("🏢 Identificando unidade atual...", "info")

            # Aguardar link de unidade aparecer
            link_unidade = WebDriverWait(self.driver, self.TIMEOUT).until(
                EC.presence_of_element_located((By.XPATH, self.XPATH_LINK_UNIDADE))
            )

            # Extrair informações
            sigla = link_unidade.text.strip()
            nome = link_unidade.get_attribute('title')
            onclick = link_unidade.get_attribute('onclick')

            # Extrair URL de trocar unidade do onclick
            # Exemplo: onclick="window.location.href='controlador.php?acao=infra_trocar_unidade&...'"
            url_trocar = ""
            if onclick:
                import re
                match = re.search(r"window\.location\.href='([^']*)'", onclick)
                if match:
                    url_trocar = match.group(1)

            unidade = {
                "sigla": sigla,
                "nome": nome or sigla,
                "url_trocar": url_trocar
            }

            self.log(f"  ✓ Unidade identificada: {nome} ({sigla})", "info")
            return unidade

        except TimeoutException:
            self.log("⚠️ Timeout ao procurar link de unidade", "warning")
            return None
        except NoSuchElementException:
            self.log("⚠️ Link de unidade não encontrado", "warning")
            return None
        except Exception as e:
            self.log(f"❌ Erro ao identificar unidade: {e}", "error")
            return None


# ===== FUNÇÃO DE CONVENIÊNCIA =====

def obter_unidade_atual_sei(navegador, callback_log: Optional[Callable] = None) -> Optional[Dict[str, str]]:
    """
    Função de conveniência para identificar a unidade atual rapidamente.

    Args:
        navegador: Instância do WebDriver
        callback_log: Função opcional para logs

    Returns:
        Dicionário com informações da unidade ou None

    Exemplo:
        >>> from integra_nuvem.sei import obter_unidade_atual_sei
        >>> driver = criar_driver_headless()
        >>> # ... fazer login ...
        >>> unidade = obter_unidade_atual_sei(driver)
        >>> print(f"Unidade: {unidade['nome']}")
    """
    identificador = IdentificadorUnidadeSEI(navegador, callback_log)
    return identificador.obter_unidade_atual()


# Exemplo de uso
if __name__ == "__main__":
    print("=== Módulo de Identificação de Unidade SEI - INTEGRA-NUVEM ===\n")
    print("Este módulo identifica a unidade atualmente selecionada no SEI.")
    print("\nClasse disponível:")
    print("  - IdentificadorUnidadeSEI: Identifica unidade atual")
    print("\nFunção de conveniência:")
    print("  - obter_unidade_atual_sei(navegador, callback_log=None)")
    print("\nUso:")
    print("  from integra_nuvem.sei import obter_unidade_atual_sei")
    print("  unidade = obter_unidade_atual_sei(driver)")
    print("  print(f'Unidade: {unidade[\"nome\"]} ({unidade[\"sigla\"]})')")
    print("\n" + "="*60)
