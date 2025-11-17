"""
Gerenciador de Estado de Processos
===================================

Gerencia estado do processamento de processos SEI, permitindo:
- Retomada após interrupções
- Evitar reprocessamento de etapas
- Manter histórico de execuções
- Armazenar dados estruturados


Estrutura de Diretórios:
------------------------
documentos/
└── controle/
    └── {numero_processo_sanitizado}/
        ├── estado.json                    # Estado e checkpoints
        ├── dados_processo.json            # Dados unificados do processo

Localização: integra-exante/automacao/GerenciadorEstadoProcesso.py
Versão: 1.0
Data: 2025-10-15
Autor: Sistema INTEGRA
"""

import json
import shutil
from datetime import datetime
from pathlib import Path
from typing import Dict, Optional, Any, List
from enum import Enum


class EtapaProcesso(Enum):
    """Enumeração de etapas do processamento"""
    FORMULARIO_LIDO = "formulario_lido"
    DADOS_ESIAPE_EXTRAIDOS = "dados_esiape_extraidos"
    FORMULARIO_PREENCHIDO = "formulario_preenchido"
    DADOS_PESSOAIS_INCLUIDOS = "dados_pessoais_incluidos"
    FICHAS_EXTRAIDAS = "fichas_extraidas"
    FICHAS_INCLUIDAS = "fichas_incluidas"
    MEMORIA_GERADA = "memoria_gerada"
    MEMORIA_INCLUIDA = "memoria_incluida"
    PROCESSO_ADM_CRIADO = "processo_adm_criado"
    LANCAMENTO_MODULO_REALIZADO = "lancamento_modulo_realizado"
    COMPROVANTE_LANCAMENTO_GERADO = "comprovante_lancamento_gerado"
    COMPROVANTE_LANCAMENTO_INCLUIDO = "comprovante_lancamento_incluido"
    FORMULARIO_COMPLETADO = "formulario_completado"
    PROCESSO_FINALIZADO = "processo_finalizado"


class GerenciadorEstadoProcesso:
    """
    Gerencia estado e checkpoints do processamento de processos SEI

    Permite retomada após interrupções e evita reprocessamento.
    Mantém histórico completo de execuções e erros.
    """

    def __init__(
            self,
            numero_processo: str,
            diretorio_base: Optional[str] = None,
            callback_log: Optional[callable] = None
    ):
        """
        Inicializa gerenciador de estado

        Args:
            numero_processo: Número do processo SEI (ex: 19975.043490/2024-25)
            diretorio_base: Diretório base para armazenamento (se None, usa GerenciadorCaminhos)
            callback_log: Função de callback para logging
        """
        self.numero_processo = numero_processo
        self.callback_log = callback_log

        # Sanitizar número do processo para nome de pasta
        # 19975.043490/2024-25 → 19975_043490_2024-25
        nome_pasta = numero_processo.replace("/", "_")

        # ✅ CORRETO: Usar GerenciadorCaminhos se diretorio_base não fornecido
        if diretorio_base is None:
            from integra.comum.gerenciador_caminhos import GerenciadorCaminhos
            caminhos = GerenciadorCaminhos()
            self.diretorio = caminhos.controle(nome_pasta)
            self.log("📁 Usando GerenciadorCaminhos", "debug")
        else:
            # Usar diretório especificado
            self.diretorio = Path(diretorio_base) / nome_pasta
            self.diretorio.mkdir(parents=True, exist_ok=True)
            self.log("📁 Usando diretório customizado", "debug")

        self.arquivo_estado = self.diretorio / 'estado.json'
        self.estado = self._carregar_estado()

        self.log("📁 Diretório do processo: {}".format(self.diretorio), "debug")

    def _carregar_estado(self) -> dict:
        """
        Carrega estado salvo ou cria novo

        Returns:
            Dict com estado atual do processo
        """
        if self.arquivo_estado.exists():
            try:
                with open(self.arquivo_estado, 'r', encoding='utf-8') as f:
                    estado = json.load(f)
                    self.log(f"📂 Estado carregado de {self.arquivo_estado}", "debug")
                    return estado
            except Exception as e:
                self.log(f"⚠️ Erro ao carregar estado: {e}. Criando novo.", "warning")

        # Estado inicial
        return {
            'numero_processo': self.numero_processo,
            'data_inicio': datetime.now().isoformat(),
            'data_ultima_atualizacao': None,
            'versao_estado': '1.0',
            'etapas_concluidas': {},
            'historico_execucoes': [],
            'erros': []
        }

    def _salvar_estado(self):
        """Salva estado atual em arquivo JSON"""
        try:
            self.estado['data_ultima_atualizacao'] = datetime.now().isoformat()

            # ✅ PROTEÇÃO: Limitar profundidade recursiva JSON (evita Stack Overflow)
            import sys
            recursion_limit_original = sys.getrecursionlimit()
            sys.setrecursionlimit(500)  # Limite conservador

            try:
                with open(self.arquivo_estado, 'w', encoding='utf-8') as f:
                    json.dump(self.estado, f, ensure_ascii=False, indent=2)

                self.log("💾 Estado salvo: {}".format(self.arquivo_estado), "debug")

            finally:
                # Restaurar limite original
                sys.setrecursionlimit(recursion_limit_original)

        except Exception as e:
            self.log("❌ Erro ao salvar estado: {}".format(e), "error")
            import traceback
            self.log(traceback.format_exc(), "debug")

    def marcar_etapa_concluida(
            self,
            etapa: str,
            dados: Optional[Dict[str, Any]] = None,
            salvar_imediatamente: bool = True
    ):
        """
        Marca etapa como concluída e salva dados associados

        Args:
            etapa: Nome da etapa (pode usar EtapaProcesso.value)
            dados: Dados relevantes da etapa (ex: caminhos de arquivos)
            salvar_imediatamente: Se deve salvar estado no disco imediatamente

        Examples:
            >>> estado.marcar_etapa_concluida(
            ...     EtapaProcesso.FICHAS_INCLUIDAS.value,
            ...     {'caminho_pdf': '/path/to/fichas.pdf'}
            ... )
        """
        self.estado['etapas_concluidas'][etapa] = {
            'concluida': True,
            'timestamp': datetime.now().isoformat(),
            'dados': dados or {}
        }

        self.log(f"✅ Etapa concluída: {etapa}", "debug")

        if salvar_imediatamente:
            self._salvar_estado()

    def etapa_concluida(self, etapa: str) -> bool:
        """
        Verifica se etapa já foi concluída

        Args:
            etapa: Nome da etapa

        Returns:
            bool: True se etapa já foi concluída
        """
        return etapa in self.estado['etapas_concluidas']

    def obter_dados_etapa(self, etapa: str) -> Optional[dict]:
        """
        Recupera dados de uma etapa concluída

        Args:
            etapa: Nome da etapa

        Returns:
            Dict com dados da etapa ou None se não concluída
        """
        if not self.etapa_concluida(etapa):
            return None
        return self.estado['etapas_concluidas'][etapa]['dados']

    def obter_timestamp_etapa(self, etapa: str) -> Optional[str]:
        """
        Obtém timestamp de conclusão de uma etapa

        Args:
            etapa: Nome da etapa

        Returns:
            Timestamp ISO ou None se não concluída
        """
        if not self.etapa_concluida(etapa):
            return None
        return self.estado['etapas_concluidas'][etapa]['timestamp']

    def registrar_erro(self, etapa: str, erro: str, traceback: Optional[str] = None):
        """
        Registra erro ocorrido durante processamento

        Args:
            etapa: Etapa onde ocorreu o erro
            erro: Descrição do erro
            traceback: Stack trace completo (opcional)
        """
        erro_registro = {
            'timestamp': datetime.now().isoformat(),
            'etapa': etapa,
            'erro': erro,
            'traceback': traceback
        }

        if 'erros' not in self.estado:
            self.estado['erros'] = []

        self.estado['erros'].append(erro_registro)
        self._salvar_estado()

        self.log(f"🔴 Erro registrado na etapa {etapa}: {erro}", "error")

    def adicionar_historico(self, acao: str, detalhes: Optional[Dict] = None):
        """
        Adiciona entrada ao histórico de execuções

        Args:
            acao: Descrição da ação
            detalhes: Detalhes adicionais
        """
        entrada = {
            'timestamp': datetime.now().isoformat(),
            'acao': acao,
            'detalhes': detalhes or {}
        }

        if 'historico_execucoes' not in self.estado:
            self.estado['historico_execucoes'] = []

        self.estado['historico_execucoes'].append(entrada)
        # Não salva imediatamente para performance

    def copiar_arquivo_para_diretorio(
            self,
            caminho_origem: str,
            nome_destino: str
    ) -> Optional[Path]:
        """
        Copia arquivo para o diretório do processo

        v1.1: Retorna SEMPRE Path absoluto e verifica existência

        Args:
            caminho_origem: Caminho do arquivo original
            nome_destino: Nome do arquivo no diretório de destino

        Returns:
            Path ABSOLUTO do arquivo copiado ou None se erro
        """
        try:
            origem = Path(caminho_origem)

            # Garantir que origem é absoluta
            if not origem.is_absolute():
                origem = origem.resolve()

            if not origem.exists():
                self.log(f"❌ Arquivo origem não existe: {origem}", "error")
                return None

            # Garantir que diretório de destino existe
            self.diretorio.mkdir(parents=True, exist_ok=True)

            destino = self.diretorio / nome_destino

            # Garantir que destino é absoluto
            if not destino.is_absolute():
                destino = destino.resolve()

            # Copiar arquivo
            shutil.copy2(origem, destino)

            # ✅ VERIFICAR que arquivo foi copiado com sucesso
            if not destino.exists():
                self.log(f"❌ Arquivo não foi copiado: {destino}", "error")
                return None

            tamanho_kb = destino.stat().st_size / 1024
            self.log(f"📋 Arquivo copiado: {destino.name} ({tamanho_kb:.2f} KB)", "debug")
            self.log(f"   Origem: {origem}", "debug")
            self.log(f"   Destino: {destino}", "debug")

            return destino  # ✅ Path ABSOLUTO garantido

        except Exception as e:
            self.log(f"❌ Erro ao copiar arquivo: {e}", "error")
            import traceback
            self.log(traceback.format_exc(), "debug")
            return None

    def obter_caminho_arquivo(self, tipo: str) -> Optional[Path]:
        """
        Retorna caminho ABSOLUTO de arquivo específico no diretório do processo

        v1.1: Garante retornar Path absoluto

        Args:
            tipo: Tipo do arquivo
                - 'dados_pessoais': PDF dos dados do e-SIAPE
                - 'fichas_pdf': PDF das fichas financeiras
                - 'fichas_json': JSON das fichas processadas
                - 'memoria_pdf': PDF da memória de cálculo
                - 'memoria_json': JSON com dados da memória

        Returns:
            Path ABSOLUTO do arquivo ou None se não existe
        """
        mapa_arquivos = {
            'dados_pessoais': 'dados_pessoais.pdf',
            'fichas_pdf': 'fichas_financeiras.pdf',
            'fichas_json': 'fichas_financeiras.json',
            'memoria_pdf': 'memoria_calculo.pdf',
            'memoria_json': 'memoria_calculo_dados.json'
        }

        if tipo not in mapa_arquivos:
            self.log(f"⚠️ Tipo de arquivo desconhecido: {tipo}", "warning")
            return None

        caminho = self.diretorio / mapa_arquivos[tipo]

        # Garantir que é absoluto
        if not caminho.is_absolute():
            caminho = caminho.resolve()

        if not caminho.exists():
            self.log(f"⚠️ Arquivo não encontrado: {tipo} ({caminho})", "debug")
            return None

        self.log(f"📂 Arquivo encontrado: {tipo} → {caminho.name}", "debug")
        return caminho  # ✅ Path ABSOLUTO garantido

    def carregar_json(self, tipo: str) -> Optional[Dict]:
        """
        Carrega arquivo JSON do diretório do processo

        Args:
            tipo: 'fichas_json' ou 'memoria_json'

        Returns:
            Dict com dados do JSON ou None se erro
        """
        caminho = self.obter_caminho_arquivo(tipo)

        if not caminho:
            self.log(f"⚠️ Arquivo JSON não encontrado: {tipo}", "warning")
            return None

        try:
            with open(caminho, 'r', encoding='utf-8') as f:
                dados = json.load(f)

            self.log(f"📂 JSON carregado: {caminho.name}", "debug")
            return dados

        except Exception as e:
            self.log(f"❌ Erro ao carregar JSON {tipo}: {e}", "error")
            return None

    def salvar_json(self, tipo: str, dados: Dict) -> bool:
        """
        Salva dados em arquivo JSON no diretório do processo

        Args:
            tipo: 'fichas_json' ou 'memoria_json'
            dados: Dados a serem salvos

        Returns:
            bool: True se salvou com sucesso
        """
        mapa_arquivos = {
            'fichas_json': 'fichas_financeiras.json',
            'memoria_json': 'memoria_calculo_dados.json'
        }

        if tipo not in mapa_arquivos:
            self.log(f"⚠️ Tipo de JSON desconhecido: {tipo}", "warning")
            return False

        try:
            caminho = self.diretorio / mapa_arquivos[tipo]

            with open(caminho, 'w', encoding='utf-8') as f:
                json.dump(dados, f, ensure_ascii=False, indent=2)

            self.log(f"💾 JSON salvo: {caminho.name}", "debug")
            return True

        except Exception as e:
            self.log(f"❌ Erro ao salvar JSON {tipo}: {e}", "error")
            return False

    def limpar_etapa(self, etapa: str):
        """
        Remove etapa da lista de concluídas (útil para reprocessamento)

        Args:
            etapa: Nome da etapa a limpar
        """
        if etapa in self.estado['etapas_concluidas']:
            del self.estado['etapas_concluidas'][etapa]
            self._salvar_estado()
            self.log(f"🔄 Etapa limpa para reprocessamento: {etapa}", "info")

    def resetar_processo(self):
        """Reseta completamente o estado do processo (cuidado!)"""
        self.estado = {
            'numero_processo': self.numero_processo,
            'data_inicio': datetime.now().isoformat(),
            'data_ultima_atualizacao': None,
            'versao_estado': '1.0',
            'etapas_concluidas': {},
            'historico_execucoes': [],
            'erros': []
        }
        self._salvar_estado()
        self.log(f"🔄 Estado do processo resetado completamente", "warning")

    def obter_resumo(self) -> Dict[str, Any]:
        """
        Retorna resumo do estado atual

        Returns:
            Dict com resumo do processamento
        """
        total_etapas = len(EtapaProcesso)
        etapas_concluidas = len(self.estado['etapas_concluidas'])

        return {
            'numero_processo': self.numero_processo,
            'diretorio': str(self.diretorio),
            'data_inicio': self.estado.get('data_inicio'),
            'data_ultima_atualizacao': self.estado.get('data_ultima_atualizacao'),
            'progresso': f"{etapas_concluidas}/{total_etapas}",
            'etapas_concluidas': list(self.estado['etapas_concluidas'].keys()),
            'total_erros': len(self.estado.get('erros', [])),
            'total_historico': len(self.estado.get('historico_execucoes', []))
        }

    def log(self, mensagem: str, nivel: str = "info"):
        """Sistema de log com callback ou print"""
        if self.callback_log:
            self.callback_log(mensagem, nivel)
        else:
            print(f"[{nivel.upper()}] {mensagem}")