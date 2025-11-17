"""
Módulo: AnexoSei
Descrição: Gerencia anexação de arquivos no sistema SEI usando pywinauto
Autor: INTEGRA Project
Data: 08/10/2025
Versão: 2.0 - Modularizado seguindo padrões INTEGRA
"""

import os
import sys
import time
import random
from pathlib import Path
from typing import Optional, Callable

from pywinauto import Application
from pywinauto.timings import TimeoutError as PywinautoTimeoutError


class AnexoSei:
    """
    Classe para anexar arquivos na janela de diálogo 'Abrir' do SEI.

    Usa pywinauto para interagir com a janela nativa do Windows.

    Funcionalidades:
    - Conversão automática de caminhos relativos/absolutos
    - Validação de existência do arquivo
    - Compatibilidade com PyInstaller
    - Simulação de comportamento humano (delays aleatórios)
    - Tratamento de espaços no caminho

    Exemplo:
        >>> anexo = AnexoSei("C:/docs/documento.pdf", callback_log=print)
        >>> sucesso = anexo.inserir_anexo()
    """

    # Configurações da janela de diálogo
    TITULO_JANELA = "Abrir"
    TIMEOUT_JANELA = 10  # segundos

    def __init__(
            self,
            arquivo: str,
            callback_log: Optional[Callable] = None
    ):
        """
        Inicializa o módulo de anexação de arquivos.

        Args:
            arquivo: Caminho do arquivo (relativo ou absoluto)
            callback_log: Função de callback para logs (opcional)
        """
        self.arquivo = arquivo
        self.callback_log = callback_log
        self.caminho_absoluto: Optional[str] = None

    def log(self, mensagem: str, nivel: str = "info"):
        """Registra mensagem no log se callback disponível."""
        if self.callback_log:
            self.callback_log(mensagem, nivel)

    def _tempo_aleatorio(self, min_sec: float = 0.3, max_sec: float = 0.8) -> float:
        """Gera tempo aleatório para simular comportamento humano."""
        return random.uniform(min_sec, max_sec)

    def _obter_diretorio_base(self) -> str:
        """
        Obtém o diretório base do script/executável.
        Compatível com PyInstaller.

        Returns:
            str: Caminho absoluto do diretório base
        """
        if getattr(sys, 'frozen', False):
            # Executável PyInstaller
            base_dir = os.path.dirname(sys.executable)
            self.log(f"Modo PyInstaller - Diretório base: {base_dir}")
        else:
            # Modo desenvolvimento
            base_dir = os.path.abspath(os.path.dirname(__file__))
            self.log(f"Modo desenvolvimento - Diretório base: {base_dir}")

        return base_dir

    def _construir_caminho_absoluto(self) -> str:
        """
        Constrói o caminho absoluto do arquivo.

        Lógica:
        - Se já é absoluto: usa direto
        - Se é relativo: constrói baseado no diretório base

        Returns:
            str: Caminho absoluto do arquivo

        Raises:
            ValueError: Se caminho estiver vazio
        """
        if not self.arquivo:
            raise ValueError("Caminho do arquivo não pode estar vazio")

        # Verificar se já é caminho absoluto
        if os.path.isabs(self.arquivo):
            self.log(f"Usando caminho absoluto fornecido: {self.arquivo}")
            return self.arquivo

        # Construir caminho absoluto a partir do relativo
        base_dir = self._obter_diretorio_base()
        caminho = os.path.join(base_dir, self.arquivo)

        self.log(f"Caminho relativo convertido: {self.arquivo} → {caminho}")
        return caminho

    def _validar_arquivo(self, caminho: str) -> bool:
        """
        Valida se o arquivo existe e é acessível.

        Args:
            caminho: Caminho do arquivo a validar

        Returns:
            bool: True se arquivo existe

        Raises:
            FileNotFoundError: Se arquivo não existe
        """
        self.log(f"Validando existência do arquivo: {caminho}")

        if not os.path.exists(caminho):
            erro = f"Arquivo não encontrado: {caminho}"
            self.log(f"❌ {erro}", "error")
            raise FileNotFoundError(erro)

        if not os.path.isfile(caminho):
            erro = f"Caminho não é um arquivo: {caminho}"
            self.log(f"❌ {erro}", "error")
            raise ValueError(erro)

        # Obter tamanho para validação adicional
        tamanho = os.path.getsize(caminho)
        self.log(f"✅ Arquivo validado - Tamanho: {tamanho} bytes")

        return True

    def _conectar_janela_dialogo(self) -> tuple:
        """
        Conecta à janela de diálogo 'Abrir' do Windows.

        Returns:
            tuple: (app, dlg) - Instâncias do Application e da janela

        Raises:
            TimeoutError: Se janela não for encontrada
            Exception: Outros erros de conexão
        """
        try:
            self.log(f"Conectando à janela '{self.TITULO_JANELA}'...")

            # Conectar à aplicação com a janela aberta
            app = Application().connect(title_re=self.TITULO_JANELA)
            time.sleep(self._tempo_aleatorio(0.3, 0.6))

            # Obter referência à janela
            dlg = app.window(title_re=self.TITULO_JANELA)
            time.sleep(self._tempo_aleatorio(0.3, 0.6))

            self.log(f"✅ Conectado à janela '{self.TITULO_JANELA}'")
            return app, dlg

        except PywinautoTimeoutError:
            erro = f"Timeout ao conectar à janela '{self.TITULO_JANELA}'"
            self.log(f"❌ {erro}", "error")
            raise TimeoutError(erro)
        except Exception as e:
            erro = f"Erro ao conectar à janela: {e}"
            self.log(f"❌ {erro}", "error")
            raise

    def _formatar_caminho_para_dialogo(self, caminho: str) -> str:
        """
        Formata o caminho para ser digitado na janela de diálogo.

        Substitui espaços por {SPACE} para compatibilidade com pywinauto.

        Args:
            caminho: Caminho original

        Returns:
            str: Caminho formatado
        """
        caminho_formatado = caminho.replace(" ", "{SPACE}")

        if caminho != caminho_formatado:
            self.log(f"Caminho formatado para diálogo (espaços substituídos)")

        return caminho_formatado

    def _digitar_caminho_e_confirmar(self, dlg, caminho_formatado: str) -> bool:
        """
        Digita o caminho do arquivo na janela e confirma.

        Args:
            dlg: Referência à janela de diálogo
            caminho_formatado: Caminho formatado para digitação

        Returns:
            bool: True se digitação e confirmação bem-sucedidas
        """
        try:
            # Digitar caminho
            self.log("Digitando caminho do arquivo na janela...")
            dlg.type_keys(caminho_formatado)

            time.sleep(self._tempo_aleatorio(0.3, 0.6))

            # Confirmar (Enter)
            self.log("Confirmando seleção (Enter)...")
            dlg.type_keys('{ENTER}')

            time.sleep(self._tempo_aleatorio(0.3, 0.6))

            self.log("✅ Caminho digitado e confirmado")
            return True

        except Exception as e:
            erro = f"Erro ao digitar caminho ou confirmar: {e}"
            self.log(f"❌ {erro}", "error")
            raise

    def inserir_anexo(self) -> bool:
        """
        Executa o fluxo completo de anexação de arquivo.

        Fluxo:
        1. Constrói caminho absoluto
        2. Valida existência do arquivo
        3. Conecta à janela de diálogo
        4. Formata caminho
        5. Digita caminho e confirma

        Returns:
            bool: True se anexação bem-sucedida

        Raises:
            FileNotFoundError: Se arquivo não existe
            TimeoutError: Se janela não for encontrada
            Exception: Outros erros durante anexação
        """
        try:
            self.log("=" * 60)
            self.log(f"INICIANDO ANEXAÇÃO DE ARQUIVO: {self.arquivo}")
            self.log("=" * 60)

            # Passo 1: Construir caminho absoluto
            self.log("Passo 1/5: Construindo caminho absoluto...")
            self.caminho_absoluto = self._construir_caminho_absoluto()

            # Passo 2: Validar arquivo
            self.log("Passo 2/5: Validando arquivo...")
            self._validar_arquivo(self.caminho_absoluto)

            # Passo 3: Conectar à janela
            self.log("Passo 3/5: Conectando à janela de diálogo...")
            app, dlg = self._conectar_janela_dialogo()

            # Passo 4: Formatar caminho
            self.log("Passo 4/5: Formatando caminho...")
            caminho_formatado = self._formatar_caminho_para_dialogo(self.caminho_absoluto)

            # Passo 5: Digitar e confirmar
            self.log("Passo 5/5: Digitando caminho e confirmando...")
            self._digitar_caminho_e_confirmar(dlg, caminho_formatado)

            self.log("=" * 60)
            self.log("✅ ARQUIVO ANEXADO COM SUCESSO!")
            self.log("=" * 60)

            return True

        except FileNotFoundError:
            # Re-propagar com contexto
            self.log("❌ Anexação abortada: arquivo não encontrado", "error")
            raise

        except TimeoutError:
            # Re-propagar com contexto
            self.log("❌ Anexação abortada: janela não encontrada", "error")
            raise

        except Exception as e:
            # Log e re-propagar erro genérico
            self.log(f"❌ Erro fatal durante anexação: {e}", "error")
            import traceback
            self.log(f"Stack trace: {traceback.format_exc()}", "error")
            raise

    def obter_caminho_absoluto(self) -> Optional[str]:
        """
        Retorna o caminho absoluto construído.
        Útil após chamar inserir_anexo() para verificar qual caminho foi usado.

        Returns:
            str: Caminho absoluto ou None se ainda não construído
        """
        return self.caminho_absoluto


# ========================================
# UTILITÁRIOS ADICIONAIS (OPCIONAIS)
# ========================================

class AnexoSeiComRetry(AnexoSei):
    """
    Versão estendida com retry automático.
    Útil quando a janela pode demorar a aparecer.
    """

    def __init__(
            self,
            arquivo: str,
            callback_log: Optional[Callable] = None,
            max_tentativas: int = 3,
            delay_entre_tentativas: float = 2.0
    ):
        """
        Args:
            arquivo: Caminho do arquivo
            callback_log: Callback de log
            max_tentativas: Número máximo de tentativas
            delay_entre_tentativas: Delay entre tentativas (segundos)
        """
        super().__init__(arquivo, callback_log)
        self.max_tentativas = max_tentativas
        self.delay_entre_tentativas = delay_entre_tentativas

    def inserir_anexo(self) -> bool:
        """
        Insere anexo com retry automático.

        Returns:
            bool: True se bem-sucedido em qualquer tentativa
        """
        for tentativa in range(1, self.max_tentativas + 1):
            try:
                self.log(f"Tentativa {tentativa}/{self.max_tentativas}...")
                return super().inserir_anexo()

            except TimeoutError:
                if tentativa < self.max_tentativas:
                    self.log(f"⚠️ Tentativa {tentativa} falhou, aguardando {self.delay_entre_tentativas}s...",
                             "warning")
                    time.sleep(self.delay_entre_tentativas)
                else:
                    self.log(f"❌ Todas as {self.max_tentativas} tentativas falharam", "error")
                    raise

            except Exception:
                # Outros erros não devem fazer retry
                raise

        return False


def validar_arquivo_antes_anexar(caminho: str) -> tuple:
    """
    Função utilitária para validar arquivo antes de tentar anexar.

    Args:
        caminho: Caminho do arquivo

    Returns:
        tuple: (valido, mensagem_erro)
    """
    if not caminho:
        return False, "Caminho vazio"

    if not os.path.exists(caminho):
        return False, f"Arquivo não encontrado: {caminho}"

    if not os.path.isfile(caminho):
        return False, f"Não é um arquivo: {caminho}"

    tamanho = os.path.getsize(caminho)
    if tamanho == 0:
        return False, "Arquivo vazio (0 bytes)"

    return True, f"Arquivo válido ({tamanho} bytes)"