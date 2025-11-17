"""
Gerenciador de Caminhos do Projeto INTEGRA

Centraliza toda a logica de estrutura de pastas do projeto,
garantindo consistencia entre desenvolvimento e executavel PyInstaller.

Estrutura de pastas:
    documentos/
    ├── controle/      # JSONs de controle e estado dos processos
    ├── entrada/       # Documentos de entrada fornecidos
    ├── saida/         # Documentos gerados (PDFs, relatorios)
    └── temp/          # Arquivos temporarios (podem ser limpos)

Autor: Marco Aurelio
Projeto: INTEGRA v3.5
Data: 17/10/2025
"""

from pathlib import Path
import sys
import shutil


class GerenciadorCaminhos:
    """
    Gerencia a estrutura de pastas do projeto INTEGRA.

    Responsavel por:
    - Criar estrutura padronizada de pastas
    - Fornecer caminhos para cada tipo de documento
    - Gerenciar pastas por numero de processo
    - Compatibilidade com PyInstaller (executavel)

    Exemplo de uso:
        >>> caminhos = GerenciadorCaminhos()
        >>> pasta_saida = caminhos.saida("14022_014588_2024-11")
        >>> caminho_json = caminhos.arquivo_dados_processo("14022_014588_2024-11")
    """

    def __init__(self, base_path=None):
        """
        Inicializa o gerenciador de caminhos.

        Args:
            base_path (str|Path, optional): Caminho base do projeto.
                Se None, usa diretório de trabalho atual (cwd).
                Compativel com PyInstaller.
        """
        if base_path is None:
            # Compativel com PyInstaller
            if getattr(sys, 'frozen', False):
                # Executavel: usa pasta do .exe
                base_path = Path(sys.executable).parent
            else:
                # ✅ CORRIGIDO: Usar diretório de trabalho atual (cwd)
                # ao invés do caminho do módulo
                base_path = Path.cwd()  # ← MUDANÇA AQUI!

        self.base = Path(base_path).resolve()

        # Pastas principais
        self.documentos = self.base / "documentos"
        self.logs = self.base / "logs"
        self.recursos = self.base / "recursos"

        # Criar estrutura base ao inicializar
        self._criar_estrutura_base()

    def _normalizar_numero_processo(self, numero_processo):
        """
        Normaliza número de processo substituindo / por _

        Previne Path de interpretar / como separador de diretório.

        Args:
            numero_processo (str): Número original (ex: "14022.014588/2024-11")

        Returns:
            str: Número normalizado (ex: "14022.014588_2024-11")

        Exemplo:
            >>> self._normalizar_numero_processo("14022.014588/2024-11")
            "14022.014588_2024-11"
        """
        if not numero_processo:
            return numero_processo

        # Substituir / por _
        return numero_processo.replace('/', '_')

    def _criar_estrutura_base(self):
        """
        Cria a estrutura basica de pastas do projeto.

        Cria as pastas principais caso nao existam:
        - documentos/controle/
        - documentos/entrada/
        - documentos/saida/
        - documentos/temp/
        - logs/
        """
        pastas_base = [
            self.documentos / "controle",
            self.documentos / "entrada",
            self.documentos / "saida",
            self.documentos / "temp",
            self.logs,
        ]

        for pasta in pastas_base:
            pasta.mkdir(parents=True, exist_ok=True)

    # =========================================================================
    # METODOS PARA PASTAS POR PROCESSO
    # =========================================================================

    def controle(self, numero_processo):
        """
        Retorna pasta de controle/estado do processo.

        Usada para armazenar:
        - dados_processo.json (JSON unificado)
        - estado.json (checkpoints e retomada)

        Args:
            numero_processo (str): Numero do processo (ex: "14022_014588_2024-11")

        Returns:
            Path: Caminho da pasta de controle

        Exemplo:
            >>> caminhos.controle("14022_014588_2024-11")
            Path("documentos/controle/14022_014588_2024-11")
        """
        numero_processo = self._normalizar_numero_processo(numero_processo)
        pasta = self.documentos / "controle" / numero_processo
        pasta.mkdir(parents=True, exist_ok=True)
        return pasta

    def entrada(self, numero_processo):
        """
        Retorna pasta de entrada do processo.

        Usada para armazenar:
        - Documentos fornecidos pelo usuario
        - Arquivos anexos que serao processados

        Args:
            numero_processo (str): Numero do processo

        Returns:
            Path: Caminho da pasta de entrada
        """
        numero_processo = self._normalizar_numero_processo(numero_processo)
        pasta = self.documentos / "entrada" / numero_processo
        pasta.mkdir(parents=True, exist_ok=True)
        return pasta

    def saida(self, numero_processo):
        """
        Retorna pasta de saida (documentos gerados) do processo.

        Usada para armazenar:
        - dados_pessoais.pdf
        - fichas_financeiras.pdf
        - memoria_calculo.pdf
        - Outros PDFs/relatorios gerados

        Args:
            numero_processo (str): Numero do processo

        Returns:
            Path: Caminho da pasta de saida
        """
        numero_processo = self._normalizar_numero_processo(numero_processo)
        pasta = self.documentos / "saida" / numero_processo
        pasta.mkdir(parents=True, exist_ok=True)
        return pasta

    def temp(self, numero_processo):
        """
        Retorna pasta temporaria do processo.

        Usada para armazenar:
        - Arquivos intermediarios
        - Downloads temporarios
        - Cache de processamento

        Nota: Esta pasta pode ser limpa a qualquer momento!

        Args:
            numero_processo (str): Numero do processo

        Returns:
            Path: Caminho da pasta temporaria
        """
        numero_processo = self._normalizar_numero_processo(numero_processo)
        pasta = self.documentos / "temp" / numero_processo
        pasta.mkdir(parents=True, exist_ok=True)
        return pasta

    # =========================================================================
    # METODOS DE CONVENIENCIA PARA ARQUIVOS ESPECIFICOS
    # =========================================================================

    def arquivo_dados_processo(self, numero_processo):
        """
        Retorna caminho completo do arquivo dados_processo.json.

        Args:
            numero_processo (str): Numero do processo

        Returns:
            Path: Caminho completo do JSON unificado

        Exemplo:
            >>> caminhos.arquivo_dados_processo("14022_014588_2024-11")
            Path("documentos/controle/14022_014588_2024-11/dados_processo.json")
        """
        return self.controle(numero_processo) / "dados_processo.json"

    def arquivo_estado_processo(self, numero_processo):
        """
        Retorna caminho completo do arquivo estado.json.

        Args:
            numero_processo (str): Numero do processo

        Returns:
            Path: Caminho completo do JSON de estado
        """
        return self.controle(numero_processo) / "estado.json"

    def arquivo_dados_pessoais(self, numero_processo):
        """
        Retorna caminho completo do PDF de dados pessoais.

        Args:
            numero_processo (str): Numero do processo

        Returns:
            Path: Caminho completo do PDF de dados pessoais
        """
        return self.saida(numero_processo) / "dados_pessoais.pdf"

    def arquivo_fichas_financeiras(self, numero_processo):
        """
        Retorna caminho completo do PDF de fichas financeiras.

        Args:
            numero_processo (str): Numero do processo

        Returns:
            Path: Caminho completo do PDF de fichas financeiras
        """
        return self.saida(numero_processo) / "fichas_financeiras.pdf"

    def arquivo_memoria_calculo(self, numero_processo):
        """
        Retorna caminho completo do PDF de memoria de calculo.

        Args:
            numero_processo (str): Numero do processo

        Returns:
            Path: Caminho completo do PDF de memoria de calculo
        """
        return self.saida(numero_processo) / "memoria_calculo.pdf"

    # =========================================================================
    # METODOS DE LIMPEZA E MANUTENCAO
    # =========================================================================

    def limpar_temp(self, numero_processo=None):
        """
        Remove arquivos temporarios.

        ATENCAO: Esta operacao e destrutiva e nao pode ser desfeita!

        Args:
            numero_processo (str, optional): Se especificado, limpa apenas
                esse processo. Se None, limpa TUDO em temp/

        Exemplo:
            >>> # Limpar apenas um processo
            >>> caminhos.limpar_temp("14022_014588_2024-11")
            >>>
            >>> # Limpar TODOS os temporarios
            >>> caminhos.limpar_temp()
        """
        if numero_processo:
            # Limpar apenas um processo especifico
            pasta_temp = self.documentos / "temp" / numero_processo
            if pasta_temp.exists():
                shutil.rmtree(pasta_temp)
        else:
            # Limpar TODA a pasta temp
            pasta_temp = self.documentos / "temp"
            if pasta_temp.exists():
                shutil.rmtree(pasta_temp)
                # Recriar pasta vazia
                pasta_temp.mkdir(parents=True, exist_ok=True)

    def processo_existe(self, numero_processo):
        """
        Verifica se existe alguma pasta/arquivo para o processo.

        Args:
            numero_processo (str): Numero do processo

        Returns:
            bool: True se existe controle, entrada, saida ou temp
        """
        pastas = [
            self.documentos / "controle" / numero_processo,
            self.documentos / "entrada" / numero_processo,
            self.documentos / "saida" / numero_processo,
            self.documentos / "temp" / numero_processo,
        ]

        return any(pasta.exists() for pasta in pastas)

    def listar_processos(self):
        """
        Lista todos os numeros de processo com pastas criadas.

        Returns:
            set: Conjunto de numeros de processo encontrados

        Exemplo:
            >>> caminhos.listar_processos()
            {'14022_014588_2024-11', '14022_014588_2024-25'}
        """
        processos = set()

        pastas_base = [
            self.documentos / "controle",
            self.documentos / "entrada",
            self.documentos / "saida",
            self.documentos / "temp",
        ]

        for pasta_base in pastas_base:
            if pasta_base.exists():
                for item in pasta_base.iterdir():
                    if item.is_dir():
                        processos.add(item.name)

        return processos

    def obter_info_processo(self, numero_processo):
        """
        Retorna informacoes sobre as pastas do processo.

        Args:
            numero_processo (str): Numero do processo

        Returns:
            dict: Dicionario com informacoes das pastas

        Exemplo:
            >>> info = caminhos.obter_info_processo("14022_014588_2024-11")
            >>> print(info)
            {
                'controle': {'existe': True, 'arquivos': 2},
                'entrada': {'existe': False, 'arquivos': 0},
                'saida': {'existe': True, 'arquivos': 3},
                'temp': {'existe': False, 'arquivos': 0}
            }
        """
        info = {}

        pastas = {
            'controle': self.documentos / "controle" / numero_processo,
            'entrada': self.documentos / "entrada" / numero_processo,
            'saida': self.documentos / "saida" / numero_processo,
            'temp': self.documentos / "temp" / numero_processo,
        }

        for nome, pasta in pastas.items():
            if pasta.exists():
                arquivos = list(pasta.iterdir())
                info[nome] = {
                    'existe': True,
                    'arquivos': len(arquivos)
                }
            else:
                info[nome] = {
                    'existe': False,
                    'arquivos': 0
                }

        return info

    def __repr__(self):
        """Representacao string do gerenciador"""
        return "GerenciadorCaminhos(base='{}')".format(self.base)

    def __str__(self):
        """String amigavel do gerenciador"""
        return "Gerenciador de Caminhos - Base: {}".format(self.base)