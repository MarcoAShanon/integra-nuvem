# -*- coding: utf-8 -*-
"""
Módulo: ComprovanteLancamentoModulo
Descrição: Gera comprovante de lançamento em módulo no SIAPE (GRCOSITPRO)
Autor: INTEGRA Project
Data: 28/10/2025
Versão: 1.2 - Com AutomacaoImpressao integrado (opcional)
"""

import time
import random
from typing import Optional, Tuple, Callable, Dict
from pathlib import Path

from .Terminal3270Connection import Terminal3270Connection
from .AutomacaoImpressao import AutomacaoImpressao


class ComprovanteLancamentoModulo:
    """Gera comprovante de lançamento em módulo no SIAPE."""

    COMANDO_GRCOSITPRO = '>GRCOSITPRO'
    TECLA_CONFIRMAR = 'S'
    TIMEOUT_CURTO = (0.3, 0.7)
    TIMEOUT_MEDIO = (0.8, 1.5)
    TIMEOUT_LONGO = (1.5, 2.5)
    TIMEOUT_IMPRESSAO = (2.0, 3.0)

    def __init__(
            self,
            terminal_conn: Terminal3270Connection,
            processo_administrativo: str,
            callback_log: Optional[Callable[[str, str], None]] = None,
            diretorio_saida: Optional[Path] = None
    ):
        self.terminal_conn = terminal_conn
        self.processo_administrativo = processo_administrativo
        self.callback_log = callback_log
        self.diretorio_saida = diretorio_saida  # 🆕 Diretório customizado para salvar PDF

        # Instanciar AutomacaoImpressao
        self.automacao_impressao = AutomacaoImpressao(callback_log=callback_log)

        self._validar_processo()
        self.componentes = self._extrair_processo_administrativo()

    def _validar_processo(self) -> None:
        """Valida formato do processo administrativo."""
        if not self.processo_administrativo:
            raise ValueError("Processo administrativo não pode ser vazio")
        if '/' not in self.processo_administrativo or '-' not in self.processo_administrativo:
            raise ValueError("Formato inválido. Esperado: 14022.014588/24-40")

    def _extrair_processo_administrativo(self) -> Dict[str, str]:
        """Extrai componentes do processo administrativo."""
        partes = self.processo_administrativo.replace('.', '/').replace('-', '/').split('/')
        return {
            'unidade': partes[0].zfill(5),
            'identificador': partes[1].zfill(6),
            'ano': partes[2].zfill(2),
            'digito': partes[3].zfill(2)
        }

    def _obter_caminho_pdf(self) -> Path:
        """Obtém caminho completo para salvar PDF."""
        # 🆕 Se diretorio_saida foi fornecido, usar ele
        if self.diretorio_saida:
            caminho = Path(self.diretorio_saida) / "comprovante_lancamento_modulo.pdf"
            caminho.parent.mkdir(parents=True, exist_ok=True)
            return caminho

        # Comportamento padrão (fallback - criar baseado no processo administrativo)
        processo_normalizado = self.processo_administrativo.replace('/', '_')
        caminho = Path.cwd() / "documentos" / "saida" / processo_normalizado / "comprovante_lancamento_modulo.pdf"
        caminho.parent.mkdir(parents=True, exist_ok=True)
        return caminho

    def _tempo_aleatorio(self, min_sec: float, max_sec: float) -> float:
        """Gera tempo aleatório para simular comportamento humano."""
        return random.uniform(min_sec, max_sec)

    def log(self, mensagem: str, nivel: str = "info") -> None:
        """Registra log via callback ou print."""
        if self.callback_log:
            self.callback_log(mensagem, nivel)
        else:
            prefixo = {"info": "INFO", "success": "SUCCESS", "warning": "WARNING", "error": "ERROR",
                       "debug": "DEBUG"}.get(nivel, "LOG")
            print("[{}] {}".format(prefixo, mensagem))

    def gerar_comprovante(self, gerar_pdf: bool = True) -> Tuple[bool, Optional[str]]:
        """
        Executa processo completo de geração do comprovante.

        Args:
            gerar_pdf: Se True, gera e salva PDF automaticamente. Se False, apenas acessa o módulo.

        Returns:
            tuple: (sucesso, caminho_pdf)
        """
        inicio = time.time()

        try:
            self.log("=" * 60, "info")
            self.log("📄 GERANDO COMPROVANTE DE LANÇAMENTO EM MÓDULO", "info")
            self.log("=" * 60, "info")

            if not self._acessar_grcositpro():
                return False, None

            if not self._informar_processo():
                self._sair_telas()
                return False, None

            if not self._confirmar_consulta():
                self._sair_telas()
                return False, None

            # Gerar PDF apenas se solicitado
            caminho_pdf = None
            if gerar_pdf:
                caminho_pdf = self._gerar_pdf()
                if not caminho_pdf:
                    self._sair_telas()
                    return False, None

            self._sair_telas()

            tempo_decorrido = time.time() - inicio
            self.log("=" * 60, "success")
            self.log("✅ COMPROVANTE GERADO COM SUCESSO!", "success")
            if caminho_pdf:
                self.log("   Arquivo: {}".format(caminho_pdf.name), "success")
            self.log("   Tempo: {:.2f}s".format(tempo_decorrido), "success")
            self.log("=" * 60, "success")

            return True, str(caminho_pdf) if caminho_pdf else None

        except Exception as e:
            self.log("❌ Erro inesperado: {}".format(str(e)), "error")
            import traceback
            self.log(traceback.format_exc(), "error")
            self._sair_telas()
            return False, None

    def _acessar_grcositpro(self) -> bool:
        """Acessa comando GRCOSITPRO no SIAPE."""
        try:
            self.log("🔄 Acessando GRCOSITPRO...", "info")
            time.sleep(self._tempo_aleatorio(*self.TIMEOUT_MEDIO))

            if not self.terminal_conn.enviar_comando(self.COMANDO_GRCOSITPRO):
                return False
            time.sleep(self._tempo_aleatorio(*self.TIMEOUT_CURTO))

            if not self.terminal_conn.enviar_comando('{ENTER}'):
                return False
            time.sleep(self._tempo_aleatorio(*self.TIMEOUT_MEDIO))

            self.log("✅ GRCOSITPRO acessado", "success")
            return True
        except Exception as e:
            self.log("❌ Erro ao acessar GRCOSITPRO: {}".format(e), "error")
            return False

    def _informar_processo(self) -> bool:
        """Informa processo administrativo."""
        try:
            processo = self.componentes
            self.log("🔄 Informando processo administrativo...", "info")
            self.log("   Processo: {}.{}/{}-{}".format(
                processo['unidade'], processo['identificador'],
                processo['ano'], processo['digito']
            ), "info")

            time.sleep(self._tempo_aleatorio(*self.TIMEOUT_MEDIO))

            for campo in ['unidade', 'identificador', 'ano', 'digito']:
                if not self.terminal_conn.enviar_comando(processo[campo]):
                    return False
                time.sleep(self._tempo_aleatorio(*self.TIMEOUT_CURTO))

            if not self.terminal_conn.enviar_comando('{ENTER}'):
                return False
            time.sleep(self._tempo_aleatorio(*self.TIMEOUT_MEDIO))

            self.log("✅ Processo informado", "success")
            return True
        except Exception as e:
            self.log("❌ Erro ao informar processo: {}".format(e), "error")
            return False

    def _confirmar_consulta(self) -> bool:
        """Confirma consulta com 'S'."""
        try:
            self.log("🔄 Confirmando consulta...", "info")
            time.sleep(self._tempo_aleatorio(*self.TIMEOUT_MEDIO))

            if not self.terminal_conn.enviar_comando(self.TECLA_CONFIRMAR):
                return False
            time.sleep(self._tempo_aleatorio(*self.TIMEOUT_CURTO))

            if not self.terminal_conn.enviar_comando('{ENTER}'):
                return False
            time.sleep(self._tempo_aleatorio(*self.TIMEOUT_LONGO))

            self.log("✅ Consulta confirmada", "success")
            return True
        except Exception as e:
            self.log("❌ Erro ao confirmar consulta: {}".format(e), "error")
            return False

    def _gerar_pdf(self) -> Optional[Path]:
        """
        Gera PDF do comprovante usando AutomacaoImpressao.

        Returns:
            Path do PDF gerado ou None se erro
        """
        try:
            caminho_pdf = self._obter_caminho_pdf()

            self.log("🔄 Gerando PDF do comprovante...", "info")
            time.sleep(self._tempo_aleatorio(*self.TIMEOUT_IMPRESSAO))

            # Enviar Ctrl+P para abrir janela de impressão
            if not self.terminal_conn.enviar_comando('^p'):
                self.log("❌ Falha ao enviar Ctrl+P", "error")
                return None

            time.sleep(self._tempo_aleatorio(*self.TIMEOUT_LONGO))

            # Usar AutomacaoImpressao para salvar PDF
            sucesso = self.automacao_impressao.salvar_pdf(
                caminho_destino=caminho_pdf.parent,
                nome_arquivo=caminho_pdf.name,
                timeout_impressao=10.0,
                timeout_salvamento=10.0
            )

            if sucesso:
                self.log("✅ PDF gerado com sucesso", "success")
                return caminho_pdf
            else:
                self.log("❌ Erro ao salvar PDF", "error")
                return None

        except Exception as e:
            self.log("❌ Erro ao gerar PDF: {}".format(e), "error")
            return None

    def _sair_telas(self) -> None:
        """Sai das telas e posiciona cursor."""
        try:
            self.log("🔄 Finalizando...", "info")
            time.sleep(self._tempo_aleatorio(*self.TIMEOUT_CURTO))
            self.terminal_conn.enviar_comando('{F3}')
            time.sleep(self._tempo_aleatorio(*self.TIMEOUT_CURTO))
            self.terminal_conn.enviar_comando('{F2}')
            time.sleep(self._tempo_aleatorio(*self.TIMEOUT_CURTO))
        except Exception as e:
            self.log("⚠ Erro ao sair das telas: {}".format(e), "warning")


def gerar_comprovante_lancamento(
        terminal_conn: Terminal3270Connection,
        processo_administrativo: str,
        callback_log: Optional[Callable[[str, str], None]] = None,
        gerar_pdf: bool = True
) -> Tuple[bool, Optional[str]]:
    """Função auxiliar para gerar comprovante de lançamento."""
    gerador = ComprovanteLancamentoModulo(terminal_conn, processo_administrativo, callback_log)
    return gerador.gerar_comprovante(gerar_pdf=gerar_pdf)