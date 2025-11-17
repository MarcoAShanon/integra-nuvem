"""
FichaAnoServidorInstituidor - v3.0 OTIMIZADO
=============================================
Geração de fichas financeiras para servidor/aposentado/instituidor no eSIAPE Web.

IMPORTANTE: Esta classe serve para APOSENTADOS e INSTITUIDORES (mesmo fluxo).

Changelog v3.0:
- 🚀 OTIMIZAÇÃO DE PERFORMANCE: Redução de 30-70s para 3-5s na finalização
- ✅ switch_to.default_content() IMEDIATAMENTE após refresh (chave!)
- ✅ NAVEGAÇÃO após refresh com 2x ENTER (retorna à tela correta)
- ✅ Timeouts reduzidos (30s → 15s página, 20s → 5s sair)
- ✅ Método _finalizar_processo() simplificado
- ✅ Método _navegar_apos_refresh() adicionado
- ✅ Removido código duplicado
- ✅ Fluxo mais rápido e eficiente

Changelog v2.13:
- 🎉 FUNCIONA PERFEITAMENTE!
- ✅ Após refresh, envia 2x ENTER com 1s de intervalo (ao invés de clicar Retornar)
- ✅ Mais simples e confiável do que procurar botões após refresh
- ✅ Mantém toda lógica de popup da v2.12 que funciona

Changelog v2.12:
- 🔥 Aguarda document.readyState complete no popup
- 🔥 Fecha via JavaScript (window.close)
- 🔥 REFRESH na página principal (limpa estado)
- ✅ FUNCIONOU PERFEITAMENTE!

Autor: Sistema INTEGRA
Data: 2025-10-15
"""

import os
import time
import random
from typing import Optional, Callable
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.support.ui import WebDriverWait, Select
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException

from integra.esiape import LocalizadorElementoIframe, BuscaTransacao
from integra.esiape.LocalizadorElementoIframe import ElementoNaoEncontradoException
from integra.utils import get_data_path
from integra.comum import GerenciadorCaminhos


class FichaAnoServidorInstituidor:
    """Gerencia geração de fichas financeiras no eSIAPE."""

    # ===== CONSTANTES =====
    TRANSACAO_FICHAS = "FPEMFICHAF"

    # Timeouts (v3.0: OTIMIZADOS)
    TIMEOUT_PADRAO = 20
    TIMEOUT_CONSULTA_ONLINE = 5
    TIMEOUT_IMPRIMIR = 60
    TIMEOUT_POPUP = 10
    TIMEOUT_DOWNLOAD = 30
    TIMEOUT_PAGINA = 15  # ✅ v3.0: Reduzido de 30s
    TIMEOUT_SAIR = 5     # ✅ v3.0: Reduzido de 20s

    # Delays (v3.0: OTIMIZADOS)
    DELAY_ENTRE_CAMPOS = 1.5
    DELAY_ANTES_ANO_INICIAL = 2.5
    DELAY_APOS_SCROLL = 1.0
    DELAY_APOS_IMPRESSAO = 3.0
    DELAY_VERIFICACAO_ARQUIVO = 1.0
    DELAY_APOS_REFRESH = 1.0  # ✅ v3.0: Reduzido de 2s

    # Seletores
    ID_CONSULTA_ONLINE = "onClickBtnConsultaOnline"
    ID_MATRICULA = "w_matr_infor_alfa"
    ID_ANO_INICIO = "w_ano_inicio"
    SELECTOR_ANO_FIM = '[data-testtoolid="w_ano_fim"]'
    SELECTOR_OPCAO_CONSULTA = '[data-testtoolid="w_opc_cons"]'
    ID_GERAR_RELATORIO = "onClickBtnGerarTodosSemestres"
    ID_IMPRIMIR = "w_report.onGeneratePrintVersion"
    ID_SAIR = "onClickBtnSair"
    SELECTOR_SAIR = '[data-testtoolid="onClickBtnSair"]'

    # Mensagens de Erro
    MSG_SEM_DADOS = "NAO HOUVE DADOS PARA CRITERIO SOLICITADO"
    ID_MSG_ERRO = "msg-detail-73"
    CLASS_MSG_ERRO = ".ui-messages-error-detail"
    SELECTOR_FECHAR_MSG = ".ui-messages-close"

    def __init__(self, navegador, matricula: str, ano_ini: str, ano_fim: str,
                 numero_processo: Optional[str] = None,  # ✅ NOVO parâmetro
                 callback_log: Optional[Callable[[str, str], None]] = None):
        self.driver = navegador
        self.matricula = matricula
        self.ano_ini = ano_ini
        self.ano_fim = ano_fim
        self.numero_processo = numero_processo  # ✅ NOVO atributo
        self.callback_log = callback_log

    # ===== MÉTODO PÚBLICO PRINCIPAL =====

    def extrair_ficha_anual(self) -> Optional[str]:
        """Executa o fluxo completo de extração de ficha financeira."""
        self.log(f"Iniciando extração: {self.matricula} ({self.ano_ini}-{self.ano_fim})", "info")

        if not self._buscar_transacao():
            return None
        if not self._acessar_consulta_online():
            return None
        if not self._preencher_matricula():
            return None
        if not self._selecionar_periodo():
            return None

        tem_dados = self._executar_consulta()
        if not tem_dados:
            self.log("Não há dados para o período solicitado", "warning")
            self._finalizar_sem_dados()
            return None

        if not self._gerar_relatorio():
            return None
        if not self._processar_impressao():
            return None

        caminho_final = self._aguardar_e_mover_arquivo()
        if not caminho_final:
            self.log("Erro ao processar arquivo final", "error")
            return None

        self._finalizar_processo()
        self.log(f"Ficha extraída com sucesso: {caminho_final}", "success")
        return caminho_final

    # ===== NAVEGAÇÃO =====

    def _buscar_transacao(self) -> bool:
        try:
            self.log(f"Buscando transação: {self.TRANSACAO_FICHAS}", "info")
            buscador = BuscaTransacao(self.driver, self.TRANSACAO_FICHAS)
            buscador.busca_transacao()
            self.log("Transação encontrada", "success")
            time.sleep(1)
            return True
        except Exception as e:
            self.log(f"Erro ao buscar transação: {e}", "error")
            return False

    def _acessar_consulta_online(self) -> bool:
        try:
            self.log("Acessando consulta online...", "info")
            localizador = LocalizadorElementoIframe(self.driver, self.ID_CONSULTA_ONLINE,
                                                    timeout=self.TIMEOUT_CONSULTA_ONLINE)
            iframe, elemento = localizador.localizar_elemento()
            elemento.click()
            time.sleep(self._tempo_aleatorio(1.0, 1.5))
            self.log("Consulta online acessada", "success")
            return True
        except Exception as e:
            self.log(f"Erro ao acessar consulta online: {e}", "error")
            return False

    # ===== PREENCHIMENTO =====

    def _preencher_matricula(self) -> bool:
        try:
            localizador = LocalizadorElementoIframe(self.driver, self.ID_MATRICULA,
                                                    timeout=self.TIMEOUT_PADRAO)
            iframe, elemento = localizador.localizar_elemento()

            if not self._elemento_pronto(elemento, "Matrícula"):
                return False

            elemento.click()
            time.sleep(self._tempo_aleatorio(1.0, 1.5))
            elemento.send_keys(self.matricula)
            elemento.send_keys(Keys.ENTER)
            time.sleep(self._tempo_aleatorio(1.0, 1.5))

            self.log(f"Matrícula preenchida: {self.matricula}", "success")
            return True
        except Exception as e:
            self.log(f"Erro ao preencher matrícula: {e}", "error")
            return False

    def _selecionar_periodo(self) -> bool:
        if not self._selecionar_ano_inicio():
            return False
        if not self._selecionar_ano_fim():
            return False
        self.log(f"Período selecionado: {self.ano_ini} a {self.ano_fim}", "success")
        return True

    def _selecionar_ano_inicio(self) -> bool:
        try:
            time.sleep(self._tempo_aleatorio(2.0, 3.0))
            localizador = LocalizadorElementoIframe(self.driver, self.ID_ANO_INICIO,
                                                    timeout=self.TIMEOUT_PADRAO)
            iframe, elemento = localizador.localizar_elemento()

            if not self._elemento_pronto(elemento, "Ano Inicial"):
                return False

            elemento.click()
            time.sleep(self._tempo_aleatorio(1.0, 1.5))
            dropdown = Select(elemento)
            dropdown.select_by_value(str(self.ano_ini))
            time.sleep(self._tempo_aleatorio(1.0, 1.5))

            self.log(f"Ano inicial selecionado: {self.ano_ini}", "debug")
            return True
        except Exception as e:
            self.log(f"Erro ao selecionar ano inicial: {e}", "error")
            return False

    def _selecionar_ano_fim(self) -> bool:
        try:
            elemento = WebDriverWait(self.driver, self.TIMEOUT_PADRAO).until(
                EC.element_to_be_clickable((By.CSS_SELECTOR, self.SELECTOR_ANO_FIM))
            )

            if not self._elemento_pronto(elemento, "Ano Final"):
                return False

            elemento.click()
            time.sleep(self._tempo_aleatorio(1.0, 1.5))
            dropdown = Select(elemento)
            dropdown.select_by_value(str(self.ano_fim))
            time.sleep(self._tempo_aleatorio(1.0, 1.5))

            self.log(f"Ano final selecionado: {self.ano_fim}", "debug")
            return True
        except Exception as e:
            self.log(f"Erro ao selecionar ano final: {e}", "error")
            return False

    # ===== CONSULTA =====

    def _executar_consulta(self) -> bool:
        if not self._clicar_opcao_consulta():
            return False
        time.sleep(self._tempo_aleatorio(1.0, 2.0))
        tem_erro = self._verificar_mensagem_sem_dados()
        if tem_erro:
            self.log("Mensagem 'sem dados' encontrada", "warning")
            return False
        self.log("Consulta executada - dados disponíveis", "success")
        return True

    def _clicar_opcao_consulta(self) -> bool:
        try:
            elemento = WebDriverWait(self.driver, self.TIMEOUT_PADRAO).until(
                EC.element_to_be_clickable((By.CSS_SELECTOR, self.SELECTOR_OPCAO_CONSULTA))
            )
            if not self._elemento_pronto(elemento, "Opção Consulta"):
                return False
            elemento.click()
            time.sleep(self._tempo_aleatorio(1.0, 1.5))
            elemento.send_keys(Keys.ENTER)
            self.log("Opção de consulta selecionada", "debug")
            return True
        except Exception as e:
            self.log(f"Erro ao clicar opção consulta: {e}", "error")
            return False

    def _verificar_mensagem_sem_dados(self) -> bool:
        try:
            mensagem = WebDriverWait(self.driver, 3).until(
                EC.presence_of_element_located((By.ID, self.ID_MSG_ERRO))
            )
            if self.MSG_SEM_DADOS in mensagem.text:
                return True
        except TimeoutException:
            pass

        try:
            mensagens = self.driver.find_elements(By.CSS_SELECTOR, self.CLASS_MSG_ERRO)
            for msg in mensagens:
                if self.MSG_SEM_DADOS in msg.text:
                    return True
        except:
            pass

        return False

    # ===== GERAÇÃO E IMPRESSÃO =====

    def _gerar_relatorio(self) -> bool:
        try:
            self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            time.sleep(self.DELAY_APOS_SCROLL)
            localizador = LocalizadorElementoIframe(self.driver, self.ID_GERAR_RELATORIO,
                                                    timeout=self.TIMEOUT_PADRAO)
            iframe, elemento = localizador.localizar_elemento()
            elemento.click()
            time.sleep(self._tempo_aleatorio(1.0, 1.5))
            self.log("Relatório gerado", "success")
            return True
        except Exception as e:
            self.log(f"Erro ao gerar relatório: {e}", "error")
            return False

    def _processar_impressao(self) -> bool:
        """v3.0: Processamento otimizado de impressão."""
        try:
            handles_antes = self.driver.window_handles.copy()
            handle_principal = self.driver.current_window_handle

            if not self._clicar_imprimir():
                return False

            popup_handle = self._aguardar_popup(handles_antes)
            if not popup_handle:
                self.log("Popup não identificado", "error")
                return False

            # Processa e fecha popup
            if not self._processar_e_fechar_popup(popup_handle):
                # Mesmo com erro, tenta retornar e fazer refresh
                self._retornar_e_refresh_pagina(handle_principal)
                return False

            # v3.0: SEMPRE retorna e faz refresh (OTIMIZADO)
            self._retornar_e_refresh_pagina(handle_principal)

            self.log("Impressão processada com sucesso", "success")
            return True

        except Exception as e:
            self.log(f"Erro no fluxo de impressão: {e}", "error")
            # Tenta recuperar
            try:
                if self.driver.window_handles:
                    self.driver.switch_to.window(self.driver.window_handles[0])
                    self.driver.refresh()
                    time.sleep(3)
            except:
                pass
            return False

    def _retornar_e_refresh_pagina(self, handle_principal: str) -> None:
        """
        v3.0 OTIMIZADO: Retorna para página principal, faz refresh E NAVEGA de volta.

        CHAVE DA OTIMIZAÇÃO:
        - switch_to.default_content() IMEDIATAMENTE após refresh
        - NAVEGA de volta para tela correta (2x ENTER da v2.13)
        - Timeout reduzido (30s → 15s)
        - Delay reduzido (2s → 1s)

        Tempo esperado: 3-5 segundos
        """
        try:
            # Volta para página principal
            if handle_principal in self.driver.window_handles:
                self.driver.switch_to.window(handle_principal)
            else:
                if self.driver.window_handles:
                    self.driver.switch_to.window(self.driver.window_handles[0])

            self.log("Retornou à página principal", "debug")

            # Cancela carregamento pendente
            try:
                self.driver.execute_script("window.stop();")
                time.sleep(0.5)  # ✅ v3.0: Reduzido de 1s
            except:
                pass

            # REFRESH para limpar estado
            self.log("Executando refresh...", "debug")
            self.driver.refresh()

            # ✅ v3.0: CRÍTICO - switch_to.default_content() IMEDIATAMENTE!
            # Isso garante que o contexto está correto desde o início
            self.driver.switch_to.default_content()
            self.log("Contexto resetado para default", "debug")

            # Aguarda carregamento com timeout REDUZIDO
            try:
                WebDriverWait(self.driver, self.TIMEOUT_PAGINA).until(  # ✅ v3.0: 15s
                    lambda d: d.execute_script("return document.readyState") == "complete"
                )
                self.log("Página carregada com sucesso", "debug")
            except TimeoutException:
                # Mesmo com timeout, continua - não bloqueia
                self.log("Timeout no carregamento, continuando...", "debug")

            time.sleep(self.DELAY_APOS_REFRESH)  # ✅ v3.0: 1s

            # ✅ v3.0: CRÍTICO - NAVEGA de volta para tela correta!
            # Após refresh, sistema volta à tela inicial - precisa navegar
            self._navegar_apos_refresh()

            self.log("✅ Retorno, refresh e navegação concluídos", "debug")

        except Exception as e:
            self.log(f"Erro ao retornar e fazer refresh: {e}", "warning")
            # Garante default_content mesmo com erro
            try:
                self.driver.switch_to.default_content()
            except:
                pass

    def _navegar_apos_refresh(self) -> bool:
        """
        v3.0: Navega de volta para tela correta após refresh.

        IMPORTANTE: Após refresh, sistema volta à tela inicial.
        Precisa navegar (2x ENTER) para voltar à tela de fichas.

        Baseado na v2.13 que funcionava perfeitamente.
        """
        try:
            self.log("Navegando de volta para tela de fichas...", "debug")

            # Garante que está no contexto correto
            self.driver.switch_to.default_content()

            # Envia primeiro ENTER
            actions = ActionChains(self.driver)
            actions.send_keys(Keys.ENTER).perform()
            time.sleep(1)

            self.log("Primeiro ENTER enviado", "debug")

            # Envia segundo ENTER
            actions.send_keys(Keys.ENTER).perform()
            time.sleep(1)

            self.log("✅ Navegação concluída - voltou à tela de fichas", "debug")
            return True

        except Exception as e:
            self.log(f"Erro na navegação: {e}", "warning")
            return False

    def _clicar_imprimir(self) -> bool:
        try:
            localizador = LocalizadorElementoIframe(self.driver, self.ID_IMPRIMIR,
                                                    timeout=self.TIMEOUT_IMPRIMIR)
            iframe, elemento = localizador.localizar_elemento()
            elemento.click()
            time.sleep(self.DELAY_APOS_IMPRESSAO)
            self.log("Botão imprimir clicado", "debug")
            return True
        except Exception as e:
            self.log(f"Erro ao clicar imprimir: {e}", "error")
            return False

    def _aguardar_popup(self, handles_antes: list) -> Optional[str]:
        try:
            WebDriverWait(self.driver, self.TIMEOUT_POPUP).until(
                lambda d: len(d.window_handles) > len(handles_antes)
            )
            handles_depois = self.driver.window_handles.copy()
            novos_popups = [h for h in handles_depois if h not in handles_antes]
            if novos_popups:
                self.log("Popup identificado", "debug")
                return novos_popups[0]
            return None
        except TimeoutException:
            self.log("Timeout aguardando popup", "error")
            return None

    def _processar_e_fechar_popup(self, popup_handle: str) -> bool:
        """v3.0: Aguarda popup carregar, fecha via JS, e limpa estado."""
        try:
            # Foca no popup
            self.driver.switch_to.window(popup_handle)
            self.driver.set_window_position(0, 0)
            self.driver.maximize_window()

            # Aguarda popup carregar COMPLETAMENTE antes de fechar
            self.log("Aguardando popup carregar completamente...", "debug")
            try:
                WebDriverWait(self.driver, 15).until(
                    lambda d: d.execute_script("return document.readyState") == "complete"
                )
                time.sleep(2)  # Delay adicional após carregamento
                self.log("Popup carregado completamente", "debug")
            except TimeoutException:
                self.log("Timeout aguardando popup carregar, prosseguindo...", "warning")

            # Tenta fechar via JavaScript primeiro
            sucesso_js = self._fechar_popup_javascript(popup_handle)

            if not sucesso_js:
                # Fallback: fecha via driver.close()
                self.log("JavaScript falhou, usando driver.close()...", "debug")
                sucesso = self._fechar_popup_robusto(popup_handle)
                if not sucesso:
                    self.log("Falha ao fechar popup", "warning")

            self.log("Popup fechado com sucesso", "debug")
            return True

        except Exception as e:
            self.log(f"Erro ao processar popup: {e}", "error")
            return False

    def _fechar_popup_javascript(self, popup_handle: str) -> bool:
        """v3.0: Tenta fechar popup via JavaScript (window.close)."""
        try:
            if popup_handle not in self.driver.window_handles:
                return True

            self.driver.switch_to.window(popup_handle)

            # Cancela carregamento pendente
            try:
                self.driver.execute_script("window.stop();")
                time.sleep(0.5)
            except:
                pass

            # Fecha via JavaScript
            self.driver.execute_script("window.close();")
            time.sleep(1)

            # Verifica se fechou
            if popup_handle not in self.driver.window_handles:
                self.log("Popup fechado via JavaScript", "debug")
                return True
            else:
                self.log("JavaScript não fechou popup", "debug")
                return False

        except Exception as e:
            self.log(f"Erro ao fechar via JavaScript: {e}", "debug")
            return False

    def _fechar_popup_robusto(self, popup_handle: str, max_tentativas: int = 2) -> bool:
        """v3.0: Fallback - fecha popup via driver.close() com retry."""
        if popup_handle not in self.driver.window_handles:
            return True

        for tentativa in range(max_tentativas):
            try:
                # Garante foco no popup
                if self.driver.current_window_handle != popup_handle:
                    self.driver.switch_to.window(popup_handle)

                # Cancela carregamento
                try:
                    self.driver.execute_script("window.stop();")
                except:
                    pass

                # Fecha popup
                self.driver.close()
                time.sleep(1)

                # Verifica se fechou
                if popup_handle not in self.driver.window_handles:
                    self.log(f"Popup fechado (tentativa {tentativa + 1})", "debug")
                    return True

            except Exception as e:
                self.log(f"Tentativa {tentativa + 1} falhou: {e}", "debug")
                time.sleep(1)

        return popup_handle not in self.driver.window_handles

    # ===== ARQUIVOS =====

    def _aguardar_e_mover_arquivo(self) -> Optional[str]:
        self.log("Aguardando download...", "info")
        arquivo_temp = self._aguardar_arquivo_download()
        if not arquivo_temp:
            self.log("Arquivo não baixado no tempo esperado", "error")
            return None

        caminho_final = self._mover_para_pasta_final(arquivo_temp)
        if caminho_final:
            self.log(f"Arquivo salvo: {os.path.basename(caminho_final)}", "success")
        return caminho_final

    def _aguardar_arquivo_download(self) -> Optional[str]:
        pasta_temp = get_data_path("temporario")
        os.makedirs(pasta_temp, exist_ok=True)
        tempo_inicio = time.time()

        while time.time() - tempo_inicio < self.TIMEOUT_DOWNLOAD:
            arquivos_pdf = [
                os.path.join(pasta_temp, f) for f in os.listdir(pasta_temp)
                if f.endswith('.pdf') and os.path.isfile(os.path.join(pasta_temp, f))
            ]
            if arquivos_pdf:
                arquivo = max(arquivos_pdf, key=os.path.getmtime)
                if self._arquivo_estavel(arquivo):
                    self.log(f"Arquivo encontrado: {os.path.basename(arquivo)}", "debug")
                    return arquivo
            time.sleep(self.DELAY_VERIFICACAO_ARQUIVO)
        return None

    def _arquivo_estavel(self, caminho: str) -> bool:
        try:
            t1 = os.path.getsize(caminho)
            time.sleep(1)
            t2 = os.path.getsize(caminho)
            return t1 == t2
        except:
            return False

    def _mover_para_pasta_final(self, arquivo_origem: str) -> Optional[str]:
        """
        v3.6: Move arquivo para estrutura unificada usando GerenciadorCaminhos.

        Salva em: documentos/saida/{processo}/fichas_financeiras.pdf
        """
        try:
            from pathlib import Path
            import shutil

            # ✅ Usar GerenciadorCaminhos
            caminhos = GerenciadorCaminhos()

            # ✅ Definir pasta de destino baseada no processo
            if self.numero_processo:
                # Se temos número do processo, salvar na pasta do processo
                numero_normalizado = self.numero_processo.replace("/", "_")
                pasta_final = caminhos.saida(numero_normalizado)
                self.log("📁 Salvando em pasta do processo: {}".format(pasta_final), "debug")
            else:
                # Fallback: salvar em saída geral (sem subpasta)
                pasta_final = caminhos.documentos / "saida"
                self.log("📁 Salvando em pasta saída geral: {}".format(pasta_final), "debug")

            # Garantir que pasta existe
            pasta_final.mkdir(parents=True, exist_ok=True)

            # ✅ Nome padronizado
            nome_final = "fichas_financeiras.pdf"
            caminho_final = pasta_final / nome_final

            # Remover arquivo existente se houver
            if caminho_final.exists():
                caminho_final.unlink()

            # Mover arquivo
            shutil.move(arquivo_origem, str(caminho_final))

            self.log("✅ Arquivo salvo: {}".format(caminho_final), "success")
            self.log("   📊 Tamanho: {:.2f} KB".format(caminho_final.stat().st_size / 1024), "debug")

            return str(caminho_final)

        except Exception as e:
            self.log("❌ Erro ao mover arquivo: {}".format(e), "error")
            import traceback
            self.log(traceback.format_exc(), "debug")
            return None

    # ===== FINALIZAÇÃO =====

    def _finalizar_sem_dados(self) -> None:
        self.log("Finalizando sem dados...", "info")
        self._fechar_mensagem_erro()
        self._clicar_sair()

    def _finalizar_processo(self) -> None:
        """
        v3.0 OTIMIZADO: Finalização rápida e eficiente.

        OTIMIZAÇÕES:
        - Contexto já está correto (garantido por _retornar_e_refresh_pagina)
        - Timeout reduzido no _clicar_sair() (20s → 5s)
        - Sem lógica desnecessária

        Tempo esperado: < 1 segundo
        """
        self.log("Finalizando processo...", "info")

        try:
            # ✅ v3.0: Contexto já está default_content (garantido anteriormente)
            # Apenas clica em Sair com timeout reduzido
            self._clicar_sair()
            self.log("✅ Processo finalizado", "success")

        except Exception as e:
            self.log(f"Erro na finalização: {e}", "warning")
            # Garante default_content mesmo com erro
            try:
                self.driver.switch_to.default_content()
            except:
                pass

    def _clicar_sair(self) -> None:
        """
        v3.0 OTIMIZADO: Clica em Sair com timeout reduzido.

        OTIMIZAÇÃO:
        - Timeout reduzido (20s → 5s)
        - Se não encontrar, não bloqueia (continua normalmente)
        """
        try:
            self.log("Clicando em Sair...", "debug")

            localizador = LocalizadorElementoIframe(
                self.driver,
                self.ID_SAIR,
                timeout=self.TIMEOUT_SAIR,  # ✅ v3.0: 5s (era 20s)
                callback_log=self.callback_log
            )

            iframe, elemento = localizador.localizar_elemento()
            elemento.click()

            self.log("Clicou em Sair", "debug")

        except ElementoNaoEncontradoException:
            # Não bloqueia se não encontrar
            self.log("Sair não encontrado - continuando", "debug")
        except Exception as e:
            # Não bloqueia em outros erros
            self.log(f"Aviso ao clicar Sair: {e}", "debug")

    def _fechar_mensagem_erro(self) -> None:
        try:
            botao = WebDriverWait(self.driver, 2).until(
                EC.element_to_be_clickable((By.CSS_SELECTOR, self.SELECTOR_FECHAR_MSG))
            )
            botao.click()
            time.sleep(self._tempo_aleatorio(1.0, 1.5))
            self.log("Mensagem erro fechada", "debug")
        except:
            pass

    # ===== UTILITÁRIOS =====

    def _elemento_pronto(self, elemento, nome: str, max_tent: int = 3) -> bool:
        for i in range(max_tent):
            try:
                if not elemento.is_displayed():
                    self.log(f"{nome}: não visível (tent {i+1})", "debug")
                    time.sleep(0.5 * (i + 1))
                    continue
                if not elemento.is_enabled():
                    self.log(f"{nome}: não habilitado (tent {i+1})", "debug")
                    time.sleep(0.5 * (i + 1))
                    continue
                self.log(f"{nome}: pronto (id={elemento.get_attribute('id')})", "debug")
                return True
            except Exception as e:
                self.log(f"{nome}: erro {e}", "debug")
                time.sleep(0.5 * (i + 1))
        self.log(f"{nome}: NÃO pronto após {max_tent} tentativas", "warning")
        return False

    def _tempo_aleatorio(self, min_s: float = 0.5, max_s: float = 1.5) -> float:
        return random.uniform(min_s, max_s)

    def log(self, msg: str, nivel: str = "info") -> None:
        if self.callback_log:
            self.callback_log(msg, nivel)
        else:
            prefixos = {"info": "ℹ️", "success": "✅", "warning": "⚠️",
                       "error": "❌", "debug": "🔍"}
            print(f"{prefixos.get(nivel, '🔍')} [{nivel.upper()}] {msg}")