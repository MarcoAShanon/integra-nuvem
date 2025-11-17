"""
Módulo para acessar e extrair dados de um processo específico no SEI.
Versão 2.0 - Com tratamento de alertas e múltiplas estratégias de busca.
"""

import logging
import time
from typing import Dict, Any, Optional
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException, NoAlertPresentException

logger = logging.getLogger(__name__)

class ProcessoSEI:
    """Classe para acessar e extrair dados de um processo específico no SEI."""
    
    def __init__(self, driver):
        self.driver = driver
        self.wait = WebDriverWait(driver, 10)
    
    def tratar_alerta(self) -> bool:
        """Trata alertas JavaScript se existirem."""
        try:
            alert = self.driver.switch_to.alert
            texto = alert.text
            logger.info(f"Alerta detectado: {texto}")
            alert.accept()
            time.sleep(1)
            return True
        except NoAlertPresentException:
            return False
    
    def abrir_processo(self, numero_processo: str) -> bool:
        """
        Abre um processo específico pelo número.
        Tenta múltiplas estratégias de busca.
        """
        try:
            logger.info(f"Tentando abrir processo: {numero_processo}")
            
            # Tratar possíveis alertas primeiro
            self.tratar_alerta()
            
            # Garantir que estamos na tela de controle
            if "procedimento_controlar" not in self.driver.current_url:
                logger.info("Navegando para tela de controle de processos")
                self.driver.get("https://colaboragov.sei.gov.br/sei/controlador.php?acao=procedimento_controlar")
                time.sleep(2)
                self.tratar_alerta()
            
            # Estratégia 1: Tentar diferentes IDs de campo
            ids_campo = [
                "txtPesquisaRapida",
                "txtInfraPesquisaRapida",
                "txtPesquisar",
                "txtNumeroProcesso"
            ]
            
            campo_encontrado = None
            for id_campo in ids_campo:
                try:
                    campo = self.driver.find_element(By.ID, id_campo)
                    campo_encontrado = campo
                    logger.info(f"Campo de pesquisa encontrado: {id_campo}")
                    break
                except:
                    continue
            
            # Estratégia 2: Buscar por CSS selector
            if not campo_encontrado:
                try:
                    campo = self.driver.find_element(
                        By.CSS_SELECTOR,
                        "input[placeholder*='Pesquisar'], input[placeholder*='pesquisar'], input[placeholder*='Processo']"
                    )
                    campo_encontrado = campo
                    logger.info("Campo encontrado por CSS selector")
                except:
                    pass
            
            # Se encontrou o campo, fazer a pesquisa
            if campo_encontrado:
                campo_encontrado.clear()
                campo_encontrado.send_keys(numero_processo)
                
                # Tentar clicar no botão de pesquisa
                botao_clicado = False
                ids_botao = ["btnPesquisaRapida", "btnInfraPesquisaRapida", "btnPesquisar", "sbmPesquisar"]
                
                for id_btn in ids_botao:
                    try:
                        btn = self.driver.find_element(By.ID, id_btn)
                        btn.click()
                        botao_clicado = True
                        logger.info(f"Botão de pesquisa clicado: {id_btn}")
                        break
                    except:
                        continue
                
                # Se não encontrou botão, tentar ENTER
                if not botao_clicado:
                    campo_encontrado.send_keys(Keys.RETURN)
                    logger.info("Pesquisa enviada com ENTER")
                
                time.sleep(3)
                self.tratar_alerta()
                
                # Verificar se o processo foi aberto
                if "procedimento_trabalhar" in self.driver.current_url:
                    logger.info(f"Processo {numero_processo} aberto com sucesso")
                    return True
            
            # Estratégia 3: Buscar direto na tabela
            logger.info("Tentando localizar processo na tabela...")
            try:
                links = self.driver.find_elements(By.PARTIAL_LINK_TEXT, numero_processo)
                if links:
                    links[0].click()
                    time.sleep(2)
                    self.tratar_alerta()
                    logger.info(f"Processo {numero_processo} aberto via link direto")
                    return True
            except:
                pass
            
            # Estratégia 4: Buscar por XPath
            try:
                xpath = f"//a[contains(text(), '{numero_processo}')]"
                link = self.wait.until(EC.element_to_be_clickable((By.XPATH, xpath)))
                link.click()
                time.sleep(2)
                self.tratar_alerta()
                logger.info(f"Processo {numero_processo} aberto via XPath")
                return True
            except TimeoutException:
                pass
            
            logger.warning(f"Processo {numero_processo} não encontrado")
            return False
            
        except Exception as e:
            logger.error(f"Erro ao abrir processo: {e}")
            return False
    
    def extrair_dados_processo(self) -> Dict[str, Any]:
        """Extrai dados do processo atualmente aberto."""
        dados = {
            "numero": "",
            "tipo": "",
            "especificacao": "",
            "interessados": [],
            "data_abertura": "",
            "nivel_acesso": "",
            "unidade_geradora": ""
        }
        
        try:
            # Tratar alertas
            self.tratar_alerta()
            
            # Tentar diferentes frames
            frames = self.driver.find_elements(By.TAG_NAME, "iframe")
            for frame in frames:
                try:
                    src = frame.get_attribute("src") or ""
                    if "procedimento_visualizar" in src or "procedimento_trabalhar" in src:
                        self.driver.switch_to.frame(frame)
                        break
                except:
                    continue
            
            # Extrair dados com múltiplas estratégias
            # Número do processo
            seletores_numero = [
                "//span[contains(@class, 'protocoloNormal')]",
                "//div[@id='divInformacao']//span[contains(@class, 'protocolo')]",
                f"//span[contains(text(), '.') and contains(text(), '/')]"
            ]
            
            for seletor in seletores_numero:
                try:
                    elemento = self.driver.find_element(By.XPATH, seletor)
                    dados["numero"] = elemento.text.strip()
                    if dados["numero"]:
                        break
                except:
                    continue
            
            # Tipo do processo
            try:
                elemento_tipo = self.driver.find_element(By.XPATH, 
                    "//td[contains(text(),'Tipo')]/following-sibling::td[1] | //label[contains(text(),'Tipo')]/following-sibling::*[1]")
                dados["tipo"] = elemento_tipo.text.strip()
            except:
                pass
            
            # Especificação
            try:
                elemento_esp = self.driver.find_element(By.XPATH,
                    "//td[contains(text(),'Especificação')]/following-sibling::td[1] | //label[contains(text(),'Especificação')]/following-sibling::*[1]")
                dados["especificacao"] = elemento_esp.text.strip()
            except:
                pass
            
            # Interessados
            try:
                elementos_int = self.driver.find_elements(By.XPATH,
                    "//td[contains(text(),'Interessado')]/following-sibling::td//a | //label[contains(text(),'Interessado')]/following-sibling::div//a")
                dados["interessados"] = [elem.text.strip() for elem in elementos_int if elem.text.strip()]
            except:
                pass
            
            # Data de autuação
            try:
                elemento_data = self.driver.find_element(By.XPATH,
                    "//td[contains(text(),'Autuação')]/following-sibling::td[1] | //label[contains(text(),'Autuação')]/following-sibling::*[1]")
                dados["data_abertura"] = elemento_data.text.strip()
            except:
                pass
            
            # Voltar ao frame principal
            self.driver.switch_to.default_content()
            
            logger.info(f"Dados extraídos: {dados}")
            return dados
            
        except Exception as e:
            logger.error(f"Erro ao extrair dados: {e}")
            self.driver.switch_to.default_content()
            return dados
