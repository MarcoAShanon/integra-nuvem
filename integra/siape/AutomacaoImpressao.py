# -*- coding: utf-8 -*-
"""
Módulo: AutomacaoImpressao
Descrição: Automação de janelas de impressão do Windows para salvar PDFs
Autor: INTEGRA Project
Data: 28/10/2025
Versão: 1.1 - CORRIGIDO: Enter nas janelas específicas
"""

import time
import random
from pathlib import Path
from typing import Optional, Callable
from pywinauto import Application


class AutomacaoImpressao:
    """Automatiza o processo de impressão em PDF no Windows."""

    def __init__(
            self,
            callback_log: Optional[Callable[[str, str], None]] = None,
            timeout_padrao: float = 10.0
    ):
        self.callback_log = callback_log
        self.timeout_padrao = timeout_padrao

    def log(self, mensagem: str, nivel: str = "info") -> None:
        if self.callback_log:
            self.callback_log(mensagem, nivel)

    def _tempo_aleatorio(self, min_sec: float = 0.5, max_sec: float = 1.5) -> float:
        return random.uniform(min_sec, max_sec)

    def _conectar_janela(
            self,
            titulo: str,
            timeout: Optional[float] = None,
            usar_regex: bool = False
    ) -> tuple[Optional[Application], Optional[object]]:
        timeout = timeout or self.timeout_padrao
        try:
            if usar_regex:
                app = Application().connect(title_re=titulo, timeout=timeout)
                dlg = app.window(title_re=titulo)
            else:
                app = Application().connect(title=titulo, timeout=timeout)
                dlg = app[titulo]
            return app, dlg
        except Exception as e:
            self.log("Erro ao conectar janela '{}': {}".format(titulo, str(e)), "error")
            return None, None

    def _selecionar_impressora_pdf(
            self,
            dlg: object,
            nome_impressora: str = "Microsoft Print to PDF"
    ) -> bool:
        try:
            dlg.set_focus()
            time.sleep(self._tempo_aleatorio(0.2, 0.4))

            # Digitar nome da impressora
            dlg.type_keys(nome_impressora)
            time.sleep(self._tempo_aleatorio(0.3, 0.6))

            # CORRIGIDO: Enter na janela específica, não globalmente
            dlg.type_keys("{ENTER}")
            time.sleep(self._tempo_aleatorio(0.2, 0.4))

            return True
        except Exception as e:
            self.log("Erro ao selecionar impressora: {}".format(str(e)), "error")
            return False

    def _salvar_arquivo_pdf(self, dlg: object, caminho_completo: Path) -> bool:
        try:
            caminho_str = str(caminho_completo)
            caminho_formatado = caminho_str.replace(" ", "{SPACE}")

            dlg.set_focus()
            time.sleep(self._tempo_aleatorio(0.2, 0.4))

            # Digitar caminho completo
            dlg.type_keys(caminho_formatado)
            time.sleep(self._tempo_aleatorio(0.5, 0.8))

            # CORRIGIDO: Enter na janela específica, não globalmente
            dlg.type_keys("{ENTER}")
            time.sleep(self._tempo_aleatorio(0.3, 0.5))

            return True
        except Exception as e:
            self.log("Erro ao salvar arquivo: {}".format(str(e)), "error")
            return False

    def salvar_pdf(
            self,
            caminho_destino: Path,
            nome_arquivo: str,
            nome_impressora: str = "Microsoft Print to PDF",
            timeout_impressao: Optional[float] = None,
            timeout_salvamento: Optional[float] = None
    ) -> bool:
        self.log("🔄 Iniciando automação de impressão...", "info")

        if not nome_arquivo.endswith(".pdf"):
            nome_arquivo = "{}.pdf".format(nome_arquivo)

        caminho_completo = caminho_destino / nome_arquivo

        try:
            caminho_destino.mkdir(parents=True, exist_ok=True)
        except Exception as e:
            self.log("Erro ao criar diretório: {}".format(str(e)), "error")
            return False

        # Etapa 1: Janela "Imprimir"
        self.log("   ▶ Aguardando janela de impressão...", "info")
        app_imprimir, dlg_imprimir = self._conectar_janela(
            "Imprimir", timeout=timeout_impressao, usar_regex=True
        )

        if not app_imprimir or not dlg_imprimir:
            self.log("❌ Erro: Janela de impressão não encontrada", "error")
            return False

        # Etapa 2: Selecionar impressora
        self.log("   ▶ Selecionando impressora PDF...", "info")
        if not self._selecionar_impressora_pdf(dlg_imprimir, nome_impressora):
            return False

        # Etapa 3: Janela "Salvar Saída de Impressão como"
        self.log("   ▶ Aguardando janela de salvamento...", "info")
        app_salvar, dlg_salvar = self._conectar_janela(
            "Salvar Saída de Impressão como", timeout=timeout_salvamento, usar_regex=False
        )

        if not app_salvar or not dlg_salvar:
            self.log("❌ Erro: Janela de salvamento não encontrada", "error")
            return False

        # Etapa 4: Salvar arquivo
        self.log("   ▶ Salvando PDF...", "info")
        if not self._salvar_arquivo_pdf(dlg_salvar, caminho_completo):
            return False

        time.sleep(self._tempo_aleatorio(0.5, 1.0))

        if caminho_completo.exists():
            self.log("✅ PDF salvo: {}".format(nome_arquivo), "success")
            return True
        else:
            self.log("❌ Erro: PDF não foi criado em {}".format(str(caminho_completo)), "error")
            return False

    def salvar_pdf_simples(self, caminho_completo: str, nome_impressora: str = "Microsoft Print to PDF") -> bool:
        caminho = Path(caminho_completo)
        return self.salvar_pdf(
            caminho_destino=caminho.parent,
            nome_arquivo=caminho.name,
            nome_impressora=nome_impressora
        )