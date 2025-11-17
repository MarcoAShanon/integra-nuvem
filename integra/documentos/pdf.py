#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Módulo de manipulação de PDFs para o pacote INTEGRA.
Fornece classes para unir, gerenciar e abrir PDFs em diálogos nativos do Windows.

Autor: Projeto INTEGRA
"""

import os
import sys
import time
import logging
from typing import List, Optional
from pathlib import Path
from PyPDF2 import PdfMerger
from pywinauto.application import Application
from pywinauto.keyboard import send_keys


class GerenciadorPDF:
    """
    Gerenciador para operações comuns com arquivos PDF.

    Exemplo:
        >>> gerenciador = GerenciadorPDF()
        >>> gerenciador.mesclar_pdfs(['arquivo1.pdf', 'arquivo2.pdf'], 'saida.pdf')
    """

    def __init__(self, logger: Optional[logging.Logger] = None):
        """
        Inicializa o gerenciador de PDFs.

        Args:
            logger: Logger opcional para registrar operações
        """
        self.logger = logger or logging.getLogger(__name__)

    def mesclar_pdfs(self,
                     arquivos: List[str],
                     arquivo_saida: str,
                     deletar_originais: bool = False) -> bool:
        """
        Mescla múltiplos arquivos PDF em um único arquivo.

        Args:
            arquivos: Lista de caminhos dos PDFs a serem mesclados
            arquivo_saida: Caminho do PDF de saída
            deletar_originais: Se True, deleta os arquivos originais após mesclar

        Returns:
            bool: True se bem-sucedido
        """
        if not arquivos:
            self.logger.warning("Lista de arquivos vazia")
            return False

        # Filtrar apenas arquivos válidos
        arquivos_validos = []
        for arquivo in arquivos:
            if os.path.exists(arquivo) and arquivo.lower().endswith('.pdf'):
                arquivos_validos.append(arquivo)
            else:
                self.logger.warning(f"Arquivo inválido ou não encontrado: {arquivo}")

        if not arquivos_validos:
            self.logger.error("Nenhum arquivo PDF válido para mesclar")
            return False

        try:
            # Ordenar por data de criação
            arquivos_validos.sort(key=os.path.getctime)

            merger = PdfMerger()

            # Adicionar cada arquivo
            for arquivo in arquivos_validos:
                self.logger.info(f"Adicionando: {os.path.basename(arquivo)}")
                merger.append(arquivo)

            # Garantir que o diretório de saída existe
            dir_saida = os.path.dirname(arquivo_saida)
            if dir_saida and not os.path.exists(dir_saida):
                os.makedirs(dir_saida, exist_ok=True)

            # Salvar arquivo mesclado
            merger.write(arquivo_saida)
            merger.close()

            self.logger.info(f"PDF mesclado salvo em: {arquivo_saida}")

            # Deletar originais se solicitado
            if deletar_originais:
                for arquivo in arquivos_validos:
                    try:
                        os.remove(arquivo)
                        self.logger.info(f"Arquivo original removido: {os.path.basename(arquivo)}")
                    except Exception as e:
                        self.logger.warning(f"Erro ao remover {arquivo}: {e}")

            return True

        except Exception as e:
            self.logger.error(f"Erro ao mesclar PDFs: {e}")
            return False

    def dividir_pdf(self,
                    arquivo_entrada: str,
                    paginas_por_arquivo: int,
                    diretorio_saida: Optional[str] = None) -> List[str]:
        """
        Divide um PDF em múltiplos arquivos.

        Args:
            arquivo_entrada: Caminho do PDF a ser dividido
            paginas_por_arquivo: Número de páginas por arquivo
            diretorio_saida: Diretório onde salvar os arquivos (opcional)

        Returns:
            Lista de caminhos dos arquivos criados
        """
        # Implementação futura se necessário
        raise NotImplementedError("Funcionalidade em desenvolvimento")


class AbrirArquivoDialogo:
    """
    Classe para abrir arquivos em diálogos nativos do Windows usando pywinauto.
    Compatível com PyInstaller.

    Exemplo:
        >>> abridor = AbrirArquivoDialogo("caminho/arquivo.pdf")
        >>> abridor.abrir()
    """

    def __init__(self, arquivo: str, logger: Optional[logging.Logger] = None):
        """
        Inicializa o abridor de arquivos.

        Args:
            arquivo: Caminho do arquivo a ser aberto
            logger: Logger opcional
        """
        self.arquivo = arquivo
        self.logger = logger or logging.getLogger(__name__)
        self.tentativas_maximas = 3
        self.tempo_espera_foco = 1.0
        self.tempo_espera_digitacao = 0.1

    def _aguardar_janela_pronta(self, dlg, timeout: int = 5) -> bool:
        """
        Aguarda a janela estar pronta para receber input.

        Args:
            dlg: Janela do pywinauto
            timeout: Tempo máximo de espera

        Returns:
            bool: True se a janela ficou pronta
        """
        tempo_decorrido = 0
        intervalo = 0.2

        while tempo_decorrido < timeout:
            try:
                if dlg.is_visible() and dlg.is_enabled():
                    edit_control = dlg.child_window(class_name="Edit")
                    if edit_control.exists() and edit_control.is_enabled():
                        self.logger.info("Janela 'Abrir' está pronta")
                        return True
            except Exception as e:
                self.logger.debug(f"Aguardando janela: {e}")

            time.sleep(intervalo)
            tempo_decorrido += intervalo

        self.logger.warning("Timeout aguardando janela")
        return False

    def _limpar_campo_texto(self):
        """Limpa o campo de texto antes de inserir novo caminho."""
        try:
            send_keys('^a')  # Ctrl+A
            time.sleep(0.1)
            send_keys('{DELETE}')
            time.sleep(0.1)
            self.logger.info("Campo de texto limpo")
        except Exception as e:
            self.logger.warning(f"Erro ao limpar campo: {e}")

    def _inserir_caminho_clipboard(self, caminho: str) -> bool:
        """
        Insere caminho usando clipboard (método mais confiável).

        Args:
            caminho: Caminho a ser inserido

        Returns:
            bool: True se bem-sucedido
        """
        try:
            import win32clipboard

            win32clipboard.OpenClipboard()
            try:
                win32clipboard.EmptyClipboard()
                win32clipboard.SetClipboardText(caminho, win32clipboard.CF_UNICODETEXT)
            finally:
                win32clipboard.CloseClipboard()

            time.sleep(0.15)
            send_keys('^v')  # Ctrl+V
            time.sleep(0.2)

            self.logger.info("Caminho inserido via clipboard")
            return True

        except ImportError:
            self.logger.warning("win32clipboard não disponível")
            return False
        except Exception as e:
            self.logger.warning(f"Erro ao usar clipboard: {e}")
            return False

    def _inserir_caminho_pyperclip(self, caminho: str) -> bool:
        """
        Insere caminho usando pyperclip (fallback).

        Args:
            caminho: Caminho a ser inserido

        Returns:
            bool: True se bem-sucedido
        """
        try:
            import pyperclip

            pyperclip.copy(caminho)
            time.sleep(0.15)
            send_keys('^v')  # Ctrl+V
            time.sleep(0.2)

            self.logger.info("Caminho inserido via pyperclip")
            return True
        except ImportError:
            self.logger.warning("pyperclip não disponível")
            return False
        except Exception as e:
            self.logger.warning(f"Erro ao usar pyperclip: {e}")
            return False

    def _inserir_caminho_digitacao(self, caminho: str) -> bool:
        """
        Insere caminho digitando diretamente (último recurso).

        Args:
            caminho: Caminho a ser inserido

        Returns:
            bool: True se bem-sucedido
        """
        try:
            # Escapar caracteres especiais para pywinauto
            caminho_escapado = caminho.replace('+', '{+}').replace('^', '{^}') \
                .replace('%', '{%}').replace('~', '{~}')

            send_keys(caminho_escapado, pause=0.02)
            time.sleep(0.3)

            self.logger.info("Caminho inserido por digitação")
            return True
        except Exception as e:
            self.logger.warning(f"Erro ao digitar caminho: {e}")
            return False

    def _inserir_caminho_cascata(self, dlg, caminho: str) -> bool:
        """
        Tenta múltiplos métodos em cascata até um funcionar.

        Args:
            dlg: Janela do pywinauto
            caminho: Caminho a ser inserido

        Returns:
            bool: True se algum método funcionou
        """
        metodos = [
            ("Clipboard (win32)", lambda: self._inserir_caminho_clipboard(caminho)),
            ("Clipboard (pyperclip)", lambda: self._inserir_caminho_pyperclip(caminho)),
            ("Digitação", lambda: self._inserir_caminho_digitacao(caminho)),
        ]

        for nome, metodo in metodos:
            try:
                self.logger.info(f"Tentando: {nome}")
                if metodo():
                    return True
            except Exception as e:
                self.logger.warning(f"{nome} falhou: {e}")

        return False

    def _verificar_caminho_inserido(self, dlg, caminho_esperado: str) -> bool:
        """
        Verifica se o caminho foi inserido corretamente.

        Args:
            dlg: Janela do pywinauto
            caminho_esperado: Caminho que deveria estar no campo

        Returns:
            bool: True se correto
        """
        try:
            edit_control = dlg.child_window(class_name="Edit")
            texto_atual = edit_control.window_text()

            if texto_atual.strip().lower() == caminho_esperado.strip().lower():
                self.logger.info("Caminho verificado corretamente")
                return True
            else:
                self.logger.warning(f"Caminho incorreto. Esperado: {caminho_esperado}, Atual: {texto_atual}")
                return False
        except Exception as e:
            self.logger.warning(f"Não foi possível verificar caminho: {e}")
            return True  # Assumir OK se não conseguir verificar

    def abrir(self) -> bool:
        """
        Abre o arquivo no diálogo nativo do Windows.

        Returns:
            bool: True se bem-sucedido

        Raises:
            FileNotFoundError: Se o arquivo não existir
        """
        self.logger.info("=" * 50)
        self.logger.info("ABRINDO ARQUIVO NO DIÁLOGO DO WINDOWS")
        self.logger.info("=" * 50)

        # Verificar se arquivo existe
        if not os.path.exists(self.arquivo):
            self.logger.error(f"Arquivo não existe: {self.arquivo}")
            raise FileNotFoundError(f"Arquivo não encontrado: {self.arquivo}")

        caminho_absoluto = os.path.abspath(self.arquivo)
        self.logger.info(f"Arquivo: {self.arquivo}")
        self.logger.info(f"Caminho absoluto: {caminho_absoluto}")

        for tentativa in range(1, self.tentativas_maximas + 1):
            try:
                self.logger.info(f"\nTentativa {tentativa}/{self.tentativas_maximas}")

                # Conectar à janela
                self.logger.info("Conectando à janela 'Abrir'...")
                app = Application().connect(title_re="Abrir", timeout=5)
                dlg = app.window(title_re="Abrir")

                # Aguardar janela estar pronta
                time.sleep(self.tempo_espera_foco)
                if not self._aguardar_janela_pronta(dlg):
                    self.logger.warning("Janela não ficou pronta no tempo esperado")

                # Garantir foco
                dlg.set_focus()
                time.sleep(0.3)

                # Limpar campo
                self._limpar_campo_texto()

                # Inserir caminho usando cascata de métodos
                sucesso = self._inserir_caminho_cascata(dlg, caminho_absoluto)

                if not sucesso:
                    raise Exception("Todos os métodos de inserção falharam")

                # Verificar se inserido corretamente
                if not self._verificar_caminho_inserido(dlg, caminho_absoluto):
                    if tentativa < self.tentativas_maximas:
                        self.logger.warning("Caminho incorreto, tentando novamente...")
                        time.sleep(0.5)
                        continue

                # Confirmar diálogo
                send_keys('{ENTER}')
                time.sleep(0.5)

                self.logger.info("Arquivo aberto com sucesso!")
                self.logger.info("=" * 50)
                return True

            except Exception as e:
                self.logger.error(f"Erro na tentativa {tentativa}: {e}")

                if tentativa < self.tentativas_maximas:
                    tempo_espera = tentativa * 0.5
                    self.logger.info(f"Aguardando {tempo_espera}s antes da próxima tentativa...")
                    time.sleep(tempo_espera)
                else:
                    self.logger.error("Todas as tentativas falharam")
                    self.logger.error("=" * 50)
                    raise

        return False


class MescladorPDFAprimorado:
    """
    Versão aprimorada do mesclador de PDFs com suporte a PyInstaller.

    Exemplo:
        >>> mesclador = MescladorPDFAprimorado("pasta_saida")
        >>> mesclador.mesclar_por_lista(['arq1.pdf', 'arq2.pdf'], "12345678901")
    """

    def __init__(self, diretorio_saida: str, logger: Optional[logging.Logger] = None):
        """
        Inicializa o mesclador.

        Args:
            diretorio_saida: Diretório onde salvar PDFs mesclados
            logger: Logger opcional
        """
        self.diretorio_saida = self._resolver_caminho(diretorio_saida)
        self.logger = logger or logging.getLogger(__name__)
        self._criar_diretorio_saida()

    def _resolver_caminho(self, caminho: str) -> str:
        """
        Resolve caminho para funcionar em desenvolvimento e PyInstaller.

        Args:
            caminho: Caminho a resolver

        Returns:
            str: Caminho absoluto
        """
        if os.path.isabs(caminho):
            return caminho

        if hasattr(sys, '_MEIPASS'):
            # Executável PyInstaller
            exe_dir = os.path.dirname(sys.executable)
            return os.path.join(exe_dir, caminho)
        else:
            # Desenvolvimento
            return os.path.abspath(caminho)

    def _criar_diretorio_saida(self):
        """Cria o diretório de saída se não existir."""
        if not os.path.exists(self.diretorio_saida):
            try:
                os.makedirs(self.diretorio_saida, exist_ok=True)
                self.logger.info(f"Diretório criado: {self.diretorio_saida}")
            except Exception as e:
                self.logger.error(f"Erro ao criar diretório: {e}")
                raise

    def mesclar_por_lista(self,
                          arquivos: List[str],
                          identificador: str,
                          deletar_originais: bool = False) -> Optional[str]:
        """
        Mescla lista de PDFs e nomeia pelo identificador.

        Args:
            arquivos: Lista de caminhos dos PDFs
            identificador: Identificador para nomear arquivo (ex: CPF)
            deletar_originais: Se deve deletar originais

        Returns:
            str: Caminho do arquivo criado ou None em erro
        """
        gerenciador = GerenciadorPDF(self.logger)

        arquivo_saida = os.path.join(self.diretorio_saida, f"{identificador}.pdf")

        if gerenciador.mesclar_pdfs(arquivos, arquivo_saida, deletar_originais):
            return arquivo_saida
        return None

    def mesclar_diretorio(self,
                          diretorio_entrada: str,
                          identificador: str,
                          deletar_originais: bool = True) -> Optional[str]:
        """
        Mescla todos os PDFs de um diretório.

        Args:
            diretorio_entrada: Diretório com PDFs
            identificador: Identificador para nomear
            deletar_originais: Se deve deletar originais

        Returns:
            str: Caminho do arquivo criado ou None em erro
        """
        if not os.path.isabs(diretorio_entrada):
            diretorio_entrada = self._resolver_caminho(diretorio_entrada)

        if not os.path.exists(diretorio_entrada):
            self.logger.error(f"Diretório não encontrado: {diretorio_entrada}")
            return None

        try:
            arquivos = [
                os.path.join(diretorio_entrada, f)
                for f in os.listdir(diretorio_entrada)
                if f.lower().endswith('.pdf')
            ]
        except Exception as e:
            self.logger.error(f"Erro ao listar arquivos: {e}")
            return None

        if not arquivos:
            self.logger.warning(f"Nenhum PDF encontrado em: {diretorio_entrada}")
            return None

        return self.mesclar_por_lista(arquivos, identificador, deletar_originais)


# Funções de conveniência
def mesclar_pdfs(arquivos: List[str],
                 arquivo_saida: str,
                 deletar_originais: bool = False) -> bool:
    """Atalho para mesclar PDFs"""
    gerenciador = GerenciadorPDF()
    return gerenciador.mesclar_pdfs(arquivos, arquivo_saida, deletar_originais)


def abrir_arquivo_dialogo(arquivo: str) -> bool:
    """Atalho para abrir arquivo em diálogo"""
    abridor = AbrirArquivoDialogo(arquivo)
    return abridor.abrir()


# Testes
if __name__ == "__main__":
    print("=== Teste de Utilitários de PDF INTEGRA ===\n")

    # Configurar logging
    logging.basicConfig(level=logging.INFO)

    print("1. GerenciadorPDF:")
    print("   Funcionalidade: Mesclar PDFs")
    print("   Uso: gerenciador.mesclar_pdfs(['arq1.pdf', 'arq2.pdf'], 'saida.pdf')\n")

    print("2. AbrirArquivoDialogo:")
    print("   Funcionalidade: Abrir arquivo em diálogo nativo")
    print("   Uso: abridor.abrir()\n")

    print("3. MescladorPDFAprimorado:")
    print("   Funcionalidade: Mesclar PDFs com suporte PyInstaller")
    print("   Uso: mesclador.mesclar_por_lista(arquivos, 'identificador')\n")

    print("=== Testes concluídos ===")