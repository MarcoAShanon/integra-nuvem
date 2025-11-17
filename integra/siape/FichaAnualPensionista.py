"""
FichaAnualPensionista - v2.0
============================
Extração e processamento de Fichas Financeiras Anuais de Pensionistas no SIAPE Desktop.

Funcionalidades:
- Extração de fichas financeiras para períodos específicos
- Seleção de pensionista e instituidor
- Processamento e merge de PDFs
- Gerenciamento de arquivos temporários

Changelog v2.0:
- ✅ Modularizado em 25+ métodos especializados
- ✅ Callback de log ao invés de print()
- ✅ Type hints completos
- ✅ Usa ControleTerminal3270 (substitui Janela3270 DEPRECATED)
- ✅ Usa get_data_path ao invés de get_resource_path
- ✅ Tempos aleatórios ao invés de sleeps fixos
- ✅ Constantes organizadas no topo
- ✅ Retornos bool consistentes
- ✅ Melhor tratamento de erros
- ✅ Compatibilidade PyInstaller

Autor: Sistema INTEGRA
Data: 2025
"""

import os
import time
import random
from typing import Optional, Callable, Dict, List
from PyPDF2 import PdfMerger, PdfReader
from pywinauto import Desktop

from integra.siape import Terminal3270Connection, ControleTerminal3270
from integra.utils import get_data_path


class FichaAnualPensionista:
    """
    Gerencia extração de Fichas Financeiras Anuais de Pensionistas no SIAPE Desktop.

    Attributes:
        terminal_conn: Conexão com Terminal 3270
        controle_terminal: Controle do Terminal 3270
        callback_log: Função de callback para logs
    """

    # ===== CONSTANTES =====

    # Timeouts
    TIMEOUT_JANELA_SALVAR = 15
    TIMEOUT_FECHAMENTO_JANELA = 10
    TIMEOUT_VERIFICACAO_ARQUIVO = 30
    TENTATIVAS_MAX_VERIFICACAO = 30

    # Tamanhos de arquivo (bytes)
    TAMANHO_MINIMO_FICHA = 5120  # 5KB
    TAMANHO_MINIMO_MERGE_PERCENT = 0.8  # 80% do total esperado

    # Intervalos de tempo (segundos)
    INTERVALO_VERIFICACAO = 0.5
    INTERVALO_ENTRE_ANOS = 2.0
    INTERVALO_APOS_SALVAMENTO = 3.0

    # Comandos SIAPE
    COMANDO_FICHA = '>FPEMPSFICF'
    TEXTO_LINHA_COMANDO = "COMANDO....."

    # Janelas
    TITULO_JANELA_SALVAR = "Salvar Saída de Impressão como"

    def __init__(
        self,
        terminal_conn: Terminal3270Connection,
        callback_log: Optional[Callable[[str, str], None]] = None
    ):
        """
        Inicializa o extrator de Fichas Anuais de Pensionistas.

        Args:
            terminal_conn: Conexão ativa com Terminal 3270
            callback_log: Função para logging (mensagem, nivel)
        """
        self.terminal_conn = terminal_conn
        self.controle_terminal = ControleTerminal3270(callback_log=callback_log)
        self.callback_log = callback_log

        # Dados do pensionista (serão preenchidos em selecionar_pensionista)
        self.mat_bene: Optional[str] = None
        self.mat_inst: Optional[str] = None

    # ===== MÉTODOS PÚBLICOS =====

    def extrair_ficha_anual(self) -> bool:
        """
        Acessa o comando de Ficha Financeira no SIAPE.

        Returns:
            True se acessou com sucesso, False caso contrário
        """
        self.log("Iniciando acesso à Ficha Financeira Anual", "info")

        if not self._garantir_menu_principal():
            self.log("Falha ao garantir menu principal", "error")
            return False

        if not self._acessar_comando_ficha():
            self.log("Falha ao acessar comando de ficha", "error")
            return False

        self.log("Comando de Ficha Financeira acessado com sucesso", "success")
        return True

    def selecionar_pensionista(
        self,
        mat_bene: str,
        mat_inst: str,
        selecao_instituidor_func: Optional[Callable] = None
    ) -> bool:
        """
        Seleciona o pensionista e instituidor para extração.

        Args:
            mat_bene: Matrícula do beneficiário
            mat_inst: Matrícula do instituidor
            selecao_instituidor_func: Função para selecionar instituidor (se necessário)

        Returns:
            True se selecionou com sucesso, False caso contrário
        """
        self.log(f"Selecionando pensionista - Beneficiário: {mat_bene}, Instituidor: {mat_inst}", "info")

        self.mat_bene = mat_bene
        self.mat_inst = mat_inst

        if not self._inserir_matricula_beneficiario(mat_bene):
            self.log("Falha ao inserir matrícula do beneficiário", "error")
            return False

        # Se foi fornecida função personalizada para selecionar instituidor, usa ela
        if selecao_instituidor_func:
            try:
                selecao_instituidor_func(self.terminal_conn, mat_inst)
                self.log("Instituidor selecionado via função personalizada", "success")
            except Exception as e:
                self.log(f"Erro ao executar função de seleção de instituidor: {e}", "error")
                return False

        time.sleep(self._tempo_aleatorio(0.3, 0.7))
        self.log("Pensionista selecionado com sucesso", "success")
        return True

    def imprimir_fichas(
        self,
        ano_ini: str,
        ano_fin: str,
        limpar_pasta_antes: bool = True
    ) -> Optional[str]:
        """
        Processa e salva fichas financeiras para o período especificado.

        Args:
            ano_ini: Ano inicial do período
            ano_fin: Ano final do período
            limpar_pasta_antes: Se True, limpa pasta temporária antes de iniciar

        Returns:
            Caminho do arquivo final unificado ou None em caso de erro
        """
        self.log(f"Iniciando impressão de fichas: {ano_ini} a {ano_fin}", "info")

        if not self._validar_periodo(ano_ini, ano_fin):
            return None

        if limpar_pasta_antes and not self._limpar_pasta_temporaria():
            self.log("Aviso: Problemas ao limpar pasta temporária", "warning")

        arquivos_processados = self._processar_periodo(ano_ini, ano_fin)

        if not arquivos_processados:
            self.log("Nenhum arquivo foi processado com sucesso", "error")
            return None

        self.log(f"Arquivos processados: {len(arquivos_processados)}", "info")

        caminho_final = self._criar_arquivo_unificado(ano_ini, ano_fin, arquivos_processados)

        if caminho_final:
            self._finalizar_processo()
            self.log(f"Processo concluído com sucesso: {caminho_final}", "success")

        return caminho_final

    def verificar_integridade_arquivo(self, caminho_arquivo: str) -> Dict:
        """
        Verifica a integridade do arquivo PDF final.

        Args:
            caminho_arquivo: Caminho do arquivo para verificar

        Returns:
            Dict com informações sobre integridade do arquivo
        """
        self.log(f"Verificando integridade: {caminho_arquivo}", "info")

        if not os.path.exists(caminho_arquivo):
            self.log("Arquivo não encontrado", "error")
            return {'valido': False, 'erro': 'Arquivo não encontrado'}

        try:
            reader = PdfReader(caminho_arquivo)
            num_paginas = len(reader.pages)
            tamanho = os.path.getsize(caminho_arquivo)

            texto_amostra = ""
            if num_paginas > 0:
                primeira_pagina = reader.pages[0]
                texto = primeira_pagina.extract_text()
                texto_amostra = texto[:100] if texto else ""

            self.log(f"Arquivo válido: {num_paginas} páginas, {tamanho} bytes", "success")

            return {
                'valido': True,
                'num_paginas': num_paginas,
                'tamanho': tamanho,
                'amostra_texto': texto_amostra
            }

        except Exception as e:
            self.log(f"Erro ao verificar integridade: {e}", "error")
            return {'valido': False, 'erro': str(e)}

    # ===== GRUPO 1: GERENCIAMENTO DE PASTAS =====

    def _obter_pasta_temporaria(self) -> str:
        """Retorna o caminho da pasta temporária."""
        return get_data_path("temporario")

    def _obter_pasta_fichas_financeiras(self) -> str:
        """Retorna o caminho da pasta de fichas financeiras (documento final)."""
        return get_data_path("docs_saida")

    def _limpar_pasta_temporaria(self) -> bool:
        """
        Limpa todos os arquivos da pasta temporária.

        Returns:
            True se limpou com sucesso, False caso contrário
        """
        pasta_temp = self._obter_pasta_temporaria()
        os.makedirs(pasta_temp, exist_ok=True)

        arquivos_removidos = 0
        arquivos_com_erro = 0
        total_tamanho = 0

        try:
            for item in os.listdir(pasta_temp):
                caminho_item = os.path.join(pasta_temp, item)

                if os.path.isfile(caminho_item):
                    try:
                        tamanho = os.path.getsize(caminho_item)
                        os.remove(caminho_item)
                        arquivos_removidos += 1
                        total_tamanho += tamanho
                        self.log(f"Removido: {item} ({tamanho} bytes)", "debug")
                    except Exception as e:
                        arquivos_com_erro += 1
                        self.log(f"Erro ao remover {item}: {e}", "warning")

            if arquivos_removidos > 0:
                self.log(
                    f"Pasta temporária limpa: {arquivos_removidos} arquivos ({total_tamanho} bytes)",
                    "info"
                )
            else:
                self.log("Pasta temporária já estava limpa", "info")

            return arquivos_com_erro == 0

        except Exception as e:
            self.log(f"Erro ao limpar pasta temporária: {e}", "error")
            return False

    # ===== GRUPO 2: NAVEGAÇÃO E COMANDOS =====

    def _garantir_menu_principal(self) -> bool:
        """
        Garante que está no menu principal do SIAPE.

        Returns:
            True se está no menu principal, False caso contrário
        """
        time.sleep(self._tempo_aleatorio(0.3, 0.7))

        tela = self.controle_terminal.copiar_tela()
        texto_linha = self.controle_terminal.extrair_texto(tela, 22, 2, 22, 13).strip()

        if texto_linha != self.TEXTO_LINHA_COMANDO:
            self.log("Não está no menu principal, voltando...", "info")

            if not self.terminal_conn.esta_conectado():
                self.log("Terminal não está conectado", "error")
                return False

            # Volta ao menu: F3 → F2
            self.terminal_conn.enviar_comando('{F3}')
            time.sleep(self._tempo_aleatorio(0.3, 0.7))
            self.terminal_conn.enviar_comando('{F2}')
            time.sleep(self._tempo_aleatorio(0.3, 0.7))

            # Verifica novamente
            tela = self.controle_terminal.copiar_tela()
            texto_linha = self.controle_terminal.extrair_texto(tela, 22, 2, 22, 13).strip()

            if texto_linha != self.TEXTO_LINHA_COMANDO:
                self.log("Falha ao retornar ao menu principal", "error")
                return False

        self.log("Menu principal confirmado", "success")
        return True

    def _acessar_comando_ficha(self) -> bool:
        """
        Acessa o comando de Ficha Financeira (FPEMPSFICF).

        Returns:
            True se acessou com sucesso, False caso contrário
        """
        try:
            self.terminal_conn.enviar_comando(self.COMANDO_FICHA)
            time.sleep(self._tempo_aleatorio(0.8, 1.5))

            self.terminal_conn.enviar_comando('{ENTER}')
            time.sleep(self._tempo_aleatorio(0.8, 1.5))

            return True

        except Exception as e:
            self.log(f"Erro ao acessar comando de ficha: {e}", "error")
            return False

    def _inserir_matricula_beneficiario(self, mat_bene: str) -> bool:
        """
        Insere a matrícula do beneficiário.

        Args:
            mat_bene: Matrícula do beneficiário

        Returns:
            True se inseriu com sucesso, False caso contrário
        """
        try:
            self.terminal_conn.enviar_comando(mat_bene)
            time.sleep(self._tempo_aleatorio(0.3, 0.7))

            self.terminal_conn.enviar_comando('{ENTER}')
            time.sleep(self._tempo_aleatorio(0.3, 0.7))

            return True

        except Exception as e:
            self.log(f"Erro ao inserir matrícula do beneficiário: {e}", "error")
            return False

    def _processar_ano(self, ano: int) -> Optional[str]:
        """
        Processa a ficha de um ano específico.

        Args:
            ano: Ano a processar

        Returns:
            Caminho do arquivo salvo ou None em caso de erro
        """
        self.log(f"Processando ficha do ano {ano}", "info")

        try:
            # Insere o ano
            time.sleep(self._tempo_aleatorio(0.8, 1.5))
            self.terminal_conn.enviar_comando(str(ano))
            time.sleep(self._tempo_aleatorio(0.3, 0.7))

            # Marca para impressão
            self.terminal_conn.enviar_comando('X')
            time.sleep(self._tempo_aleatorio(0.3, 0.7))

            # Confirma
            self.terminal_conn.enviar_comando('{ENTER}')
            time.sleep(self._tempo_aleatorio(0.3, 0.7))

            # Confirma impressão
            self.terminal_conn.enviar_comando('S')
            time.sleep(self._tempo_aleatorio(0.3, 0.7))

            self.terminal_conn.enviar_comando('{ENTER}')
            time.sleep(self._tempo_aleatorio(0.3, 0.7))

            self.terminal_conn.enviar_comando('{ENTER}')

            # Aguarda janela de salvamento aparecer
            time.sleep(self.INTERVALO_APOS_SALVAMENTO)

            # Salva o arquivo
            nome_arquivo = f"{self.mat_inst}_{self.mat_bene}_{ano}.pdf"
            pasta_destino = self._obter_pasta_temporaria()
            caminho_completo = os.path.join(pasta_destino, nome_arquivo)

            if not self._processar_salvamento_arquivo(caminho_completo):
                self.log(f"Falha ao salvar arquivo do ano {ano}", "error")
                return None

            # Verifica se arquivo foi salvo corretamente
            if not self._verificar_arquivo_salvo(caminho_completo):
                self.log(f"Arquivo do ano {ano} não foi salvo corretamente", "error")
                return None

            self.log(f"Ano {ano} processado com sucesso", "success")
            return caminho_completo

        except Exception as e:
            self.log(f"Erro ao processar ano {ano}: {e}", "error")
            return None

    # ===== GRUPO 3: SALVAMENTO DE ARQUIVOS =====

    def _processar_salvamento_arquivo(self, caminho_completo: str) -> bool:
        """
        Processa a janela de salvamento e salva o arquivo.

        Args:
            caminho_completo: Caminho completo onde salvar o arquivo

        Returns:
            True se salvou com sucesso, False caso contrário
        """
        dlg_salvar = self._aguardar_janela_salvar()

        if not dlg_salvar:
            return False

        try:
            dlg_salvar.wait("ready", timeout=10)
            dlg_salvar.type_keys(caminho_completo, with_spaces=True)
            time.sleep(self._tempo_aleatorio(0.8, 1.2))
            dlg_salvar.type_keys('{ENTER}')

            # Aguarda janela fechar
            if not self._aguardar_fechamento_janela(dlg_salvar):
                self.log("Janela não fechou no tempo esperado", "warning")

            return True

        except Exception as e:
            self.log(f"Erro ao processar salvamento: {e}", "error")
            return False

    def _aguardar_janela_salvar(self) -> Optional[object]:
        """
        Aguarda a janela de salvamento aparecer.

        Returns:
            Objeto da janela ou None se não aparecer
        """
        start_time = time.time()

        while time.time() - start_time < self.TIMEOUT_JANELA_SALVAR:
            try:
                dlg_salvar = Desktop(backend="win32").window(title=self.TITULO_JANELA_SALVAR)
                if dlg_salvar.exists():
                    self.log("Janela de salvamento encontrada", "success")
                    return dlg_salvar
            except Exception:
                pass

            time.sleep(1)

        self.log(
            f"Janela '{self.TITULO_JANELA_SALVAR}' não foi encontrada em {self.TIMEOUT_JANELA_SALVAR}s",
            "error"
        )
        return None

    def _aguardar_fechamento_janela(self, janela: object) -> bool:
        """
        Aguarda a janela de salvamento fechar.

        Args:
            janela: Objeto da janela

        Returns:
            True se fechou, False se timeout
        """
        start_time = time.time()

        while janela.exists() and (time.time() - start_time < self.TIMEOUT_FECHAMENTO_JANELA):
            time.sleep(0.5)

        return not janela.exists()

    def _verificar_arquivo_salvo(
        self,
        caminho_arquivo: str,
        tamanho_minimo: Optional[int] = None
    ) -> bool:
        """
        Verifica se um arquivo foi salvo corretamente.

        Args:
            caminho_arquivo: Caminho do arquivo a verificar
            tamanho_minimo: Tamanho mínimo em bytes (default: TAMANHO_MINIMO_FICHA)

        Returns:
            True se arquivo foi salvo corretamente, False caso contrário
        """
        if tamanho_minimo is None:
            tamanho_minimo = self.TAMANHO_MINIMO_FICHA

        inicio = time.time()

        for tentativa in range(self.TENTATIVAS_MAX_VERIFICACAO):
            try:
                if os.path.exists(caminho_arquivo):
                    tamanho = os.path.getsize(caminho_arquivo)

                    if tamanho >= tamanho_minimo:
                        # Aguarda para garantir que escrita terminou
                        time.sleep(0.5)

                        # Verifica estabilidade do tamanho
                        tamanho_final = os.path.getsize(caminho_arquivo)
                        if tamanho_final == tamanho:
                            tempo_total = time.time() - inicio
                            self.log(
                                f"Arquivo verificado: {os.path.basename(caminho_arquivo)} "
                                f"({tamanho_final} bytes, {tempo_total:.1f}s)",
                                "success"
                            )
                            return True

            except Exception as e:
                self.log(f"Erro ao verificar arquivo: {e}", "warning")

            time.sleep(self.INTERVALO_VERIFICACAO)

        tempo_total = time.time() - inicio
        self.log(
            f"Falha na verificação: {os.path.basename(caminho_arquivo)} após {tempo_total:.1f}s",
            "error"
        )
        return False

    # ===== GRUPO 4: PROCESSAMENTO DO PERÍODO =====

    def _validar_periodo(self, ano_ini: str, ano_fin: str) -> bool:
        """
        Valida o período informado.

        Args:
            ano_ini: Ano inicial
            ano_fin: Ano final

        Returns:
            True se período é válido, False caso contrário
        """
        try:
            ano_ini_int = int(ano_ini)
            ano_fin_int = int(ano_fin)

            if ano_ini_int > ano_fin_int:
                self.log(f"Período inválido: {ano_ini} > {ano_fin}", "error")
                return False

            if ano_fin_int - ano_ini_int > 50:
                self.log("Período muito longo (máximo 50 anos)", "error")
                return False

            return True

        except ValueError:
            self.log(f"Anos inválidos: {ano_ini}, {ano_fin}", "error")
            return False

    def _processar_periodo(self, ano_ini: str, ano_fin: str) -> List[Dict]:
        """
        Processa todos os anos do período.

        Args:
            ano_ini: Ano inicial
            ano_fin: Ano final

        Returns:
            Lista de dicionários com informações dos arquivos processados
        """
        ano_ini_int = int(ano_ini)
        ano_fin_int = int(ano_fin)

        arquivos_processados = []

        for ano in range(ano_ini_int, ano_fin_int + 1):
            caminho_arquivo = self._processar_ano(ano)

            if caminho_arquivo:
                tamanho = os.path.getsize(caminho_arquivo)
                arquivos_processados.append({
                    'ano': ano,
                    'caminho': caminho_arquivo,
                    'tamanho': tamanho
                })
            else:
                self.log(f"Falha ao processar ano {ano}", "warning")

            # Aguarda antes do próximo ano
            if ano < ano_fin_int:
                time.sleep(self.INTERVALO_ENTRE_ANOS)

        return arquivos_processados

    # ===== GRUPO 5: MERGE DE PDFs =====

    def _criar_arquivo_unificado(
        self,
        ano_ini: str,
        ano_fin: str,
        arquivos_processados: List[Dict]
    ) -> Optional[str]:
        """
        Cria arquivo PDF unificado a partir dos arquivos individuais.

        Args:
            ano_ini: Ano inicial
            ano_fin: Ano final
            arquivos_processados: Lista de arquivos processados

        Returns:
            Caminho do arquivo final ou None em caso de erro
        """
        self.log("Iniciando merge de PDFs", "info")

        if not arquivos_processados:
            self.log("Nenhum arquivo para fazer merge", "error")
            return None

        # Realiza o merge
        caminho_unificado = self._realizar_merge_pdfs(arquivos_processados)

        if not caminho_unificado:
            return None

        # Verifica integridade do arquivo final
        tamanho_esperado = sum(arq['tamanho'] for arq in arquivos_processados)
        tamanho_minimo = int(tamanho_esperado * self.TAMANHO_MINIMO_MERGE_PERCENT)

        if not self._verificar_arquivo_salvo(caminho_unificado, tamanho_minimo):
            self.log("Arquivo final não passou na verificação", "error")
            return None

        # Remove arquivos temporários
        self._limpar_arquivos_temporarios(arquivos_processados)

        return caminho_unificado

    def _realizar_merge_pdfs(self, arquivos: List[Dict]) -> Optional[str]:
        """
        Realiza o merge dos PDFs.

        Args:
            arquivos: Lista de arquivos para fazer merge

        Returns:
            Caminho do arquivo unificado ou None em caso de erro
        """
        self.log(f"Realizando merge de {len(arquivos)} arquivos", "info")

        for arquivo in arquivos:
            self.log(f"  Arquivo {arquivo['ano']}: {arquivo['tamanho']} bytes", "debug")

        merger = PdfMerger()
        merge_sucesso = True

        try:
            # Adiciona arquivos ao merger
            for arquivo in arquivos:
                try:
                    merger.append(arquivo['caminho'])
                    self.log(f"Adicionado ao merge: {arquivo['ano']}", "success")
                except Exception as e:
                    self.log(f"Erro ao adicionar {arquivo['ano']} ao merge: {e}", "error")
                    merge_sucesso = False

            if not merge_sucesso:
                merger.close()
                return None

            time.sleep(0.5)

            # Define caminho do arquivo final
            pasta_destino = self._obter_pasta_fichas_financeiras()
            os.makedirs(pasta_destino, exist_ok=True)

            caminho_unificado = os.path.join(
                pasta_destino,
                f"{self.mat_inst}_{self.mat_bene}.pdf"
            )

            # Grava o arquivo
            merger.write(caminho_unificado)
            merger.close()

            self.log(f"Arquivo unificado criado: {caminho_unificado}", "success")
            return caminho_unificado

        except Exception as e:
            self.log(f"Erro ao criar arquivo unificado: {e}", "error")
            if 'merger' in locals():
                merger.close()
            return None

    def _limpar_arquivos_temporarios(self, arquivos: List[Dict]) -> None:
        """
        Remove arquivos temporários após merge bem-sucedido.

        Args:
            arquivos: Lista de arquivos a remover
        """
        arquivos_removidos = 0

        for arquivo in arquivos:
            try:
                os.remove(arquivo['caminho'])
                arquivos_removidos += 1
                self.log(f"Removido arquivo temporário: {arquivo['ano']}", "debug")
            except Exception as e:
                self.log(f"Erro ao remover {arquivo['caminho']}: {e}", "warning")

        self.log(f"Arquivos temporários removidos: {arquivos_removidos}/{len(arquivos)}", "info")

    def _finalizar_processo(self) -> None:
        """Finaliza o processo retornando ao menu principal."""
        try:
            time.sleep(0.5)
            self.terminal_conn.enviar_comando('{F12}')
            time.sleep(self._tempo_aleatorio(0.3, 0.7))
            self.terminal_conn.enviar_comando('{F3}')
            time.sleep(self._tempo_aleatorio(0.3, 0.7))
            self.terminal_conn.enviar_comando('{F2}')
            self.log("Processo finalizado, retornou ao menu principal", "success")
        except Exception as e:
            self.log(f"Erro ao finalizar processo: {e}", "warning")

    # ===== GRUPO 6: UTILITÁRIOS =====

    def _tempo_aleatorio(self, min_sec: float = 0.5, max_sec: float = 1.5) -> float:
        """
        Gera tempo aleatório para simular comportamento humano.

        Args:
            min_sec: Tempo mínimo em segundos
            max_sec: Tempo máximo em segundos

        Returns:
            Tempo aleatório em segundos
        """
        return random.uniform(min_sec, max_sec)

    def log(self, mensagem: str, nivel: str = "info") -> None:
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
                "info": "ℹ️",
                "success": "✅",
                "warning": "⚠️",
                "error": "❌",
                "debug": "🔍"
            }.get(nivel, "📝")
            print(f"{prefixo} [{nivel.upper()}] {mensagem}")