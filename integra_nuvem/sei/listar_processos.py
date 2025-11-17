#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Módulo para listar processos do SEI - INTEGRA-NUVEM
====================================================

Lista TODOS os processos da tela de Controle de Processos com paginação.

Adaptado de: integra/sei/ (visualizacao_detalhada.py + paginador.py)
Autor: Projeto INTEGRA
Adaptação: INTEGRA-NUVEM (Cloud/Headless)

Funcionalidades:
- Ativa visualização detalhada
- Extrai dados de todos os processos da página atual
- Navega por todas as páginas (100 processos por página)
- Retorna lista completa consolidada
"""

import time
import logging
from typing import Optional, List, Dict, Any, Callable

from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import (
    TimeoutException,
    NoSuchElementException,
    ElementClickInterceptedException
)

from .tela_aviso import TelaAviso


class ListadorProcessosSEI:
    """
    Lista todos os processos do SEI com paginação automática.

    IMPORTANTE: Assume que o driver JÁ está na tela de Controle de Processos
    (após login e seleção de unidade).

    Fluxo:
    1. Fecha telas de aviso (se houver)
    2. Ativa visualização detalhada (mais informações)
    3. Extrai processos da página atual (até 100)
    4. Clica em "Próxima página" se disponível
    5. Repete até última página
    6. Retorna lista completa
    """

    # ===== CONSTANTES =====
    TIMEOUT = 10

    # XPaths - Navegação para Controle de Processos
    XPATH_ICONE_CONTROLE_PROCESSOS = '//img[@title="Controle de Processos"]'

    # XPaths - Visualização Detalhada
    XPATH_BTN_DETALHADO = '//a[contains(@onclick, "trocarVisualizacao") and contains(@onclick, "D")]'

    # XPaths - Paginação
    # Usar XPath genérico que funciona para Recebidos, Gerados, etc
    XPATH_BTN_PROXIMA = '//a[contains(@id, "ProximaPaginaSuperior")]'

    # XPaths - Tabela de Processos
    # Pega linhas que tenham ID (ignorando cabeçalho)
    XPATH_TABELA_PROCESSOS = '//table[@id="tblProcessosRecebidos"]//tr[@id]'

    def __init__(self, navegador, callback_log: Optional[Callable[[str, str], None]] = None):
        """
        Inicializa o listador de processos.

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

    # ===== MÉTODO PRINCIPAL =====

    def listar_todos_processos(self) -> List[Dict[str, Any]]:
        """
        Lista TODOS os processos de todas as páginas.

        IMPORTANTE: Deve ser chamado quando o driver JÁ está na tela de
        Controle de Processos (após login e seleção de unidade).

        Returns:
            Lista de dicionários com dados dos processos
            Cada processo contém: numero, tipo, especificacao, interessados

        Exemplo:
            >>> listador = ListadorProcessosSEI(driver)
            >>> processos = listador.listar_todos_processos()
            >>> print(f"Total: {len(processos)} processos")
            >>> for p in processos:
            >>>     print(f"{p['numero']} - {p['tipo']}")
        """
        self.log("🔍 Iniciando listagem completa de processos...", "info")

        todos_processos = []
        pagina_atual = 1

        try:
            # 0. Fechar telas de aviso (se houver)
            self.log("🔔 Verificando telas de aviso...", "info")
            tela_aviso = TelaAviso(self.driver, callback_log=self.callback_log)
            avisos_fechados = 0
            for i in range(3):
                if tela_aviso.fechar_tela_aviso_sei():
                    avisos_fechados += 1
                    time.sleep(0.5)
                else:
                    break
            if avisos_fechados > 0:
                self.log(f"  ✓ {avisos_fechados} aviso(s) fechado(s)", "info")
            else:
                self.log("  ✓ Nenhum aviso detectado", "info")
            time.sleep(1)  # Aguardar

            # 1. Navegar para Controle de Processos (se necessário)
            if not self._verificar_e_navegar_controle_processos():
                self.log("❌ Não foi possível acessar Controle de Processos", "error")
                return []

            # 2. Ativar visualização detalhada
            if not self._ativar_visualizacao_detalhada():
                self.log("⚠️ Não foi possível ativar visualização detalhada", "warning")
                # Continua mesmo assim, pode já estar ativa

            # 3. Loop por todas as páginas
            while True:
                self.log(f"📄 Processando página {pagina_atual}...", "info")

                # Extrair processos da página atual
                processos_pagina = self._extrair_processos_pagina_atual()

                if processos_pagina:
                    todos_processos.extend(processos_pagina)
                    self.log(f"  ✓ {len(processos_pagina)} processos extraídos (Total acumulado: {len(todos_processos)})", "info")
                else:
                    self.log("  ⚠️ Nenhum processo encontrado nesta página", "warning")

                # Verificar se há próxima página
                if not self._tem_proxima_pagina():
                    self.log("📊 Última página alcançada", "info")
                    break

                # Navegar para próxima página
                if not self._clicar_proxima_pagina():
                    self.log("⚠️ Não foi possível navegar para próxima página", "warning")
                    break

                pagina_atual += 1
                time.sleep(1)  # Aguarda carregamento da próxima página

            self.log(f"✅ Listagem concluída: {len(todos_processos)} processos em {pagina_atual} página(s)", "info")
            return todos_processos

        except Exception as e:
            self.log(f"❌ Erro ao listar processos: {e}", "error")
            return todos_processos  # Retorna o que conseguiu até agora

    # ===== NAVEGAÇÃO =====

    def _verificar_e_navegar_controle_processos(self) -> bool:
        """
        Verifica se já está em Controle de Processos.

        NOTA: Após o login, o SEI já redireciona para Controle de Processos
        automaticamente, então geralmente já estaremos na página correta.

        Returns:
            True se está na página correta, False caso contrário
        """
        try:
            # Verificar URL atual
            url_atual = self.driver.current_url
            self.log(f"📍 URL atual: {url_atual}", "info")

            # Se já estiver em Controle de Processos, OK!
            if 'procedimento_controlar' in url_atual:
                self.log("✅ Já estamos em Controle de Processos!", "info")
                return True

            # Se não estiver, é um caso inesperado
            self.log("⚠️ Não estamos em Controle de Processos após login", "warning")
            self.log("   Isso pode indicar que o login não foi feito ou houve erro", "warning")
            return False

        except Exception as e:
            self.log(f"❌ Erro ao verificar página: {e}", "error")
            return False

    # ===== VISUALIZAÇÃO DETALHADA =====

    def _ativar_visualizacao_detalhada(self) -> bool:
        """
        Ativa a visualização detalhada de processos.

        Exibe mais informações na tabela (descrição, interessados, etc).

        Returns:
            True se ativou com sucesso, False caso contrário
        """
        try:
            self.log("Tentando ativar visualização detalhada...", "info")

            botao = WebDriverWait(self.driver, self.TIMEOUT).until(
                EC.element_to_be_clickable((By.XPATH, self.XPATH_BTN_DETALHADO))
            )

            botao.click()
            time.sleep(1.5)

            self.log("✓ Visualização detalhada ativada", "info")
            return True

        except TimeoutException:
            self.log("Botão de visualização detalhada não encontrado (pode já estar ativa)", "warning")
            return False
        except Exception as e:
            self.log(f"Erro ao ativar visualização detalhada: {e}", "error")
            return False

    # ===== EXTRAÇÃO DE DADOS =====

    def _extrair_processos_pagina_atual(self) -> List[Dict[str, Any]]:
        """
        Extrai dados de todos os processos da página atual.

        Returns:
            Lista de dicionários com dados dos processos
        """
        processos = []

        try:
            # Aguarda tabela carregar
            time.sleep(2)

            # Log da URL atual para debug
            url_atual = self.driver.current_url
            self.log(f"  📍 URL atual: {url_atual}", "info")

            # Tentar encontrar a tabela
            self.log(f"  🔍 Procurando tabela com XPath: {self.XPATH_TABELA_PROCESSOS}", "info")

            # Busca todas as linhas da tabela de processos
            linhas = self.driver.find_elements(By.XPATH, self.XPATH_TABELA_PROCESSOS)

            if len(linhas) == 0:
                # Tentar XPath alternativo
                self.log("  ⚠️ Nenhuma linha encontrada com XPath principal, tentando alternativo...", "warning")

                xpaths_alternativos = [
                    '//table[@id="tblProcessosRecebidos"]//tr[@class="infraTrClara"]',
                    '//table[@id="tblProcessosRecebidos"]//tr[@class="infraTrEscura"]',
                    '//table//tr[contains(@class, "infraTr")]',
                    '//form//table//tr[td]'
                ]

                for xpath_alt in xpaths_alternativos:
                    self.log(f"    Tentando: {xpath_alt}", "info")
                    linhas = self.driver.find_elements(By.XPATH, xpath_alt)
                    if len(linhas) > 0:
                        self.log(f"    ✓ Encontrado com XPath alternativo!", "info")
                        break

            self.log(f"  📊 Encontradas {len(linhas)} linhas na tabela", "info")

            for idx, linha in enumerate(linhas, 1):
                try:
                    processo = self._extrair_dados_linha(linha, idx)
                    if processo:
                        processos.append(processo)
                except Exception as e:
                    self.log(f"  Erro ao extrair linha {idx}: {e}", "warning")
                    continue

            return processos

        except NoSuchElementException as e:
            self.log(f"❌ Tabela de processos não encontrada: {e}", "error")
            return []
        except Exception as e:
            self.log(f"❌ Erro ao extrair processos da página: {e}", "error")
            return []

    def _extrair_dados_linha(self, linha, idx: int) -> Optional[Dict[str, Any]]:
        """
        Extrai dados de uma linha da tabela de processos.

        Args:
            linha: WebElement da linha
            idx: Índice da linha (para debug)

        Returns:
            Dicionário com dados do processo ou None se falhar
        """
        try:
            # Extrai células da linha
            colunas = linha.find_elements(By.TAG_NAME, 'td')

            if len(colunas) < 3:
                return None

            # Estrutura da tabela do SEI (sem visualização detalhada):
            # Coluna 0: Checkbox
            # Coluna 1: Marcador/Status
            # Coluna 2: Número do Processo (link com informações)
            # Coluna 3: Atribuição

            # Coluna 2 contém o link do processo
            coluna_processo = colunas[2] if len(colunas) > 2 else None
            if not coluna_processo:
                return None

            # Extrair número do processo (texto do link)
            numero_elem = coluna_processo.find_element(By.TAG_NAME, 'a')
            numero = numero_elem.text.strip().replace('\u200b', '').replace('.\u200b', '.')

            # Extrair tipo e especificação do onmouseover
            # Exemplo: onmouseover="return infraTooltipMostrar('ADESAO AO PLANO DE SAUDE','Pessoal: Saúde - Plano de Saúde');"
            onmouseover = numero_elem.get_attribute('onmouseover')
            tipo = ""
            especificacao = ""

            if onmouseover:
                import re
                match = re.search(r"infraTooltipMostrar\('([^']*)',\s*'([^']*)'\)", onmouseover)
                if match:
                    especificacao = match.group(1)
                    tipo = match.group(2)

            # Extrair atribuição (coluna 3)
            atribuicao = ""
            if len(colunas) > 3:
                try:
                    link_atrib = colunas[3].find_element(By.TAG_NAME, 'a')
                    atribuicao = link_atrib.text.strip()
                except:
                    pass

            # Validação básica
            if not numero:
                return None

            processo = {
                "numero": numero,
                "tipo": tipo,
                "especificacao": especificacao,
                "interessados": "",  # Não disponível sem visualização detalhada
                "atribuicao": atribuicao
            }

            return processo

        except Exception as e:
            self.log(f"  Erro ao extrair dados da linha {idx}: {e}", "warning")
            return None

    # ===== PAGINAÇÃO =====

    def _tem_proxima_pagina(self) -> bool:
        """
        Verifica se existe botão de próxima página.

        Returns:
            True se botão existe, False caso contrário
        """
        try:
            self.driver.find_element(By.XPATH, self.XPATH_BTN_PROXIMA)
            return True
        except NoSuchElementException:
            return False

    def _clicar_proxima_pagina(self) -> bool:
        """
        Clica no botão de próxima página usando JavaScript (evita overlays).

        Returns:
            True se clique foi bem-sucedido, False caso contrário
        """
        try:
            botao = self.driver.find_element(By.XPATH, self.XPATH_BTN_PROXIMA)

            # Usar JavaScript para clicar (ignora overlays/modais)
            self.driver.execute_script("arguments[0].click();", botao)

            self.log("  ➡️ Navegando para próxima página...", "info")
            return True
        except (NoSuchElementException, Exception) as e:
            self.log(f"Erro ao clicar em próxima página: {e}", "error")
            return False

    def _navegar_proxima_pagina(self) -> bool:
        """
        Verifica se há próxima página, navega e aguarda carregamento.

        Returns:
            True se navegou para próxima página, False se não há mais páginas
        """
        if not self._tem_proxima_pagina():
            return False

        if not self._clicar_proxima_pagina():
            return False

        # Aguardar um pouco para página carregar
        time.sleep(1.5)

        return True


# ===== FUNÇÕES DE CONVENIÊNCIA =====

def listar_processos(navegador, callback_log: Optional[Callable] = None) -> List[Dict[str, Any]]:
    """
    Função de conveniência para listar todos os processos rapidamente.

    Args:
        navegador: Instância do WebDriver
        callback_log: Função opcional para logs

    Returns:
        Lista de dicionários com dados dos processos

    Exemplo:
        >>> from integra_nuvem.sei import listar_processos
        >>> driver = criar_driver_headless()
        >>> # ... fazer login e selecionar unidade ...
        >>> processos = listar_processos(driver)
        >>> print(f"Total: {len(processos)} processos")
    """
    listador = ListadorProcessosSEI(navegador, callback_log)
    return listador.listar_todos_processos()


# Exemplo de uso
if __name__ == "__main__":
    print("=== Teste do Módulo de Listagem de Processos INTEGRA-NUVEM ===\n")
    print("Este módulo lista TODOS os processos do SEI com paginação.")
    print("\nClasse disponível:")
    print("  - ListadorProcessosSEI: Lista processos com paginação automática")
    print("\nFunção de conveniência:")
    print("  - listar_processos(navegador, callback_log=None)")
    print("\nUso:")
    print("  from integra_nuvem.sei import listar_processos")
    print("  processos = listar_processos(driver)")
    print("  print(f'Total: {len(processos)} processos')")
    print("\n" + "="*60)
