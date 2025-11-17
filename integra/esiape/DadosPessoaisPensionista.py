# -*- coding: utf-8 -*-
"""
Módulo: DadosPessoaisPensionista
Descrição: Extrai dados pessoais de pensionistas do sistema eSIAPE
Autor: INTEGRA Project
Data: 04/11/2025
Versão: 1.0 - Extração de dados de pensionistas via CDCOPSBENE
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

import re
from pywinauto import Application

from integra.utils import get_data_path
from integra.comum import GerenciadorCaminhos

# Imports dos módulos eSIAPE
from .LocalizadorElementoIframe import LocalizadorElementoIframe, ElementoNaoEncontradoException
from .BuscaTransacao import BuscaTransacao
from .ImpressaoPdfPensionista import ImpressaoPdfPensionista


@dataclass
class DadosPensionista:
    """Estrutura de dados para informações do pensionista."""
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
        linhas = ["=== DADOS DO PENSIONISTA ==="]
        for campo, valor in self.to_dict().items():
            linhas.append("{}: {}".format(campo.upper(), valor))
        linhas.append("=" * 30)
        return "\n".join(linhas)


class DadosPessoaisPensionista:
    """Extrai dados pessoais de pensionistas do sistema eSIAPE."""

    # Seletores CSS organizados
    SELETORES = {
        'campo_matricula': 'w_matr_infor_alfa',
        'btn_consulta': 'onClickbtnConsulta',
        'btn_imprimir': 'onPrintPDF',
        'btn_gerar_pdf': 'w_report.onGeneratePrintVersion',
        'checkbox_certificado': 'meucert.onCheck',
        'btn_pular': 'onClickBtnPular',

        # Campos de dados específicos de pensionista
        'nome': 'w_tl_no_benef',
        'data_nascimento': 'w_da_nascimento',
        'cpf': 'w_tl_nu_cpf',
        'email': 'w_tl_ed_correio_eletronico',
        'logradouro': 'w_tl_no_logradouro',
        'numero': 'w_nu_end',
        'complemento': 'w_tl_complemento_endereco',
        'bairro': 'w_tl_no_bairro_novo',
        'municipio': 'w_tl_no_municipio',
        'uf': 'w_tl_uf_end',
        'cep': 'w_co_cep',
    }

    def __init__(
            self,
            driver: webdriver.Chrome,
            matricula: str,
            numero_processo: Optional[str] = None,
            callback_log: Optional[Callable] = None
    ):
        self.driver = driver
        self.matricula = matricula
        self.numero_processo = numero_processo
        self.callback_log = callback_log
        self.caminho_pdf_gerado: Optional[str] = None

    def log(self, mensagem: str, nivel: str = "info"):
        """Registra mensagem no log se callback disponível."""
        if self.callback_log:
            self.callback_log(mensagem, nivel)
        else:
            print("[{}] {}".format(nivel.upper(), mensagem))

    def _tempo_aleatorio(self, min_sec: float = 0.5, max_sec: float = 1.5) -> float:
        """Gera tempo aleatório para simular comportamento humano."""
        return random.uniform(min_sec, max_sec)

    def _buscar_transacao(self, codigo_transacao: str) -> bool:
        """
        Busca e acessa uma transação no eSIAPE usando BuscaTransacao.

        Args:
            codigo_transacao: Código da transação (ex: CDCOPSBENE)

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
            self.log("Erro ao buscar transação: {}".format(e), "error")
            return False

    def _preencher_matricula(self) -> bool:
        """Preenche campo de matrícula e aciona consulta."""
        try:
            time.sleep(3)
            self.log("Localizando campo de matrícula...")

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

            self.log("Preenchendo matrícula: {}".format(self.matricula))
            campo_matricula.click()
            campo_matricula.clear()
            campo_matricula.send_keys(self.matricula)
            campo_matricula.send_keys(Keys.ENTER)

            time.sleep(self._tempo_aleatorio())

            self.log("✅ Matrícula preenchida!", "success")
            return True

        except ElementoNaoEncontradoException as e:
            self.log("Erro: {}".format(e), "error")
            return False
        except Exception as e:
            self.log("Erro ao preencher matrícula: {}".format(e), "error")
            return False

    def _extrair_campo_input(
        self,
        seletor: str,
        nome_campo: str
    ) -> str:
        """
        Extrai valor de um campo INPUT usando data-testtoolid.
        
        IMPORTANTE: Este método assume que o driver JÁ ESTÁ dentro do iframe correto!
        """
        try:
            elemento = WebDriverWait(self.driver, 10).until(
                EC.presence_of_element_located(
                    (By.CSS_SELECTOR, 'input[data-testtoolid="{}"]'.format(seletor))
                )
            )

            # Para inputs, usar .get_attribute('value')
            valor = elemento.get_attribute('value') or ""
            valor = valor.strip()
            
            self.log("{} extraído: {}".format(nome_campo, valor))
            return valor

        except TimeoutException:
            self.log("Campo INPUT {} não encontrado".format(nome_campo), "warning")
            return ""
        except Exception as e:
            self.log("Erro ao extrair {}: {}".format(nome_campo, e), "error")
            return ""

    def _extrair_todos_campos(self) -> DadosPensionista:
        """
        Extrai todos os campos de dados pessoais do pensionista.

        ESTRATÉGIA PARA CDCOPSBENE (Pensionista):
        1. Localiza o grid usando LocalizadorElementoIframe
        2. Posiciona driver dentro do iframe correto
        3. Extrai campos usando XPath baseado em texto do grid
        """
        self.log("Iniciando extração de dados pessoais do pensionista...")

        dados = DadosPensionista(matricula=self.matricula)

        try:
            # PASSO CRÍTICO: Localizar grid usando LocalizadorElementoIframe
            self.log("Localizando grid de dados no iframe...")

            # Tentar localizar qualquer elemento do grid para posicionar no iframe
            localizador = LocalizadorElementoIframe(
                self.driver,
                self.SELETORES['nome'],  # Qualquer seletor para entrar no iframe
                timeout=10,
                callback_log=self.callback_log
            )

            iframe, elemento = localizador.localizar_elemento()
            self.log("✅ Driver posicionado no iframe: {}".format(iframe))

        except ElementoNaoEncontradoException as e:
            self.log("❌ Erro ao localizar grid: {}".format(e), "error")
            self.log("Tentando buscar dados diretamente por XPath...", "warning")
            # Continua tentando extrair via XPath mesmo sem LocalizadorElementoIframe

        # AGORA o driver ESTÁ dentro do iframe (ou no contexto raiz se falhou)
        self.log("Extraindo campos usando INPUT fields...")

        # Nome do beneficiário
        dados.nome = self._extrair_campo_input(
            self.SELETORES['nome'],
            "Nome"
        )

        # Data de nascimento
        dados.data_nascimento = self._extrair_campo_input(
            self.SELETORES['data_nascimento'],
            "Data de Nascimento"
        )

        # CPF
        cpf_bruto = self._extrair_campo_input(self.SELETORES['cpf'], "CPF")
        dados.cpf = re.sub(r'[^\d]', '', cpf_bruto)

        # Email
        dados.email = self._extrair_campo_input(
            self.SELETORES['email'],
            "E-mail"
        )

        # Logradouro
        dados.logradouro = self._extrair_campo_input(
            self.SELETORES['logradouro'],
            "Logradouro"
        )

        # Número
        dados.numero = self._extrair_campo_input(
            self.SELETORES['numero'],
            "Número"
        )

        # Complemento
        dados.complemento = self._extrair_campo_input(
            self.SELETORES['complemento'],
            "Complemento"
        )

        # Bairro
        dados.bairro = self._extrair_campo_input(
            self.SELETORES['bairro'],
            "Bairro"
        )

        # Município
        dados.municipio = self._extrair_campo_input(
            self.SELETORES['municipio'],
            "Município"
        )

        # UF
        dados.uf = self._extrair_campo_input(
            self.SELETORES['uf'],
            "UF"
        )

        # CEP
        dados.cep = self._extrair_campo_input(
            self.SELETORES['cep'],
            "CEP"
        )

        # Voltar ao contexto raiz
        self.driver.switch_to.default_content()

        # Log de campos vazios (alerta sobre erros de cadastro)
        campos_vazios = []
        for campo, valor in dados.to_dict().items():
            if campo != 'matricula' and not valor:
                campos_vazios.append(campo)
        
        if campos_vazios:
            self.log("⚠️ Campos vazios detectados (erro de cadastro): {}".format(
                ', '.join(campos_vazios)), "warning")
        
        self.log("✅ Extração de dados concluída!", "success")
        return dados

    def _clicar_botao_imprimir(self) -> bool:
        """Clica no botão de imprimir usando LocalizadorElementoIframe."""
        self.log("Clicando no botão de imprimir...")
        
        try:
            self.driver.switch_to.default_content()
            
            # Usar iframe WA2 (padrao para pensionistas)
            WebDriverWait(self.driver, 20).until(
                EC.frame_to_be_available_and_switch_to_it((By.NAME, 'WA2'))
            )
            
            # Clicar no botao usando CSS selector
            WebDriverWait(self.driver, 60).until(
                EC.element_to_be_clickable((By.CSS_SELECTOR, '[data-testtoolid="onPrintPDF"]'))
            ).click()
            
            self.log("✅ Botão de imprimir clicado!")
            time.sleep(1)
            
            self.driver.switch_to.default_content()
            return True
            
        except Exception as e:
            self.log("❌ Erro ao clicar botão de imprimir: {}".format(str(e)), "error")
            self.driver.switch_to.default_content()
            return False

    def _imprimir_relatorio(self) -> Optional[str]:
        """
        Gera PDF usando ImpressaoPdfPensionista (classe que funciona).
        
        Returns:
            str: Caminho do PDF gerado ou None se falhar
        """
        self.log("Iniciando geracao de PDF...")
        
        try:
            impressora = ImpressaoPdfPensionista(
                driver=self.driver,
                matricula=self.matricula,
                numero_processo=self.numero_processo,
                callback_log=self.callback_log
            )
            
            caminho_pdf = impressora.gerar_pdf()
            
            if caminho_pdf:
                self.log("✅ PDF gerado com sucesso: {}".format(caminho_pdf), "success")
                return caminho_pdf
            else:
                self.log("❌ Falha ao gerar PDF", "error")
                return None
                
        except Exception as e:
            self.log("❌ Erro ao gerar PDF: {}".format(str(e)), "error")
            return None

    def _finalizar_processo(self) -> bool:
        """Finaliza processo clicando em certificado e pular."""
        try:
            self.log("Finalizando processo...")

            # CRÍTICO: Garantir que estamos na janela e contexto corretos
            # Verificar se há múltiplas janelas abertas
            handles_atuais = self.driver.window_handles
            self.log("Janelas abertas: {}".format(len(handles_atuais)), "debug")
            
            if len(handles_atuais) > 2:
                # Se há mais de 2 janelas (SEI + eSIAPE + popup), fechar apenas popups de PDF
                self.log("⚠️ Múltiplas janelas abertas! Identificando popups de PDF para fechar...", "warning")
                
                janelas_para_manter = []
                janelas_para_fechar = []
                
                for handle in handles_atuais:
                    try:
                        self.driver.switch_to.window(handle)
                        url_atual = self.driver.current_url
                        
                        # Identificar popups de PDF pela URL
                        if 'popupdbquerypdfoutput' in url_atual.lower() or \
                           'startdynamiccontent.pdf' in url_atual.lower() or \
                           '.pdf' in url_atual.lower():
                            janelas_para_fechar.append(handle)
                            self.log("🔍 Popup PDF identificado: {}...".format(handle[:20]), "debug")
                        else:
                            janelas_para_manter.append(handle)
                            self.log("✅ Janela mantida: {}... (URL: {}...)".format(
                                handle[:20], url_atual[:50]), "debug")
                    except:
                        # Se der erro ao acessar a janela, manter por segurança
                        janelas_para_manter.append(handle)
                
                # Fechar APENAS os popups de PDF identificados
                for handle in janelas_para_fechar:
                    try:
                        self.driver.switch_to.window(handle)
                        self.driver.close()
                        self.log("✅ Popup PDF fechado: {}...".format(handle[:20]), "debug")
                    except Exception as e:
                        self.log("⚠️ Erro ao fechar popup: {}".format(e), "warning")
                
                # Voltar para a primeira janela mantida (provavelmente eSIAPE)
                if janelas_para_manter:
                    # Tentar encontrar a janela do eSIAPE
                    janela_esiape = None
                    for handle in janelas_para_manter:
                        try:
                            self.driver.switch_to.window(handle)
                            url = self.driver.current_url
                            if 'esiape' in url.lower() or 'modsiape' in url.lower():
                                janela_esiape = handle
                                break
                        except:
                            pass
                    
                    if janela_esiape:
                        self.driver.switch_to.window(janela_esiape)
                        self.log("✅ Retornado para janela eSIAPE")
                    else:
                        # Fallback: usar a última janela mantida
                        self.driver.switch_to.window(janelas_para_manter[-1])
                        self.log("✅ Retornado para última janela disponível")
                    
                    time.sleep(1)
            
            # Voltar ao contexto raiz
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

            # Aguardar retorno à tela inicial do eSIAPE
            time.sleep(2)
            self.driver.switch_to.default_content()
            
            self.log("✅ Processo finalizado - eSIAPE pronto para próxima interação", "success")
            return True

        except ElementoNaoEncontradoException as e:
            self.log("Erro ao finalizar processo: {}".format(e), "error")
            return False
        except Exception as e:
            self.log("Erro ao finalizar processo: {}".format(e), "error")
            return False

    def extrair_dados_pessoais(self) -> Optional[DadosPensionista]:
        """
        Executa fluxo completo de extração de dados pessoais de pensionista.

        Returns:
            DadosPensionista: Objeto com dados extraídos ou None se falhar
        """
        try:
            self.log("=" * 60)
            self.log("INICIANDO EXTRAÇÃO - Matrícula: {}".format(self.matricula))
            self.log("=" * 60)

            # Passo 1: Buscar transação CDCOPSBENE
            self.log("Passo 1/6: Buscando transação CDCOPSBENE...")
            if not self._buscar_transacao("CDCOPSBENE"):
                self.log("❌ Falha ao buscar transação", "error")
                return None

            # Passo 2: Preencher matrícula
            self.log("Passo 2/6: Preenchendo matrícula...")
            if not self._preencher_matricula():
                self.log("❌ Falha ao preencher matrícula", "error")
                return None

            # Voltar ao contexto raiz antes de extrair dados
            self.driver.switch_to.default_content()

            # Passo 3: Extrair dados
            self.log("Passo 3/6: Extraindo dados pessoais...")
            dados = self._extrair_todos_campos()

            # Verificar se conseguiu extrair dados mínimos
            if not dados.nome:
                self.log("❌ Falha ao extrair dados (Nome não encontrado)", "error")
                return None

            # Passo 4: Clicar no botão de imprimir (abre popup com PDF)
            self.log("Passo 4/6: Clicando em imprimir...")
            if not self._clicar_botao_imprimir():
                self.log("❌ Falha ao clicar botão de imprimir", "error")
                return None
                
            # Passo 5: Gerar PDF usando ImpressaoPdfPensionista
            self.log("Passo 5/6: Gerando e salvando PDF...")
            caminho_pdf = self._imprimir_relatorio()
            if caminho_pdf:
                self.caminho_pdf_gerado = caminho_pdf
            else:
                self.log("⚠️ PDF não foi gerado", "warning")

            # Passo 6: Finalizar processo
            self.log("Passo 6/6: Finalizando processo...")
            self._finalizar_processo()

            # Exibir resumo
            self.log("\n" + dados.resumo())
            self.log("=" * 60)
            self.log("✅ EXTRAÇÃO CONCLUÍDA COM SUCESSO!")
            self.log("=" * 60)

            return dados

        except Exception as e:
            self.log("❌ Erro durante extração: {}".format(e), "error")
            import traceback
            self.log(traceback.format_exc(), "debug")
            return None

    def obter_caminho_pdf_gerado(self) -> Optional[str]:
        """
        Retorna caminho do PDF gerado.

        Returns:
            str: Caminho completo do PDF ou None se não gerado
        """
        return self.caminho_pdf_gerado
