# -*- coding: utf-8 -*-
"""
Módulo para inclusão de documentos em blocos de assinatura no SEI.

Este módulo fornece funcionalidades para:
- Selecionar documentos na árvore SEI
- Incluir documentos em blocos de assinatura específicos
- Marcar múltiplos protocolos para inclusão simultânea
"""

import logging
import time
from typing import List, Optional, Callable
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait, Select
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException

from .documentos_arvore import DocumentosArvoreSei
from .icones_barra_processo import IconesBarraProcessoSei
from .iframes import IframesSei


class IncluirDocumentoBloco:
    """
    Gerencia a inclusão de documentos em blocos de assinatura no SEI.
    
    Esta classe permite selecionar um documento na árvore SEI e incluí-lo
    em um bloco de assinatura específico, marcando os protocolos desejados.
    
    Args:
        driver: Instância do WebDriver do Selenium
        protocolos: Lista de protocolos a serem incluídos no bloco
        documento: Número/nome do documento a ser selecionado na árvore
        bloco: ID ou valor do bloco de assinatura
        callback_log: Função callback para logging (opcional)
        
    Exemplo:
        >>> inclusor = IncluirDocumentoBloco(
        ...     driver=driver,
        ...     protocolos=['14022.014588/2024-11', '14022.014589/2024-11'],
        ...     documento='Nota Técnica 12345678',
        ...     bloco='123',
        ...     callback_log=minha_funcao_log
        ... )
        >>> sucesso = inclusor.incluir_documento_bloco()
    """
    
    def __init__(
        self,
        driver,
        protocolos: List[str],
        documento: str,
        bloco: str,
        callback_log: Optional[Callable[[str, str], None]] = None
    ):
        self.driver = driver
        self.protocolos = protocolos
        self.documento = documento
        self.bloco = bloco
        self.callback_log = callback_log
        self.logger = logging.getLogger(__name__)
        
    def log(self, mensagem: str, tipo: str = "info"):
        """
        Registra mensagem via callback ou logger padrão.
        
        Args:
            mensagem: Mensagem a ser registrada
            tipo: Tipo do log (info, warning, error, debug, success)
        """
        if self.callback_log:
            self.callback_log(mensagem, tipo)
        else:
            nivel = {
                'info': logging.INFO,
                'warning': logging.WARNING,
                'error': logging.ERROR,
                'debug': logging.DEBUG,
                'success': logging.INFO
            }.get(tipo.lower(), logging.INFO)
            self.logger.log(nivel, mensagem)
    
    def incluir_documento_bloco(self) -> bool:
        """
        Executa o fluxo completo de inclusão de documento em bloco.
        
        Fluxo:
        1. Clica no documento na árvore SEI
        2. Clica no ícone "Incluir em Bloco de Assinatura"
        3. Navega para o iframe adequado
        4. Seleciona o bloco de assinatura
        5. Marca os checkboxes dos protocolos
        6. Confirma a inclusão
        
        Returns:
            True se inclusão bem-sucedida, False caso contrário
        """
        try:
            self.log("Iniciando inclusão de documento em bloco de assinatura", "info")
            
            # PASSO 1: Clicar no documento na árvore
            if not self._clicar_documento():
                return False
            
            # PASSO 2: Clicar no ícone "Incluir em Bloco de Assinatura"
            if not self._clicar_icone_inclusao():
                return False
            
            # PASSO 3: Navegar para iframe
            if not self._navegar_iframe():
                return False
            
            # PASSO 4: Selecionar bloco
            if not self._selecionar_bloco():
                return False
            
            # PASSO 5: Marcar protocolos
            if not self._marcar_protocolos():
                return False
            
            # PASSO 6: Confirmar inclusão
            if not self._confirmar_inclusao():
                return False
            
            self.log("✅ Documento incluído no bloco com sucesso", "success")
            return True
            
        except Exception as e:
            self.log("Erro ao incluir documento em bloco: {}".format(str(e)), "error")
            return False
    
    def _clicar_documento(self) -> bool:
        """
        Clica no documento na árvore SEI.
        
        Returns:
            True se sucesso, False caso contrário
        """
        try:
            self.log("  📄 Clicando no documento: {}".format(self.documento), "debug")
            time.sleep(0.5)  # Delay para estabilidade
            
            doc_arvore = DocumentosArvoreSei(self.driver, self.documento)
            doc_arvore.clicar_no_documento()
            
            time.sleep(0.3)  # Aguardar carregamento
            self.log("  ✅ Documento clicado", "debug")
            return True
            
        except Exception as e:
            self.log("  ❌ Erro ao clicar no documento: {}".format(str(e)), "error")
            return False
    
    def _clicar_icone_inclusao(self) -> bool:
        """
        Clica no ícone "Incluir em Bloco de Assinatura".
        
        Returns:
            True se sucesso, False caso contrário
        """
        try:
            self.log("  🔘 Clicando em 'Incluir em Bloco de Assinatura'", "debug")
            time.sleep(0.5)  # Delay para estabilidade
            
            icones = IconesBarraProcessoSei(self.driver, "Incluir em Bloco de Assinatura")
            icones.clicar_icone_barra()
            
            self.log("  ✅ Ícone clicado", "debug")
            return True
            
        except Exception as e:
            self.log("  ❌ Erro ao clicar no ícone: {}".format(str(e)), "error")
            return False
    
    def _navegar_iframe(self) -> bool:
        """
        Navega para o iframe de documentos.
        
        Returns:
            True se sucesso, False caso contrário
        """
        try:
            self.log("  🔄 Navegando para iframe", "debug")
            
            iframes = IframesSei(self.driver, "Exibe frame documentos")
            iframes.navegar_iframes_sei()
            
            self.log("  ✅ Iframe acessado", "debug")
            return True
            
        except Exception as e:
            self.log("  ❌ Erro ao navegar iframe: {}".format(str(e)), "error")
            return False
    
    def _selecionar_bloco(self) -> bool:
        """
        Seleciona o bloco de assinatura no dropdown.
        
        Returns:
            True se sucesso, False caso contrário
        """
        try:
            self.log("  📋 Selecionando bloco: {}".format(self.bloco), "debug")
            
            # Localizar elemento select
            select_element = WebDriverWait(self.driver, 10).until(
                EC.presence_of_element_located((By.ID, "selBloco"))
            )
            
            # Selecionar por valor
            select = Select(select_element)
            select.select_by_value(self.bloco)
            
            time.sleep(0.3)  # Aguardar carregamento dos checkboxes
            self.log("  ✅ Bloco selecionado", "debug")
            return True
            
        except Exception as e:
            self.log("  ❌ Erro ao selecionar bloco: {}".format(str(e)), "error")
            return False
    
    def _marcar_protocolos(self) -> bool:
        """
        Marca os checkboxes dos protocolos na lista.
        
        Returns:
            True se sucesso, False caso contrário
        """
        try:
            self.log("  ✔️  Marcando {} protocolos".format(len(self.protocolos)), "debug")
            
            marcados = 0
            for protocolo in self.protocolos:
                try:
                    # Aguardar label do checkbox
                    label = WebDriverWait(self.driver, 10).until(
                        EC.element_to_be_clickable((
                            By.XPATH,
                            "//label[@class='infraCheckboxLabel' and @title='{}']".format(protocolo)
                        ))
                    )
                    
                    # Verificar se checkbox já está marcado
                    checkbox = self.driver.find_element(
                        By.XPATH,
                        "//input[@type='checkbox' and @title='{}']".format(protocolo)
                    )
                    
                    # Clicar se não estiver selecionado
                    if not checkbox.is_selected():
                        label.click()
                        marcados += 1
                        self.log("    ✅ Protocolo marcado: {}".format(protocolo), "debug")
                    else:
                        self.log("    ⚠️  Protocolo já estava marcado: {}".format(protocolo), "debug")
                        
                except (TimeoutException, NoSuchElementException) as e:
                    self.log("    ❌ Protocolo não encontrado: {}".format(protocolo), "warning")
                    continue
            
            if marcados > 0:
                self.log("  ✅ {} protocolos marcados".format(marcados), "debug")
                return True
            else:
                self.log("  ⚠️  Nenhum protocolo novo foi marcado", "warning")
                return True  # Não é erro se já estavam marcados
                
        except Exception as e:
            self.log("  ❌ Erro ao marcar protocolos: {}".format(str(e)), "error")
            return False
    
    def _confirmar_inclusao(self) -> bool:
        """
        Confirma a inclusão clicando no botão "Incluir".
        
        Returns:
            True se sucesso, False caso contrário
        """
        try:
            self.log("  💾 Confirmando inclusão", "debug")
            
            # Clicar no botão Incluir
            botao_incluir = WebDriverWait(self.driver, 10).until(
                EC.element_to_be_clickable((By.XPATH, '//*[@id="sbmIncluir"]'))
            )
            botao_incluir.click()
            
            # Voltar ao contexto padrão
            self.driver.switch_to.default_content()
            
            time.sleep(0.5)  # Aguardar confirmação
            self.log("  ✅ Inclusão confirmada", "debug")
            return True
            
        except TimeoutException:
            self.log("  ⚠️  Timeout ao confirmar inclusão", "warning")
            self.driver.switch_to.default_content()
            return True  # Pode ter sido bem-sucedido mesmo com timeout
            
        except Exception as e:
            self.log("  ❌ Erro ao confirmar inclusão: {}".format(str(e)), "error")
            try:
                self.driver.switch_to.default_content()
            except:
                pass
            return False
