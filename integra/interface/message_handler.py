#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Módulo de gerenciamento de mensagens para interfaces PyQt5 do INTEGRA.
Fornece logs coloridos e formatados para componentes QTextEdit.

Autor: Projeto INTEGRA
"""

import time
from typing import Optional, Callable
from PyQt5 import QtWidgets, QtGui, QtCore


class MessageHandler:
    """
    Gerenciador de mensagens para interface gráfica PyQt5 com formatação colorida.

    Esta classe permite exibir mensagens em um componente QTextEdit
    com cores diferentes conforme o tipo de mensagem (info, warning, error, success).

    Exemplo:
        >>> text_edit = QTextEdit()
        >>> handler = MessageHandler(text_edit)
        >>> handler.add_message("Operação iniciada", "info")
        >>> handler.add_message("Atenção necessária", "warning")
        >>> handler.add_message("Erro crítico", "error")
    """

    # Definição de cores padrão
    CORES = {
        'info': QtGui.QColor(0, 170, 0),  # Verde
        'success': QtGui.QColor(0, 200, 0),  # Verde mais claro
        'warning': QtGui.QColor(255, 165, 0),  # Laranja
        'error': QtGui.QColor(255, 0, 0),  # Vermelho
        'debug': QtGui.QColor(128, 128, 128),  # Cinza
    }

    def __init__(self, text_edit: QtWidgets.QTextEdit, callback: Optional[Callable] = None):
        """
        Inicializa o manipulador de mensagens.

        Args:
            text_edit: Widget QTextEdit para exibir as mensagens
            callback: Função opcional a ser chamada após adicionar uma mensagem
        """
        if not isinstance(text_edit, QtWidgets.QTextEdit):
            raise TypeError("text_edit deve ser uma instância de QTextEdit")

        self.text_edit = text_edit
        self.callback = callback
        self._mensagens_historico = []
        self._contador_mensagens = 0

    def add_message(self, message: str, message_type: str = "info"):
        """
        Adiciona uma mensagem ao TextEdit com formatação de cor e timestamp.

        Args:
            message: Texto da mensagem a ser exibida
            message_type: Tipo da mensagem ("info", "success", "warning", "error", "debug")

        Raises:
            ValueError: Se message_type não for reconhecido
        """
        # Validar tipo de mensagem
        if message_type not in self.CORES:
            raise ValueError(
                f"Tipo de mensagem '{message_type}' inválido. "
                f"Use um dos seguintes: {', '.join(self.CORES.keys())}"
            )

        # Formatação da hora
        timestamp = time.strftime("[%d/%m/%Y %H:%M:%S]")
        message_with_time = f"{timestamp} {message}"

        # Armazenar no histórico
        self._mensagens_historico.append({
            'timestamp': timestamp,
            'message': message,
            'type': message_type
        })
        self._contador_mensagens += 1

        # Obter cor conforme o tipo
        color = self.CORES[message_type]

        try:
            # Mover o cursor para o final do texto
            self.text_edit.moveCursor(QtGui.QTextCursor.End)

            # Mudar a cor do texto
            self.text_edit.setTextColor(color)

            # Inserir a mensagem
            self.text_edit.append(message_with_time)

            # Resetar para a cor padrão (info)
            self.text_edit.setTextColor(self.CORES['info'])

            # Garantir que o cursor fique visível
            self.text_edit.ensureCursorVisible()

            # Chamar o callback se fornecido
            if self.callback:
                try:
                    self.callback()
                except Exception as e:
                    print(f"Erro ao executar callback: {e}")

            # Processar eventos pendentes para atualizar a interface
            QtWidgets.QApplication.processEvents()

        except Exception as e:
            print(f"Erro ao adicionar mensagem no log: {str(e)}")
            # Tenta um fallback mais simples
            try:
                self.text_edit.append(message_with_time)
            except Exception as fallback_error:
                print(f"Erro crítico ao registrar mensagem: {message_with_time}")
                print(f"Detalhes do erro: {fallback_error}")

    def add_info(self, message: str):
        """Atalho para adicionar mensagem do tipo info."""
        self.add_message(message, "info")

    def add_success(self, message: str):
        """Atalho para adicionar mensagem do tipo success."""
        self.add_message(message, "success")

    def add_warning(self, message: str):
        """Atalho para adicionar mensagem do tipo warning."""
        self.add_message(message, "warning")

    def add_error(self, message: str):
        """Atalho para adicionar mensagem do tipo error."""
        self.add_message(message, "error")

    def add_debug(self, message: str):
        """Atalho para adicionar mensagem do tipo debug."""
        self.add_message(message, "debug")

    def clear(self):
        """Limpa todas as mensagens do TextEdit."""
        try:
            self.text_edit.clear()
            self._mensagens_historico.clear()
            self._contador_mensagens = 0
        except Exception as e:
            print(f"Erro ao limpar mensagens: {e}")

    def get_historico(self) -> list:
        """
        Retorna o histórico de mensagens.

        Returns:
            list: Lista de dicionários com timestamp, message e type
        """
        return self._mensagens_historico.copy()

    def export_log(self, filepath: str) -> bool:
        """
        Exporta o log de mensagens para um arquivo de texto.

        Args:
            filepath: Caminho do arquivo onde salvar o log

        Returns:
            bool: True se exportado com sucesso
        """
        try:
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write("=" * 80 + "\n")
                f.write("LOG DE MENSAGENS - INTEGRA\n")
                f.write("=" * 80 + "\n\n")

                for msg in self._mensagens_historico:
                    f.write(f"{msg['timestamp']} [{msg['type'].upper()}] {msg['message']}\n")

                f.write("\n" + "=" * 80 + "\n")
                f.write(f"Total de mensagens: {self._contador_mensagens}\n")
                f.write("=" * 80 + "\n")

            return True
        except Exception as e:
            print(f"Erro ao exportar log: {e}")
            return False

    def obter_estatisticas(self) -> dict:
        """
        Retorna estatísticas sobre as mensagens processadas.

        Returns:
            dict: Dicionário com contadores por tipo de mensagem
        """
        stats = {
            'total': self._contador_mensagens,
            'por_tipo': {}
        }

        for msg in self._mensagens_historico:
            tipo = msg['type']
            stats['por_tipo'][tipo] = stats['por_tipo'].get(tipo, 0) + 1

        return stats

    def set_cor_customizada(self, message_type: str, cor: QtGui.QColor):
        """
        Define uma cor customizada para um tipo de mensagem.

        Args:
            message_type: Tipo de mensagem
            cor: Objeto QColor com a nova cor
        """
        if not isinstance(cor, QtGui.QColor):
            raise TypeError("cor deve ser uma instância de QColor")

        self.CORES[message_type] = cor


class MessageHandlerThreadSafe(MessageHandler):
    """
    Versão thread-safe do MessageHandler para uso em threads de automação.

    Utiliza sinais Qt para garantir que as atualizações da interface
    sejam feitas na thread principal.
    """

    def __init__(self, text_edit: QtWidgets.QTextEdit, callback: Optional[Callable] = None):
        super().__init__(text_edit, callback)
        self._signal_emitter = _MessageSignalEmitter()
        self._signal_emitter.message_signal.connect(self._add_message_slot)

    def add_message(self, message: str, message_type: str = "info"):
        """
        Adiciona mensagem de forma thread-safe usando sinais Qt.

        Args:
            message: Texto da mensagem
            message_type: Tipo da mensagem
        """
        # Emitir sinal para adicionar mensagem na thread principal
        self._signal_emitter.message_signal.emit(message, message_type)

    @QtCore.pyqtSlot(str, str)
    def _add_message_slot(self, message: str, message_type: str):
        """Slot que recebe o sinal e adiciona a mensagem na thread principal."""
        super().add_message(message, message_type)


class _MessageSignalEmitter(QtCore.QObject):
    """
    Classe auxiliar para emitir sinais Qt de mensagens.
    Usada internamente pelo MessageHandlerThreadSafe.
    """
    message_signal = QtCore.pyqtSignal(str, str)


# Função de conveniência
def criar_message_handler(text_edit: QtWidgets.QTextEdit,
                          thread_safe: bool = False,
                          callback: Optional[Callable] = None) -> MessageHandler:
    """
    Cria uma instância de MessageHandler configurada.

    Args:
        text_edit: Widget QTextEdit
        thread_safe: Se True, cria versão thread-safe
        callback: Função opcional de callback

    Returns:
        MessageHandler ou MessageHandlerThreadSafe
    """
    if thread_safe:
        return MessageHandlerThreadSafe(text_edit, callback)
    else:
        return MessageHandler(text_edit, callback)


# Exemplo de uso
if __name__ == "__main__":
    import sys

    app = QtWidgets.QApplication(sys.argv)

    # Criar janela de teste
    window = QtWidgets.QWidget()
    window.setWindowTitle("Teste MessageHandler INTEGRA")
    window.setGeometry(100, 100, 600, 400)

    layout = QtWidgets.QVBoxLayout()

    # Criar QTextEdit
    text_edit = QtWidgets.QTextEdit()
    text_edit.setReadOnly(True)
    layout.addWidget(text_edit)

    # Criar MessageHandler
    handler = MessageHandler(text_edit)

    # Adicionar botões de teste
    btn_layout = QtWidgets.QHBoxLayout()

    btn_info = QtWidgets.QPushButton("Info")
    btn_info.clicked.connect(lambda: handler.add_info("Mensagem informativa"))
    btn_layout.addWidget(btn_info)

    btn_success = QtWidgets.QPushButton("Success")
    btn_success.clicked.connect(lambda: handler.add_success("Operação bem-sucedida!"))
    btn_layout.addWidget(btn_success)

    btn_warning = QtWidgets.QPushButton("Warning")
    btn_warning.clicked.connect(lambda: handler.add_warning("Atenção necessária"))
    btn_layout.addWidget(btn_warning)

    btn_error = QtWidgets.QPushButton("Error")
    btn_error.clicked.connect(lambda: handler.add_error("Erro detectado!"))
    btn_layout.addWidget(btn_error)

    btn_clear = QtWidgets.QPushButton("Limpar")
    btn_clear.clicked.connect(handler.clear)
    btn_layout.addWidget(btn_clear)

    layout.addLayout(btn_layout)

    # Estatísticas
    btn_stats = QtWidgets.QPushButton("Mostrar Estatísticas")


    def mostrar_stats():
        stats = handler.obter_estatisticas()
        handler.add_info(f"Estatísticas: {stats}")


    btn_stats.clicked.connect(mostrar_stats)
    layout.addWidget(btn_stats)

    window.setLayout(layout)
    window.show()

    # Mensagens iniciais
    handler.add_info("Sistema MessageHandler inicializado")
    handler.add_success("Pronto para uso!")

    sys.exit(app.exec_())