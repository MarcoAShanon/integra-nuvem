"""
Módulo: DadosPessoaisAposentado
Descrição: Extrai dados pessoais de aposentados do sistema eSIAPE
Autor: INTEGRA Project
Data: 08/10/2025
Versão: 2.1 - Corrigido fluxo de impressão (2 botões) e extração de dados (iframe)
"""

import os
import re
import time
import glob
import shutil
import random
from pathlib import Path
from typing import Dict, Optional, Callable, Any
from dataclasses import dataclass, asdict

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException

from integra.utils import get_data_path
from integra.comum import GerenciadorCaminhos

# Imports dos módulos eSIAPE
from .LocalizadorElementoIframe import LocalizadorElementoIframe, ElementoNaoEncontradoException
from .BuscaTransacao import BuscaTransacao


@dataclass
class DadosAposentado:
    """Estrutura de dados para informações do aposentado."""
    matricula: str
    cpf: str = ""
    nome: str = ""
    data_nascimento: str = ""
    email: str = ""
    logradouro: str = ""
    numero: str = ""
    complemento: str = ""
    bairro: str = ""
    municipio: str = ""
    cep: str = ""
    uf: str = ""

    def to_dict(self) -> Dict[str, str]:
        """Converte para dicionário."""
        return asdict(self)

    def resumo(self) -> str:
        """Gera resumo formatado dos dados."""
        linhas = ["=== DADOS DO APOSENTADO ==="]
        for campo, valor in self.to_dict().items():
            linhas.append(f"{campo.upper()}: {valor}")
        linhas.append("=" * 30)
        return "\n".join(linhas)


class DadosPessoaisAposentado:
    """Extrai dados pessoais de aposentados do sistema eSIAPE."""

    # Seletores CSS organizados
    SELETORES = {
        'campo_matricula': 'w_matr_infor_alfa',
        'btn_consulta': 'onClickbtnConsulta',
        'btn_imprimir': 'onClickbtnImprimir',
        'btn_gerar_pdf': 'w_report.onGeneratePrintVersion',
        'checkbox_certificado': 'meucert.onCheck',
        'btn_pular': 'onClickBtnPular',

        # Campos de dados
        'cpf': 'w_grid_dados.items[0].w_col1',
        'nome': 'w_nome',
        'data_nascimento': 'w_grid_dados.items[1].w_col1',
        'email': 'w_grid_dados.items[3].w_col1',
        'logradouro': 'w_grid_dados.items[6].w_col1',
        'numero': 'w_grid_dados.items[6].w_col2',
        'complemento': 'w_grid_dados.items[6].w_col3',
        'bairro': 'w_grid_dados.items[7].w_col1',
        'municipio': 'w_grid_dados.items[7].w_col2',
        'cep': 'w_grid_dados.items[7].w_col3',
        'uf': 'w_grid_dados.items[8].w_col1',
    }

    def __init__(
            self,
            driver: webdriver.Chrome,
            matricula: str,
            numero_processo: Optional[str] = None,  # ✅ NOVO parâmetro
            callback_log: Optional[Callable] = None
    ):
        self.driver = driver
        self.matricula = matricula
        self.numero_processo = numero_processo  # ✅ Salvar para uso posterior
        self.callback_log = callback_log
        self.caminho_pdf_gerado: Optional[str] = None

    def log(self, mensagem: str, nivel: str = "info"):
        """Registra mensagem no log se callback disponível."""
        if self.callback_log:
            self.callback_log(mensagem, nivel)
        else:
            print(f"[{nivel.upper()}] {mensagem}")

    def _tempo_aleatorio(self, min_sec: float = 0.5, max_sec: float = 1.5) -> float:
        """Gera tempo aleatório para simular comportamento humano."""
        return random.uniform(min_sec, max_sec)

    def _buscar_transacao(self, codigo_transacao: str) -> bool:
        """
        Busca e acessa uma transação no eSIAPE usando BuscaTransacao.

        Args:
            codigo_transacao: Código da transação (ex: CDCOINDPES)

        Returns:
            bool: True se acessou com sucesso
        """
        try:
            self.driver.switch_to.default_content()

            buscador = BuscaTransacao(
                self.driver,
                transacao=codigo_transacao,
                callback_log=self.callback_log
            )

            return buscador.buscar_transacao()

        except Exception as e:
            self.log(f"Erro ao buscar transação: {e}", "error")
            return False

    def _preencher_matricula(self) -> bool:
        """Preenche campo de matrícula e aciona consulta."""
        try:
            self.log(f"Localizando campo de matrícula...")

            # Garantir que estamos no contexto raiz
            self.driver.switch_to.default_content()

            # Buscar campo de matrícula usando LocalizadorElementoIframe
            localizador = LocalizadorElementoIframe(
                self.driver,
                self.SELETORES['campo_matricula'],
                timeout=10,
                callback_log=self.callback_log
            )

            iframe, campo_matricula = localizador.localizar_elemento()

            self.log(f"Preenchendo matrícula: {self.matricula}")
            campo_matricula.click()
            campo_matricula.clear()
            campo_matricula.send_keys(self.matricula)
            campo_matricula.send_keys(Keys.ENTER)

            time.sleep(self._tempo_aleatorio())

            # Voltar ao contexto raiz antes de buscar próximo elemento
            self.driver.switch_to.default_content()

            # Clicar no botão de consulta
            self.log("Localizando botão de consulta...")
            localizador_btn = LocalizadorElementoIframe(
                self.driver,
                self.SELETORES['btn_consulta'],
                timeout=10,
                callback_log=self.callback_log
            )

            iframe, btn_consulta = localizador_btn.localizar_elemento()

            self.log("Clicando em consultar...")
            btn_consulta.click()

            time.sleep(self._tempo_aleatorio(1, 2))

            self.log("✅ Matrícula preenchida e consulta iniciada!", "success")
            return True

        except ElementoNaoEncontradoException as e:
            self.log(f"Erro: {e}", "error")
            return False
        except Exception as e:
            self.log(f"Erro ao preencher matrícula: {e}", "error")
            return False

    def _extrair_campo_texto(
        self,
        seletor: str,
        nome_campo: str,
        prefixo_remover: str = ""
    ) -> str:
        """
        Extrai texto de um campo específico.

        IMPORTANTE: Este método assume que o driver JÁ ESTÁ dentro do iframe correto!
        Use LocalizadorElementoIframe para o primeiro campo antes de chamar este método.
        """
        try:
            elemento = WebDriverWait(self.driver, 10).until(
                EC.presence_of_element_located(
                    (By.CSS_SELECTOR, f'div[data-testtoolid="{seletor}"]')
                )
            )

            texto = elemento.text
            if not texto:
                texto = elemento.get_attribute("title") or ""

            if prefixo_remover:
                texto = texto.replace(prefixo_remover, "").strip()
            else:
                texto = texto.strip()

            self.log(f"{nome_campo} extraído: {texto}")
            return texto

        except TimeoutException:
            self.log(f"Elemento {nome_campo} não encontrado", "warning")
            return ""
        except Exception as e:
            self.log(f"Erro ao extrair {nome_campo}: {e}", "error")
            return ""

    def _extrair_todos_campos(self) -> DadosAposentado:
        """
        Extrai todos os campos de dados pessoais.

        ESTRATÉGIA:
        1. Usa LocalizadorElementoIframe para localizar o PRIMEIRO campo (CPF)
        2. Isso posiciona o driver dentro do iframe correto
        3. Os demais campos são extraídos com CSS direto (já está no iframe)
        """
        self.log("Iniciando extração de dados pessoais...")
        self.log("v2.1 - Extração com posicionamento correto de iframe")

        dados = DadosAposentado(matricula=self.matricula)

        try:
            # PASSO CRÍTICO: Localizar primeiro campo usando LocalizadorElementoIframe
            self.log("Localizando primeiro campo (CPF) no iframe...")

            localizador = LocalizadorElementoIframe(
                self.driver,
                self.SELETORES['cpf'],
                timeout=10,
                callback_log=self.callback_log
            )

            iframe, elemento_cpf = localizador.localizar_elemento()
            self.log(f"✅ Driver posicionado no iframe: {iframe}")

            # Extrair CPF do elemento já localizado
            cpf_bruto = elemento_cpf.text or elemento_cpf.get_attribute("title") or ""
            cpf_bruto = cpf_bruto.replace("NUMERO DO CPF: ", "").strip()
            dados.cpf = re.sub(r'[^\d]', '', cpf_bruto)
            self.log(f"CPF extraído: {dados.cpf}")

        except ElementoNaoEncontradoException as e:
            self.log(f"❌ Erro ao localizar campo CPF: {e}", "error")
            self.log("Não será possível extrair os demais campos", "error")
            return dados
        except Exception as e:
            self.log(f"❌ Erro ao extrair CPF: {e}", "error")
            return dados

        # AGORA o driver JÁ ESTÁ dentro do iframe correto!
        # Podemos extrair os demais campos com CSS direto
        self.log("Driver já está no iframe correto - extraindo demais campos...")

        # Nome
        dados.nome = self._extrair_campo_texto(self.SELETORES['nome'], "Nome")

        # Data de nascimento
        dados.data_nascimento = self._extrair_campo_texto(
            self.SELETORES['data_nascimento'],
            "Data de Nascimento",
            "DATA NASCIMENTO:"
        )

        # Email
        dados.email = self._extrair_campo_texto(
            self.SELETORES['email'],
            "E-mail",
            "E-MAIL PESSOAL:"
        )

        # Endereço
        dados.logradouro = self._extrair_campo_texto(
            self.SELETORES['logradouro'],
            "Logradouro",
            "ENDERECO:"
        )

        dados.numero = self._extrair_campo_texto(
            self.SELETORES['numero'],
            "Número",
            "NUMERO:"
        )

        dados.complemento = self._extrair_campo_texto(
            self.SELETORES['complemento'],
            "Complemento",
            "COMPLEMENTO:"
        )

        dados.bairro = self._extrair_campo_texto(
            self.SELETORES['bairro'],
            "Bairro",
            "BAIRRO:"
        )

        dados.municipio = self._extrair_campo_texto(
            self.SELETORES['municipio'],
            "Município",
            "MUNICIPIO:"
        )

        dados.cep = self._extrair_campo_texto(
            self.SELETORES['cep'],
            "CEP",
            "CEP:"
        )

        dados.uf = self._extrair_campo_texto(
            self.SELETORES['uf'],
            "UF",
            "UF:"
        )

        # Log de campos vazios (alerta sobre erros de cadastro)
        campos_vazios = []
        for campo, valor in dados.to_dict().items():
            if campo != 'matricula' and not valor:
                campos_vazios.append(campo)
        
        if campos_vazios:
            self.log("⚠️ Campos vazios detectados (erro de cadastro): {}".format(
                ', '.join(campos_vazios)), "warning")
        
        self.log("✅ Extração de dados concluída", "success")
        return dados

    def _clicar_botao_imprimir(self) -> bool:
        """Clica no botão inicial de imprimir para abrir tela de impressão."""
        try:
            self.log("Clicando no botão de imprimir...")

            # Garantir que estamos no contexto raiz
            self.driver.switch_to.default_content()

            # Localizar e clicar no botão de imprimir
            localizador = LocalizadorElementoIframe(
                self.driver,
                self.SELETORES['btn_imprimir'],
                timeout=20,
                callback_log=self.callback_log
            )

            iframe, btn_imprimir = localizador.localizar_elemento()
            btn_imprimir.click()
            time.sleep(0.5)

            self.log("✅ Botão de imprimir clicado", "success")
            return True

        except ElementoNaoEncontradoException:
            self.log("Botão de impressão não encontrado", "error")
            return False
        except Exception as e:
            self.log(f"Erro ao clicar botão de imprimir: {e}", "error")
            return False

    def _imprimir_relatorio(self) -> bool:
        """
        Aciona geração do PDF e gerencia o popup.

        IMPORTANTE: Este método assume que o botão inicial de imprimir já foi clicado!
        """
        try:
            self.log("Gerando relatório PDF...")

            # Captura handles antes do clique
            handles_antes = self.driver.window_handles.copy()
            handle_principal = self.driver.current_window_handle

            # Garantir que estamos no contexto raiz
            self.driver.switch_to.default_content()

            # Localizar e clicar no botão de GERAR PDF (não imprimir!)
            localizador = LocalizadorElementoIframe(
                self.driver,
                self.SELETORES['btn_gerar_pdf'],  # ← w_report.onGeneratePrintVersion
                timeout=60,  # Timeout maior como no original
                callback_log=self.callback_log
            )

            iframe, btn_gerar_pdf = localizador.localizar_elemento()
            btn_gerar_pdf.click()
            time.sleep(3)  # Sleep maior como no original

            # Aguardar novo popup aparecer
            WebDriverWait(self.driver, 10).until(
                lambda d: len(d.window_handles) > len(handles_antes)
            )

            handles_depois = self.driver.window_handles
            novo_popup = [h for h in handles_depois if h not in handles_antes]

            if not novo_popup:
                self.log("Popup não identificado", "error")
                return False

            popup_handle = novo_popup[0]

            # Mudar para o popup
            self.driver.switch_to.window(popup_handle)

            # Aguardar carregamento completo
            WebDriverWait(self.driver, 15).until(
                lambda d: d.execute_script("return document.readyState") == "complete"
            )
            time.sleep(2)

            # Tentar fechar com JavaScript primeiro
            sucesso_js = self._fechar_popup_javascript(popup_handle)

            if not sucesso_js:
                # Fallback para método robusto
                sucesso = self._fechar_popup_robusto(popup_handle)
            else:
                sucesso = True

            # SEMPRE volta para página principal
            self._retornar_pagina_principal(handle_principal)

            if sucesso:
                self.log("✅ Relatório PDF gerado com sucesso", "success")

            return sucesso

        except ElementoNaoEncontradoException:
            self.log("Botão de gerar PDF não encontrado", "error")
            return False
        except Exception as e:
            self.log(f"Erro ao gerar relatório PDF: {e}", "error")
            # Tentar voltar para janela principal em caso de erro
            try:
                if self.driver.window_handles:
                    self.driver.switch_to.window(self.driver.window_handles[0])
                    self.driver.refresh()
                    time.sleep(3)
            except:
                pass
            return False

    def _fechar_popup_javascript(self, popup_handle: str) -> bool:
        """
        Tenta fechar popup usando JavaScript (método preferencial).

        Args:
            popup_handle: Handle do popup a ser fechado

        Returns:
            bool: True se conseguiu fechar com sucesso
        """
        try:
            if popup_handle not in self.driver.window_handles:
                return True

            self.driver.switch_to.window(popup_handle)
            self.driver.execute_script("window.close();")
            time.sleep(1)

            if popup_handle not in self.driver.window_handles:
                self.log("Popup fechado com sucesso via JavaScript")
                return True
            else:
                self.log("JavaScript não conseguiu fechar o popup", "warning")
                return False

        except Exception as e:
            self.log(f"Erro ao fechar popup via JavaScript: {e}", "warning")
            return False

    def _fechar_popup_robusto(self, popup_handle: str, max_tentativas: int = 2) -> bool:
        """Fecha popup de impressão de forma robusta."""
        if popup_handle not in self.driver.window_handles:
            return True

        for tentativa in range(max_tentativas):
            try:
                if self.driver.current_window_handle != popup_handle:
                    self.driver.switch_to.window(popup_handle)

                try:
                    self.driver.execute_script("window.stop();")
                except:
                    pass

                self.driver.close()
                time.sleep(1)

                if popup_handle not in self.driver.window_handles:
                    return True

            except Exception:
                time.sleep(1)

        return popup_handle not in self.driver.window_handles

    def _retornar_pagina_principal(self, handle_principal: str):
        """
        Retorna para página principal e limpa estado.
        Baseado no código original que funcionava.
        """
        try:
            # Volta para a página principal
            if handle_principal in self.driver.window_handles:
                self.driver.switch_to.window(handle_principal)
            else:
                if self.driver.window_handles:
                    self.driver.switch_to.window(self.driver.window_handles[0])

            self.log("Voltando para página principal...")

            # Cancela qualquer operação de carregamento pendente
            try:
                self.driver.execute_script("window.stop();")
                time.sleep(1)
            except:
                pass

            # Força refresh para limpar estado
            self.log("Executando refresh para limpar estado...")
            self.driver.refresh()

            # Aguarda carregamento completo com timeout maior
            try:
                WebDriverWait(self.driver, 30).until(
                    lambda d: d.execute_script("return document.readyState") == "complete"
                )
                self.log("Página principal carregada com sucesso")
            except TimeoutException:
                self.log("Timeout no carregamento, mas continuando...", "warning")

            time.sleep(2)

        except Exception as e:
            self.log(f"Erro ao retornar para página principal: {e}", "error")

    def _mover_pdf_gerado(self, timeout: int = 30) -> Optional[str]:
        """
        Aguarda download do PDF e move para pasta de destino.

        v3.6: Usa GerenciadorCaminhos e estrutura unificada
        """
        try:
            self.log("Aguardando download do PDF...")

            pasta_temporaria = get_data_path("temporario")

            # ✅ USAR GERENCIADOR DE CAMINHOS
            caminhos = GerenciadorCaminhos()

            # ✅ Definir pasta de destino baseada no processo
            if self.numero_processo:
                # Se temos número do processo, salvar na pasta do processo
                numero_normalizado = self.numero_processo.replace("/", "_")
                pasta_destino = caminhos.saida(numero_normalizado)
                self.log("📁 Salvando em pasta do processo: {}".format(pasta_destino), "debug")
            else:
                # Fallback: salvar em saida geral (sem subpasta)
                pasta_destino = caminhos.documentos / "saida"
                self.log("📁 Salvando em pasta saída geral: {}".format(pasta_destino), "debug")

            # Garantir que pasta existe
            pasta_destino.mkdir(parents=True, exist_ok=True)

            tempo_inicio = time.time()
            arquivo_encontrado = None

            while time.time() - tempo_inicio < timeout:
                arquivos_pdf = glob.glob(os.path.join(pasta_temporaria, "*.pdf"))

                if arquivos_pdf:
                    arquivo_encontrado = max(arquivos_pdf, key=os.path.getmtime)

                    tamanho1 = os.path.getsize(arquivo_encontrado)
                    time.sleep(1)
                    tamanho2 = os.path.getsize(arquivo_encontrado)

                    if tamanho1 == tamanho2:
                        break

                time.sleep(1)

            if not arquivo_encontrado:
                self.log("Timeout: PDF não encontrado", "error")
                return None

            nome_destino = "dados_pessoais.pdf"  # ✅ Nome padronizado
            caminho_destino = pasta_destino / nome_destino

            # Remover arquivo existente se houver
            if caminho_destino.exists():
                caminho_destino.unlink()

            shutil.move(arquivo_encontrado, str(caminho_destino))
            self.log("✅ PDF salvo: {}".format(caminho_destino), "success")
            self.log("   📊 Tamanho: {:.2f} KB".format(caminho_destino.stat().st_size / 1024), "debug")

            return str(caminho_destino)

        except Exception as e:
            self.log("❌ Erro ao mover PDF: {}".format(e), "error")
            import traceback
            self.log(traceback.format_exc(), "debug")
            return None

    def _finalizar_processo(self) -> bool:
        """Finaliza processo clicando em certificado e pular."""
        try:
            self.log("Finalizando processo...")

            # Voltar ao contexto raiz antes de buscar novos elementos
            self.driver.switch_to.default_content()
            time.sleep(self._tempo_aleatorio())

            # Checkbox do certificado
            localizador_check = LocalizadorElementoIframe(
                self.driver,
                self.SELETORES['checkbox_certificado'],
                timeout=20,
                callback_log=self.callback_log
            )

            iframe, checkbox = localizador_check.localizar_elemento()
            checkbox.click()

            time.sleep(self._tempo_aleatorio())

            # Voltar ao contexto raiz
            self.driver.switch_to.default_content()
            time.sleep(self._tempo_aleatorio())

            # Botão Pular
            localizador_pular = LocalizadorElementoIframe(
                self.driver,
                self.SELETORES['btn_pular'],
                timeout=20,
                callback_log=self.callback_log
            )

            iframe, btn_pular = localizador_pular.localizar_elemento()
            btn_pular.click()

            self.log("Processo finalizado", "success")
            return True

        except ElementoNaoEncontradoException as e:
            self.log(f"Erro ao finalizar processo: {e}", "error")
            return False
        except Exception as e:
            self.log(f"Erro ao finalizar processo: {e}", "error")
            return False

    def extrair_dados_pessoais(self) -> Optional[DadosAposentado]:
        """
        Executa fluxo completo de extração de dados pessoais.

        Returns:
            DadosAposentado: Objeto com dados extraídos ou None se falhar
        """
        try:
            self.log("=" * 60)
            self.log(f"INICIANDO EXTRAÇÃO - Matrícula: {self.matricula}")
            self.log("=" * 60)

            # Passo 1: Buscar transação (já tem espera interna)
            self.log("Passo 1/6: Buscando transação CDCOINDPES...")
            if not self._buscar_transacao("CDCOINDPES"):
                self.log("❌ Falha ao buscar transação", "error")
                return None

            # Passo 2: Preencher matrícula
            self.log("Passo 2/6: Preenchendo matrícula...")
            if not self._preencher_matricula():
                self.log("❌ Falha ao preencher matrícula", "error")
                return None

            # CRÍTICO: Voltar ao contexto raiz antes de extrair dados
            self.driver.switch_to.default_content()

            # Passo 3: Extrair dados
            self.log("Passo 3/6: Extraindo dados pessoais...")
            dados = self._extrair_todos_campos()

            # Verificar se conseguiu extrair dados mínimos
            if not dados.cpf:
                self.log("❌ Falha ao extrair dados (CPF não encontrado)", "error")
                return None

            # Passo 4: Clicar no botão inicial de imprimir
            self.log("Passo 4/7: Abrindo tela de impressão...")
            if not self._clicar_botao_imprimir():
                self.log("⚠️ Falha ao clicar botão de imprimir, continuando...", "warning")

            # Passo 5: Gerar PDF e processar popup
            self.log("Passo 5/7: Gerando relatório PDF...")
            if self._imprimir_relatorio():
                # Passo 6: Mover PDF
                self.log("Passo 6/7: Salvando PDF...")
                caminho_pdf = self._mover_pdf_gerado()
                if caminho_pdf:
                    self.caminho_pdf_gerado = caminho_pdf

            # Passo 7: Finalizar processo
            self.log("Passo 7/7: Finalizando processo...")
            self._finalizar_processo()

            # Exibir resumo
            self.log("\n" + dados.resumo())
            self.log("=" * 60)
            self.log("✅ EXTRAÇÃO CONCLUÍDA COM SUCESSO!")
            self.log("=" * 60)

            return dados

        except Exception as e:
            self.log(f"❌ Erro fatal durante extração: {e}", "error")
            return None

    def obter_caminho_pdf_gerado(self) -> Optional[str]:
        """Retorna o caminho completo do PDF gerado."""
        return self.caminho_pdf_gerado