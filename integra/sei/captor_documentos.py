# -*- coding: utf-8 -*-
"""
Módulo para capturar e consultar documentos na árvore do SEI.
Permite buscar, contar e listar documentos baseado em textos parciais.

Versão: 2.2
Mudanças v2.2:
- CORREÇÃO CRÍTICA: Cache de texto original para evitar acessar elementos fora do iframe
- Métodos não tentam mais acessar WebDriver elements após sair do iframe
- Extração de protocolos melhorada com múltiplas estratégias (parênteses, e-mail, número solto)

Mudanças v2.0:
- obter_protocolo_por_nome agora aceita Union[str, List[str]]
- obter_todos_protocolos_por_nome agora aceita Union[str, List[str]]
- Busca por múltiplos nomes retorna primeiro/todos que correspondam a QUALQUER nome
"""

import logging
import re
from typing import List, Dict, Optional, Union

from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC


class CaptorDocumentos:
    """
    Classe para capturar e consultar documentos do SEI.

    Captura todos os documentos da árvore e mantém um cache
    para consultas rápidas por texto parcial.

    Funcionalidades:
    - Capturar todos os documentos
    - Verificar se documento existe
    - Contar documentos com texto específico
    - Listar documentos encontrados
    - Verificar múltiplos textos simultaneamente
    - Buscar protocolos por nome único ou múltiplos nomes

    Attributes:
        driver: Instância do Selenium WebDriver
        callback_log: Função opcional para enviar logs para interface
        documentos_capturados: Lista de elementos WebDriver capturados
        documentos_texto: Cache dos textos em lowercase para busca rápida
        documentos_texto_original: Cache dos textos originais para extração de protocolos
    """

    def __init__(self, navegador, callback_log: Optional[callable] = None):
        """
        Inicializa a classe CaptorDocumentos.

        Args:
            navegador: Instância do Selenium WebDriver
            callback_log: Função opcional para callback de logs
        """
        self.driver = navegador
        self.callback_log = callback_log
        self.logger = logging.getLogger(__name__)
        self.documentos_capturados = []
        self.documentos_texto = {}  # Cache dos textos em lowercase para busca
        self.documentos_texto_original = {}  # Cache dos textos originais para extração

    def log(self, mensagem: str, tipo: str = "info"):
        """
        Envia log via callback ou logging padrão.

        Args:
            mensagem: Mensagem a ser logada
            tipo: Tipo do log (info, success, warning, error)
        """
        if self.callback_log:
            self.callback_log(mensagem, tipo)

        if tipo == "error":
            self.logger.error(mensagem)
        elif tipo == "warning":
            self.logger.warning(mensagem)
        elif tipo == "success":
            self.logger.info(mensagem)
        else:
            self.logger.info(mensagem)

    def capturar_documentos(self) -> List:
        """
        Captura todos os documentos do iframe ifrArvore.

        Realiza as seguintes ações:
        1. Navega para o iframe da árvore
        2. Localiza todos os elementos de documento
        3. Cria cache dos textos para buscas rápidas

        Returns:
            List: Lista de elementos WebDriver capturados
        """
        self.log("Capturando documentos da árvore...", "info")

        try:
            # Volta para o contexto principal
            self.driver.switch_to.default_content()

            # Aguarda o iframe estar presente
            iframe = WebDriverWait(self.driver, 10).until(
                EC.presence_of_element_located((By.ID, "ifrArvore"))
            )

            # Entra no iframe
            self.driver.switch_to.frame(iframe)

            # Aguarda os elementos estarem presentes
            WebDriverWait(self.driver, 10).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, "a.infraArvoreNo"))
            )

            # Captura todos os elementos de documento
            elementos = self.driver.find_elements(By.CSS_SELECTOR, "a.infraArvoreNo")

            # Armazena os elementos e cria cache dos textos
            self.documentos_capturados = elementos
            self.documentos_texto = {}

            for i, elemento in enumerate(elementos):
                try:
                    span = elemento.find_element(By.TAG_NAME, 'span')
                    texto_original = span.text.strip()
                    self.documentos_texto_original[i] = texto_original
                    self.documentos_texto[i] = texto_original.lower()
                except:
                    self.documentos_texto_original[i] = ""
                    self.documentos_texto[i] = ""

            total = len(elementos)
            self.log("Capturados {} documentos da árvore".format(total), "success")
            return elementos

        except Exception as e:
            self.log("Erro ao capturar documentos: {}".format(str(e)), "error")
            return []

        finally:
            # Volta para o contexto principal
            try:
                self.driver.switch_to.default_content()
            except:
                pass

    def documento_existe(self, texto_parcial: str) -> bool:
        """
        Verifica se existe algum documento que contém o texto parcial.

        A busca é case-insensitive.

        Args:
            texto_parcial: Texto para buscar (ex: "Nota Técnica")

        Returns:
            bool: True se encontrou algum documento, False caso contrário
        """
        if not self.documentos_capturados:
            self.log(
                "Nenhum documento foi capturado ainda. Execute capturar_documentos() primeiro.",
                "warning"
            )
            return False

        texto_busca = texto_parcial.lower()

        for texto_documento in self.documentos_texto.values():
            if texto_busca in texto_documento:
                return True

        return False

    def contar_documentos_com_texto(self, texto_parcial: str) -> int:
        """
        Conta quantos documentos contêm o texto parcial.

        Args:
            texto_parcial: Texto para buscar

        Returns:
            int: Quantidade de documentos encontrados
        """
        if not self.documentos_capturados:
            return 0

        texto_busca = texto_parcial.lower()
        contador = 0

        for texto_documento in self.documentos_texto.values():
            if texto_busca in texto_documento:
                contador += 1

        return contador

    def listar_documentos_com_texto(self, texto_parcial: str) -> List[str]:
        """
        Lista todos os documentos que contêm o texto parcial.

        Args:
            texto_parcial: Texto para buscar

        Returns:
            List[str]: Lista com os textos completos dos documentos encontrados
        """
        if not self.documentos_capturados:
            return []

        texto_busca = texto_parcial.lower()
        documentos_encontrados = []

        for i, texto_documento in self.documentos_texto.items():
            if texto_busca in texto_documento:
                # Pegar texto original do cache
                texto_original = self.documentos_texto_original.get(i, "")
                if texto_original:
                    documentos_encontrados.append(texto_original)

        return documentos_encontrados

    def get_total_documentos(self) -> int:
        """
        Retorna o total de documentos capturados.

        Returns:
            int: Quantidade total de documentos
        """
        return len(self.documentos_capturados)

    def gerar_relatorio_busca(self, textos_busca: List[str]) -> Dict[str, bool]:
        """
        Gera um relatório de múltiplas buscas de uma vez.

        Útil para verificar vários documentos simultaneamente.

        Args:
            textos_busca: Lista de textos para buscar

        Returns:
            Dict[str, bool]: Dicionário com resultado de cada busca
        """
        relatorio = {}

        for texto in textos_busca:
            relatorio[texto] = self.documento_existe(texto)

        return relatorio

    def verificar_multiplos_textos(self, textos_parciais: List[str]) -> Dict[str, bool]:
        """
        Verifica múltiplos textos parciais de uma vez.

        Alias para gerar_relatorio_busca().

        Args:
            textos_parciais: Lista de textos para buscar

        Returns:
            Dict[str, bool]: Dicionário com True/False para cada texto
        """
        return self.gerar_relatorio_busca(textos_parciais)

    def algum_texto_existe(self, textos_parciais: List[str]) -> bool:
        """
        Verifica se ALGUM dos textos da lista existe (OR lógico).

        Args:
            textos_parciais: Lista de textos para buscar

        Returns:
            bool: True se encontrou pelo menos um, False se não encontrou nenhum
        """
        for texto in textos_parciais:
            if self.documento_existe(texto):
                return True
        return False

    def todos_textos_existem(self, textos_parciais: List[str]) -> bool:
        """
        Verifica se TODOS os textos da lista existem (AND lógico).

        Args:
            textos_parciais: Lista de textos para buscar

        Returns:
            bool: True se encontrou todos, False se faltou algum
        """
        for texto in textos_parciais:
            if not self.documento_existe(texto):
                return False
        return True

    def limpar_cache(self):
        """
        Limpa o cache de documentos capturados.

        Útil quando precisar recapturar documentos após mudanças na árvore.
        """
        self.documentos_capturados = []
        self.documentos_texto = {}
        self.documentos_texto_original = {}
        self.log("Cache de documentos limpo", "info")

    @staticmethod
    def extrair_protocolo(texto_documento: str) -> Optional[str]:
        """
        Extrai o número do protocolo do texto do documento.

        Tenta múltiplas estratégias em ordem de prioridade:
        1. Número entre parênteses: "(55037618)"
        2. Número após "e-mail": "e-mail 47878790"
        3. Sequência de 7-8 dígitos no final do texto

        Args:
            texto_documento: Texto completo do documento

        Returns:
            Optional[str]: Número do protocolo ou None se não encontrado

        Examples:
            >>> CaptorDocumentos.extrair_protocolo("Anexo (55037618)")
            '55037618'
            >>> CaptorDocumentos.extrair_protocolo("e-mail 47878790")
            '47878790'
            >>> CaptorDocumentos.extrair_protocolo("e-mail documentos solicitados (48083353)")
            '48083353'
        """
        # Estratégia 0: Despacho seguido de número (para documentos assinados)
        match = re.search(r'Despacho\s+(\d{7,8})', texto_documento)
        if match:
            return match.group(1)
        
        # Estratégia 1: Número entre parênteses (maior prioridade)
        match = re.search(r'\((\d{7,8})\)', texto_documento)
        if match:
            return match.group(1)

        # Estratégia 2: Número após "e-mail" (case insensitive)
        match = re.search(r'e-?mail\s+(\d{7,8})', texto_documento, re.IGNORECASE)
        if match:
            return match.group(1)

        # Estratégia 3: Sequência de 7-8 dígitos (última tentativa)
        match = re.search(r'(\d{7,8})', texto_documento)
        if match:
            return match.group(1)

        return None

    def obter_protocolo_por_nome(
            self,
            nomes: Union[str, List[str]]
    ) -> Optional[str]:
        """
        Busca documento por nome(s) parcial(is) e retorna o primeiro protocolo encontrado.

        Args:
            nomes: String única ou lista de strings para buscar (busca parcial)

        Returns:
            Optional[str]: Número do primeiro protocolo encontrado ou None

        Examples:
            >>> # Busca simples com string
            >>> protocolo = captor.obter_protocolo_por_nome("Beneficiário")
            >>> print(protocolo)  # "55037618"

            >>> # Busca com múltiplas opções (retorna o primeiro encontrado)
            >>> protocolo = captor.obter_protocolo_por_nome(["Memória", "Anexo", "Ficha"])
            >>> print(protocolo)  # Retorna o primeiro que encontrar
        """
        if not self.documentos_capturados:
            self.log(
                "Nenhum documento capturado. Execute capturar_documentos() primeiro.",
                "warning"
            )
            return None

        # Normaliza para lista
        if isinstance(nomes, str):
            nomes_busca = [nomes.lower()]
            nome_original = nomes
        else:
            nomes_busca = [nome.lower() for nome in nomes]
            nome_original = ", ".join(nomes)

        # Busca o primeiro que corresponder a qualquer nome
        for i, texto_documento in self.documentos_texto.items():
            for nome_busca in nomes_busca:
                if nome_busca in texto_documento:
                    try:
                        # Usar texto do cache ao invés de acessar elemento
                        texto_completo = self.documentos_texto_original.get(i, "")
                        if not texto_completo:
                            continue

                        protocolo = self.extrair_protocolo(texto_completo)

                        if protocolo:
                            self.log(
                                "Protocolo '{}' encontrado para '{}'".format(
                                    protocolo, nome_original
                                ),
                                "success"
                            )
                            return protocolo
                    except Exception as e:
                        self.log(
                            "Erro ao extrair protocolo: {}".format(str(e)),
                            "error"
                        )
                        continue

        self.log(
            "Nenhum protocolo encontrado para '{}'".format(nome_original),
            "warning"
        )
        return None

    def obter_todos_protocolos_por_nome(
            self,
            nomes: Union[str, List[str]]
    ) -> List[str]:
        """
        Busca todos os documentos com nome(s) parcial(is) e retorna lista de protocolos.

        Útil quando há múltiplos documentos com nomes similares.
        Se receber lista, retorna protocolos de documentos que contenham QUALQUER um dos nomes.

        Args:
            nomes: String única ou lista de strings para buscar (busca parcial)

        Returns:
            List[str]: Lista de todos os protocolos encontrados

        Examples:
            >>> # Buscar todos os anexos
            >>> protocolos = captor.obter_todos_protocolos_por_nome("Anexo")
            >>> print(protocolos)  # ["55037618", "55037642", "55037650"]

            >>> # Buscar todos que contenham "Anexo", "Ficha" ou "Nota"
            >>> protocolos = captor.obter_todos_protocolos_por_nome(["Anexo", "Ficha", "Nota"])
            >>> print(len(protocolos))  # Total de documentos encontrados
        """
        if not self.documentos_capturados:
            self.log(
                "Nenhum documento capturado. Execute capturar_documentos() primeiro.",
                "warning"
            )
            return []

        # Normaliza para lista
        if isinstance(nomes, str):
            nomes_busca = [nomes.lower()]
            nome_original = nomes
        else:
            nomes_busca = [nome.lower() for nome in nomes]
            nome_original = ", ".join(nomes)

        protocolos = []
        protocolos_encontrados = set()  # Para evitar duplicatas

        # Busca todos que correspondam a qualquer nome
        for i, texto_documento in self.documentos_texto.items():
            for nome_busca in nomes_busca:
                if nome_busca in texto_documento:
                    try:
                        # Usar texto do cache ao invés de acessar elemento
                        texto_completo = self.documentos_texto_original.get(i, "")
                        if not texto_completo:
                            continue

                        protocolo = self.extrair_protocolo(texto_completo)

                        if protocolo and protocolo not in protocolos_encontrados:
                            protocolos.append(protocolo)
                            protocolos_encontrados.add(protocolo)
                    except:
                        continue
                    break  # Já encontrou match, não precisa testar outros nomes

        if protocolos:
            self.log(
                "Encontrados {} protocolos para '{}'".format(
                    len(protocolos), nome_original
                ),
                "success"
            )
        else:
            self.log(
                "Nenhum protocolo encontrado para '{}'".format(nome_original),
                "warning"
            )

        return protocolos

    def listar_documentos_com_protocolos(self) -> Dict[str, str]:
        """
        Lista todos os documentos capturados com seus protocolos.

        Returns:
            Dict[str, str]: Dicionário {nome_documento: protocolo}
        """
        if not self.documentos_capturados:
            self.log(
                "Nenhum documento capturado. Execute capturar_documentos() primeiro.",
                "warning"
            )
            return {}

        documentos_protocolos = {}

        for i, texto_completo in self.documentos_texto_original.items():
            try:
                protocolo = self.extrair_protocolo(texto_completo)

                if protocolo:
                    documentos_protocolos[texto_completo] = protocolo
            except:
                continue

        self.log(
            "Listados {} documentos com protocolos".format(
                len(documentos_protocolos)
            ),
            "info"
        )

        return documentos_protocolos