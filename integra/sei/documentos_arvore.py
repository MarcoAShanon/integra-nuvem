"""
Módulo para manipulação de documentos na árvore do SEI.

Este módulo fornece funcionalidades para:
- Localizar e clicar em documentos na árvore
- Extrair informações de documentos (números SEI, notificações)
- Identificar tipos de documentos (PDF, Interno)
- Contar e listar documentos
"""

import re
import logging
import random
import time
from typing import Optional, List, Dict, Any
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

from .core.enums import TipoDocumento
from .iframes import IframesSei


class DocumentosArvoreSei:
    """
    Classe para manipular documentos na árvore de documentos do SEI.

    Permite localizar, clicar e extrair informações de documentos
    através da navegação na árvore de documentos do processo SEI.

    Args:
        navegador: Instância do WebDriver do Selenium
        texto_parcial: Texto parcial para filtrar documentos
        callback_log: Função de callback para logging (opcional)
    """

    def __init__(self, navegador, texto_parcial: str, callback_log: Optional[callable] = None):
        self.driver = navegador
        self.texto_parcial = texto_parcial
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

    def _tempo_aleatorio(self, min_sec: float = 0.5, max_sec: float = 1.5) -> float:
        """
        Gera um tempo aleatório para simular comportamento humano.

        Args:
            min_sec: Tempo mínimo em segundos
            max_sec: Tempo máximo em segundos

        Returns:
            Tempo aleatório em segundos
        """
        return random.uniform(min_sec, max_sec)

    def _navegar_para_iframe_arvore(self):
        """
        Navega para o iframe da árvore de documentos do SEI.
        """
        try:
            self.driver.switch_to.default_content()
            WebDriverWait(self.driver, 10).until(
                EC.frame_to_be_available_and_switch_to_it((By.NAME, 'ifrArvore'))
            )
        except Exception as e:
            self.log(f"Erro ao navegar para iframe da árvore: {str(e)}", "error")
            raise

    def _obter_elementos_filtrados(self) -> List:
        """
        Obtém elementos da árvore filtrados pelo texto parcial.

        Returns:
            Lista de elementos WebElement filtrados
        """
        self._navegar_para_iframe_arvore()
        elementos = self.driver.find_elements(By.CLASS_NAME, "infraArvoreNo")
        elementos_filtrados = [elem for elem in elementos if self.texto_parcial in elem.text]

        self.log(f"Total de elementos na árvore: {len(elementos)}")
        self.log(f"Elementos filtrados com '{self.texto_parcial}': {len(elementos_filtrados)}")

        return elementos_filtrados

    def clicar_no_documento(self, indice: int = -1) -> bool:
        """
        Clica no documento na árvore.

        Args:
            indice: Índice do elemento a clicar (-1 para o último, 0 para o primeiro)

        Returns:
            True se clicou com sucesso, False caso contrário
        """
        try:
            self.log(f"Iniciando busca pelo documento com o texto parcial: {self.texto_parcial}")

            elementos_filtrados = self._obter_elementos_filtrados()

            if not elementos_filtrados:
                self.log(f"Nenhum documento encontrado com o texto parcial '{self.texto_parcial}'", "warning")
                return False

            if abs(indice) > len(elementos_filtrados):
                self.log(f"Índice {indice} fora do range. Total: {len(elementos_filtrados)}", "error")
                return False

            # Clica no elemento especificado
            elementos_filtrados[indice].click()
            self.log(f"Documento com texto parcial '{self.texto_parcial}' clicado com sucesso", "success")

            # Simula comportamento humano
            time.sleep(self._tempo_aleatorio())

            return True

        except Exception as e:
            self.log(f"Erro ao clicar no documento: {str(e)}", "error")
            return False
        finally:
            self.driver.switch_to.default_content()

    def extrair_numeroSEI_do_ultimo_elemento(self) -> Optional[str]:
        """
        Extrai o número SEI entre parênteses do último elemento encontrado.

        Busca padrões como: (1234567) ou 1234567 no final do texto.

        Returns:
            Número extraído ou None se não encontrado
        """
        try:
            self.log(f"Iniciando extração do número SEI para: {self.texto_parcial}")

            elementos_filtrados = self._obter_elementos_filtrados()

            if not elementos_filtrados:
                self.log(f"Nenhum elemento encontrado", "warning")
                return None

            # Pega o texto do último elemento
            texto_ultimo_elemento = elementos_filtrados[-1].text

            # Usa regex para capturar o número entre parênteses no final
            match = re.search(r'(?:\((\d+)\)|(\d+))$', texto_ultimo_elemento.strip())

            if match:
                numero = match.group(1) if match.group(1) else match.group(2)
                self.log(f"Número SEI extraído: {numero}", "success")
                return numero
            else:
                self.log(f"Nenhum número encontrado no texto: '{texto_ultimo_elemento}'", "warning")
                return None

        except Exception as e:
            self.log(f"Erro ao extrair número SEI: {str(e)}", "error")
            return None
        finally:
            self.driver.switch_to.default_content()

    def extrair_numero_notificacao_do_ultimo_elemento(self) -> Optional[str]:
        """
        Extrai o número que vem após "(numerada)" no último elemento.

        Busca padrão: (numerada) 12345

        Returns:
            Número da notificação ou None se não encontrado
        """
        try:
            self.log(f"Iniciando extração do número de notificação para: {self.texto_parcial}")

            elementos_filtrados = self._obter_elementos_filtrados()

            if not elementos_filtrados:
                self.log(f"Nenhum elemento encontrado", "warning")
                return None

            # Pega o texto do último elemento
            texto_ultimo_elemento = elementos_filtrados[-1].text

            # Usa regex para capturar o número após "(numerada)"
            match = re.search(r'\(numerada\)\s*(\d+)', texto_ultimo_elemento)

            if match:
                numero = match.group(1)
                self.log(f"Número de notificação extraído: {numero}", "success")
                return numero
            else:
                self.log(f"Nenhum número após '(numerada)' encontrado", "warning")
                return None

        except Exception as e:
            self.log(f"Erro ao extrair número de notificação: {str(e)}", "error")
            return None
        finally:
            self.driver.switch_to.default_content()

    def extrair_qtd_elementos(self) -> int:
        """
        Conta a quantidade de elementos filtrados na árvore.

        Returns:
            Quantidade de elementos encontrados
        """
        try:
            self.log(f"Contando elementos com texto parcial: {self.texto_parcial}")

            # Usa IframesSei para navegação consistente
            IframesSei(self.driver, "Arvore documentos", self.callback_log).navegar_iframes_sei()
            time.sleep(0.5)

            elementos = self.driver.find_elements(By.CLASS_NAME, "infraArvoreNo")
            elementos_filtrados = [elem for elem in elementos if self.texto_parcial in elem.text]

            qtd_elementos = len(elementos_filtrados)
            self.log(f"Quantidade de elementos encontrados: {qtd_elementos}")

            return qtd_elementos

        except Exception as e:
            self.log(f"Erro ao contar elementos: {str(e)}", "error")
            return 0
        finally:
            self.driver.switch_to.default_content()

    def documento_existe(self) -> bool:
        """
        Verifica se existe pelo menos um documento com o texto parcial especificado.

        Returns:
            True se o documento existe, False caso contrário
        """
        try:
            self.log(f"Verificando existência de documento: {self.texto_parcial}")

            elementos_filtrados = self._obter_elementos_filtrados()
            existe = len(elementos_filtrados) > 0

            if existe:
                self.log(f"Documento encontrado. Total: {len(elementos_filtrados)} documento(s)", "success")
            else:
                self.log(f"Nenhum documento encontrado", "warning")

            return existe

        except Exception as e:
            self.log(f"Erro ao verificar existência: {str(e)}", "error")
            return False
        finally:
            self.driver.switch_to.default_content()

    def _obter_icone_por_elemento_id(self, elemento_id: str):
        """
        Obtém o elemento ícone correspondente ao elemento.
        Converte anchorXXXXX ou spanXXXXX para iconXXXXX.

        Args:
            elemento_id: ID do elemento (anchor ou span)

        Returns:
            Elemento WebElement do ícone ou None
        """
        try:
            # Extrai apenas o número do ID
            if elemento_id.startswith('anchor'):
                numero_id = elemento_id.replace('anchor', '')
                icon_id = f'icon{numero_id}'
            elif elemento_id.startswith('span'):
                numero_id = elemento_id.replace('span', '')
                icon_id = f'icon{numero_id}'
            else:
                icon_id = elemento_id.replace('span', 'icon').replace('anchor', 'icon')

            return self.driver.find_element(By.ID, icon_id)

        except Exception as e:
            self.log(f"Erro ao buscar ícone derivado de {elemento_id}: {e}", "warning")
            return None

    def _identificar_tipo_documento_por_icone(self, elemento_icone) -> TipoDocumento:
        """
        Identifica o tipo do documento através do ícone.

        Args:
            elemento_icone: Elemento WebElement do ícone

        Returns:
            TipoDocumento: PDF, INTERNO ou DESCONHECIDO
        """
        try:
            src_icone = elemento_icone.get_attribute('src')

            if src_icone is None:
                self.log("Src do ícone é None", "warning")
                return TipoDocumento.DESCONHECIDO

            if TipoDocumento.PDF.value in src_icone:
                return TipoDocumento.PDF
            elif TipoDocumento.INTERNO.value in src_icone:
                return TipoDocumento.INTERNO
            else:
                self.log(f"Tipo de ícone não reconhecido: {src_icone}", "warning")
                return TipoDocumento.DESCONHECIDO

        except Exception as e:
            self.log(f"Erro ao identificar tipo: {e}", "error")
            return TipoDocumento.DESCONHECIDO

    def _identificar_por_estrutura_alternativa(self, elemento) -> TipoDocumento:
        """
        Método alternativo para identificar tipo quando não há ID no span.
        Busca o ícone por proximidade na estrutura HTML.

        Args:
            elemento: Elemento WebElement para buscar ícone

        Returns:
            TipoDocumento identificado
        """
        try:
            parent = elemento.find_element(By.XPATH, '..')
            icones = parent.find_elements(By.TAG_NAME, 'img')

            for icone in icones:
                src = icone.get_attribute('src')
                if src and ('documento_pdf.svg' in src or 'documento_interno.svg' in src):
                    return self._identificar_tipo_documento_por_icone(icone)

        except Exception as e:
            self.log(f"Erro na identificação alternativa: {e}", "warning")

        return TipoDocumento.DESCONHECIDO

    def obter_tipo_documento(self, indice: int = -1) -> TipoDocumento:
        """
        Identifica se o documento é PDF ou documento interno.

        Args:
            indice: Índice do elemento a ser verificado (-1 para o último)

        Returns:
            TipoDocumento: PDF, INTERNO ou DESCONHECIDO
        """
        try:
            self.log(f"Identificando tipo do documento: {self.texto_parcial}")

            elementos_filtrados = self._obter_elementos_filtrados()

            if not elementos_filtrados:
                self.log(f"Nenhum documento encontrado", "warning")
                return TipoDocumento.DESCONHECIDO

            # Valida índice
            if abs(indice) > len(elementos_filtrados):
                self.log(f"Índice {indice} fora do range. Total: {len(elementos_filtrados)}", "error")
                return TipoDocumento.DESCONHECIDO

            # Seleciona elemento
            elemento_selecionado = elementos_filtrados[indice]
            elemento_id = elemento_selecionado.get_attribute('id')

            if not elemento_id:
                self.log("Elemento sem ID, usando método alternativo", "warning")
                return self._identificar_por_estrutura_alternativa(elemento_selecionado)

            # Busca ícone correspondente
            icone = self._obter_icone_por_elemento_id(elemento_id)
            if not icone:
                self.log(f"Ícone não encontrado para ID: {elemento_id}", "warning")
                return TipoDocumento.DESCONHECIDO

            tipo = self._identificar_tipo_documento_por_icone(icone)

            tipo_str = {
                TipoDocumento.PDF: "PDF",
                TipoDocumento.INTERNO: "Documento Interno",
                TipoDocumento.DESCONHECIDO: "Desconhecido"
            }.get(tipo, "Desconhecido")

            self.log(f"Tipo identificado: {tipo_str}", "success")

            return tipo

        except Exception as e:
            self.log(f"Erro ao identificar tipo: {str(e)}", "error")
            return TipoDocumento.DESCONHECIDO
        finally:
            self.driver.switch_to.default_content()

    def eh_pdf(self, indice: int = -1) -> bool:
        """
        Verifica se o documento é um PDF.

        Args:
            indice: Índice do elemento (-1 para o último)

        Returns:
            True se for PDF, False caso contrário
        """
        return self.obter_tipo_documento(indice) == TipoDocumento.PDF

    def eh_documento_interno(self, indice: int = -1) -> bool:
        """
        Verifica se o documento é interno.

        Args:
            indice: Índice do elemento (-1 para o último)

        Returns:
            True se for documento interno, False caso contrário
        """
        return self.obter_tipo_documento(indice) == TipoDocumento.INTERNO

    def listar_tipos_documentos(self) -> List[Dict[str, Any]]:
        """
        Lista todos os documentos encontrados e seus tipos.

        Returns:
            Lista de dicionários com informações dos documentos
        """
        try:
            self.log(f"Listando documentos: {self.texto_parcial}")

            elementos_filtrados = self._obter_elementos_filtrados()
            documentos_info = []

            for i, elemento in enumerate(elementos_filtrados):
                tipo = self.obter_tipo_documento(i)
                tipo_str = {
                    TipoDocumento.PDF: "PDF",
                    TipoDocumento.INTERNO: "Documento Interno",
                    TipoDocumento.DESCONHECIDO: "Desconhecido"
                }.get(tipo, "Desconhecido")

                info = {
                    'indice': i,
                    'texto': elemento.text,
                    'tipo': tipo,
                    'tipo_string': tipo_str,
                    'id': elemento.get_attribute('id')
                }
                documentos_info.append(info)

                self.log(f"Documento {i}: {tipo_str} - {elemento.text}")

            return documentos_info

        except Exception as e:
            self.log(f"Erro ao listar documentos: {str(e)}", "error")
            return []
        finally:
            self.driver.switch_to.default_content()

    def contar_documentos_por_tipo(self) -> Dict[str, int]:
        """
        Conta quantos documentos de cada tipo existem.

        Returns:
            Dicionário com a contagem por tipo
        """
        documentos = self.listar_tipos_documentos()

        contagem = {
            'pdf': sum(1 for doc in documentos if doc['tipo'] == TipoDocumento.PDF),
            'interno': sum(1 for doc in documentos if doc['tipo'] == TipoDocumento.INTERNO),
            'desconhecido': sum(1 for doc in documentos if doc['tipo'] == TipoDocumento.DESCONHECIDO),
            'total': len(documentos)
        }

        self.log(
            f"Contagem - PDF: {contagem['pdf']}, "
            f"Interno: {contagem['interno']}, "
            f"Desconhecido: {contagem['desconhecido']}, "
            f"Total: {contagem['total']}"
        )

        return contagem

    def debug_identificacao_detalhada(self, indice: int = -1):
        """
        Realiza debug detalhado do processo de identificação.
        Útil para troubleshooting quando a identificação falha.

        Args:
            indice: Índice do elemento a debugar (-1 para o último)
        """
        try:
            self.log("=== DEBUG DETALHADO ===")

            elementos_filtrados = self._obter_elementos_filtrados()

            if not elementos_filtrados:
                self.log("Nenhum elemento encontrado", "error")
                return

            elemento = elementos_filtrados[indice]
            elemento_id = elemento.get_attribute('id')

            self.log(f"Texto: {elemento.text}")
            self.log(f"ID: {elemento_id}")

            if elemento_id:
                if elemento_id.startswith('anchor'):
                    icon_id = f"icon{elemento_id.replace('anchor', '')}"
                elif elemento_id.startswith('span'):
                    icon_id = f"icon{elemento_id.replace('span', '')}"
                else:
                    icon_id = elemento_id.replace('span', 'icon').replace('anchor', 'icon')

                self.log(f"ID do ícone esperado: {icon_id}")

                try:
                    icone = self.driver.find_element(By.ID, icon_id)
                    self.log("Ícone encontrado!", "success")

                    src_icone = icone.get_attribute('src')
                    self.log(f"Src: {src_icone}")

                    if src_icone:
                        self.log(f"PDF? {'documento_pdf.svg' in src_icone}")
                        self.log(f"Interno? {'documento_interno.svg' in src_icone}")

                        tipo = self._identificar_tipo_documento_por_icone(icone)
                        self.log(f"Tipo identificado: {tipo}")
                    else:
                        self.log("Src é None", "warning")

                except Exception as e:
                    self.log(f"Erro ao buscar ícone: {e}", "error")
            else:
                self.log("Elemento sem ID", "warning")

            self.log("=== FIM DEBUG ===")

        except Exception as e:
            self.log(f"Erro no debug: {e}", "error")
        finally:
            self.driver.switch_to.default_content()