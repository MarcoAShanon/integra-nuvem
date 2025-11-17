#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Módulo de interface base para aplicações INTEGRA.
Fornece janela principal parametrizável e reutilizável com PyQt5.

Autor: Projeto INTEGRA
"""

import os
from typing import Optional, List, Dict, Any, Callable
from PyQt5.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
                             QTextEdit, QPushButton, QLabel, QComboBox, QLineEdit,
                             QFrame, QGridLayout, QMessageBox, QCheckBox)
from PyQt5.QtGui import QFont, QIcon, QPixmap
from PyQt5.QtCore import Qt, pyqtSlot


class ConfiguracaoInterface:
    """
    Classe de configuração para a interface INTEGRA.

    Define todos os parâmetros customizáveis da interface.
    """

    def __init__(self):
        # Informações da janela
        self.titulo = "INTEGRA"
        self.titulo_completo = "Sistema Integrado de Automação"
        self.versao = "1.0.0"
        self.desenvolvedor = "Mr. M"

        # Dimensões
        self.geometria = (1120, 510, 680, 500)  # x, y, largura, altura
        self.tamanho_minimo = (800, 500)

        # Comportamento
        self.sempre_no_topo = True
        self.tema = "claro"  # claro ou escuro

        # Recursos visuais
        self.logo_path = None  # Caminho para logo
        self.icone_path = None  # Caminho para ícone

        # Automações disponíveis
        self.automacoes = ["Automação Padrão"]

        # Campos do formulário
        self.campos_formulario = {
            'login': {'label': 'Login:', 'placeholder': 'Digite seu login', 'obrigatorio': True},
            'senha': {'label': 'Senha:', 'placeholder': 'Digite sua senha', 'obrigatorio': True},
            'token': {'label': 'Token:', 'placeholder': 'Digite o token (se necessário)', 'obrigatorio': False},
        }

        # Credenciais
        self.usar_gerenciamento_credenciais = True
        self.nome_app_credenciais = "INTEGRA"

        # Callbacks personalizados
        self.callback_iniciar = None  # Função chamada ao iniciar automação
        self.callback_parar = None  # Função chamada ao parar automação


class JanelaIntegraBase(QMainWindow):
    """
    Janela base parametrizável para aplicações INTEGRA.

    Fornece interface completa com:
    - Formulário de login parametrizável
    - Seleção de automações
    - Área de log colorida
    - Gerenciamento de credenciais
    - Sistema de threads para automações

    Exemplo:
        >>> from integra.interface import JanelaIntegraBase, ConfiguracaoInterface
        >>> config = ConfiguracaoInterface()
        >>> config.titulo = "Minha Aplicação"
        >>> config.automacoes = ["Automação 1", "Automação 2"]
        >>> janela = JanelaIntegraBase(config)
        >>> janela.show()
    """

    def __init__(self, config: Optional[ConfiguracaoInterface] = None):
        """
        Inicializa a janela.

        Args:
            config: Configuração da interface (usa padrão se None)
        """
        super().__init__()

        # Usar configuração padrão se não fornecida
        self.config = config or ConfiguracaoInterface()

        # Inicializar componentes
        self._inicializar_janela()
        self._inicializar_gerenciadores()
        self._inicializar_ui()
        self._carregar_credenciais_salvas()

        # Log inicial
        self.adicionar_log(f"Sistema {self.config.titulo} iniciado com sucesso")
        self.adicionar_log("Aguardando configurações para iniciar automação...")

    def _inicializar_janela(self):
        """Configura propriedades básicas da janela."""
        self.setWindowTitle(self.config.titulo)
        self.setGeometry(*self.config.geometria)
        self.setMinimumSize(*self.config.tamanho_minimo)

        # Sempre no topo se configurado
        if self.config.sempre_no_topo:
            self.setWindowFlags(self.windowFlags() | Qt.WindowStaysOnTopHint)

        # Configurar ícone
        if self.config.icone_path and os.path.exists(self.config.icone_path):
            self.setWindowIcon(QIcon(self.config.icone_path))

        # Configurar estilo
        self._configurar_estilo()

    def _inicializar_gerenciadores(self):
        """Inicializa gerenciadores de credenciais e mensagens."""
        # Importar aqui para evitar dependências circulares
        from integra.utils import CredencialManager
        from integra.interface import MessageHandler

        # Gerenciador de credenciais
        if self.config.usar_gerenciamento_credenciais:
            self.credential_manager = CredencialManager(
                app_name=self.config.nome_app_credenciais
            )
        else:
            self.credential_manager = None

        # MessageHandler será inicializado após criar log_text
        self.message_handler = None

        # Thread de automação
        self.thread_automacao = None

    def _inicializar_ui(self):
        """Inicializa todos os elementos da interface."""
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        main_layout = QVBoxLayout(central_widget)
        main_layout.setSpacing(10)
        main_layout.setContentsMargins(15, 15, 15, 15)

        self._criar_cabecalho(main_layout)
        self._criar_separador(main_layout)
        self._criar_formulario(main_layout)
        self._criar_botoes(main_layout)
        self._criar_area_log(main_layout)
        self._criar_rodape(main_layout)

        # Agora inicializar MessageHandler
        from integra.interface import MessageHandler
        self.message_handler = MessageHandler(self.log_text)

    def _criar_cabecalho(self, main_layout):
        """Cria o cabeçalho com logo e título."""
        header_layout = QHBoxLayout()

        # Logo
        logo_label = QLabel()
        if self.config.logo_path and os.path.exists(self.config.logo_path):
            logo = QPixmap(self.config.logo_path)
            if not logo.isNull():
                logo_label.setPixmap(logo.scaled(80, 80, Qt.KeepAspectRatio, Qt.SmoothTransformation))
            else:
                self._criar_logo_texto(logo_label)
        else:
            self._criar_logo_texto(logo_label)

        header_layout.addWidget(logo_label)

        # Títulos
        title_layout = QVBoxLayout()

        title_label = QLabel(self.config.titulo)
        title_label.setFont(QFont("Arial", 18, QFont.Bold))
        title_label.setStyleSheet("color: #2C3E50;")

        subtitle_label = QLabel(self.config.titulo_completo)
        subtitle_label.setFont(QFont("Arial", 10))
        subtitle_label.setStyleSheet("color: #7F8C8D;")

        title_layout.addWidget(title_label)
        title_layout.addWidget(subtitle_label)

        header_layout.addLayout(title_layout)
        header_layout.addStretch()

        main_layout.addLayout(header_layout)

    def _criar_logo_texto(self, label):
        """Cria logo textual quando imagem não disponível."""
        label.setText(self.config.titulo)
        label.setFont(QFont("Arial", 24, QFont.Bold))
        label.setStyleSheet("color: #2C3E50;")

    def _criar_separador(self, main_layout):
        """Cria linha separadora."""
        separator = QFrame()
        separator.setFrameShape(QFrame.HLine)
        separator.setFrameShadow(QFrame.Sunken)
        separator.setStyleSheet("background-color: #BDC3C7;")
        main_layout.addWidget(separator)

    def _criar_formulario(self, main_layout):
        """Cria formulário com campos parametrizáveis."""
        form_layout = QGridLayout()
        form_layout.setVerticalSpacing(10)
        form_layout.setHorizontalSpacing(20)

        # Campos dinâmicos
        self.campos_input = {}
        linha = 0
        coluna = 0

        for campo_id, campo_config in self.config.campos_formulario.items():
            # Label
            label = QLabel(campo_config['label'])
            label.setFont(QFont("Arial", 10))
            form_layout.addWidget(label, linha, coluna)

            # Input
            input_widget = QLineEdit()
            input_widget.setPlaceholderText(campo_config['placeholder'])
            input_widget.setMinimumWidth(250)

            # Senha: ocultar caracteres
            if 'senha' in campo_id.lower() or 'password' in campo_id.lower() or 'token' in campo_id.lower():
                input_widget.setEchoMode(QLineEdit.Password)

            form_layout.addWidget(input_widget, linha, coluna + 1)
            self.campos_input[campo_id] = input_widget

            # Próxima posição
            coluna += 2
            if coluna >= 4:  # Máximo 2 campos por linha
                coluna = 0
                linha += 1

        # ComboBox de automações
        linha += 1
        automacao_label = QLabel("Selecionar Automação:")
        automacao_label.setFont(QFont("Arial", 10))
        form_layout.addWidget(automacao_label, linha, 0)

        self.automacao_combo = QComboBox()
        self.automacao_combo.addItems(self.config.automacoes)
        self.automacao_combo.setMinimumWidth(250)
        form_layout.addWidget(self.automacao_combo, linha, 1)

        # Checkbox salvar credenciais
        if self.credential_manager:
            linha += 1
            self.salvar_credenciais_check = QCheckBox("Salvar credenciais")
            self.salvar_credenciais_check.setFont(QFont("Arial", 10))
            self.salvar_credenciais_check.setChecked(True)
            form_layout.addWidget(self.salvar_credenciais_check, linha, 0, 1, 2)

        main_layout.addLayout(form_layout)

    def _criar_botoes(self, main_layout):
        """Cria botões de ação."""
        buttons_layout = QHBoxLayout()
        buttons_layout.setSpacing(15)

        # Botão Iniciar
        self.iniciar_btn = QPushButton("Iniciar Automação")
        self.iniciar_btn.setFont(QFont("Arial", 10))
        self.iniciar_btn.setMinimumSize(150, 35)
        self.iniciar_btn.setCursor(Qt.PointingHandCursor)
        self.iniciar_btn.setStyleSheet("""
            QPushButton {
                background-color: #27AE60;
                color: white;
                border-radius: 3px;
                padding: 5px;
            }
            QPushButton:hover {
                background-color: #2ECC71;
            }
            QPushButton:pressed {
                background-color: #1D8348;
            }
        """)
        self.iniciar_btn.clicked.connect(self.iniciar_automacao)

        # Botão Parar
        self.parar_btn = QPushButton("Parar Automação")
        self.parar_btn.setFont(QFont("Arial", 10))
        self.parar_btn.setMinimumSize(150, 35)
        self.parar_btn.setCursor(Qt.PointingHandCursor)
        self.parar_btn.setStyleSheet("""
            QPushButton {
                background-color: #E74C3C;
                color: white;
                border-radius: 3px;
                padding: 5px;
            }
            QPushButton:hover {
                background-color: #F1948A;
            }
            QPushButton:pressed {
                background-color: #922B21;
            }
        """)
        self.parar_btn.clicked.connect(self.parar_automacao)
        self.parar_btn.setEnabled(False)

        # Botão Sair
        self.sair_btn = QPushButton("Sair")
        self.sair_btn.setFont(QFont("Arial", 10))
        self.sair_btn.setMinimumSize(100, 35)
        self.sair_btn.setCursor(Qt.PointingHandCursor)
        self.sair_btn.setStyleSheet("""
            QPushButton {
                background-color: #95A5A6;
                color: white;
                border-radius: 3px;
                padding: 5px;
            }
            QPushButton:hover {
                background-color: #BDC3C7;
            }
            QPushButton:pressed {
                background-color: #7F8C8D;
            }
        """)
        self.sair_btn.clicked.connect(self.close)

        buttons_layout.addWidget(self.iniciar_btn)
        buttons_layout.addWidget(self.parar_btn)
        buttons_layout.addStretch()
        buttons_layout.addWidget(self.sair_btn)

        main_layout.addLayout(buttons_layout)

    def _criar_area_log(self, main_layout):
        """Cria área de log."""
        log_frame = QFrame()
        log_frame.setFrameShape(QFrame.StyledPanel)
        log_frame.setStyleSheet("""
            QFrame {
                background-color: #F8F9F9;
                border: 1px solid #BDC3C7;
                border-radius: 3px;
            }
        """)

        log_layout = QVBoxLayout(log_frame)
        log_layout.setContentsMargins(5, 5, 5, 5)

        log_header = QLabel("Log de Ações")
        log_header.setFont(QFont("Arial", 10))
        log_header.setStyleSheet("color: #2C3E50;")
        log_layout.addWidget(log_header)

        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)
        self.log_text.setFont(QFont("Consolas", 9))
        self.log_text.setStyleSheet("""
            QTextEdit {
                background-color: #FFFFFF;
                border: 1px solid #EAECEE;
                color: #2C3E50;
            }
        """)
        log_layout.addWidget(self.log_text)

        # Botão Continuar (para pausas na automação)
        self.continuar_btn = QPushButton("Continuar")
        self.continuar_btn.setFont(QFont("Arial", 10))
        self.continuar_btn.setMinimumSize(150, 35)
        self.continuar_btn.setStyleSheet("""
            QPushButton {
                background-color: #F9E79F;
                color: #2C3E50;
                border-radius: 3px;
                padding: 5px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #F7DC6F;
            }
            QPushButton:pressed {
                background-color: #B7950B;
            }
        """)
        self.continuar_btn.setCursor(Qt.PointingHandCursor)
        self.continuar_btn.clicked.connect(self.liberar_pausa_automacao)
        self.continuar_btn.hide()
        log_layout.addWidget(self.continuar_btn)

        main_layout.addWidget(log_frame, 1)

    def _criar_rodape(self, main_layout):
        """Cria rodapé com informações."""
        footer_layout = QHBoxLayout()
        footer_layout.setContentsMargins(0, 5, 0, 0)

        # Botão limpar credenciais
        if self.credential_manager:
            self.limpar_cred_btn = QPushButton("Limpar Credenciais")
            self.limpar_cred_btn.setFont(QFont("Arial", 8))
            self.limpar_cred_btn.setCursor(Qt.PointingHandCursor)
            self.limpar_cred_btn.setStyleSheet("""
                QPushButton {
                    background-color: transparent;
                    color: #3498DB;
                    border: none;
                    text-decoration: underline;
                }
                QPushButton:hover {
                    color: #2980B9;
                }
            """)
            self.limpar_cred_btn.clicked.connect(self.limpar_credenciais)
            footer_layout.addWidget(self.limpar_cred_btn)

        # Info do desenvolvedor
        dev_label = QLabel(f"Desenvolvido por {self.config.desenvolvedor}")
        dev_label.setFont(QFont("Arial", 8))
        dev_label.setStyleSheet("color: #7F8C8D;")
        footer_layout.addWidget(dev_label)

        footer_layout.addStretch()

        # Versão
        version_label = QLabel(f"Versão {self.config.versao}")
        version_label.setFont(QFont("Arial", 8))
        version_label.setStyleSheet("color: #7F8C8D;")
        version_label.setAlignment(Qt.AlignRight)
        footer_layout.addWidget(version_label)

        main_layout.addLayout(footer_layout)

    def _configurar_estilo(self):
        """Configura o estilo da interface."""
        self.setStyleSheet("""
            QMainWindow {
                background-color: #F2F3F4;
            }
            QLabel {
                color: #2C3E50;
            }
            QLineEdit, QComboBox {
                background-color: #FFFFFF;
                border: 1px solid #BDC3C7;
                border-radius: 2px;
                padding: 5px;
                color: #2C3E50;
                selection-background-color: #3498DB;
            }
            QLineEdit:focus, QComboBox:focus {
                border: 1px solid #3498DB;
            }
            QComboBox::drop-down {
                subcontrol-origin: padding;
                subcontrol-position: right;
                width: 20px;
                border-left: 1px solid #BDC3C7;
            }
        """)

    def _carregar_credenciais_salvas(self):
        """Carrega credenciais salvas se existirem."""
        if not self.credential_manager:
            return

        credenciais = self.credential_manager.load_credentials()
        if credenciais:
            self.adicionar_log("Credenciais salvas encontradas")

            # Preencher campos
            for campo_id, input_widget in self.campos_input.items():
                if campo_id in credenciais:
                    input_widget.setText(credenciais[campo_id])

            # Automação selecionada
            if 'automacao' in credenciais:
                index = self.automacao_combo.findText(credenciais['automacao'])
                if index >= 0:
                    self.automacao_combo.setCurrentIndex(index)

    @pyqtSlot(str, str)
    def adicionar_log(self, mensagem: str, tipo: str = "info"):
        """
        Adiciona mensagem ao log.

        Args:
            mensagem: Texto da mensagem
            tipo: Tipo (info, success, warning, error, debug)
        """
        if self.message_handler:
            self.message_handler.add_message(mensagem, tipo)
        else:
            self.log_text.append(mensagem)

        # Detectar se precisa mostrar botão continuar
        msg_lower = mensagem.lower()
        if "clique em 'continuar'" in msg_lower or "aguardando ação do usuário" in msg_lower:
            self.continuar_btn.show()
            self.continuar_btn.setEnabled(True)
        elif "retomada" in msg_lower or "continuando" in msg_lower:
            self.continuar_btn.hide()

    def obter_valores_formulario(self) -> Dict[str, Any]:
        """
        Obtém valores de todos os campos do formulário.

        Returns:
            dict: Dicionário com valores dos campos
        """
        valores = {}
        for campo_id, input_widget in self.campos_input.items():
            valores[campo_id] = input_widget.text()

        valores['automacao'] = self.automacao_combo.currentText()

        return valores

    def validar_campos_obrigatorios(self) -> bool:
        """
        Valida se campos obrigatórios estão preenchidos.

        Returns:
            bool: True se todos os campos obrigatórios estão preenchidos
        """
        for campo_id, campo_config in self.config.campos_formulario.items():
            if campo_config.get('obrigatorio', False):
                if not self.campos_input[campo_id].text():
                    self.adicionar_log(f"ERRO: {campo_config['label']} não informado", "error")
                    return False
        return True

    def iniciar_automacao(self):
        """Inicia a automação selecionada."""
        # Validar campos
        if not self.validar_campos_obrigatorios():
            return

        # Salvar credenciais se solicitado
        if self.credential_manager and self.salvar_credenciais_check.isChecked():
            valores = self.obter_valores_formulario()
            self.credential_manager.save_credentials(valores)
            self.adicionar_log("Credenciais salvas")

        # Desabilitar/habilitar botões
        self.iniciar_btn.setEnabled(False)
        self.parar_btn.setEnabled(True)

        # Obter valores
        valores = self.obter_valores_formulario()

        self.adicionar_log(f"Iniciando automação: {valores['automacao']}", "info")

        # Chamar callback personalizado se fornecido
        if self.config.callback_iniciar:
            self.config.callback_iniciar(self, valores)
        else:
            self.adicionar_log("AVISO: Callback de iniciar não configurado", "warning")
            self.automacao_finalizada()

    def parar_automacao(self):
        """Para a automação em execução."""
        if hasattr(self, 'thread_automacao') and self.thread_automacao:
            if hasattr(self.thread_automacao, 'isRunning') and self.thread_automacao.isRunning():
                self.adicionar_log("Interrompendo automação...")
                self.thread_automacao.stop()

        # Chamar callback personalizado
        if self.config.callback_parar:
            self.config.callback_parar(self)

        self.automacao_finalizada()

    def automacao_finalizada(self):
        """Chamado quando automação finaliza."""
        self.iniciar_btn.setEnabled(True)
        self.parar_btn.setEnabled(False)
        self.adicionar_log("Automação finalizada")

    def liberar_pausa_automacao(self):
        """Libera pausa da automação."""
        self.continuar_btn.setEnabled(False)
        self.continuar_btn.hide()

        if hasattr(self, 'thread_automacao') and self.thread_automacao:
            if hasattr(self.thread_automacao, 'continuar'):
                self.thread_automacao.continuar()
                self.adicionar_log("Automação retomada pelo usuário", "info")

    def limpar_credenciais(self):
        """Limpa credenciais salvas."""
        if not self.credential_manager:
            return

        resposta = QMessageBox.question(
            self,
            "Limpar Credenciais",
            "Deseja limpar todas as credenciais salvas?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )

        if resposta == QMessageBox.Yes:
            for input_widget in self.campos_input.values():
                input_widget.clear()

            if self.credential_manager.clear_credentials():
                self.adicionar_log("Credenciais removidas do sistema")
                self.salvar_credenciais_check.setChecked(False)

    def closeEvent(self, event):
        """Evento de fechamento da janela."""
        # Salvar credenciais se configurado
        if self.credential_manager and self.salvar_credenciais_check.isChecked():
            valores = self.obter_valores_formulario()
            self.credential_manager.save_credentials(valores)

        # Verificar se há automação rodando
        if hasattr(self, 'thread_automacao') and self.thread_automacao:
            if hasattr(self.thread_automacao, 'isRunning') and self.thread_automacao.isRunning():
                resposta = QMessageBox.question(
                    self,
                    "Confirmar Saída",
                    "Existe uma automação em execução. Tem certeza que deseja sair?",
                    QMessageBox.Yes | QMessageBox.No,
                    QMessageBox.No
                )

                if resposta == QMessageBox.Yes:
                    self.thread_automacao.stop()
                    event.accept()
                else:
                    event.ignore()
                    return

        event.accept()


# Exemplo de uso
if __name__ == "__main__":
    import sys
    from PyQt5.QtWidgets import QApplication

    app = QApplication(sys.argv)

    # Criar configuração
    config = ConfiguracaoInterface()
    config.titulo = "INTEGRA PSS"
    config.titulo_completo = "Sistema de Automação PSS"
    config.versao = "3.5.1"
    config.desenvolvedor = "Mr. M"
    config.automacoes = ["Mensageria PSS", "PSS Instrução Processual"]


    # Callback personalizado
    def minha_automacao(janela, valores):
        janela.adicionar_log("Iniciando minha automação customizada...", "info")
        janela.adicionar_log(f"Login: {valores['login']}", "info")
        janela.adicionar_log(f"Automação: {valores['automacao']}", "info")
        # Simular conclusão
        from PyQt5.QtCore import QTimer
        QTimer.singleShot(2000, janela.automacao_finalizada)


    config.callback_iniciar = minha_automacao

    # Criar janela
    janela = JanelaIntegraBase(config)
    janela.show()

    sys.exit(app.exec_())