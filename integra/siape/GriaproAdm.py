# -*- coding: utf-8 -*-
"""
Módulo: GriaproAdm
Descrição: Cria processos administrativos no SIAPE usando comando GRIAPROADM
Autor: INTEGRA Project
Data: 15/10/2025
Versão: 1.0 - Modularizado seguindo padrões INTEGRA

Funcionalidades:
- Criação de processo administrativo no SIAPE
- Validação de número de processo (3 partes)
- Configuração de objeto e descrição
- Captura de DV (dígito verificador) gerado pelo SIAPE
- Montagem do processo administrativo completo
- Tratamento robusto de erros

O que faz:
    O SIAPE recebe um número de processo SEI (ex: 19975.043490/2024-25) e:
    1. Gera um NOVO dígito verificador (DV)
    2. Retorna o processo administrativo no formato: XXXXX.XXXXXX/YY-ZZ
       - YY = apenas 2 dígitos do ano (ex: 24)
       - ZZ = novo DV gerado pelo SIAPE

Exemplo de uso:
    >>> criador = GriaproAdm(
    ...     terminal_conn=terminal,
    ...     numero_processo="19975.043490/2024-25",
    ...     objeto="0242",
    ...     descricao="PER CAPITA - LUCIA ROMAR BARBEIRA",
    ...     callback_log=print
    ... )
    >>> processo_adm, erro = criador.criar_processo_administrativo()
    >>> if processo_adm:
    ...     print("Processo administrativo: {}".format(processo_adm))
    ...     # Output: Processo administrativo: 19975.043490/24-37
"""

import time
import random
import re
from typing import Optional, Callable, Tuple

from .Terminal3270Connection import Terminal3270Connection
from .ControleTerminal3270 import ControleTerminal3270


class GriaproAdm:
    """
    Gerencia criação de processos administrativos no SIAPE.

    O SIAPE recebe dados de um processo SEI e gera um processo administrativo
    com um novo dígito verificador (DV). O processo retornado tem formato:
    XXXXX.XXXXXX/YY-ZZ onde YY são os 2 últimos dígitos do ano e ZZ é o
    novo DV gerado pelo SIAPE.

    Attributes:
        terminal_conn: Conexão com Terminal 3270
        numero_processo: Número completo do processo SEI (ex: 19975.043490/2024-25)
        objeto: Código do objeto de pagamento (ex: "0242")
        descricao: Descrição do processo (até 60 caracteres)
        callback_log: Função de callback para logs

    Example:
        >>> criador = GriaproAdm(terminal, "19975.043490/2024-25", "0242",
        ...                      "PER CAPITA - MARIA SILVA", print)
        >>> processo_adm, erro = criador.criar_processo_administrativo()
        >>> print(processo_adm)
        '19975.043490/24-37'
    """

    # ===== CONSTANTES =====

    # Comandos
    COMANDO_GRIAPROADM = '>GRIAPROADM'
    TECLA_CONFIRMAR = 'S'

    # Posições na tela
    POSICAO_ERRO = (24, 2, 24, 80)
    POSICAO_DV = (7, 45, 7, 46)
    POSICAO_DESCRICAO = (16, 8, 16, 67)

    # Limites
    MAX_CARACTERES_DESCRICAO = 60
    CARACTERE_VAZIO = '_'

    # Timeouts
    TIMEOUT_CURTO = (0.3, 0.7)
    TIMEOUT_MEDIO = (0.8, 1.5)
    TIMEOUT_LONGO = (1.5, 2.5)

    def __init__(
        self,
        terminal_conn: Terminal3270Connection,
        numero_processo: str,
        objeto: str,
        descricao: str,
        callback_log: Optional[Callable[[str, str], None]] = None
    ):
        """
        Inicializa o criador de processos administrativos.

        Args:
            terminal_conn: Conexão ativa com Terminal 3270
            numero_processo: Número completo do processo (formato: XXXXX.XXXXXX/XXXX-XX)
            objeto: Código do objeto de pagamento (4 dígitos)
            descricao: Descrição do processo (até 60 caracteres)
            callback_log: Função para logging (mensagem, nivel)

        Raises:
            ValueError: Se número do processo ou objeto estiver em formato inválido

        Note:
            O SIAPE espera o processo dividido em 3 partes:
            - Parte 1: 5 dígitos (ex: 19975)
            - Parte 2: 6 dígitos (ex: 043490)
            - Parte 3: 2 dígitos do ano (ex: 24)
        """
        self.terminal_conn = terminal_conn
        self.callback_log = callback_log

        # Validar e processar número do processo
        self.processo_parte1, self.processo_parte2, self.processo_parte3 = \
            self._validar_e_dividir_processo(numero_processo)

        # Validar objeto
        self.objeto = self._validar_objeto(objeto)

        # Processar descrição
        self.descricao = self._processar_descricao(descricao)

        # Controle de terminal
        self.controle = ControleTerminal3270(callback_log=callback_log)

        self.log("GriaproAdm inicializado", "debug")
        self.log("  Processo: {}".format(numero_processo), "debug")
        self.log("  Objeto: {}".format(self.objeto), "debug")
        self.log("  Descricao: {}...".format(self.descricao[:40]), "debug")

    # ===== MÉTODOS PÚBLICOS =====

    def criar_processo_administrativo(self) -> Tuple[Optional[str], Optional[str]]:
        """
        Cria processo administrativo no SIAPE.

        O SIAPE gera um novo DV (dígito verificador) e retorna o processo
        administrativo completo no formato: XXXXX.XXXXXX/YY-ZZ

        Fluxo:
        1. Acessa comando GRIAPROADM
        2. Insere número do processo (3 partes)
        3. Captura novo DV gerado pelo SIAPE
        4. Define objeto
        5. Configura descrição
        6. Confirma criação
        7. Monta e retorna processo administrativo completo

        Returns:
            tuple: (processo_administrativo, erro)
                - processo_administrativo: Número completo se sucesso (ex: "19975.043490/24-37")
                - erro: Mensagem de erro se falha, None se sucesso

        Examples:
            >>> processo_adm, erro = criador.criar_processo_administrativo()
            >>> if erro:
            ...     print("Erro: {}".format(erro))
            ... else:
            ...     print("Processo administrativo: {}".format(processo_adm))
            ...     # Output: Processo administrativo: 19975.043490/24-37
        """
        try:
            self.log("=" * 60, "info")
            self.log("CRIANDO PROCESSO ADMINISTRATIVO", "info")
            self.log("=" * 60, "info")

            # Etapa 1: Acessar comando
            if not self._acessar_comando_griaproadm():
                erro = self._capturar_erro()
                return None, erro or "Falha ao acessar comando GRIAPROADM"

            # Etapa 2: Inserir número do processo
            if not self._inserir_numero_processo():
                erro = self._capturar_erro()
                return None, erro or "Falha ao inserir numero do processo"

            # Etapa 3: Capturar novo DV gerado pelo SIAPE
            novo_dv = self._capturar_dv()
            if not novo_dv:
                return None, "Nao foi possivel capturar DV do processo"

            self.log("DV gerado pelo SIAPE: {}".format(novo_dv), "success")

            # Etapa 4: Inserir objeto
            if not self._inserir_objeto():
                erro = self._capturar_erro()
                return None, erro or "Falha ao inserir objeto"

            # Etapa 5: Configurar descrição
            if not self._configurar_descricao():
                erro = self._capturar_erro()
                return None, erro or "Falha ao configurar descricao"

            # Etapa 6: Confirmar criação
            if not self._confirmar_criacao():
                erro = self._capturar_erro()
                return None, erro or "Falha ao confirmar criacao"

            # Etapa 7: Finalizar e voltar ao menu
            if not self._finalizar_processo():
                self.log("Aviso ao finalizar processo", "warning")

            # Etapa 8: Montar processo administrativo completo
            processo_administrativo = self._montar_processo_administrativo(novo_dv)

            self.log("=" * 60, "success")
            self.log("PROCESSO ADMINISTRATIVO CRIADO COM SUCESSO!", "success")
            self.log("   Processo: {}".format(processo_administrativo), "success")
            self.log("=" * 60, "success")

            return processo_administrativo, None

        except Exception as e:
            self.log("Erro ao criar processo: {}".format(e), "error")
            import traceback
            self.log(traceback.format_exc(), "error")
            return None, str(e)

    # ===== MÉTODOS PRIVADOS - VALIDAÇÃO =====

    def _validar_e_dividir_processo(self, numero_processo: str) -> Tuple[str, str, str]:
        """
        Valida e divide número do processo em 3 partes.

        IMPORTANTE: O SIAPE espera apenas os 2 últimos dígitos do ano na parte 3!

        Args:
            numero_processo: Número completo (ex: 19975.043490/2024-25)

        Returns:
            tuple: (parte1, parte2, parte3)
                - parte1: 19975
                - parte2: 043490
                - parte3: 24 (apenas 2 últimos dígitos do ano)

        Raises:
            ValueError: Se formato for inválido
        """
        # Formato esperado: XXXXX.XXXXXX/XXXX-XX
        padrao = r"^(\d{5})\.(\d{6})/(\d{4})-(\d{2})$"
        match = re.match(padrao, numero_processo.strip())

        if not match:
            raise ValueError(
                "Numero do processo invalido: {}. Formato esperado: XXXXX.XXXXXX/XXXX-XX".format(numero_processo)
            )

        parte1 = match.group(1)  # 19975
        parte2 = match.group(2)  # 043490
        ano_completo = match.group(3)  # 2024
        # O DV original (match.group(4)) não é usado - SIAPE gera um novo

        # Enviar apenas 2 últimos dígitos do ano
        parte3 = ano_completo[2:]  # 24

        self.log("Processo dividido: {} / {} / {}".format(parte1, parte2, parte3), "debug")
        return parte1, parte2, parte3

    def _validar_objeto(self, objeto: str) -> str:
        """
        Valida código do objeto de pagamento.

        Args:
            objeto: Código do objeto (deve ter 4 dígitos)

        Returns:
            str: Objeto validado

        Raises:
            ValueError: Se objeto for inválido
        """
        objeto = objeto.strip()

        if not re.match(r"^\d{4}$", objeto):
            raise ValueError(
                "Objeto invalido: {}. Deve conter exatamente 4 digitos.".format(objeto)
            )

        return objeto

    def _processar_descricao(self, descricao: str) -> str:
        """
        Processa descrição do processo.

        Args:
            descricao: Texto descritivo

        Returns:
            str: Descrição processada (uppercase, limitada a 60 chars)
        """
        # Converter para maiúsculas
        descricao = descricao.upper().strip()

        # Limitar a 60 caracteres
        descricao = descricao[:self.MAX_CARACTERES_DESCRICAO]

        # Preencher com underlines até 60 caracteres
        descricao = descricao.ljust(self.MAX_CARACTERES_DESCRICAO, self.CARACTERE_VAZIO)

        return descricao

    # ===== MÉTODOS PRIVADOS - COMANDOS =====

    def _acessar_comando_griaproadm(self) -> bool:
        """
        Acessa o comando GRIAPROADM no SIAPE.

        Returns:
            bool: True se acessou com sucesso
        """
        try:
            self.log("Acessando comando GRIAPROADM...", "info")

            # Aguardar antes de iniciar
            time.sleep(self._tempo_aleatorio(*self.TIMEOUT_MEDIO))

            # Enviar comando
            if not self.terminal_conn.enviar_comando(self.COMANDO_GRIAPROADM):
                return False

            time.sleep(self._tempo_aleatorio(*self.TIMEOUT_CURTO))

            # Pressionar ENTER
            if not self.terminal_conn.enviar_comando('{ENTER}'):
                return False

            time.sleep(self._tempo_aleatorio(*self.TIMEOUT_MEDIO))

            # Verificar se houve erro
            erro = self._capturar_erro()
            if erro:
                self.log("Erro ao acessar comando: {}".format(erro), "error")
                return False

            self.log("Comando GRIAPROADM acessado", "success")
            return True

        except Exception as e:
            self.log("Erro ao acessar comando: {}".format(e), "error")
            return False

    def _inserir_numero_processo(self) -> bool:
        """
        Insere número do processo (3 partes).

        Returns:
            bool: True se inseriu com sucesso
        """
        try:
            self.log("Inserindo numero do processo...", "info")

            # Parte 1
            if not self.terminal_conn.enviar_comando(self.processo_parte1):
                return False
            time.sleep(self._tempo_aleatorio(*self.TIMEOUT_CURTO))

            # Parte 2
            if not self.terminal_conn.enviar_comando(self.processo_parte2):
                return False
            time.sleep(self._tempo_aleatorio(*self.TIMEOUT_CURTO))

            # Parte 3
            if not self.terminal_conn.enviar_comando(self.processo_parte3):
                return False
            time.sleep(self._tempo_aleatorio(*self.TIMEOUT_CURTO))

            # Confirmar
            if not self.terminal_conn.enviar_comando('{ENTER}'):
                return False
            time.sleep(self._tempo_aleatorio(*self.TIMEOUT_MEDIO))

            # Verificar erro
            erro = self._capturar_erro()
            if erro:
                self.log("Erro ao inserir processo: {}".format(erro), "error")
                return False

            self.log("Numero do processo inserido", "success")
            return True

        except Exception as e:
            self.log("Erro ao inserir numero: {}".format(e), "error")
            return False

    def _inserir_objeto(self) -> bool:
        """
        Insere código do objeto de pagamento.

        Returns:
            bool: True se inseriu com sucesso
        """
        try:
            self.log("Inserindo objeto: {}...".format(self.objeto), "info")

            time.sleep(self._tempo_aleatorio(*self.TIMEOUT_CURTO))

            if not self.terminal_conn.enviar_comando(self.objeto):
                return False

            time.sleep(self._tempo_aleatorio(*self.TIMEOUT_CURTO))

            self.log("Objeto inserido", "success")
            return True

        except Exception as e:
            self.log("Erro ao inserir objeto: {}".format(e), "error")
            return False

    def _configurar_descricao(self) -> bool:
        """
        Configura descrição do processo.

        Verifica se descrição já está preenchida corretamente.
        Se não estiver, limpa e preenche com nova descrição.

        Returns:
            bool: True se configurou com sucesso
        """
        try:
            self.log("Configurando descricao...", "info")

            # Capturar descrição atual
            tela = self.controle.copiar_tela()
            if not tela:
                return False

            lin_ini, col_ini, lin_fim, col_fim = self.POSICAO_DESCRICAO
            descricao_atual = self.controle.extrair_texto(
                tela, lin_ini, col_ini, lin_fim, col_fim
            )

            if not descricao_atual:
                return False

            descricao_atual = descricao_atual.strip()
            descricao_esperada = self.descricao[:self.MAX_CARACTERES_DESCRICAO]
            campo_vazio = self.CARACTERE_VAZIO * self.MAX_CARACTERES_DESCRICAO

            self.log("Descricao atual: '{}...'".format(descricao_atual[:40]), "debug")
            self.log("Descricao esperada: '{}...'".format(descricao_esperada[:40]), "debug")

            # Caso 1: Descrição já está correta
            if descricao_atual == descricao_esperada:
                self.log("Descricao ja esta correta", "info")
                time.sleep(self._tempo_aleatorio(*self.TIMEOUT_CURTO))
                return self.terminal_conn.enviar_comando('{ENTER}')

            # Caso 2: Campo está vazio - apenas preencher
            elif descricao_atual == campo_vazio:
                self.log("Campo vazio - preenchendo...", "info")
                return self._preencher_descricao()

            # Caso 3: Descrição diferente - limpar e preencher
            else:
                self.log("Descricao diferente - limpando e preenchendo...", "info")
                if not self._limpar_campo_descricao():
                    return False
                return self._preencher_descricao()

        except Exception as e:
            self.log("Erro ao configurar descricao: {}".format(e), "error")
            return False

    def _limpar_campo_descricao(self) -> bool:
        """
        Limpa campo de descrição usando seleção de texto (CTRL+A + DEL).

        OTIMIZAÇÃO v2.0:
        - Antes: 3 ciclos × 60 DELs = 180 operações (~18-36 segundos)
        - Agora: CTRL+A + DEL = 2 operações (~0.5-1 segundo)
        - Ganho: ~97% de redução no tempo de limpeza

        Returns:
            bool: True se limpou com sucesso
        """
        try:
            self.log("Limpando campo de descrição (otimizado)...", "debug")

            # Aguardar antes de limpar
            time.sleep(self._tempo_aleatorio(*self.TIMEOUT_CURTO))

            # Selecionar todo o texto (CTRL+A)
            if not self.terminal_conn.enviar_comando('^a'):
                self.log("⚠️  Falha ao selecionar texto (CTRL+A)", "warning")
                return False

            time.sleep(self._tempo_aleatorio(0.1, 0.2))

            # Deletar texto selecionado
            if not self.terminal_conn.enviar_comando('{DEL}'):
                self.log("⚠️  Falha ao deletar texto selecionado", "warning")
                return False

            time.sleep(self._tempo_aleatorio(0.1, 0.2))

            self.log("✅ Campo limpo (0.5s vs 30s anterior)", "debug")
            return True

        except Exception as e:
            self.log("Erro ao limpar campo: {}".format(e), "error")
            return False

    def _preencher_descricao(self) -> bool:
        """
        Preenche campo com descrição.

        Returns:
            bool: True se preencheu com sucesso
        """
        try:
            self.log("Preenchendo descricao...", "debug")

            # Substituir espaços por {SPACE} para pywinauto
            descricao_formatada = self.descricao.replace(' ', '{SPACE}')

            time.sleep(self._tempo_aleatorio(*self.TIMEOUT_CURTO))

            if not self.terminal_conn.enviar_comando(descricao_formatada):
                return False

            time.sleep(self._tempo_aleatorio(*self.TIMEOUT_CURTO))

            # Confirmar
            if not self.terminal_conn.enviar_comando('{ENTER}'):
                return False

            self.log("Descricao preenchida", "debug")
            return True

        except Exception as e:
            self.log("Erro ao preencher descricao: {}".format(e), "error")
            return False

    def _confirmar_criacao(self) -> bool:
        """
        Confirma criação do processo.

        Returns:
            bool: True se confirmou com sucesso
        """
        try:
            self.log("Confirmando criacao...", "info")

            time.sleep(self._tempo_aleatorio(*self.TIMEOUT_MEDIO))

            # Verificar erro antes de confirmar
            erro = self._capturar_erro()
            if erro:
                self.log("Erro antes de confirmar: {}".format(erro), "error")
                return False

            # Confirmar com 'S'
            if not self.terminal_conn.enviar_comando(self.TECLA_CONFIRMAR):
                return False

            time.sleep(self._tempo_aleatorio(*self.TIMEOUT_CURTO))

            # ENTER
            if not self.terminal_conn.enviar_comando('{ENTER}'):
                return False

            time.sleep(self._tempo_aleatorio(*self.TIMEOUT_MEDIO))

            # ENTER novamente
            if not self.terminal_conn.enviar_comando('{ENTER}'):
                return False

            time.sleep(self._tempo_aleatorio(*self.TIMEOUT_MEDIO))

            self.log("Criacao confirmada", "success")
            return True

        except Exception as e:
            self.log("Erro ao confirmar: {}".format(e), "error")
            return False

    def _finalizar_processo(self) -> bool:
        """
        Finaliza processo e retorna ao menu principal.

        Returns:
            bool: True se finalizou com sucesso
        """
        try:
            self.log("Finalizando processo...", "info")

            # F3
            if not self.terminal_conn.enviar_comando('{F3}'):
                return False
            time.sleep(self._tempo_aleatorio(*self.TIMEOUT_MEDIO))

            # F2
            if not self.terminal_conn.enviar_comando('{F2}'):
                return False

            self.log("Processo finalizado", "success")
            return True

        except Exception as e:
            self.log("Erro ao finalizar: {}".format(e), "warning")
            return False

    # ===== MÉTODOS PRIVADOS - CAPTURA =====

    def _capturar_erro(self) -> Optional[str]:
        """
        Captura mensagem de erro da linha 24.

        Returns:
            str: Mensagem de erro ou None se não houver erro
        """
        try:
            tela = self.controle.copiar_tela()
            if not tela:
                return None

            lin_ini, col_ini, lin_fim, col_fim = self.POSICAO_ERRO
            mensagem = self.controle.extrair_texto(tela, lin_ini, col_ini, lin_fim, col_fim)

            if mensagem:
                mensagem = mensagem.strip()
                if mensagem:  # Se não estiver vazio
                    return mensagem

            return None

        except Exception as e:
            self.log("Erro ao capturar mensagem de erro: {}".format(e), "warning")
            return None

    def _capturar_dv(self) -> Optional[str]:
        """
        Captura DV (dígito verificador) do processo gerado pelo SIAPE.

        Returns:
            str: DV capturado ou None se erro
        """
        try:
            tela = self.controle.copiar_tela()
            if not tela:
                return None

            lin_ini, col_ini, lin_fim, col_fim = self.POSICAO_DV
            dv = self.controle.extrair_texto(tela, lin_ini, col_ini, lin_fim, col_fim)

            if dv:
                dv = dv.strip()
                if dv:  # Se não estiver vazio
                    return dv

            return None

        except Exception as e:
            self.log("Erro ao capturar DV: {}".format(e), "error")
            return None

    def _montar_processo_administrativo(self, novo_dv: str) -> str:
        """
        Monta número completo do processo administrativo.

        Formato: XXXXX.XXXXXX/YY-ZZ
        - XXXXX: parte1 (5 dígitos)
        - XXXXXX: parte2 (6 dígitos)
        - YY: parte3 (2 dígitos do ano)
        - ZZ: novo_dv (2 dígitos gerados pelo SIAPE)

        Args:
            novo_dv: Dígito verificador gerado pelo SIAPE (2 dígitos)

        Returns:
            str: Processo administrativo completo

        Examples:
            >>> # parte1="19975", parte2="043490", parte3="24", novo_dv="37"
            >>> self._montar_processo_administrativo("37")
            '19975.043490/24-37'
        """
        processo_adm = "{}.{}/{}-{}".format(
            self.processo_parte1,
            self.processo_parte2,
            self.processo_parte3,
            novo_dv
        )

        self.log("Processo administrativo montado: {}".format(processo_adm), "debug")
        return processo_adm

    # ===== MÉTODOS UTILITÁRIOS =====

    def _tempo_aleatorio(self, min_sec: float = 0.5, max_sec: float = 1.5) -> float:
        """
        Gera tempo aleatório para simular comportamento humano.

        Args:
            min_sec: Tempo mínimo em segundos
            max_sec: Tempo máximo em segundos

        Returns:
            float: Tempo aleatório
        """
        return random.uniform(min_sec, max_sec)

    def log(self, mensagem: str, nivel: str = "info"):
        """
        Registra log via callback ou print.

        Args:
            mensagem: Mensagem a registrar
            nivel: Nível do log (info, success, warning, error, debug)
        """
        if self.callback_log:
            self.callback_log(mensagem, nivel)
        else:
            prefixo = {
                "info": "INFO",
                "success": "SUCCESS",
                "warning": "WARNING",
                "error": "ERROR",
                "debug": "DEBUG"
            }.get(nivel, "LOG")
            print("[{}] {}".format(prefixo, mensagem))