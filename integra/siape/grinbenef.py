# -*- coding: utf-8 -*-
"""
Módulo: GrinbenefSiape
Descrição: Inclusão de benefícios retroativos no SIAPE usando comando GRINBENEF
Autor: INTEGRA Project
Data: 28/10/2025
Versão: 2.3 - Logs otimizados para experiência do usuário final

Funcionalidades:
- Inclusão de retroativos de benefícios no SIAPE
- Suporte a servidor ativo, aposentado, reformado
- Suporte a abono permanência (objeto 0099)
- Preenchimento automático de valores mensais
- Distribuição de cotas (pensão) - em desenvolvimento
- Tratamento robusto de erros

O que faz:
    Recebe dados de um processo (JSON) e:
    1. Acessa o comando GRINBENEF no SIAPE
    2. Informa o processo administrativo
    3. Seleciona o beneficiário
    4. Define período de processamento
    5. Preenche valores mensais (reais e centavos)
    6. Confirma o lançamento

    Nota: A impressão do comprovante deve ser feita em módulo separado.

Exemplo de uso:
    >>> inclusor = GrinbenefSiape(
    ...     terminal_conn=terminal,
    ...     dados_processo=dados_json,
    ...     callback_log=minha_funcao_log
    ... )
    >>> sucesso, erro = inclusor.incluir_modulo()
    >>> if erro:
    ...     print("Erro: {}".format(erro))
    ... else:
    ...     print("Inclusao concluida com sucesso!")
"""

import time
import random
from typing import Dict, List, Any, Optional, Tuple, Callable
from datetime import datetime
from pathlib import Path

from .Terminal3270Connection import Terminal3270Connection
from .ControleTerminal3270 import ControleTerminal3270
from ..comum.validacao import Validador


class GrinbenefSiape:
    """
    Gerencia inclusão de benefícios retroativos no SIAPE.

    Recebe dados estruturados (JSON) de um processo e executa a inclusão
    automática no sistema SIAPE via Terminal 3270, preenchendo todos os
    campos necessários.

    Nota: A impressão do comprovante deve ser feita em módulo separado.

    Attributes:
        terminal_conn: Conexão com Terminal 3270
        dados_processo: Dicionário com dados completos do processo
        callback_log: Função de callback para logs (mensagem, nivel)
        controle: Instância de ControleTerminal3270

    Example:
        >>> inclusor = GrinbenefSiape(terminal, dados, print_log)
        >>> sucesso, erro = inclusor.incluir_modulo()
        >>> print("Sucesso!" if sucesso else "Erro: {}".format(erro))
    """

    # ===== CONSTANTES =====

    # Comandos
    COMANDO_GRINBENEF = '>GRINBENEF'
    TECLA_CONFIRMAR = 'S'
    TECLA_CIENTE = 'C'
    TECLA_SELECIONAR = 'X'

    # Posições na tela
    POSICAO_ERRO = (24, 2, 24, 80)

    # Mapeamento de meses
    ORDEM_MESES = {
        'JAN': 1, 'FEV': 2, 'MAR': 3, 'ABR': 4, 'MAI': 5, 'JUN': 6,
        'JUL': 7, 'AGO': 8, 'SET': 9, 'OUT': 10, 'NOV': 11, 'DEZ': 12
    }

    # Timeouts
    TIMEOUT_CURTO = (0.3, 0.7)
    TIMEOUT_MEDIO = (0.8, 1.5)
    TIMEOUT_LONGO = (1.5, 2.5)

    # Situações funcionais que exigem confirmação com 'C'
    SITUACOES_COM_CIENTE = ['APOSENTADO', 'APOSENTADA', 'SERVIDOR', 'SERVIDORA', 'REFORMADO']

    def __init__(
            self,
            terminal_conn: Terminal3270Connection,
            dados_processo: Dict[str, Any],
            callback_log: Optional[Callable[[str, str], None]] = None
    ):
        """
        Inicializa o inclusor de benefícios.

        Args:
            terminal_conn: Conexão ativa com Terminal 3270
            dados_processo: Dicionário com dados do processo (estrutura JSON)
            callback_log: Função para logging (mensagem, nivel)

        Raises:
            ValueError: Se dados_processo não contiver campos obrigatórios
        """
        self.terminal_conn = terminal_conn
        self.dados_processo = dados_processo
        self.callback_log = callback_log

        # Validar dados obrigatórios
        self._validar_dados_obrigatorios()

        # Controle de terminal
        self.controle = ControleTerminal3270(callback_log=callback_log)

    # ===== MÉTODOS PÚBLICOS =====

    def incluir_modulo(self) -> Tuple[bool, Optional[str]]:
        """
        Executa o processo completo de inclusão de benefício no GRINBENEF.

        Fluxo completo:
        1. Acesso ao GRINBENEF
        2. Informação do processo administrativo
        3. Seleção do beneficiário
        4. Informação do período
        5. Preenchimento de valores mensais
        6. Confirmação do lançamento
        7. Seleção de beneficiários (se pensão)
        8. Distribuição de cotas (se pensão)

        Nota: A impressão do comprovante deve ser feita em módulo separado.

        Returns:
            tuple: (sucesso, erro)
                - sucesso: True se operação bem-sucedida, False se falha
                - erro: Mensagem de erro se falha, None se sucesso

        Examples:
            >>> sucesso, erro = inclusor.incluir_modulo()
            >>> if erro:
            ...     print("Falha: {}".format(erro))
            ... else:
            ...     print("Inclusao concluida com sucesso!")
        """
        inicio = time.time()

        try:
            self.log("=" * 60, "info")
            self.log("🔄 INICIANDO LANÇAMENTO EM MÓDULO - GRINBENEF", "info")
            self.log("=" * 60, "info")

            # Etapa 1: Acessar GRINBENEF
            if not self._acessar_grinbenef():
                erro = self._capturar_erro()
                return False, erro or "Falha ao acessar GRINBENEF"

            # Etapa 2: Informar processo administrativo
            if not self._informar_processo_administrativo():
                erro = self._capturar_erro()
                self._sair_telas()
                return False, erro or "Falha ao informar processo"

            # Etapa 3: Selecionar beneficiário
            sucesso, erro = self._selecionar_beneficiario()
            if not sucesso:
                self._sair_telas()
                return False, erro or "Falha ao selecionar beneficiario"

            # Etapa 4: Informar período
            if not self._informar_periodo():
                erro = self._capturar_erro()
                self._sair_telas()
                return False, erro or "Falha ao informar periodo"

            # Etapa 5: Preencher valores mensais
            if not self._preencher_valores_mensais():
                erro = self._capturar_erro()
                self._sair_telas()
                return False, erro or "Falha ao preencher valores mensais"

            # Etapa 6: Confirmar lançamento
            if not self._confirmar_lancamento():
                erro = self._capturar_erro()
                self._sair_telas()
                return False, erro or "Falha ao confirmar lancamento"

            # Etapa 7: Selecionar beneficiários de pensão (se aplicável)
            if not self._selecionar_beneficiarios_pensao():
                self.log("⚠ Sem beneficiários de pensão para selecionar", "debug")

            # Etapa 8: Distribuir cotas (se aplicável)
            if not self._distribuir_cotas():
                self.log("⚠ Sem cotas para distribuir", "debug")

            tempo_decorrido = time.time() - inicio
            self.log("=" * 60, "success")
            self.log("✅ LANÇAMENTO CONCLUÍDO COM SUCESSO!", "success")
            self.log("   Tempo total: {:.2f}s".format(tempo_decorrido), "success")
            self.log("=" * 60, "success")

            return True, None

        except Exception as e:
            self.log("❌ Erro inesperado: {}".format(str(e)), "error")
            import traceback
            self.log(traceback.format_exc(), "error")
            self._sair_telas()
            return False, str(e)

    # ===== MÉTODOS PRIVADOS - VALIDAÇÃO =====

    def _validar_dados_obrigatorios(self) -> None:
        """
        Valida se o dicionário possui campos obrigatórios.

        Raises:
            ValueError: Se faltar algum campo obrigatório
        """
        campos_obrigatorios = [
            'processo', 'beneficiario', 'pagamento',
            'valores_mensais', 'periodo'
        ]

        for campo in campos_obrigatorios:
            if campo not in self.dados_processo:
                raise ValueError(
                    "Campo obrigatorio ausente: {}".format(campo)
                )

    # ===== MÉTODOS PRIVADOS - EXTRAÇÃO DE DADOS =====

    def _extrair_processo_administrativo(self) -> Dict[str, str]:
        """
        Extrai componentes do processo administrativo.

        Returns:
            dict: Componentes do processo (unidade, identificador, ano, digito)
        """
        proc_adm = self.dados_processo['processo']['administrativo']
        # Formato: "14022.014588/24-40"
        partes = proc_adm.replace('.', '/').replace('-', '/').split('/')

        return {
            'unidade': partes[0].zfill(5),
            'identificador': partes[1].zfill(6),
            'ano': partes[2].zfill(2),
            'digito': partes[3].zfill(2)
        }

    def _obter_objeto_pagamento(self) -> str:
        """Obtém código do objeto de pagamento."""
        return self.dados_processo['pagamento']['objeto']

    def _obter_matricula_servidor(self) -> str:
        """
        Obtém matrícula SIAPE do servidor/beneficiário.
        
        LÓGICA ESPECIAL PARA PENSIONISTA:
        - Se situação funcional = PENSIONISTA → usa matrícula do INSTITUIDOR
        - Caso contrário → usa matrícula do beneficiário
        
        Returns:
            str: Matrícula com 7 dígitos (zeros à esquerda)
        """
        situacao = self._obter_situacao_funcional()
        
        # ✅ PENSIONISTA: Usar matrícula do instituidor
        if situacao == 'PENSIONISTA':
            matricula_inst = self.dados_processo.get('instituidor', {}).get('siape', '')
            if matricula_inst:
                self.log("✅ Pensionista detectado - usando matrícula do instituidor: {}".format(matricula_inst), "info")
                return str(matricula_inst).zfill(7)
            else:
                self.log("⚠️ Pensionista sem matrícula do instituidor - usando matrícula do beneficiário", "warning")
        
        # ✅ DEMAIS SITUAÇÕES: Usar matrícula do beneficiário
        return str(self.dados_processo['beneficiario']['siape']).zfill(7)

    def _obter_nome_servidor(self) -> str:
        """Obtém nome do servidor/beneficiário."""
        return self.dados_processo['beneficiario']['nome']

    def _obter_situacao_funcional(self) -> str:
        """Obtém situação funcional em maiúsculas."""
        return self.dados_processo['beneficiario']['situacao_funcional'].upper()

    def _preparar_valores_mensais(self) -> Dict[str, Dict[str, Dict[str, str]]]:
        """
        Prepara estrutura de valores mensais organizada por ano e mês.

        IMPORTANTE: Centavos devem sempre ter 2 dígitos com zero à esquerda.

        Exemplos:
        - 06 (correto) → não "6"
        - 00 (correto) → não "0"
        - 33 (correto) → OK
        - 61 (correto) → OK

        Returns:
            dict: {ano: {mes: {'antes': reais_str, 'depois': centavos_str}}}
        """
        valores_organizados = {}

        for item in self.dados_processo['valores_mensais']:
            ano = str(item['ano'])
            mes = item['mes'].lower()

            if ano not in valores_organizados:
                valores_organizados[ano] = {}

            # ✅ CORREÇÃO CRÍTICA: Garantir que centavos tenha sempre 2 dígitos
            # Converter para int primeiro (normaliza) e depois zfill(2)
            valor_reais_int = int(item['valor_reais'])
            valor_centavos_int = int(item['valor_centavos'])

            valores_organizados[ano][mes] = {
                'antes': str(valor_reais_int),  # Reais: "174"
                'depois': str(valor_centavos_int).zfill(2)  # Centavos: "06" (não "6"!)
            }

        return valores_organizados

    def _obter_periodo_processamento(self) -> Tuple[str, str, str, str]:
        """
        Obtém período inicial e final.

        Returns:
            tuple: (mes_inicio, ano_inicio, mes_fim, ano_fim)
        """
        periodo = self.dados_processo['periodo']

        return (
            periodo['mes_inicial'].lower(),
            str(periodo['ano_inicial']),
            periodo['mes_final'].lower(),
            str(periodo['ano_final'])
        )

    def _verificar_maior_cinco_anos(self) -> bool:
        """
        Verifica se período > 5 anos (62 meses).

        Usa validação centralizada do módulo validacao.py.

        Returns:
            bool: True se período >= 62 meses
        """
        periodo = self.dados_processo['periodo']
        return Validador.validar_periodo_maior_cinco_anos(
            periodo['mes_inicial'],
            str(periodo['ano_inicial']),
            periodo['mes_final'],
            str(periodo['ano_final'])
        )

    # ===== MÉTODOS PRIVADOS - FLUXO PRINCIPAL =====

    def _acessar_grinbenef(self) -> bool:
        """
        Acessa tela do GRINBENEF no SIAPE.

        Returns:
            bool: True se acesso bem-sucedido
        """
        try:
            self.log("🔄 Acessando módulo GRINBENEF...", "info")

            time.sleep(self._tempo_aleatorio(*self.TIMEOUT_MEDIO))

            if not self.terminal_conn.enviar_comando(self.COMANDO_GRINBENEF):
                return False

            time.sleep(self._tempo_aleatorio(*self.TIMEOUT_CURTO))

            if not self.terminal_conn.enviar_comando('{ENTER}'):
                return False

            time.sleep(self._tempo_aleatorio(*self.TIMEOUT_MEDIO))

            self.log("✅ Módulo GRINBENEF acessado", "success")
            return True

        except Exception as e:
            self.log("❌ Erro ao acessar GRINBENEF: {}".format(e), "error")
            return False

    def _informar_processo_administrativo(self) -> bool:
        """
        Informa número do processo administrativo.

        Returns:
            bool: True se informou com sucesso
        """
        try:
            processo = self._extrair_processo_administrativo()

            self.log("🔄 Informando processo administrativo...", "info")
            self.log("   Processo: {}.{}/{}-{}".format(
                processo['unidade'], processo['identificador'],
                processo['ano'], processo['digito']
            ), "info")

            time.sleep(self._tempo_aleatorio(*self.TIMEOUT_MEDIO))

            # Unidade
            if not self.terminal_conn.enviar_comando(processo['unidade']):
                return False
            time.sleep(self._tempo_aleatorio(*self.TIMEOUT_CURTO))

            # Identificador
            if not self.terminal_conn.enviar_comando(processo['identificador']):
                return False
            time.sleep(self._tempo_aleatorio(*self.TIMEOUT_CURTO))

            # Ano
            if not self.terminal_conn.enviar_comando(processo['ano']):
                return False
            time.sleep(self._tempo_aleatorio(*self.TIMEOUT_CURTO))

            # Dígito
            if not self.terminal_conn.enviar_comando(processo['digito']):
                return False
            time.sleep(self._tempo_aleatorio(*self.TIMEOUT_CURTO))

            # Confirmar
            if not self.terminal_conn.enviar_comando('{ENTER}'):
                return False

            time.sleep(self._tempo_aleatorio(*self.TIMEOUT_MEDIO))

            self.log("✅ Processo informado", "success")
            return True

        except Exception as e:
            self.log("❌ Erro ao informar processo: {}".format(e), "error")
            return False

    def _selecionar_beneficiario(self) -> Tuple[bool, Optional[str]]:
        """
        Seleciona beneficiário no sistema.

        Returns:
            tuple: (sucesso, erro)
        """
        objeto = self._obter_objeto_pagamento()

        if objeto == '0099':
            return self._selecionar_beneficiario_abono()
        else:
            return self._selecionar_beneficiario_padrao()

    def _selecionar_beneficiario_padrao(self) -> Tuple[bool, Optional[str]]:
        """
        Seleciona beneficiário informando matrícula.

        Returns:
            tuple: (sucesso, erro)
        """
        try:
            matricula = self._obter_matricula_servidor()
            nome = self._obter_nome_servidor()

            self.log("🔄 Localizando beneficiário...", "info")
            self.log("   SIAPE: {}".format(matricula), "info")
            self.log("   Nome: {}".format(nome), "info")

            time.sleep(self._tempo_aleatorio(*self.TIMEOUT_MEDIO))

            if not self.terminal_conn.enviar_comando(matricula):
                return False, "Falha ao enviar matricula"

            time.sleep(self._tempo_aleatorio(*self.TIMEOUT_CURTO))

            if not self.terminal_conn.enviar_comando('{ENTER}'):
                return False, "Falha ao confirmar matricula"

            time.sleep(self._tempo_aleatorio(*self.TIMEOUT_MEDIO))

            # Verificar erro
            erro = self._capturar_erro()
            if erro:
                self.log("❌ Erro ao selecionar: {}".format(erro), "error")
                return False, erro

            self.log("✅ Beneficiário localizado", "success")
            return True, None

        except Exception as e:
            self.log("❌ Erro ao selecionar beneficiario: {}".format(e), "error")
            return False, str(e)

    def _selecionar_beneficiario_abono(self) -> Tuple[bool, Optional[str]]:
        """
        Seleciona beneficiário para Abono Permanência (busca por nome).

        Returns:
            tuple: (sucesso, erro)
        """
        try:
            nome = self._obter_nome_servidor()
            self.log("🔄 Selecionando por nome (Abono Permanência)...", "info")
            self.log("   Nome: {}".format(nome), "info")

            time.sleep(self._tempo_aleatorio(*self.TIMEOUT_CURTO))

            # Pula para campo de nome
            if not self.terminal_conn.enviar_comando('{TAB}'):
                return False, "Falha ao navegar para campo nome"

            time.sleep(self._tempo_aleatorio(*self.TIMEOUT_CURTO))

            if not self.terminal_conn.enviar_comando('{TAB}'):
                return False, "Falha ao navegar para campo nome"

            time.sleep(self._tempo_aleatorio(*self.TIMEOUT_CURTO))

            # Digita nome com espaços
            nome_formatado = nome.replace(' ', '{SPACE}')
            if not self.terminal_conn.enviar_comando(nome_formatado):
                return False, "Falha ao digitar nome"

            time.sleep(self._tempo_aleatorio(*self.TIMEOUT_CURTO))

            if not self.terminal_conn.enviar_comando('{ENTER}'):
                return False, "Falha ao confirmar nome"

            time.sleep(self._tempo_aleatorio(*self.TIMEOUT_LONGO))

            # Buscar e selecionar na lista
            matricula = self._obter_matricula_servidor()[1:]  # Remove primeiro dígito
            sucesso, erro = self._buscar_e_selecionar_na_lista(matricula)

            if sucesso:
                self.log("✅ Beneficiário selecionado", "success")

            return sucesso, erro

        except Exception as e:
            self.log("❌ Erro ao selecionar abono: {}".format(e), "error")
            return False, str(e)

    def _buscar_texto_na_tela(self, texto_busca: str) -> Optional[int]:
        """
        Busca texto na tela e retorna a linha onde foi encontrado.

        Varre a tela linha por linha procurando o texto.
        Usa apenas self.controle seguindo padrão GriaproAdm.

        Args:
            texto_busca: Texto a localizar

        Returns:
            int: Número da linha onde encontrou (1-24) ou None se não encontrou
        """
        try:
            tela = self.controle.copiar_tela()
            if not tela:
                return None

            # Varre todas as linhas da tela (1 a 24)
            for linha in range(1, 25):
                # Extrai texto da linha inteira (colunas 1 a 80)
                texto_linha = self.controle.extrair_texto(tela, linha, 1, linha, 80)

                if texto_linha and texto_busca in texto_linha:
                    return linha

            return None

        except Exception as e:
            self.log("❌ Erro ao buscar texto na tela: {}".format(e), "error")
            return None

    def _buscar_e_selecionar_na_lista(self, texto_busca: str) -> Tuple[bool, Optional[str]]:
        """
        Busca e seleciona item em lista do terminal.

        Usa apenas self.controle seguindo padrão GriaproAdm.

        Args:
            texto_busca: Texto a localizar

        Returns:
            tuple: (sucesso, erro)
        """
        try:
            # Busca texto na tela
            linha = self._buscar_texto_na_tela(texto_busca)

            if not linha:
                return False, "Beneficiario nao encontrado"

            # Navega até a linha (assumindo que linha 8 é a primeira da lista)
            num_tabs = linha - 8

            if num_tabs > 0:
                comando = '{{TAB {}}}'.format(num_tabs)

                if not self.terminal_conn.enviar_comando(comando):
                    return False, "Falha ao navegar na lista"

                time.sleep(self._tempo_aleatorio(*self.TIMEOUT_CURTO))

            # Seleciona
            if not self.terminal_conn.enviar_comando(self.TECLA_SELECIONAR):
                return False, "Falha ao selecionar item"

            time.sleep(self._tempo_aleatorio(*self.TIMEOUT_CURTO))

            if not self.terminal_conn.enviar_comando('{ENTER}'):
                return False, "Falha ao confirmar selecao"

            time.sleep(self._tempo_aleatorio(*self.TIMEOUT_MEDIO))

            return True, None

        except Exception as e:
            self.log("❌ Erro na busca: {}".format(e), "error")
            return False, str(e)

    def _informar_periodo(self) -> bool:
        """
        Informa período de processamento.

        Returns:
            bool: True se informou com sucesso
        """
        try:
            mes_ini, ano_ini, mes_fim, ano_fim = self._obter_periodo_processamento()

            self.log("🔄 Informando período de processamento...", "info")
            self.log("   Período: {}/{} a {}/{}".format(
                mes_ini.upper(), ano_ini, mes_fim.upper(), ano_fim
            ), "info")

            time.sleep(self._tempo_aleatorio(*self.TIMEOUT_MEDIO))

            # Confirmar tela anterior (se necessário)
            if not self.terminal_conn.enviar_comando('{ENTER}'):
                return False

            time.sleep(self._tempo_aleatorio(*self.TIMEOUT_CURTO))

            # Mês inicial
            if not self.terminal_conn.enviar_comando(mes_ini):
                return False
            time.sleep(self._tempo_aleatorio(*self.TIMEOUT_CURTO))

            # Ano inicial
            if not self.terminal_conn.enviar_comando(ano_ini):
                return False
            time.sleep(self._tempo_aleatorio(*self.TIMEOUT_CURTO))

            # Mês final
            if not self.terminal_conn.enviar_comando(mes_fim):
                return False
            time.sleep(self._tempo_aleatorio(*self.TIMEOUT_CURTO))

            # Ano final
            if not self.terminal_conn.enviar_comando(ano_fim):
                return False

            time.sleep(self._tempo_aleatorio(*self.TIMEOUT_MEDIO))

            # Confirmar
            if not self.terminal_conn.enviar_comando('{ENTER}'):
                return False

            time.sleep(self._tempo_aleatorio(*self.TIMEOUT_MEDIO))

            # Verificar se período > 5 anos
            maior_cinco = self._verificar_maior_cinco_anos()

            if maior_cinco:
                self.log("⚠ Período superior a 5 anos - confirmando...", "warning")

                if not self.terminal_conn.enviar_comando(self.TECLA_CONFIRMAR):
                    return False
                time.sleep(self._tempo_aleatorio(*self.TIMEOUT_MEDIO))

                if not self.terminal_conn.enviar_comando('{ENTER}'):
                    return False
                time.sleep(self._tempo_aleatorio(*self.TIMEOUT_MEDIO))

                if not self.terminal_conn.enviar_comando(self.TECLA_CONFIRMAR):
                    return False
                time.sleep(self._tempo_aleatorio(*self.TIMEOUT_MEDIO))
            else:
                # Verificar erro
                erro = self._capturar_erro()
                if erro:
                    self.log("❌ Erro no periodo: {}".format(erro), "error")
                    return False

                if not self.terminal_conn.enviar_comando(self.TECLA_CONFIRMAR):
                    return False
                time.sleep(self._tempo_aleatorio(*self.TIMEOUT_MEDIO))

            # Confirmar novamente
            if not self.terminal_conn.enviar_comando('{ENTER}'):
                return False

            time.sleep(self._tempo_aleatorio(*self.TIMEOUT_MEDIO))

            # Verificar erro final
            erro = self._capturar_erro()
            if erro:
                self.log("❌ Erro apos confirmar periodo: {}".format(erro), "error")
                return False

            self.log("✅ Período informado", "success")
            return True

        except Exception as e:
            self.log("❌ Erro ao informar periodo: {}".format(e), "error")
            return False

    def _preencher_valores_mensais(self) -> bool:
        """
        Preenche valores mensais de reais e centavos.

        OTIMIZAÇÃO: Logs apenas a cada 25% do progresso + resumo final.

        Returns:
            bool: True se preencheu com sucesso
        """
        try:
            valores = self._preparar_valores_mensais()
            total_meses = len(self.dados_processo['valores_mensais'])

            self.log("", "info")
            self.log("🔄 Preenchendo {} meses de valores...".format(total_meses), "info")

            contador = 0
            progresso_anterior = 0  # Para logs de progresso

            for ano in sorted(valores.keys()):
                meses_ordenados = sorted(
                    valores[ano].keys(),
                    key=lambda m: self.ORDEM_MESES.get(m.upper(), 99)
                )

                for mes in meses_ordenados:
                    valor_reais = valores[ano][mes]['antes']
                    valor_centavos = valores[ano][mes]['depois']

                    # ✅ CORREÇÃO: Valores já vêm como string com formato correto
                    # reais: "174"
                    # centavos: "06" (com zero à esquerda!)

                    time.sleep(self._tempo_aleatorio(*self.TIMEOUT_CURTO))

                    # Valor em reais
                    if not self.terminal_conn.enviar_comando(valor_reais):
                        return False

                    time.sleep(self._tempo_aleatorio(0.1, 0.2))

                    # TAB para próximo campo
                    if not self.terminal_conn.enviar_comando('{TAB}'):
                        return False

                    time.sleep(self._tempo_aleatorio(0.1, 0.2))

                    # Valor em centavos (com zero à esquerda garantido!)
                    if not self.terminal_conn.enviar_comando(valor_centavos):
                        return False

                    contador += 1

                    # ✅ Log de progresso a cada 25%
                    progresso_atual = int((contador / total_meses) * 100)
                    if progresso_atual >= progresso_anterior + 25:
                        self.log("   ▶ Progresso: {}% ({}/{} meses)".format(
                            progresso_atual, contador, total_meses
                        ), "info")
                        progresso_anterior = progresso_atual

                    # A cada 10 registros, navega para próxima tela
                    if contador % 10 == 0:
                        time.sleep(self._tempo_aleatorio(*self.TIMEOUT_CURTO))

                        if not self.terminal_conn.enviar_comando('{F8}'):
                            return False
                        time.sleep(self._tempo_aleatorio(*self.TIMEOUT_CURTO))

                        if not self.terminal_conn.enviar_comando('{F8}'):
                            return False
                        time.sleep(self._tempo_aleatorio(*self.TIMEOUT_CURTO))

            # Log final
            self.log("", "success")
            self.log("✅ Valores preenchidos: {} meses processados".format(contador), "success")

            time.sleep(self._tempo_aleatorio(*self.TIMEOUT_MEDIO))

            # Confirmar valores
            if not self.terminal_conn.enviar_comando('{ENTER}'):
                return False

            time.sleep(self._tempo_aleatorio(*self.TIMEOUT_CURTO))

            if not self.terminal_conn.enviar_comando('{ENTER}'):
                return False

            time.sleep(self._tempo_aleatorio(*self.TIMEOUT_MEDIO))

            return True

        except Exception as e:
            self.log("❌ Erro ao preencher valores: {}".format(e), "error")
            return False

    def _confirmar_lancamento(self) -> bool:
        """
        Confirma lançamento conforme situação funcional.

        Returns:
            bool: True se confirmou com sucesso
        """
        try:
            situacao = self._obter_situacao_funcional()
            self.log("🔄 Confirmando lançamento...", "info")
            self.log("   Situação: {}".format(situacao), "info")
            
            time.sleep(self._tempo_aleatorio(*self.TIMEOUT_MEDIO))

            situacao = situacao.upper()
            
            # ✅ VERIFICAR SE HÁ PENSIONISTAS (independente de objeto/situação)
            tem_pensionistas = self._verificar_tem_pensionistas()

            if situacao in self.SITUACOES_COM_CIENTE:
                # Servidor, Aposentado, Reformado (sem pensionistas)
                
                # Confirmar com 'C' (Ciente)
                if not self.terminal_conn.enviar_comando(self.TECLA_CIENTE):
                    return False

                time.sleep(self._tempo_aleatorio(*self.TIMEOUT_CURTO))

                if not self.terminal_conn.enviar_comando('{ENTER}'):
                    return False

                time.sleep(self._tempo_aleatorio(*self.TIMEOUT_LONGO))

                # ✅ Sair das telas após confirmação
                # F3 → Sai da tela de confirmação
                if not self.terminal_conn.enviar_comando('{F3}'):
                    return False

                time.sleep(self._tempo_aleatorio(*self.TIMEOUT_LONGO))

                # F3 → Sai da tela de valores
                if not self.terminal_conn.enviar_comando('{F3}'):
                    return False

                time.sleep(self._tempo_aleatorio(*self.TIMEOUT_LONGO))

                # F3 → Sai do GRINBENEF
                if not self.terminal_conn.enviar_comando('{F3}'):
                    return False

                time.sleep(self._tempo_aleatorio(*self.TIMEOUT_MEDIO))

                # F2 → Retorna ao menu principal (COMANDO)
                if not self.terminal_conn.enviar_comando('{F2}'):
                    return False

                time.sleep(self._tempo_aleatorio(*self.TIMEOUT_MEDIO))

            elif situacao == 'INSTITUIDOR' or tem_pensionistas:
                # ✅ FLUXO PENSIONISTA: Pode acontecer em QUALQUER objeto
                self.log("", "info")
                self.log("🔄 Fluxo de pensionista detectado", "info")
                
                # Navegar com ENTER até tela de seleção
                if not self.terminal_conn.enviar_comando('{ENTER}'):
                    return False
                
                time.sleep(self._tempo_aleatorio(*self.TIMEOUT_MEDIO))
                
                # Selecionar pensionista(s) na tela
                if not self._selecionar_pensionistas():
                    return False
                
                # Lançar cota parte
                if not self._lancar_cota_parte():
                    return False
                
                # Confirmar com 'C'
                if not self.terminal_conn.enviar_comando(self.TECLA_CIENTE):
                    return False
                
                time.sleep(self._tempo_aleatorio(*self.TIMEOUT_CURTO))
                
                if not self.terminal_conn.enviar_comando('{ENTER}'):
                    return False
                
                time.sleep(self._tempo_aleatorio(*self.TIMEOUT_LONGO))
                
                # ✅ Sair das telas após confirmação
                # F3 → Sai da tela de confirmação
                if not self.terminal_conn.enviar_comando('{F3}'):
                    return False
                
                time.sleep(self._tempo_aleatorio(*self.TIMEOUT_LONGO))
                
                # F3 → Sai da tela de valores
                if not self.terminal_conn.enviar_comando('{F3}'):
                    return False
                
                time.sleep(self._tempo_aleatorio(*self.TIMEOUT_LONGO))
                
                # F3 → Sai do GRINBENEF
                if not self.terminal_conn.enviar_comando('{F3}'):
                    return False
                
                time.sleep(self._tempo_aleatorio(*self.TIMEOUT_MEDIO))
                
                # F2 → Retorna ao menu principal (COMANDO)
                if not self.terminal_conn.enviar_comando('{F2}'):
                    return False
                
                time.sleep(self._tempo_aleatorio(*self.TIMEOUT_MEDIO))

            time.sleep(self._tempo_aleatorio(*self.TIMEOUT_MEDIO))

            self.log("✅ Lançamento confirmado", "success")
            return True

        except Exception as e:
            self.log("❌ Erro ao confirmar: {}".format(e), "error")
            return False

    def _selecionar_pensionistas(self) -> bool:
        """
        Seleciona pensionista(s) na tela 'BENEFICIÁRIOS DE PENSÃO'.
        
        Busca pela matrícula do beneficiário na lista e marca com 'X'.
        Suporta múltiplos pensionistas (objeto 0099).
        
        Returns:
            bool: True se selecionou com sucesso
        """
        try:
            self.log("🔍 Selecionando pensionista(s)...", "info")
            
            # Obter matrícula(s) do(s) pensionista(s)
            matriculas_pensionistas = self._obter_matriculas_pensionistas()
            
            if not matriculas_pensionistas:
                self.log("❌ Nenhuma matrícula de pensionista encontrada", "error")
                return False
            
            self.log("   → {} pensionista(s) para selecionar".format(len(matriculas_pensionistas)), "info")
            
            # Resetar cursor para início da lista
            if not self.terminal_conn.enviar_comando('{F2}'):
                return False
            
            time.sleep(self._tempo_aleatorio(*self.TIMEOUT_CURTO))
            
            # Buscar e marcar cada pensionista
            linha_inicial = 10  # Linha onde começa a lista
            max_linhas = 15     # Máximo de linhas para verificar
            espacos_branco = " " * 8
            
            pensionistas_encontrados = []
            
            for iteracao in range(max_linhas):
                # Resetar cursor
                if not self.terminal_conn.enviar_comando('{F2}'):
                    return False
                
                time.sleep(self._tempo_aleatorio(0.1, 0.2))
                
                # Avançar para linha correta
                for _ in range(iteracao):
                    if not self.terminal_conn.enviar_comando('{TAB}'):
                        return False
                    time.sleep(self._tempo_aleatorio(0.05, 0.1))
                
                # Capturar matrícula na linha
                tela = self.controle.copiar_tela()
                if not tela:
                    continue
                
                linha_atual = linha_inicial + iteracao
                matricula_tela = self.controle.extrair_texto(
                    tela, linha_atual, 6, linha_atual, 13
                ).strip()
                
                # Verificar se encontrou espaços em branco (fim da lista)
                if matricula_tela == espacos_branco or not matricula_tela:
                    self.log("   → Fim da lista alcançado", "debug")
                    break
                
                # Verificar se é um dos pensionistas
                if matricula_tela in matriculas_pensionistas:
                    self.log("   ✓ Pensionista encontrado: {}".format(matricula_tela), "info")
                    
                    # Marcar com 'X'
                    if not self.terminal_conn.enviar_comando(self.TECLA_SELECIONAR):
                        return False
                    
                    pensionistas_encontrados.append(matricula_tela)
                    
                    # Se já encontrou todos, pode parar
                    if len(pensionistas_encontrados) == len(matriculas_pensionistas):
                        break
            
            # Validar se encontrou todos
            if len(pensionistas_encontrados) != len(matriculas_pensionistas):
                faltantes = set(matriculas_pensionistas) - set(pensionistas_encontrados)
                self.log("❌ Pensionista(s) não encontrado(s): {}".format(", ".join(faltantes)), "error")
                return False
            
            self.log("✅ {} pensionista(s) selecionado(s)".format(len(pensionistas_encontrados)), "success")
            
            time.sleep(self._tempo_aleatorio(*self.TIMEOUT_MEDIO))
            
            # Confirmar seleção
            if not self.terminal_conn.enviar_comando('{ENTER}'):
                return False
            
            time.sleep(self._tempo_aleatorio(*self.TIMEOUT_MEDIO))
            
            return True
            
        except Exception as e:
            self.log("❌ Erro ao selecionar pensionistas: {}".format(e), "error")
            return False
    
    def _lancar_cota_parte(self) -> bool:
        """
        Lança cota parte para pensionista(s).
        
        Para pensionistas, sempre usa 100,00 (cota_esquerda=100, cota_direita=00).
        Para objeto 0099, distribui conforme dados do processo.
        
        Returns:
            bool: True se lançou com sucesso
        """
        try:
            self.log("💰 Lançando cota parte...", "info")
            
            # Obter dados de cota parte
            cotas = self._obter_cotas_pensionistas()
            
            if not cotas:
                self.log("❌ Dados de cota parte não encontrados", "error")
                return False
            
            self.log("   → {} cota(s) para lançar".format(len(cotas)), "info")
            
            # Lançar cada cota
            linha_inicial = 10
            espacos_branco = " " * 8
            
            for iteracao in range(len(cotas) + 5):  # +5 para margem de segurança
                # Capturar matrícula na linha atual
                tela = self.controle.copiar_tela()
                if not tela:
                    continue
                
                linha_atual = linha_inicial + iteracao
                matricula_tela = self.controle.extrair_texto(
                    tela, linha_atual, 4, linha_atual, 11
                ).strip()
                
                # Verificar se encontrou espaços em branco (fim da lista)
                if matricula_tela == espacos_branco or not matricula_tela:
                    self.log("   → Fim da lista de cotas alcançado", "debug")
                    break
                
                # Verificar se tem cota para esta matrícula
                if matricula_tela in cotas:
                    cota_esq = cotas[matricula_tela]['esquerda']
                    cota_dir = cotas[matricula_tela]['direita']
                    
                    # ✅ PADDING: Garantir 3 dígitos no campo inteiro (025, 100, 050)
                    cota_esq_padded = str(cota_esq).zfill(3)
                    
                    # ✅ PADDING: Garantir 2 dígitos no campo decimal (00, 50)
                    cota_dir_padded = str(cota_dir).zfill(2)
                    
                    self.log("   → Matrícula {}: {},{} %".format(
                        matricula_tela, cota_esq_padded, cota_dir_padded
                    ), "info")
                    
                    # Lançar parte inteira (3 dígitos)
                    if not self.terminal_conn.enviar_comando(cota_esq_padded):
                        return False
                    
                    time.sleep(self._tempo_aleatorio(0.1, 0.2))
                    
                    # ✅ CORREÇÃO: Não enviar TAB manual!
                    # Terminal 3270 faz auto-tab quando campo (3 dígitos) é preenchido
                    
                    # Lançar parte decimal (2 dígitos)
                    if not self.terminal_conn.enviar_comando(cota_dir_padded):
                        return False
                    
                    time.sleep(self._tempo_aleatorio(0.1, 0.2))
                    
                    # TAB para próxima linha (apenas após campo decimal)
                    if not self.terminal_conn.enviar_comando('{TAB}'):
                        return False
                    
                else:
                    # Pular linha (TAB duas vezes)
                    if not self.terminal_conn.enviar_comando('{TAB}'):
                        return False
                    
                    time.sleep(self._tempo_aleatorio(0.05, 0.1))
                    
                    if not self.terminal_conn.enviar_comando('{TAB}'):
                        return False
            
            self.log("✅ Cotas lançadas com sucesso", "success")
            
            time.sleep(self._tempo_aleatorio(*self.TIMEOUT_MEDIO))
            
            # Confirmar lançamento
            if not self.terminal_conn.enviar_comando('{ENTER}'):
                return False
            
            time.sleep(self._tempo_aleatorio(*self.TIMEOUT_MEDIO))
            
            return True
            
        except Exception as e:
            self.log("❌ Erro ao lançar cota parte: {}".format(e), "error")
            return False
    
    def _verificar_tem_pensionistas(self) -> bool:
        """
        Verifica se há pensionistas no processo (único ou múltiplos).
        
        IMPORTANTE: Pensionistas podem existir em QUALQUER objeto (0242, 0099, etc.)
        
        Returns:
            bool: True se há pelo menos um pensionista
        """
        try:
            # Caso 1: Beneficiário único é pensionista
            if 'beneficiario' in self.dados_processo:
                situacao = self.dados_processo['beneficiario'].get('situacao_funcional', '').upper()
                if 'PENSIONISTA' in situacao:
                    return True
            
            # Caso 2: Array de pensionistas existe e não está vazio
            if 'beneficiarios_pensao' in self.dados_processo:
                pensionistas = self.dados_processo['beneficiarios_pensao']
                if pensionistas and len(pensionistas) > 0:
                    return True
            
            return False
            
        except Exception as e:
            self.log("❌ Erro ao verificar pensionistas: {}".format(e), "error")
            return False
    
    def _obter_matriculas_pensionistas(self) -> List[str]:
        """
        Obtém lista de matrículas de pensionistas do JSON.
        
        Returns:
            List[str]: Lista de matrículas (com 8 dígitos)
        """
        matriculas = []
        
        try:
            # Caso 1: Pensionista único (estrutura padrão)
            if 'beneficiario' in self.dados_processo:
                situacao = self.dados_processo['beneficiario'].get('situacao_funcional', '').upper()
                
                if 'PENSIONISTA' in situacao:
                    siape = self.dados_processo['beneficiario'].get('siape', '')
                    if siape:
                        # Garantir 8 dígitos com zeros à esquerda
                        matriculas.append(str(siape).zfill(8))
            
            # Caso 2: Múltiplos pensionistas (objeto 0099)
            if 'beneficiarios_pensao' in self.dados_processo:
                for beneficiario in self.dados_processo['beneficiarios_pensao']:
                    siape = beneficiario.get('siape', '')
                    if siape:
                        matriculas.append(str(siape).zfill(8))
            
            return matriculas
            
        except Exception as e:
            self.log("❌ Erro ao obter matrículas: {}".format(e), "error")
            return []
    
    def _obter_cotas_pensionistas(self) -> Dict[str, Dict[str, str]]:
        """
        Obtém dados de cota parte para pensionistas.
        
        Returns:
            Dict: {matricula: {'esquerda': '100', 'direita': '00'}}
        """
        cotas = {}
        
        try:
            # Caso 1: Pensionista único (estrutura padrão)
            if 'beneficiario' in self.dados_processo:
                situacao = self.dados_processo['beneficiario'].get('situacao_funcional', '').upper()
                
                if 'PENSIONISTA' in situacao:
                    siape = self.dados_processo['beneficiario'].get('siape', '')
                    
                    # Buscar cota parte no JSON
                    pagamento = self.dados_processo.get('pagamento', {})
                    cota_esq = pagamento.get('cota_esquerda', '100')
                    cota_dir = pagamento.get('cota_direita', '00')
                    
                    if siape:
                        matricula = str(siape).zfill(8)
                        cotas[matricula] = {
                            'esquerda': str(cota_esq),
                            'direita': str(cota_dir)
                        }
            
            # Caso 2: Múltiplos pensionistas (objeto 0099)
            if 'beneficiarios_pensao' in self.dados_processo:
                for beneficiario in self.dados_processo['beneficiarios_pensao']:
                    siape = beneficiario.get('siape', '')
                    cota_esq = beneficiario.get('cota_esquerda', '100')
                    cota_dir = beneficiario.get('cota_direita', '00')
                    
                    if siape:
                        matricula = str(siape).zfill(8)
                        cotas[matricula] = {
                            'esquerda': str(cota_esq),
                            'direita': str(cota_dir)
                        }
            
            return cotas
            
        except Exception as e:
            self.log("❌ Erro ao obter cotas: {}".format(e), "error")
            return {}

    def _selecionar_beneficiarios_pensao(self) -> bool:
        """
        DEPRECATED: Use _selecionar_pensionistas() ao invés deste método.

        Returns:
            bool: True (implementação futura)
        """
        # Verifica se há dados de pensão
        if 'beneficiarios_pensao' not in self.dados_processo:
            return True

        self.log("⚠ Seleção de beneficiários de pensão não implementada", "warning")
        return True
    # ===== MÉTODOS PRIVADOS - CAPTURA =====

    def _capturar_erro(self) -> Optional[str]:
        """
        Captura mensagem de erro da linha 24.

        Returns:
            str: Mensagem de erro ou None se não houver
        """
        try:
            tela = self.controle.copiar_tela()
            if not tela:
                return None

            lin_ini, col_ini, lin_fim, col_fim = self.POSICAO_ERRO
            mensagem = self.controle.extrair_texto(tela, lin_ini, col_ini, lin_fim, col_fim)

            if mensagem:
                mensagem = mensagem.strip()
                if mensagem:
                    return mensagem

            return None

        except Exception as e:
            return None

    # ===== MÉTODOS PRIVADOS - UTILITÁRIOS =====

    def _sair_telas(self) -> None:
        """Sai das telas do SIAPE em caso de erro."""
        try:
            time.sleep(self._tempo_aleatorio(*self.TIMEOUT_CURTO))
            self.terminal_conn.enviar_comando('{F3}')

            time.sleep(self._tempo_aleatorio(*self.TIMEOUT_CURTO))
            self.terminal_conn.enviar_comando('{F3}')

            time.sleep(self._tempo_aleatorio(*self.TIMEOUT_CURTO))
            self.terminal_conn.enviar_comando('{F2}')

        except Exception as e:
            pass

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

    def log(self, mensagem: str, nivel: str = "info") -> None:
        """
        Registra log via callback ou print.

        Args:
            mensagem: Mensagem a registrar
            nivel: Nível (info, success, warning, error, debug)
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


def processar_grinbenef_por_json(
        terminal_conn: Terminal3270Connection,
        caminho_json: Path,
        callback_log: Optional[Callable[[str, str], None]] = None
) -> Tuple[bool, Optional[str]]:
    """
    Função auxiliar para processar GRINBENEF a partir de arquivo JSON.

    Args:
        terminal_conn: Conexão ativa com Terminal 3270
        caminho_json: Caminho para arquivo dados_processo.json
        callback_log: Função opcional para logging

    Returns:
        tuple: (sucesso, erro)
            - sucesso: True se operação bem-sucedida
            - erro: Mensagem de erro se falha, None se sucesso

    Raises:
        FileNotFoundError: Se arquivo JSON não existir
    """
    import json

    if not caminho_json.exists():
        raise FileNotFoundError(
            "Arquivo nao encontrado: {}".format(caminho_json)
        )

    with open(caminho_json, 'r', encoding='utf-8') as f:
        dados_processo = json.load(f)

    inclusor = GrinbenefSiape(terminal_conn, dados_processo, callback_log)
    return inclusor.incluir_modulo()