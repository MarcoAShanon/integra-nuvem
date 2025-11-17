#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Módulo de gerenciamento de recursos e caminhos para o pacote INTEGRA.
Compatível com desenvolvimento e executáveis PyInstaller.

Autor: Projeto INTEGRA
"""

import os
import sys
from pathlib import Path
from typing import Optional, List, Union
from functools import lru_cache


class GerenciadorRecursos:
    """
    Classe para gerenciar caminhos de recursos de forma compatível
    com PyInstaller e ambiente de desenvolvimento.
    """

    def __init__(self):
        """Inicializa o gerenciador de recursos"""
        self._cache_caminhos = {}
        self._base_path = self._obter_base_path()
        self._is_frozen = getattr(sys, 'frozen', False) and hasattr(sys, '_MEIPASS')

    @staticmethod
    def _obter_base_path() -> str:
        """
        Obtém o caminho base da aplicação.

        Returns:
            str: Caminho base (diretório do executável ou projeto)
        """
        try:
            # PyInstaller cria um atributo _MEIPASS temporário
            return sys._MEIPASS
        except AttributeError:
            # Executando em modo desenvolvimento
            return os.path.abspath(".")

    def get_resource_path(self, relative_path: str, criar_se_ausente: bool = False) -> str:
        """
        Obtém o caminho correto para recursos estáticos (imagens, ícones, etc).

        Args:
            relative_path: Caminho relativo do recurso (ex: 'img/logo.png')
            criar_se_ausente: Se True, cria o diretório se não existir

        Returns:
            str: Caminho absoluto correto para o recurso

        Raises:
            FileNotFoundError: Se o recurso não existe e criar_se_ausente=False
        """
        # Verificar cache
        if relative_path in self._cache_caminhos:
            return self._cache_caminhos[relative_path]

        # Construir caminho
        full_path = os.path.join(self._base_path, relative_path)

        # Se não existe e deve criar
        if criar_se_ausente and not os.path.exists(full_path):
            parent_dir = os.path.dirname(full_path)
            if parent_dir:
                os.makedirs(parent_dir, exist_ok=True)

        # Adicionar ao cache
        self._cache_caminhos[relative_path] = full_path

        return full_path

    def get_data_path(self, relative_path: str) -> str:
        """
        Obtém caminho para arquivos de dados (CSV, Excel, etc).
        Tenta múltiplas localizações possíveis.

        Args:
            relative_path: Caminho relativo (ex: 'planilhas/dados.csv')

        Returns:
            str: Caminho absoluto correto

        Raises:
            FileNotFoundError: Se o arquivo não for encontrado em nenhuma localização
        """
        # Lista de possíveis localizações
        possible_paths = [
            os.path.join(self._base_path, relative_path),
        ]

        # Se for executável PyInstaller, tentar _internal
        if self._is_frozen:
            possible_paths.extend([
                os.path.join(self._base_path, '_internal', relative_path),
                os.path.join(os.path.dirname(sys.executable), relative_path),
                os.path.join(os.path.dirname(sys.executable), '_internal', relative_path),
            ])

        # Retornar o primeiro que existir
        for path in possible_paths:
            if os.path.exists(path):
                return path

        # Se nenhum existir, retornar o primeiro (padrão)
        return possible_paths[0]

    def verificar_recurso(self, relative_path: str) -> bool:
        """
        Verifica se um recurso existe.

        Args:
            relative_path: Caminho relativo do recurso

        Returns:
            bool: True se o recurso existe
        """
        try:
            path = self.get_resource_path(relative_path)
            return os.path.exists(path)
        except Exception:
            return False

    def listar_arquivos(self, directory: str = '', extensoes: Optional[List[str]] = None) -> List[str]:
        """
        Lista arquivos disponíveis em um diretório.

        Args:
            directory: Diretório relativo para listar (ex: 'planilhas')
            extensoes: Lista de extensões para filtrar (ex: ['.csv', '.xlsx'])

        Returns:
            list: Lista de caminhos absolutos dos arquivos encontrados
        """
        files_found = []

        # Normalizar extensões
        if extensoes:
            extensoes = [ext.lower() if ext.startswith('.') else f'.{ext.lower()}'
                         for ext in extensoes]

        # Tentar no caminho normal
        normal_path = self.get_resource_path(directory, criar_se_ausente=False)
        if os.path.exists(normal_path) and os.path.isdir(normal_path):
            for f in os.listdir(normal_path):
                full_path = os.path.join(normal_path, f)
                if os.path.isfile(full_path):
                    if not extensoes or any(f.lower().endswith(ext) for ext in extensoes):
                        files_found.append(full_path)

        # Se executável, tentar também no _internal
        if self._is_frozen:
            internal_path = os.path.join(self._base_path, '_internal', directory)
            if os.path.exists(internal_path) and os.path.isdir(internal_path):
                for f in os.listdir(internal_path):
                    full_path = os.path.join(internal_path, f)
                    if os.path.isfile(full_path):
                        if not extensoes or any(f.lower().endswith(ext) for ext in extensoes):
                            if full_path not in files_found:  # Evitar duplicatas
                                files_found.append(full_path)

        return sorted(files_found)

    def criar_estrutura_pastas(self, estrutura: dict) -> dict:
        """
        Cria estrutura de pastas necessárias para a aplicação.

        Args:
            estrutura: Dicionário com a estrutura desejada
                      Ex: {'logs': {}, 'temp': {}, 'planilhas': {'entrada': {}, 'saida': {}}}

        Returns:
            dict: Dicionário com os caminhos absolutos criados
        """
        caminhos_criados = {}

        def criar_recursivo(base, struct, result):
            for nome, sub_struct in struct.items():
                caminho = os.path.join(base, nome)
                os.makedirs(caminho, exist_ok=True)
                result[nome] = caminho

                if isinstance(sub_struct, dict) and sub_struct:
                    result[nome] = {}
                    criar_recursivo(caminho, sub_struct, result[nome])

        criar_recursivo(self._base_path, estrutura, caminhos_criados)
        return caminhos_criados

    def obter_info_ambiente(self) -> dict:
        """
        Obtém informações sobre o ambiente de execução.

        Returns:
            dict: Informações do ambiente
        """
        info = {
            'executavel': self._is_frozen,
            'base_path': self._base_path,
            'diretorio_atual': os.getcwd(),
            'python_executable': sys.executable,
            'plataforma': sys.platform,
        }

        if self._is_frozen:
            info['meipass'] = getattr(sys, '_MEIPASS', None)
            info['executable_dir'] = os.path.dirname(sys.executable)

            internal_dir = os.path.join(self._base_path, '_internal')
            if os.path.exists(internal_dir):
                info['internal_dir'] = internal_dir
                info['internal_contents'] = os.listdir(internal_dir)

        return info

    def debug_paths(self, verbose: bool = True) -> str:
        """
        Gera relatório de debug sobre caminhos e recursos.

        Args:
            verbose: Se True, imprime o relatório

        Returns:
            str: Relatório formatado
        """
        lines = ["=" * 60]
        lines.append("INTEGRA - DEBUG DE CAMINHOS E RECURSOS")
        lines.append("=" * 60)

        info = self.obter_info_ambiente()

        lines.append(f"\nAmbiente de Execução:")
        lines.append(f"  Executável PyInstaller: {info['executavel']}")
        lines.append(f"  Diretório Base: {info['base_path']}")
        lines.append(f"  Diretório Atual: {info['diretorio_atual']}")
        lines.append(f"  Python Executable: {info['python_executable']}")
        lines.append(f"  Plataforma: {info['plataforma']}")

        if info['executavel']:
            lines.append(f"\nInformações PyInstaller:")
            lines.append(f"  MEIPASS: {info.get('meipass', 'N/A')}")
            lines.append(f"  Diretório do Executável: {info.get('executable_dir', 'N/A')}")

            if 'internal_dir' in info:
                lines.append(f"  Diretório _internal: {info['internal_dir']}")
                lines.append(f"  Conteúdo _internal: {', '.join(info['internal_contents'][:10])}")

        lines.append(f"\nCache de Caminhos ({len(self._cache_caminhos)} entradas):")
        for rel_path, abs_path in list(self._cache_caminhos.items())[:5]:
            exists = "✓" if os.path.exists(abs_path) else "✗"
            lines.append(f"  {exists} {rel_path} -> {abs_path}")

        lines.append("=" * 60)

        report = "\n".join(lines)

        if verbose:
            print(report)

        return report


# Instância global padrão
_gerenciador_global = GerenciadorRecursos()


# Funções de conveniência (compatibilidade com código legado)
def get_resource_path(relative_path: str) -> str:
    """
    Obtém caminho para recurso estático.
    Atalho para GerenciadorRecursos.get_resource_path()
    """
    return _gerenciador_global.get_resource_path(relative_path)


def get_data_path(relative_path: str) -> str:
    """
    Obtém caminho para arquivo de dados.
    Atalho para GerenciadorRecursos.get_data_path()
    """
    return _gerenciador_global.get_data_path(relative_path)


def verificar_recurso(relative_path: str) -> bool:
    """
    Verifica se um recurso existe.
    Atalho para GerenciadorRecursos.verificar_recurso()
    """
    return _gerenciador_global.verificar_recurso(relative_path)


def listar_arquivos(directory: str = '', extensoes: Optional[List[str]] = None) -> List[str]:
    """
    Lista arquivos em um diretório.
    Atalho para GerenciadorRecursos.listar_arquivos()
    """
    return _gerenciador_global.listar_arquivos(directory, extensoes)


def debug_paths(verbose: bool = True) -> str:
    """
    Debug de caminhos.
    Atalho para GerenciadorRecursos.debug_paths()
    """
    return _gerenciador_global.debug_paths(verbose)


# Exemplo de uso
if __name__ == "__main__":
    # Teste básico
    print("Testando módulo de recursos INTEGRA...")

    gerenciador = GerenciadorRecursos()

    # Debug completo
    gerenciador.debug_paths()

    # Testar caminhos
    print("\nTestando caminhos:")
    print(f"Recurso (img/logo.png): {gerenciador.get_resource_path('img/logo.png')}")
    print(f"Dados (planilhas/teste.csv): {gerenciador.get_data_path('planilhas/teste.csv')}")

    # Criar estrutura
    print("\nCriando estrutura de pastas:")
    estrutura = gerenciador.criar_estrutura_pastas({
        'logs': {},
        'temp': {},
        'planilhas': {
            'entrada': {},
            'saida': {}
        }
    })
    print(f"Estrutura criada: {estrutura}")