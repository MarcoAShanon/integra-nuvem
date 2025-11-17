"""
Módulo: TrocaHabilitacao
Descrição: Gerencia troca de habilitação ÓRGÃO/UPAG no SIAPE
Autor: INTEGRA Project
Data: 09/10/2025
Versão: 2.0 - Modularizado seguindo padrões INTEGRA
"""

import time
import random
from typing import Optional, Tuple, Callable

from .Terminal3270Connection import Terminal3270Connection
from .ControleTerminal3270 import ControleTerminal3270


class TrocaHabilitacao:
    """
    Classe para gerenciar troca de habilitação (ÓRGÃO/UPAG) no SIAPE.

    Funcionalidades:
    - Verifica se troca é necessária (evita trocas redundantes)
    - Busca habilitação específica em múltiplas páginas
    - Seleciona habilitação automaticamente
    - Mantém histórico da última habilitação

    Exemplo:
        >>> troca = TrocaHabilitacao(
        ...     terminal_conn=terminal,
        ...     orgao="26232",
        ...     upag="987654",
        ...     callback_log=print
        ... )
        >>> if troca.trocar_habilitacao():
        ...     print("Habilitação trocada com sucesso!")
    """

    # Constantes - Comandos
    COMANDO_TROCAHAB = "TROCAHAB"
    TEXTO_COMANDO_LINHA = "COMANDO....."
    TEXTO_CONTINUA = "CONTINUA ==>"

    # Constantes - Posições na tela
    POSICAO_COMANDO = (22, 2, 22, 13)
    LINHA_INICIO_LISTA = 12

    # Constantes - Teclas
    TECLA_CONFIRMAR = 'S'
    TECLA_SELECIONAR = 'X'

    # Constantes - Limites e timeouts
    MAX_PAGINAS = 20
    CARACTERES_POR_LINHA = 82
    TIMEOUT_TELA = 1.0
    TIMEOUT_COMANDO = 0.5
    TIMEOUT_SELECAO = 0.3
    TIMEOUT_TAB = 0.1

    def __init__(
            self,
            terminal_conn: Terminal3270Connection,
            orgao: str,
            upag: str,
            callback_log: Optional[Callable] = None
    ):
        """
        Inicializa o gerenciador de troca de habilitação.

        Args:
            terminal_conn: Instância de Terminal3270Connection
            orgao: Código do órgão
            upag: Código da UPAG
            callback_log: Função de callback para logs (opcional)
        """
        self.terminal_conn = terminal_conn
        self.orgao = str(orgao).strip()
        self.upag = str(upag).strip()
        self.callback_log = callback_log

        # Controle de habilitação anterior
        self.ultimo_orgao: Optional[str] = None
        self.ultima_upag: Optional[str] = None

        # Instância do controle de terminal
        self.controle = ControleTerminal3270(callback_log=callback_log)

    def log(self, mensagem: str, nivel: str = "info"):
        """Registra mensagem no log se callback disponível."""
        if self.callback_log:
            self.callback_log(mensagem, nivel)

    def _tempo_aleatorio(self, min_sec: float = 0.3, max_sec: float = 0.7) -> float:
        """Gera tempo aleatório para simular comportamento humano."""
        return random.uniform(min_sec, max_sec)

    def _precisa_trocar_habilitacao(self) -> bool:
        """
        Verifica se é necessário trocar habilitação.
        Evita troca se ÓRGÃO e UPAG são iguais aos anteriores.

        Returns:
            bool: True se precisa trocar, False se já está na habilitação correta
        """
        # Primeira execução - sempre precisa trocar
        if self.ultimo_orgao is None or self.ultima_upag is None:
            self.log("Primeira troca de habilitação")
            return True

        # Comparar com valores anteriores
        orgao_igual = self.orgao == self.ultimo_orgao
        upag_igual = self.upag == self.ultima_upag

        if orgao_igual and upag_igual:
            self.log(f"Habilitação já está em ÓRGÃO={self.orgao}, UPAG={self.upag}")
            return False

        self.log(f"Mudança detectada: ÓRGÃO {self.ultimo_orgao}→{self.orgao}, UPAG {self.ultima_upag}→{self.upag}")
        return True

    def _atualizar_historico(self):
        """Atualiza histórico da última habilitação usada."""
        self.ultimo_orgao = self.orgao
        self.ultima_upag = self.upag
        self.log(f"Histórico atualizado: ÓRGÃO={self.orgao}, UPAG={self.upag}")

    def _verificar_linha_comando(self) -> bool:
        """
        Verifica se a linha de comando está disponível.

        Returns:
            bool: True se linha de comando está pronta, False se não conseguiu verificar
        """
        try:
            self.log("Verificando linha de comando...")

            # Copiar tela
            tela = self.controle.copiar_tela()
            if not tela:
                return False

            # Extrair texto da linha de comando
            lin_ini, col_ini, lin_fim, col_fim = self.POSICAO_COMANDO
            comando = self.controle.extrair_texto(tela, lin_ini, col_ini, lin_fim, col_fim)

            if not comando:
                self.log("⚠️ Não foi possível ler linha de comando", "warning")
                return False

            comando = comando.strip()

            # Verificar se está disponível
            if comando == self.TEXTO_COMANDO_LINHA:
                self.log("✅ Linha de comando disponível")
                return True
            else:
                self.log(f"⚠️ Linha de comando não está pronta (encontrado: '{comando}')", "warning")
                return False

        except Exception as e:
            self.log(f"❌ Erro ao verificar linha de comando: {e}", "error")
            return False

    def _garantir_menu_principal(self) -> bool:
        """
        Garante que está no menu principal (linha de comando disponível).
        Tenta retornar ao menu se necessário.

        Returns:
            bool: True se conseguiu chegar ao menu principal
        """
        try:
            max_tentativas = 3
            tentativa = 0

            while tentativa < max_tentativas:
                # Verificar se já está no menu
                if self._verificar_linha_comando():
                    return True

                # Não está no menu - tentar voltar
                self.log(f"Tentativa {tentativa + 1}/{max_tentativas}: Voltando ao menu principal...")

                # F3 para sair da tela atual
                if not self.terminal_conn.enviar_comando('{F3}'):
                    return False

                time.sleep(self._tempo_aleatorio(0.4, 0.6))

                # F2 para confirmar
                if not self.terminal_conn.enviar_comando('{F2}'):
                    return False

                time.sleep(self._tempo_aleatorio(0.8, 1.2))

                tentativa += 1

            # Não conseguiu em 3 tentativas
            self.log("❌ Não foi possível retornar ao menu principal", "error")
            return False

        except Exception as e:
            self.log(f"❌ Erro ao garantir menu principal: {e}", "error")
            return False

        """
        Verifica se a linha de comando está disponível.

        Returns:
            bool: True se linha de comando está pronta, False se não conseguiu verificar
        """
        try:
            self.log("Verificando linha de comando...")

            # Copiar tela
            tela = self.controle.copiar_tela()
            if not tela:
                return False

            # Extrair texto da linha de comando
            lin_ini, col_ini, lin_fim, col_fim = self.POSICAO_COMANDO
            comando = self.controle.extrair_texto(tela, lin_ini, col_ini, lin_fim, col_fim)

            if not comando:
                self.log("⚠️ Não foi possível ler linha de comando", "warning")
                return False

            comando = comando.strip()

            # Verificar se está disponível
            if comando == self.TEXTO_COMANDO_LINHA:
                self.log("✅ Linha de comando disponível")
                return True
            else:
                self.log(f"⚠️ Linha de comando não está pronta (encontrado: '{comando}')", "warning")
                return False

        except Exception as e:
            self.log(f"❌ Erro ao verificar linha de comando: {e}", "error")
            return False

    def _enviar_comando_trocahab(self) -> bool:
        """
        Envia comando TROCAHAB para entrar na tela de troca.

        Returns:
            bool: True se comando enviado com sucesso
        """
        try:
            self.log(f"Enviando comando: {self.COMANDO_TROCAHAB}")

            # Digitar comando
            if not self.terminal_conn.enviar_comando(self.COMANDO_TROCAHAB):
                return False

            time.sleep(self._tempo_aleatorio(0.4, 0.6))

            # Pressionar ENTER
            if not self.terminal_conn.enviar_comando('{ENTER}'):
                return False

            time.sleep(self._tempo_aleatorio(0.8, 1.2))

            self.log("✅ Comando TROCAHAB enviado")
            return True

        except Exception as e:
            self.log(f"❌ Erro ao enviar comando TROCAHAB: {e}", "error")
            return False

    def _obter_texto_busca(self) -> str:
        """
        Obtém o texto de busca formatado (ÓRGÃO + UPAG).

        Returns:
            str: Texto para buscar
        """
        texto = f"{self.orgao} {self.upag}"
        self.log(f"Texto de busca: '{texto}'")
        return texto

    def _buscar_texto_na_tela(self, tela: str, texto: str) -> Tuple[Optional[int], Optional[int]]:
        """
        Busca texto em uma tela já capturada.

        Args:
            tela: Conteúdo da tela normalizado
            texto: Texto a buscar

        Returns:
            tuple: (linha, coluna) se encontrado, (None, None) caso contrário
        """
        import re

        try:
            padrao = re.compile(re.escape(texto))
            match = padrao.search(tela)

            if match:
                inicio = match.start()
                linha = (inicio // self.CARACTERES_POR_LINHA) + 1
                coluna = (inicio % self.CARACTERES_POR_LINHA) + 1
                return linha, coluna
            else:
                return None, None

        except Exception as e:
            self.log(f"❌ Erro ao buscar texto: {e}", "error")
            return None, None

    def _normalizar_tela(self, tela: str) -> str:
        """
        Normaliza conteúdo da tela substituindo caracteres especiais.

        Args:
            tela: Conteúdo da tela

        Returns:
            str: Tela normalizada
        """
        return tela.replace("\xa0", " ")

    def _verificar_continua(self, tela: str) -> bool:
        """
        Verifica se há mais páginas disponíveis.

        Args:
            tela: Conteúdo da tela normalizado

        Returns:
            bool: True se há próxima página
        """
        linha, _ = self._buscar_texto_na_tela(tela, self.TEXTO_CONTINUA)
        return linha is not None

    def _ir_proxima_pagina(self) -> bool:
        """
        Navega para a próxima página (F8).

        Returns:
            bool: True se navegação bem-sucedida
        """
        try:
            self.log("Indo para próxima página...")

            if not self.terminal_conn.enviar_comando('{F8}'):
                return False

            time.sleep(self._tempo_aleatorio(0.4, 0.6))

            self.log("✅ Próxima página carregada")
            return True

        except Exception as e:
            self.log(f"❌ Erro ao ir para próxima página: {e}", "error")
            return False

    def _selecionar_habilitacao_na_linha(self, linha: int) -> bool:
        """
        Seleciona habilitação na linha especificada.

        Args:
            linha: Número da linha onde está a habilitação

        Returns:
            bool: True se seleção bem-sucedida
        """
        try:
            self.log(f"Selecionando habilitação na linha {linha}...")

            # Calcular número de TABs necessários
            num_tabs = linha - self.LINHA_INICIO_LISTA

            if num_tabs < 0:
                self.log(f"❌ Linha {linha} inválida (antes da linha {self.LINHA_INICIO_LISTA})", "error")
                return False

            # Mover cursor com TAB
            for i in range(num_tabs):
                if not self.terminal_conn.enviar_comando('{TAB}'):
                    return False
                time.sleep(self.TIMEOUT_TAB)

            # Marcar seleção com X
            if not self.terminal_conn.enviar_comando(self.TECLA_SELECIONAR):
                return False

            time.sleep(self._tempo_aleatorio(0.4, 0.6))

            # Pressionar ENTER
            if not self.terminal_conn.enviar_comando('{ENTER}'):
                return False

            time.sleep(self._tempo_aleatorio(0.8, 1.2))

            # Confirmar com S
            if not self.terminal_conn.enviar_comando(self.TECLA_CONFIRMAR):
                return False

            # Pressionar ENTER
            if not self.terminal_conn.enviar_comando('{ENTER}'):
                return False

            time.sleep(self.TIMEOUT_SELECAO)

            # Retornar ao menu (F2)
            if not self.terminal_conn.enviar_comando('{F2}'):
                return False

            self.log("✅ Habilitação selecionada com sucesso")
            return True

        except Exception as e:
            self.log(f"❌ Erro ao selecionar habilitação: {e}", "error")
            return False

    def _buscar_e_selecionar_habilitacao(self, texto_busca: str) -> bool:
        """
        Busca e seleciona habilitação em múltiplas páginas.

        Args:
            texto_busca: Texto da habilitação (ÓRGÃO + UPAG)

        Returns:
            bool: True se encontrada e selecionada
        """
        try:
            self.log(f"Buscando habilitação: '{texto_busca}'")

            pagina_atual = 0

            while pagina_atual < self.MAX_PAGINAS:
                # Aguardar tela estabilizar
                time.sleep(self.TIMEOUT_TELA)

                # Capturar e normalizar tela
                tela = self.controle.copiar_tela()
                if not tela:
                    self.log("❌ Falha ao copiar tela", "error")
                    return False

                tela_normalizada = self._normalizar_tela(tela)

                # Buscar habilitação
                linha, _ = self._buscar_texto_na_tela(tela_normalizada, texto_busca)

                if linha:
                    self.log(f"✅ Habilitação encontrada na linha {linha}")
                    return self._selecionar_habilitacao_na_linha(linha)

                # Verificar se há próxima página
                if self._verificar_continua(tela_normalizada):
                    self.log(f"Habilitação não encontrada na página {pagina_atual + 1}")

                    if not self._ir_proxima_pagina():
                        return False

                    pagina_atual += 1
                else:
                    # Não encontrou e não há mais páginas
                    self.log(f"❌ Habilitação '{texto_busca}' não encontrada", "error")

                    # Retornar ao menu principal de forma segura
                    self._garantir_menu_principal()

                    return False

            # Limite de páginas atingido
            self.log(f"❌ Limite de {self.MAX_PAGINAS} páginas atingido", "error")
            return False

        except Exception as e:
            self.log(f"❌ Erro ao buscar/selecionar habilitação: {e}", "error")
            return False

    def trocar_habilitacao(self) -> bool:
        """
        Executa troca de habilitação completa.

        Fluxo:
        1. Verifica se troca é necessária
        2. Valida conexão com terminal
        3. Garante que está no menu principal
        4. Envia comando TROCAHAB
        5. Busca e seleciona habilitação
        6. Atualiza histórico

        Returns:
            bool: True se troca bem-sucedida
        """
        try:
            self.log("=" * 60)
            self.log(f"TROCA DE HABILITAÇÃO: ÓRGÃO={self.orgao}, UPAG={self.upag}")
            self.log("=" * 60)

            # Passo 1: Verificar se precisa trocar
            if not self._precisa_trocar_habilitacao():
                self.log("✅ Troca não necessária (já na habilitação correta)")
                return True

            # Passo 2: Verificar conexão com terminal
            if not self.terminal_conn.esta_conectado():
                self.log("❌ Terminal não está conectado", "error")
                return False

            # Aguardar antes de iniciar
            time.sleep(self._tempo_aleatorio(1.5, 2.5))

            # Passo 3: Garantir que está no menu principal
            if not self._garantir_menu_principal():
                self.log("❌ Não foi possível acessar menu principal", "error")
                return False

            # Passo 4: Enviar comando TROCAHAB
            if not self._enviar_comando_trocahab():
                return False

            # Passo 5: Buscar e selecionar habilitação
            texto_busca = self._obter_texto_busca()

            if not self._buscar_e_selecionar_habilitacao(texto_busca):
                return False

            # Passo 6: Atualizar histórico
            self._atualizar_historico()

            self.log("=" * 60)
            self.log("✅ HABILITAÇÃO TROCADA COM SUCESSO!")
            self.log("=" * 60)

            return True

        except Exception as e:
            self.log(f"❌ Erro fatal na troca de habilitação: {e}", "error")
            import traceback
            self.log(f"Stack trace: {traceback.format_exc()}", "error")
            return False

    def obter_habilitacao_atual(self) -> Tuple[Optional[str], Optional[str]]:
        """
        Obtém a habilitação atual armazenada no histórico.

        Returns:
            tuple: (orgao, upag) ou (None, None) se nunca trocou
        """
        return self.ultimo_orgao, self.ultima_upag

    def resetar_historico(self):
        """Reseta o histórico de habilitação (força próxima troca)."""
        self.log("Resetando histórico de habilitação")
        self.ultimo_orgao = None
        self.ultima_upag = None