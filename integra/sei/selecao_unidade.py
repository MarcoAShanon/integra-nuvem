"""
Módulo para seleção de unidade no SEI
Parte do pacote INTEGRA
"""
import time
import logging
from typing import Optional, List

from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel,
    QLineEdit, QListWidget, QPushButton, QWidget
)
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QIcon

from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import (
    TimeoutException,
    NoSuchElementException
)


class JanelaSelecaoUnidade(QDialog):
    """Janela para seleção interativa de unidade"""

    def __init__(self, unidades_disponiveis: List[str], parent=None, icon_path: str = None):
        # ✅ Adicionar parâmetro icon_path
        if parent is not None and not isinstance(parent, QWidget):
            parent = None

        super().__init__(parent)
        self.unidade_selecionada = None
        self.confirmado = False
        self.unidades_originais = sorted(unidades_disponiveis)
        self.icon_path = icon_path  # ✅ Armazenar caminho do ícone
        self.setupUI()

    def setupUI(self):
        self.setWindowTitle("Seleção de Unidade")
        self.setModal(True)
        self.resize(500, 400)
        self.setWindowFlags(self.windowFlags() | Qt.WindowStaysOnTopHint)

        # ✅ Usar ícone se fornecido
        if self.icon_path:
            try:
                from pathlib import Path
                if Path(self.icon_path).exists():
                    self.setWindowIcon(QIcon(self.icon_path))
            except:
                pass  # Ícone é opcional

        # Layout principal
        layout = QVBoxLayout()

        # Label explicativo
        label = QLabel("Selecione a unidade desejada:")
        layout.addWidget(label)

        # Campo de busca
        label_busca = QLabel("Buscar unidade:")
        layout.addWidget(label_busca)

        self.campo_busca = QLineEdit()
        self.campo_busca.setPlaceholderText("Digite para filtrar as unidades...")
        self.campo_busca.textChanged.connect(self.filtrar_unidades)
        layout.addWidget(self.campo_busca)

        # Lista de unidades
        self.lista_unidades = QListWidget()
        self.lista_unidades.addItems(self.unidades_originais)
        self.lista_unidades.setMaximumHeight(200)
        self.lista_unidades.setSelectionMode(QListWidget.SingleSelection)
        self.lista_unidades.itemDoubleClicked.connect(self.confirmar_selecao)

        # Seleciona o primeiro item por padrão
        if self.lista_unidades.count() > 0:
            self.lista_unidades.setCurrentRow(0)

        layout.addWidget(self.lista_unidades)

        # Label informativo
        self.label_info = QLabel(f"Total: {len(self.unidades_originais)} unidades")
        self.label_info.setStyleSheet("color: gray; font-size: 10px;")
        layout.addWidget(self.label_info)

        # Botões
        layout_botoes = QHBoxLayout()

        btn_confirmar = QPushButton("Confirmar")
        btn_confirmar.clicked.connect(self.confirmar_selecao)
        btn_confirmar.setDefault(True)
        layout_botoes.addWidget(btn_confirmar)

        btn_cancelar = QPushButton("Cancelar")
        btn_cancelar.clicked.connect(self.reject)
        layout_botoes.addWidget(btn_cancelar)

        layout.addLayout(layout_botoes)
        self.setLayout(layout)

        # Foca no campo de busca
        self.campo_busca.setFocus()

    def filtrar_unidades(self, texto: str):
        """Filtra as unidades baseado no texto digitado"""
        self.lista_unidades.clear()

        if not texto.strip():
            self.lista_unidades.addItems(self.unidades_originais)
            unidades_filtradas = self.unidades_originais
        else:
            texto_lower = texto.lower()
            unidades_filtradas = [
                unidade for unidade in self.unidades_originais
                if texto_lower in unidade.lower()
            ]
            self.lista_unidades.addItems(unidades_filtradas)

        # Atualiza o label informativo
        total_filtradas = len(unidades_filtradas)
        total_original = len(self.unidades_originais)
        self.label_info.setText(f"Mostrando: {total_filtradas} de {total_original} unidades")

        # Seleciona o primeiro item se houver resultados
        if self.lista_unidades.count() > 0:
            self.lista_unidades.setCurrentRow(0)

    def confirmar_selecao(self):
        """Confirma a seleção da unidade"""
        item_selecionado = self.lista_unidades.currentItem()
        if item_selecionado:
            self.unidade_selecionada = item_selecionado.text()
            self.confirmado = True
            self.accept()
        else:
            if self.lista_unidades.count() > 0:
                self.lista_unidades.setCurrentRow(0)
                self.unidade_selecionada = self.lista_unidades.currentItem().text()
                self.confirmado = True
                self.accept()

    def keyPressEvent(self, event):
        """Permite usar Enter para confirmar a seleção"""
        if event.key() in (Qt.Key_Return, Qt.Key_Enter):
            self.confirmar_selecao()
        else:
            super().keyPressEvent(event)


class SelecaoUnidade:
    """Seleção de unidade com janela interativa"""

    ORGAO_PADRAO = 'MGI'
    TIMEOUT = 10

    def __init__(self, navegador, callback_log: Optional[callable] = None):
        self.driver = navegador
        self.callback_log = callback_log
        self.logger = logging.getLogger(__name__)

    def log(self, mensagem: str, tipo: str = "info"):
        """Envia log via callback ou logging padrão"""
        if self.callback_log:
            self.callback_log(mensagem, tipo)

        if tipo == "error":
            self.logger.error(mensagem)
        elif tipo == "warning":
            self.logger.warning(mensagem)
        else:
            self.logger.info(mensagem)

    def obter_unidades_disponiveis(self) -> List[str]:
        """Obtém todas as unidades disponíveis na página"""
        self.log('Obtendo lista de unidades disponíveis...', 'info')
        unidades = []

        try:
            # Navega para a página de seleção de unidades
            elemento = WebDriverWait(self.driver, self.TIMEOUT).until(
                EC.element_to_be_clickable(
                    (By.CSS_SELECTOR, 'div.nav-item:nth-child(3) > div:nth-child(1) > a:nth-child(1)'))
            )
            elemento.click()
            time.sleep(2)

            # Seleciona o órgão
            WebDriverWait(self.driver, self.TIMEOUT).until(
                EC.element_to_be_clickable((By.XPATH, '//*[@id="selInfraOrgaoUnidade"]'))
            ).send_keys(self.ORGAO_PADRAO)
            time.sleep(2)

            # Obtém todas as unidades da tabela
            rows = self.driver.find_elements(By.XPATH, '/html/body/div[1]/div/div[2]/form/div[3]/table/tbody/tr')

            for row in rows[1:]:  # Pula o cabeçalho
                try:
                    second_column_text = row.find_element(By.XPATH, "./td[2]").text
                    if second_column_text.strip():
                        unidades.append(second_column_text.strip())
                except NoSuchElementException:
                    continue

            self.log(f'Encontradas {len(unidades)} unidades disponíveis', 'success')
            return unidades

        except TimeoutException:
            self.log('Timeout ao tentar obter as unidades disponíveis', 'error')
            return []
        except Exception as e:
            self.log(f'Erro inesperado ao obter unidades: {str(e)}', 'error')
            return []

    def selecionar_unidade_sei(self) -> bool:
        """Processo principal de seleção de unidade com interface gráfica"""
        self.log('Iniciando seleção de unidade...', 'info')

        # Obtém as unidades disponíveis
        unidades_disponiveis = self.obter_unidades_disponiveis()

        if not unidades_disponiveis:
            self.log('Nenhuma unidade disponível encontrada', 'error')
            return False

        # ✅ AQUI - Fora do if, no mesmo nível
        from pathlib import Path
        icon_path = None

        # Tentar encontrar ícone no projeto atual
        possible_paths = [
            Path("recursos/img/icon.ico"),  # Seu caminho real
            Path("recursos/img/icon2.ico"),  # Alternativa
            Path("img/icon.ico"),  # Fallback
            Path("img/icon2.ico"),
        ]

        for path in possible_paths:
            if path.exists():
                icon_path = str(path)
                break

        # Abre a janela de seleção
        janela_selecao = JanelaSelecaoUnidade(
            unidades_disponiveis,
            icon_path=icon_path
        )

        if janela_selecao.exec_() == QDialog.Accepted and janela_selecao.confirmado:
            unidade_selecionada = janela_selecao.unidade_selecionada
            self.log(f'Unidade selecionada: {unidade_selecionada}', 'info')
            return self._processar_selecao_unidade(unidade_selecionada)
        else:
            self.log('Seleção cancelada pelo usuário', 'warning')
            return False

    def _processar_selecao_unidade(self, unidade_desejada: str) -> bool:
        """Processa a seleção da unidade específica"""
        try:
            rows = self.driver.find_elements(By.XPATH, '/html/body/div[1]/div/div[2]/form/div[3]/table/tbody/tr')
            found = False

            for row in rows[1:]:
                try:
                    second_column_text = row.find_element(By.XPATH, "./td[2]").text
                    if unidade_desejada in second_column_text:
                        first_column_radiobutton = row.find_element(By.XPATH, "./td[1]//input[@type='radio']")
                        is_checked = first_column_radiobutton.get_attribute('checked')

                        if is_checked:
                            self.log('Unidade já selecionada. Confirmando...', 'info')
                            self.driver.find_element(By.XPATH,
                                                     '/html/body/div[1]/nav/div/div[3]/div[2]/div[4]/a/img').click()
                        else:
                            self.log('Selecionando unidade...', 'info')
                            self.driver.execute_script("arguments[0].click();", first_column_radiobutton)
                            time.sleep(2)

                            confirmar_btn = WebDriverWait(self.driver, self.TIMEOUT).until(
                                EC.element_to_be_clickable(
                                    (By.XPATH, '/html/body/div[1]/nav/div/div[3]/div[2]/div[4]/a/img'))
                            )
                            confirmar_btn.click()

                        found = True
                        break
                except NoSuchElementException:
                    continue

            if not found:
                self.log(f'Unidade "{unidade_desejada}" não encontrada', 'error')
                return False

            time.sleep(2)
            self.log('Unidade selecionada com sucesso!', 'success')
            return True

        except Exception as e:
            self.log(f'Erro durante seleção de unidade: {str(e)}', 'error')
            return False


class SelecaoUnidadeDireta:
    """Seleção direta de unidade (sem janela interativa)"""

    ORGAO_PADRAO = 'MGI'
    TIMEOUT = 10

    def __init__(self, navegador, unidade: str, callback_log: Optional[callable] = None):
        self.driver = navegador
        self.unidade = unidade
        self.callback_log = callback_log
        self.logger = logging.getLogger(__name__)

    def log(self, mensagem: str, tipo: str = "info"):
        """Envia log via callback ou logging padrão"""
        if self.callback_log:
            self.callback_log(mensagem, tipo)

        if tipo == "error":
            self.logger.error(mensagem)
        elif tipo == "warning":
            self.logger.warning(mensagem)
        else:
            self.logger.info(mensagem)

    def selecionar_unidade_sei(self) -> bool:
        """Seleciona unidade diretamente (sem interação do usuário)"""
        self.log(f'Verificando unidade atual...', 'info')

        try:
            # Verifica se a unidade desejada já está selecionada
            elemento = WebDriverWait(self.driver, self.TIMEOUT).until(
                EC.element_to_be_clickable(
                    (By.CSS_SELECTOR, 'div.nav-item:nth-child(3) > div:nth-child(1) > a:nth-child(1)'))
            )

            if elemento.text == self.unidade:
                self.log(f'Unidade "{self.unidade}" já está selecionada', 'success')
                return True
            else:
                self.log(f'Unidade atual: {elemento.text}. Trocando para: {self.unidade}', 'info')
                return self._trocar_unidade()

        except TimeoutException:
            self.log('Timeout ao verificar unidade atual', 'error')
            return False

    def _trocar_unidade(self) -> bool:
        """Realiza a troca de unidade"""
        try:
            # Clica para abrir seleção
            WebDriverWait(self.driver, self.TIMEOUT).until(
                EC.element_to_be_clickable(
                    (By.CSS_SELECTOR, 'div.nav-item:nth-child(3) > div:nth-child(1) > a:nth-child(1)'))
            ).click()
            time.sleep(2)

            # Seleciona o órgão
            WebDriverWait(self.driver, self.TIMEOUT).until(
                EC.element_to_be_clickable((By.XPATH, '//*[@id="selInfraOrgaoUnidade"]'))
            ).send_keys(self.ORGAO_PADRAO)
            time.sleep(2)

            # Procura a unidade na tabela
            rows = self.driver.find_elements(By.XPATH, '/html/body/div[1]/div/div[2]/form/div[3]/table/tbody/tr')
            found = False

            for row in rows[1:]:
                try:
                    second_column_text = row.find_element(By.XPATH, "./td[2]").text
                    if self.unidade in second_column_text:
                        first_column_radiobutton = row.find_element(By.XPATH, "./td[1]//input[@type='radio']")
                        self.driver.execute_script("arguments[0].click();", first_column_radiobutton)
                        time.sleep(2)

                        # Confirma seleção
                        confirmar_btn = WebDriverWait(self.driver, self.TIMEOUT).until(
                            EC.element_to_be_clickable(
                                (By.XPATH, '/html/body/div[1]/nav/div/div[3]/div[2]/div[4]/a/img'))
                        )
                        confirmar_btn.click()

                        found = True
                        break
                except NoSuchElementException:
                    continue

            if not found:
                self.log(f'Unidade "{self.unidade}" não encontrada. Verifique sua habilitação.', 'error')
                return False

            time.sleep(2)
            self.log(f'Unidade "{self.unidade}" selecionada com sucesso!', 'success')
            return True

        except Exception as e:
            self.log(f'Erro ao trocar unidade: {str(e)}', 'error')
            return False