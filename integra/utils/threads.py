#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Módulo de gerenciamento de threads para automações do INTEGRA.
Fornece classes base para execução de automações em background sem bloquear a UI.

Autor: Projeto INTEGRA
"""

import time
import threading
import traceback
from typing import Optional, Callable, Dict, Any
from PyQt5.QtCore import QThread, pyqtSignal, QTimer


class AutomacaoThreadBase(QThread):
    """
    Classe base para threads de automação.

    Fornece infraestrutura comum para:
    - Execução em background
    - Comunicação com interface via sinais
    - Sistema de pausa/continuação
    - Sistema de interrupção
    - Tratamento robusto de erros

    Exemplo:
        >>> class MinhaAutomacao(AutomacaoThreadBase):
        ...     def executar_automacao(self):
        ...         self.enviar_log("Iniciando...")
        ...         # ... lógica da automação ...
        ...         return True
    """

    # Sinais para comunicação thread-safe com a interface
    log_signal = pyqtSignal(str, str)  # (mensagem, tipo)
    finished = pyqtSignal()  # Conclusão bem-sucedida
    error_signal = pyqtSignal(str)  # Erro ocorrido
    progress_signal = pyqtSignal(int)  # Progresso (0-100)

    def __init__(self, parametros: Optional[Dict[str, Any]] = None):
        """
        Inicializa a thread de automação.

        Args:
            parametros: Dicionário com parâmetros da automação
        """
        super().__init__()
        self.parametros = parametros or {}
        self.stop_requested = False
        self.pause_event = threading.Event()
        self.pause_event.set()  # Iniciado sem pausa

    def run(self):
        """
        Método principal executado na thread.
        NÃO sobrescrever este método. Sobrescrever executar_automacao().
        """
        try:
            self.enviar_log("Iniciando automação...", "info")

            # Executar a automação (método a ser implementado pela subclasse)
            resultado = self.executar_automacao()

            if self.stop_requested:
                self.enviar_log("Automação interrompida pelo usuário", "warning")
                return

            if resultado:
                self.enviar_log("Automação concluída com sucesso!", "success")
                self.finished.emit()
            else:
                self.enviar_log("Automação concluída com ressalvas", "warning")
                self.error_signal.emit("Verifique o log para detalhes")

        except Exception as e:
            error_message = f"Erro na automação: {str(e)}"
            self.enviar_log(error_message, "error")
            self.error_signal.emit(error_message)

            # Registrar traceback completo
            self.enviar_log("Detalhes do erro:", "error")
            self.enviar_log(traceback.format_exc(), "error")

    def executar_automacao(self) -> bool:
        """
        Método a ser implementado pelas subclasses com a lógica da automação.

        Returns:
            bool: True se bem-sucedido, False caso contrário

        Raises:
            NotImplementedError: Se não for implementado pela subclasse
        """
        raise NotImplementedError(
            "Subclasses devem implementar o método executar_automacao()"
        )

    def enviar_log(self, mensagem: str, tipo: str = "info"):
        """
        Envia mensagem de log para a interface.

        Args:
            mensagem: Texto da mensagem
            tipo: Tipo ("info", "success", "warning", "error", "debug")
        """
        self.log_signal.emit(mensagem, tipo)

    def detectar_tipo_mensagem(self, mensagem: str) -> str:
        """
        Detecta automaticamente o tipo de mensagem baseado no conteúdo.

        Args:
            mensagem: Texto da mensagem

        Returns:
            str: Tipo detectado ("error", "warning" ou "info")
        """
        mensagem_lower = mensagem.lower()

        if any(palavra in mensagem_lower for palavra in
               ["erro", "falha", "exception", "crítico"]):
            return "error"
        elif any(palavra in mensagem_lower for palavra in
                 ["aviso", "atenção", "alerta", "cuidado"]):
            return "warning"
        else:
            return "info"

    def atualizar_progresso(self, percentual: int):
        """
        Atualiza o progresso da automação.

        Args:
            percentual: Valor entre 0 e 100
        """
        percentual = max(0, min(100, percentual))  # Limitar entre 0-100
        self.progress_signal.emit(percentual)

    def stop(self):
        """Solicita interrupção da thread."""
        self.stop_requested = True
        self.pause_event.set()  # Liberar pausa se estiver pausado
        self.enviar_log("Solicitação de interrupção recebida", "warning")

    def verificar_interrupcao(self):
        """
        Verifica se houve solicitação de interrupção.
        Use dentro de loops para permitir cancelamento.

        Raises:
            InterruptedError: Se interrupção foi solicitada
        """
        if self.stop_requested:
            raise InterruptedError("Automação interrompida pelo usuário")

    def pausar(self, mensagem: str = "Aguardando ação do usuário..."):
        """
        Pausa a execução aguardando ação do usuário.

        Args:
            mensagem: Mensagem a ser exibida
        """
        self.pause_event.clear()
        self.enviar_log(mensagem, "warning")
        self.pause_event.wait()

        # Verificar se foi interrompido durante a pausa
        self.verificar_interrupcao()

        self.enviar_log("Automação retomada pelo usuário", "info")

    def continuar(self):
        """Libera a pausa da automação."""
        self.pause_event.set()

    def aguardar(self, segundos: float, mensagem: Optional[str] = None):
        """
        Aguarda um tempo permitindo interrupção.

        Args:
            segundos: Tempo de espera
            mensagem: Mensagem opcional a ser exibida
        """
        if mensagem:
            self.enviar_log(mensagem, "info")

        # Dividir em intervalos pequenos para permitir interrupção
        intervalos = int(segundos * 10)
        for _ in range(intervalos):
            self.verificar_interrupcao()
            time.sleep(0.1)

    def executar_etapa(self, funcao: Callable, descricao: str) -> Any:
        """
        Executa uma etapa da automação com tratamento de erros.

        Args:
            funcao: Função a ser executada
            descricao: Descrição da etapa para logs

        Returns:
            Resultado da função

        Raises:
            Exception: Se a função falhar
        """
        try:
            self.enviar_log(f"Executando: {descricao}", "info")
            resultado = funcao()
            self.enviar_log(f"✓ Concluído: {descricao}", "success")
            return resultado
        except Exception as e:
            self.enviar_log(f"✗ Erro em: {descricao}", "error")
            raise

    def obter_parametro(self, chave: str, padrao: Any = None) -> Any:
        """
        Obtém um parâmetro da automação.

        Args:
            chave: Nome do parâmetro
            padrao: Valor padrão se não existir

        Returns:
            Valor do parâmetro
        """
        return self.parametros.get(chave, padrao)


class AutomacaoThreadComIntegrador(AutomacaoThreadBase):
    """
    Thread de automação que integra com um integrador externo.

    Útil quando a lógica de automação está em uma classe separada
    (como IntegradorAutomacao, IntegradorSelenium, etc.)
    """

    def __init__(self, integrador_class, parametros: Optional[Dict[str, Any]] = None):
        """
        Inicializa com uma classe integradora.

        Args:
            integrador_class: Classe do integrador (não instância)
            parametros: Parâmetros da automação
        """
        super().__init__(parametros)
        self.integrador_class = integrador_class
        self.integrador = None
        self.timer = None

    def executar_automacao(self) -> bool:
        """
        Executa automação usando o integrador.

        Returns:
            bool: True se bem-sucedido
        """
        try:
            # Criar instância do integrador com callbacks
            self.integrador = self.integrador_class(
                callback_log=self.enviar_log,
                callback_pausa=self.pausar
            )

            # Configurar sincronização de stop_requested
            self._configurar_sincronizacao_stop()

            # Configurar integrador (ex: Selenium driver)
            if hasattr(self.integrador, 'configurar_driver'):
                opcoes = self.parametros.get('opcoes_driver')
                if not self.integrador.configurar_driver(opcoes):
                    raise RuntimeError("Falha ao configurar driver")

            # Obter tipo de automação
            tipo_automacao = self.parametros.get('tipo_automacao', 'default')

            # Executar automação específica
            resultado = self.integrador.executar_automacao(
                tipo_automacao,
                self.parametros
            )

            # Fechar recursos
            if hasattr(self.integrador, 'fechar_driver'):
                self.integrador.fechar_driver()

            return resultado

        finally:
            # Garantir limpeza
            if self.timer:
                self.timer.stop()

    def _configurar_sincronizacao_stop(self):
        """Configura sincronização da flag stop_requested com o integrador."""
        if not hasattr(self.integrador, 'set_stop_requested'):
            return

        def atualizar_stop():
            self.integrador.set_stop_requested(self.stop_requested)

        self.timer = QTimer()
        self.timer.timeout.connect(atualizar_stop)
        self.timer.start(100)  # Verificar a cada 100ms


class AutomacaoThreadSimples(AutomacaoThreadBase):
    """
    Thread de automação simples que executa uma função.

    Útil para automações simples sem necessidade de integrador.

    Exemplo:
        >>> def minha_funcao(thread):
        ...     thread.enviar_log("Processando...")
        ...     time.sleep(2)
        ...     return True
        >>>
        >>> thread = AutomacaoThreadSimples(minha_funcao)
        >>> thread.start()
    """

    def __init__(self, funcao: Callable, parametros: Optional[Dict[str, Any]] = None):
        """
        Inicializa com uma função a ser executada.

        Args:
            funcao: Função que recebe a thread como primeiro argumento
            parametros: Parâmetros adicionais
        """
        super().__init__(parametros)
        self.funcao = funcao

    def executar_automacao(self) -> bool:
        """
        Executa a função fornecida.

        Returns:
            bool: Resultado da função
        """
        return self.funcao(self)


# Classe de compatibilidade com código legado
class AutomacaoThread(AutomacaoThreadComIntegrador):
    """
    Classe para compatibilidade com código legado do INTEGRA 3.0.

    Mantém a mesma interface do código original.
    """

    def __init__(self, login, senha, tipo_automacao, token=None, parametros_adicionais=None):
        """
        Inicializa thread de automação (interface legada).

        Args:
            login: Login do usuário
            senha: Senha do usuário
            tipo_automacao: Tipo de automação a executar
            token: Token opcional
            parametros_adicionais: Parâmetros extras
        """
        # Importar aqui para evitar dependência circular
        try:
            from integrador_automacoes import IntegradorAutomacao
        except ImportError:
            raise ImportError(
                "IntegradorAutomacao não encontrado. "
                "Use AutomacaoThreadBase para criar sua própria implementação."
            )

        # Montar dicionário de parâmetros
        parametros = {
            'user': login,
            'senha': senha,
            'tipo_automacao': tipo_automacao,
            'token': token,
            **(parametros_adicionais or {})
        }

        super().__init__(IntegradorAutomacao, parametros)

        # Manter atributos para compatibilidade
        self.login = login
        self.senha = senha
        self.tipo_automacao = tipo_automacao
        self.token = token
        self.parametros_adicionais = parametros_adicionais or {}

    def enviar_log(self, mensagem: str, tipo: Optional[str] = None):
        """
        Mantém compatibilidade com método original que detecta tipo automaticamente.
        """
        if tipo is None:
            tipo = self.detectar_tipo_mensagem(mensagem)
        super().enviar_log(mensagem, tipo)

    def pausar_ate_usuario(self, mensagem: str):
        """Método de compatibilidade com código legado."""
        self.pausar(mensagem)

    def liberar_pausa(self):
        """Método de compatibilidade com código legado."""
        self.continuar()


# Função de conveniência
def criar_thread_automacao(funcao: Callable,
                           parametros: Optional[Dict[str, Any]] = None) -> AutomacaoThreadSimples:
    """
    Cria uma thread de automação simples.

    Args:
        funcao: Função a ser executada (recebe thread como argumento)
        parametros: Parâmetros opcionais

    Returns:
        AutomacaoThreadSimples configurada
    """
    return AutomacaoThreadSimples(funcao, parametros)


# Exemplo de uso
if __name__ == "__main__":
    import sys
    from PyQt5.QtWidgets import QApplication, QMainWindow, QTextEdit, QPushButton, QVBoxLayout, QWidget


    class JanelaTeste(QMainWindow):
        def __init__(self):
            super().__init__()
            self.setWindowTitle("Teste AutomacaoThread")
            self.setGeometry(100, 100, 600, 400)

            widget = QWidget()
            layout = QVBoxLayout()

            self.log_text = QTextEdit()
            self.log_text.setReadOnly(True)
            layout.addWidget(self.log_text)

            btn_iniciar = QPushButton("Iniciar Automação")
            btn_iniciar.clicked.connect(self.iniciar_automacao)
            layout.addWidget(btn_iniciar)

            btn_parar = QPushButton("Parar")
            btn_parar.clicked.connect(self.parar_automacao)
            layout.addWidget(btn_parar)

            widget.setLayout(layout)
            self.setCentralWidget(widget)

            self.thread = None

        def iniciar_automacao(self):
            def minha_automacao(thread):
                for i in range(10):
                    thread.enviar_log(f"Etapa {i + 1}/10", "info")
                    thread.atualizar_progresso((i + 1) * 10)
                    thread.aguardar(1, f"Aguardando... {i + 1}s")
                return True

            self.thread = criar_thread_automacao(minha_automacao)
            self.thread.log_signal.connect(self.adicionar_log)
            self.thread.finished.connect(lambda: self.adicionar_log("Concluído!", "success"))
            self.thread.start()

        def parar_automacao(self):
            if self.thread:
                self.thread.stop()

        def adicionar_log(self, msg, tipo="info"):
            self.log_text.append(f"[{tipo.upper()}] {msg}")


    app = QApplication(sys.argv)
    janela = JanelaTeste()
    janela.show()
    sys.exit(app.exec_())