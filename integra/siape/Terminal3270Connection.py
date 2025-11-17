"""
Módulo: Terminal3270Connection
Descrição: Gerencia conexão e interação com Terminal 3270 do SIAPE
Autor: INTEGRA Project
Data: 09/10/2025
Versão: 2.0 - Modularizado seguindo padrões INTEGRA
"""

import time
import random
from typing import Optional, Callable

from pywinauto import Application
from pywinauto.findwindows import ElementNotFoundError

# Imports de módulos INTEGRA
from .ControleTerminal3270 import ControleTerminal3270


class Terminal3270Connection:
    """
    Classe para gerenciar conexão e interação com Terminal 3270 do SIAPE.

    Funcionalidades:
    - Conexão automática com Terminal 3270
    - Tratamento de mensagens específicas (UORG)
    - Envio de comandos de tecla
    - Manutenção de sessão HOD ativa

    Exemplo:
        >>> terminal = Terminal3270Connection(callback_log=print)
        >>> if terminal.conectar_terminal():
        ...     terminal.mantem_hod_ativo()
    """

    # Constantes - Padrão de título
    TITULO_TERMINAL = "^Terminal 3270.*"

    # Constantes - Mensagens esperadas
    MENSAGEM_UORG_NAO_CADASTRADA = "UORG DO CORREIO DO USUARIO NAO CADASTRADA"

    # Constantes - Posições da tela (linha, coluna inicial, linha, coluna final)
    POSICAO_UORG_CORREIO = (23, 2, 23, 42)

    # Constantes - Timeouts
    TIMEOUT_CONEXAO = 10
    TIMEOUT_COMANDO = 0.5
    TIMEOUT_PADRAO = 2.0
    TIMEOUT_VERIFICACAO = 3.0

    def __init__(self, callback_log: Optional[Callable] = None):
        """
        Inicializa o gerenciador de Terminal 3270.

        Args:
            callback_log: Função de callback para logs (opcional)
        """
        self.callback_log = callback_log
        self.app: Optional[Application] = None
        self.dlg = None

    def log(self, mensagem: str, nivel: str = "info"):
        """Registra mensagem no log se callback disponível."""
        if self.callback_log:
            self.callback_log(mensagem, nivel)

    def _tempo_aleatorio(self, min_sec: float = 0.3, max_sec: float = 0.7) -> float:
        """Gera tempo aleatório para simular comportamento humano."""
        return random.uniform(min_sec, max_sec)

    def _conectar_aplicacao(self) -> bool:
        """
        Conecta à aplicação Terminal 3270.

        Returns:
            bool: True se conexão bem-sucedida
        """
        try:
            self.log("Conectando ao Terminal 3270...")
            self.app = Application().connect(title_re=self.TITULO_TERMINAL)
            self.log("✅ Aplicação conectada")
            return True

        except ElementNotFoundError:
            self.log("❌ Terminal 3270 não encontrado", "error")
            return False
        except Exception as e:
            self.log(f"❌ Erro ao conectar à aplicação: {e}", "error")
            return False

    def _conectar_janela(self) -> bool:
        """
        Conecta à janela do Terminal 3270.

        Returns:
            bool: True se janela conectada
        """
        try:
            self.log("Conectando à janela do terminal...")
            self.dlg = self.app.window(title_re=self.TITULO_TERMINAL)
            self.dlg.set_focus()

            time.sleep(self._tempo_aleatorio(1.5, 2.5))

            self.log("✅ Janela conectada e focada")
            return True

        except Exception as e:
            self.log(f"❌ Erro ao conectar janela: {e}", "error")
            return False

    def _verificar_mensagem_uorg(self) -> Optional[str]:
        """
        Verifica se há mensagem sobre UORG não cadastrada na tela.

        Returns:
            str: Mensagem encontrada ou None
        """
        try:
            self.log("Verificando mensagem UORG...")

            # Usar ControleTerminal3270 para copiar tela
            controle = ControleTerminal3270(callback_log=self.callback_log)
            janela = controle.copiar_tela()

            if not janela:
                return None

            # Extrair texto da posição específica
            lin_ini, col_ini, lin_fim, col_fim = self.POSICAO_UORG_CORREIO
            mensagem = controle.extrair_texto(janela, lin_ini, col_ini, lin_fim, col_fim)

            if mensagem:
                self.log(f"Mensagem encontrada: '{mensagem}'")

            return mensagem

        except Exception as e:
            self.log(f"⚠️ Erro ao verificar mensagem UORG: {e}", "warning")
            return None

    def _tratar_mensagem_uorg(self) -> bool:
        """
        Trata mensagem de UORG não cadastrada se presente.

        Returns:
            bool: True se tratamento bem-sucedido ou não necessário
        """
        try:
            mensagem = self._verificar_mensagem_uorg()

            if mensagem and self.MENSAGEM_UORG_NAO_CADASTRADA in mensagem:
                self.log("⚠️ UORG não cadastrada detectada - tratando...", "warning")

                time.sleep(self._tempo_aleatorio(0.8, 1.2))

                if not self._enviar_comando_tecla('{F3}'):
                    return False

                self.log("✅ Mensagem UORG tratada")
            else:
                self.log("Mensagem UORG não presente (OK)")

            return True

        except Exception as e:
            self.log(f"❌ Erro ao tratar mensagem UORG: {e}", "error")
            return False

    def _enviar_comando_tecla(self, comando: str, aguardar: float = None) -> bool:
        """
        Envia comando de tecla para o terminal.

        Args:
            comando: Comando de tecla (ex: '{F3}', '{ENTER}')
            aguardar: Tempo de espera após comando (usa padrão se None)

        Returns:
            bool: True se comando enviado com sucesso
        """
        if not self.dlg:
            self.log("❌ Terminal não conectado", "error")
            return False

        try:
            # Logs removidos para evitar poluição da interface
            self.dlg.type_keys(comando)

            if aguardar is None:
                aguardar = self._tempo_aleatorio(0.1, 0.2)

            time.sleep(aguardar)

            return True

        except Exception as e:
            self.log(f"❌ Erro ao enviar comando {comando}: {e}", "error")
            return False

    def _executar_sequencia_inicial(self) -> bool:
        """
        Executa sequência inicial de comandos no terminal.

        Sequência: F3 → F2

        Returns:
            bool: True se sequência executada com sucesso
        """
        try:
            self.log("Executando sequência inicial de comandos...")

            # Aguardar estabilização
            time.sleep(self._tempo_aleatorio(2.5, 3.5))

            # F3 para garantir menu limpo
            if not self._enviar_comando_tecla('{F3}'):
                return False

            # F2 para confirmar/entrar
            if not self._enviar_comando_tecla('{F2}', aguardar=0.5):
                return False

            self.log("✅ Sequência inicial executada")
            return True

        except Exception as e:
            self.log(f"❌ Erro na sequência inicial: {e}", "error")
            return False

    def conectar_terminal(self) -> bool:
        """
        Executa conexão completa ao Terminal 3270.

        Fluxo:
        1. Conectar à aplicação
        2. Conectar à janela
        3. Verificar/tratar mensagem UORG
        4. Executar sequência inicial (F3 → F2)

        Returns:
            bool: True se conexão bem-sucedida
        """
        try:
            self.log("=" * 60)
            self.log("INICIANDO CONEXÃO COM TERMINAL 3270")
            self.log("=" * 60)

            # Passo 1: Conectar aplicação
            if not self._conectar_aplicacao():
                return False

            # Passo 2: Conectar janela
            if not self._conectar_janela():
                return False

            # Passo 3: Tratar mensagem UORG
            if not self._tratar_mensagem_uorg():
                return False

            # Passo 4: Sequência inicial
            if not self._executar_sequencia_inicial():
                return False

            self.log("=" * 60)
            self.log("✅ TERMINAL 3270 CONECTADO COM SUCESSO!")
            self.log("=" * 60)

            return True

        except Exception as e:
            self.log(f"❌ Erro fatal na conexão: {e}", "error")
            import traceback
            self.log(f"Stack trace: {traceback.format_exc()}", "error")
            return False

    def esta_conectado(self) -> bool:
        """
        Verifica se o terminal está conectado.

        Returns:
            bool: True se conectado
        """
        return self.dlg is not None

    def mantem_hod_ativo(self) -> bool:
        """
        Mantém sessão HOD ativa enviando comando F2.

        Returns:
            bool: True se comando enviado com sucesso
        """
        if not self.esta_conectado():
            self.log("❌ Não conectado ao Terminal 3270", "error")
            return False

        try:
            self.log("Mantendo HOD ativo (F2)...")
            return self._enviar_comando_tecla('{F2}')

        except Exception as e:
            self.log(f"❌ Erro ao manter HOD ativo: {e}", "error")
            return False

    def enviar_comando(self, comando: str) -> bool:
        """
        Envia comando customizado para o terminal.

        Args:
            comando: Comando de tecla a enviar

        Returns:
            bool: True se comando enviado com sucesso
        """
        if not self.esta_conectado():
            self.log("❌ Não conectado ao Terminal 3270", "error")
            return False

        return self._enviar_comando_tecla(comando)

    def desconectar(self) -> bool:
        """
        Desconecta do terminal e limpa recursos.

        Returns:
            bool: True se desconexão bem-sucedida
        """
        try:
            self.log("Desconectando do Terminal 3270...")

            self.dlg = None
            self.app = None

            self.log("✅ Terminal desconectado")
            return True

        except Exception as e:
            self.log(f"⚠️ Erro ao desconectar: {e}", "warning")
            return False