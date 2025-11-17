"""
Módulo: ControleTerminal3270
Descrição: Controla interações com Terminal 3270 do SIAPE
Autor: INTEGRA Project
Data: 09/10/2025
Versão: 2.0 - Modularizado seguindo padrões INTEGRA
"""

import re
import time
import random
from typing import Optional, Tuple, List, Callable

from pywinauto import Application, clipboard
from pywinauto.findwindows import ElementNotFoundError


class ControleTerminal3270:
    """
    Classe para controlar interações com Terminal 3270 do SIAPE.

    Funcionalidades:
    - Cópia de tela completa
    - Extração de texto por coordenadas
    - Busca de texto na tela
    - Movimentação de cursor
    - Limpeza de linhas

    Exemplo:
        >>> terminal = ControleTerminal3270(callback_log=print)
        >>> tela = terminal.copiar_tela()
        >>> texto = terminal.extrair_texto(tela, 23, 2, 23, 42)
    """

    # Constantes - Padrão de título
    TITULO_TERMINAL = "^Terminal 3270.*"

    # Constantes - Dimensões da tela
    CARACTERES_POR_LINHA = 82

    # Constantes - Delays
    DELAY_PADRAO = 0.1
    DELAY_CLIPBOARD = 0.5

    def __init__(self, callback_log: Optional[Callable] = None):
        """
        Inicializa o controlador do Terminal 3270.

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

    def _tempo_aleatorio(self, min_sec: float = 0.08, max_sec: float = 0.15) -> float:
        """Gera tempo aleatório para simular comportamento humano."""
        return random.uniform(min_sec, max_sec)

    def _conectar_terminal(self) -> bool:
        """
        Conecta à janela do Terminal 3270.

        Returns:
            bool: True se conexão bem-sucedida
        """
        try:
            if not self.app or not self.dlg:
                self.app = Application().connect(title_re=self.TITULO_TERMINAL)
                self.dlg = self.app.top_window()
            return True

        except ElementNotFoundError:
            self.log("❌ Terminal 3270 não encontrado", "error")
            return False
        except Exception as e:
            self.log(f"❌ Erro ao conectar terminal: {e}", "error")
            return False

    def _enviar_teclas(self, comando: str, aguardar: float = None) -> bool:
        """
        Envia comando de teclas para o terminal.

        Args:
            comando: Comando de teclas
            aguardar: Tempo de espera após comando

        Returns:
            bool: True se comando enviado
        """
        try:
            if not self._conectar_terminal():
                return False

            self.dlg.type_keys(comando)

            if aguardar is None:
                aguardar = self._tempo_aleatorio()

            time.sleep(aguardar)
            return True

        except Exception as e:
            self.log(f"❌ Erro ao enviar teclas '{comando}': {e}", "error")
            return False

    def copiar_tela(self) -> Optional[str]:
        """
        Copia todo o conteúdo da tela do Terminal 3270.

        Returns:
            str: Conteúdo da tela ou None se erro
        """
        try:
            self.log("Copiando tela do terminal...")

            if not self._conectar_terminal():
                return None

            # Selecionar tudo (Ctrl+A)
            if not self._enviar_teclas('^a', aguardar=self.DELAY_PADRAO):
                return None

            # Copiar (Ctrl+C)
            if not self._enviar_teclas('^c', aguardar=self.DELAY_CLIPBOARD):
                return None

            # Obter dados do clipboard
            tela = clipboard.GetData()

            if tela:
                self.log("✅ Tela copiada com sucesso")
            else:
                self.log("⚠️ Tela vazia", "warning")

            return tela

        except Exception as e:
            self.log(f"❌ Erro ao copiar tela: {e}", "error")
            return None

    def extrair_texto(
            self,
            tela: str,
            linha_inicial: int,
            coluna_inicial: int,
            linha_final: int,
            coluna_final: int
    ) -> Optional[str]:
        """
        Extrai texto de uma área específica da tela.

        Args:
            tela: Conteúdo da tela (resultado de copiar_tela)
            linha_inicial: Linha inicial (1-indexed)
            coluna_inicial: Coluna inicial (1-indexed)
            linha_final: Linha final (1-indexed)
            coluna_final: Coluna final (1-indexed)

        Returns:
            str: Texto extraído ou None se erro

        Exemplo:
            >>> tela = terminal.copiar_tela()
            >>> texto = terminal.extrair_texto(tela, 23, 2, 23, 42)
        """
        try:
            # Validar entrada
            if not tela:
                self.log("❌ Tela vazia para extração", "error")
                return None

            # Calcular posições no array
            posicao_inicial = (linha_inicial - 1) * self.CARACTERES_POR_LINHA + coluna_inicial - 1
            posicao_final = (linha_final - 1) * self.CARACTERES_POR_LINHA + coluna_final

            # Extrair texto
            texto = tela[posicao_inicial:posicao_final]

            self.log(f"Texto extraído: '{texto}'")
            return texto

        except IndexError:
            self.log("❌ Coordenadas fora dos limites da tela", "error")
            return None
        except Exception as e:
            self.log(f"❌ Erro ao extrair texto: {e}", "error")
            return None

    def buscar_texto(self, texto_alvo: str) -> Tuple[Optional[int], Optional[int]]:
        """
        Busca texto na tela e retorna suas coordenadas.

        Args:
            texto_alvo: Texto a ser buscado

        Returns:
            tuple: (linha, coluna) se encontrado, (None, None) caso contrário

        Exemplo:
            >>> linha, coluna = terminal.buscar_texto("UORG")
            >>> if linha:
            ...     print(f"Encontrado na linha {linha}, coluna {coluna}")
        """
        try:
            self.log(f"Buscando texto: '{texto_alvo}'...")

            # Copiar tela
            tela = self.copiar_tela()
            if not tela:
                return None, None

            # Buscar texto com regex
            padrao = re.compile(re.escape(texto_alvo))
            match = padrao.search(tela)

            if match:
                inicio = match.start()
                linha = (inicio // self.CARACTERES_POR_LINHA) + 1
                coluna = (inicio % self.CARACTERES_POR_LINHA) + 1

                self.log(f"✅ Texto encontrado em: linha {linha}, coluna {coluna}")
                return linha, coluna
            else:
                self.log(f"⚠️ Texto '{texto_alvo}' não encontrado", "warning")
                return None, None

        except Exception as e:
            self.log(f"❌ Erro ao buscar texto: {e}", "error")
            return None, None

    def mover_cursor(self, linha: int, coluna: int) -> bool:
        """
        Move cursor para uma posição específica da tela.

        Args:
            linha: Linha destino (1-indexed)
            coluna: Coluna destino (1-indexed)

        Returns:
            bool: True se movimentação bem-sucedida

        Nota:
            Usa comando padrão do Terminal 3270: "linha,coluna"
        """
        try:
            self.log(f"Movendo cursor para linha {linha}, coluna {coluna}...")

            comando = f'{linha},{coluna}'

            if not self._enviar_teclas(comando, aguardar=self.DELAY_PADRAO):
                return False

            self.log(f"✅ Cursor movido para {linha},{coluna}")
            return True

        except Exception as e:
            self.log(f"❌ Erro ao mover cursor: {e}", "error")
            return False

    def limpar_area(
            self,
            linhas: List[int],
            coluna_inicio: int,
            coluna_fim: int,
            retornar_cursor: Tuple[int, int] = (16, 8)
    ) -> bool:
        """
        Limpa área específica da tela sobrescrevendo com espaços.

        Args:
            linhas: Lista de linhas a limpar
            coluna_inicio: Coluna inicial da área
            coluna_fim: Coluna final da área
            retornar_cursor: Posição para retornar cursor após limpeza

        Returns:
            bool: True se limpeza bem-sucedida

        Exemplo:
            >>> terminal.limpar_area([10, 11, 12], 20, 40)
        """
        try:
            self.log(f"Limpando {len(linhas)} linha(s)...")

            if not self._conectar_terminal():
                return False

            # Limpar cada linha
            for linha in linhas:
                # Mover para início da área
                if not self.mover_cursor(linha, coluna_inicio):
                    return False

                # Sobrescrever com espaços
                num_espacos = coluna_fim - coluna_inicio + 1
                espacos = ' ' * num_espacos

                if not self._enviar_teclas(espacos, aguardar=self.DELAY_PADRAO):
                    return False

            # Retornar cursor para posição inicial
            linha_retorno, coluna_retorno = retornar_cursor
            if not self.mover_cursor(linha_retorno, coluna_retorno):
                self.log("⚠️ Falha ao retornar cursor", "warning")

            self.log("✅ Área limpa com sucesso")
            return True

        except Exception as e:
            self.log(f"❌ Erro ao limpar área: {e}", "error")
            return False

    def escrever_texto(self, texto: str, linha: int, coluna: int) -> bool:
        """
        Escreve texto em uma posição específica da tela.

        Args:
            texto: Texto a ser escrito
            linha: Linha onde escrever
            coluna: Coluna onde escrever

        Returns:
            bool: True se escrita bem-sucedida
        """
        try:
            self.log(f"Escrevendo texto na linha {linha}, coluna {coluna}...")

            # Mover cursor
            if not self.mover_cursor(linha, coluna):
                return False

            # Escrever texto
            if not self._enviar_teclas(texto, aguardar=self.DELAY_PADRAO):
                return False

            self.log(f"✅ Texto '{texto}' escrito")
            return True

        except Exception as e:
            self.log(f"❌ Erro ao escrever texto: {e}", "error")
            return False

    def verificar_texto_presente(
            self,
            texto_esperado: str,
            linha: int,
            coluna_inicio: int,
            coluna_fim: int
    ) -> bool:
        """
        Verifica se texto específico está presente em determinada linha.

        Args:
            texto_esperado: Texto a verificar
            linha: Linha onde verificar
            coluna_inicio: Coluna inicial
            coluna_fim: Coluna final

        Returns:
            bool: True se texto encontrado
        """
        try:
            self.log(f"Verificando presença de '{texto_esperado}'...")

            # Copiar tela
            tela = self.copiar_tela()
            if not tela:
                return False

            # Extrair texto da área
            texto = self.extrair_texto(tela, linha, coluna_inicio, linha, coluna_fim)
            if not texto:
                return False

            # Verificar se contém texto esperado
            encontrado = texto_esperado in texto

            if encontrado:
                self.log(f"✅ Texto '{texto_esperado}' encontrado")
            else:
                self.log(f"⚠️ Texto '{texto_esperado}' não encontrado", "warning")

            return encontrado

        except Exception as e:
            self.log(f"❌ Erro ao verificar texto: {e}", "error")
            return False

    def obter_linha_completa(self, linha: int) -> Optional[str]:
        """
        Obtém conteúdo completo de uma linha.

        Args:
            linha: Número da linha (1-indexed)

        Returns:
            str: Conteúdo da linha ou None se erro
        """
        try:
            tela = self.copiar_tela()
            if not tela:
                return None

            return self.extrair_texto(tela, linha, 1, linha, self.CARACTERES_POR_LINHA)

        except Exception as e:
            self.log(f"❌ Erro ao obter linha: {e}", "error")
            return None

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


# ============================================================
# CLASSES AUXILIARES PARA RETROCOMPATIBILIDADE
# ============================================================

class Janela3270(ControleTerminal3270):
    """
    Classe auxiliar para manter retrocompatibilidade com código antigo.

    DEPRECATED: Use ControleTerminal3270 diretamente.
    """

    def __init__(self):
        super().__init__()
        self.delay = self.DELAY_PADRAO

    def copia_tela(self):
        """DEPRECATED: Use copiar_tela()"""
        return self.copiar_tela()

    @staticmethod
    def pega_texto_siape(tela, L1, C1, L2, C2):
        """DEPRECATED: Use extrair_texto()"""
        terminal = ControleTerminal3270()
        return terminal.extrair_texto(tela, L1, C1, L2, C2)

    def limpar_linhas(self, linhas, coluna_inicio, coluna_fim):
        """DEPRECATED: Use limpar_area()"""
        return self.limpar_area(linhas, coluna_inicio, coluna_fim)

    def mover_para(self, linha, coluna):
        """DEPRECATED: Use mover_cursor()"""
        return self.mover_cursor(linha, coluna)


class JanelaPrint(ControleTerminal3270):
    """
    Classe auxiliar para busca de texto.

    DEPRECATED: Use ControleTerminal3270.buscar_texto() diretamente.
    """

    def __init__(self, texto_alvo):
        super().__init__()
        self.texto_alvo = texto_alvo
        self.delay = self.DELAY_CLIPBOARD

    def copia_tela(self):
        """DEPRECATED: Use copiar_tela()"""
        return self.copiar_tela()

    def buscar_texto(self):
        """DEPRECATED: Use buscar_texto(texto_alvo)"""
        return super().buscar_texto(self.texto_alvo)