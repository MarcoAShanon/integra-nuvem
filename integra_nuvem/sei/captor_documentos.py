"""
Módulo para capturar documentos de um processo no SEI.
Adaptado de captor_documentos.py para execução em ambiente cloud.
"""

import logging
import time
import re
from typing import List, Dict, Any, Optional
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException

logger = logging.getLogger(__name__)

class CaptorDocumentosSEI:
    def __init__(self, driver):
        self.driver = driver
        self.wait = WebDriverWait(driver, 10)
        
    def capturar_documentos_processo(self, numero_processo: Optional[str] = None) -> List[Dict[str, Any]]:
        documentos = []
        
        try:
            if numero_processo:
                if not self._abrir_processo(numero_processo):
                    logger.error(f"Não foi possível abrir o processo {numero_processo}")
                    return documentos
            
            self.driver.switch_to.default_content()
            
            try:
                frame_arvore = self.wait.until(
                    EC.presence_of_element_located((By.ID, "ifrArvore"))
                )
                self.driver.switch_to.frame(frame_arvore)
                logger.info("Acessou frame da árvore de documentos")
            except TimeoutException:
                logger.error("Não foi possível acessar o frame da árvore")
                return documentos
            
            elementos_documentos = self.driver.find_elements(
                By.CSS_SELECTOR,
                "div#divArvore a[target='ifrVisualizacao']"
            )
            
            logger.info(f"Encontrados {len(elementos_documentos)} documentos na árvore")
            
            for idx, elemento in enumerate(elementos_documentos, 1):
                try:
                    texto = elemento.text.strip()
                    href = elemento.get_attribute("href")
                    title = elemento.get_attribute("title") or ""
                    
                    numero_doc = self._extrair_numero_documento(texto)
                    tipo_doc = self._identificar_tipo_documento(texto, title)
                    assinado = self._verificar_assinatura(elemento)
                    restrito = self._verificar_restricao(elemento)
                    
                    documento = {
                        "indice": idx,
                        "numero": numero_doc,
                        "tipo": tipo_doc,
                        "descricao": texto,
                        "link": href,
                        "assinado": assinado,
                        "restrito": restrito,
                        "data_documento": self._extrair_data_documento(texto)
                    }
                    
                    documentos.append(documento)
                    logger.debug(f"Documento {idx}: {numero_doc} - {tipo_doc}")
                    
                except Exception as e:
                    logger.error(f"Erro ao processar documento {idx}: {e}")
                    continue
            
            self.driver.switch_to.default_content()
            logger.info(f"Captura concluída: {len(documentos)} documentos processados")
            return documentos
            
        except Exception as e:
            logger.error(f"Erro geral na captura de documentos: {e}")
            self.driver.switch_to.default_content()
            return documentos
    
    def _abrir_processo(self, numero_processo: str) -> bool:
        try:
            campo_pesquisa = self.wait.until(
                EC.presence_of_element_located((By.ID, "txtPesquisaRapida"))
            )
            campo_pesquisa.clear()
            campo_pesquisa.send_keys(numero_processo)
            
            btn_pesquisa = self.driver.find_element(By.ID, "btnPesquisaRapida")
            btn_pesquisa.click()
            
            time.sleep(3)
            return "procedimento_trabalhar" in self.driver.current_url
            
        except Exception as e:
            logger.error(f"Erro ao abrir processo: {e}")
            return False
    
    def _extrair_numero_documento(self, texto: str) -> str:
        padrao_sei = re.search(r'SEI[^\d]*(\d{7,})', texto)
        if padrao_sei:
            return f"SEI {padrao_sei.group(1)}"
        
        padrao_protocolo = re.search(r'(\d{5}\.\d{6}/\d{4}-\d{2})', texto)
        if padrao_protocolo:
            return padrao_protocolo.group(1)
        
        padrao_numero = re.search(r'(\d{4,})', texto)
        if padrao_numero:
            return padrao_numero.group(1)
        
        return ""
    
    def _identificar_tipo_documento(self, texto: str, title: str = "") -> str:
        texto_completo = f"{texto} {title}".lower()
        
        tipos = {
            "despacho": ["despacho"],
            "oficio": ["ofício", "oficio"],
            "memorando": ["memorando", "mem."],
            "parecer": ["parecer"],
            "nota_tecnica": ["nota técnica", "nota tecnica"],
            "portaria": ["portaria"],
            "relatorio": ["relatório", "relatorio"],
            "anexo": ["anexo"],
            "minuta": ["minuta"]
        }
        
        for tipo, palavras in tipos.items():
            for palavra in palavras:
                if palavra in texto_completo:
                    return tipo.upper()
        
        if "externo" in texto_completo:
            return "DOCUMENTO_EXTERNO"
        
        return "DOCUMENTO"
    
    def _verificar_assinatura(self, elemento) -> bool:
        try:
            parent = elemento.find_element(By.XPATH, "..")
            imgs = parent.find_elements(By.TAG_NAME, "img")
            
            for img in imgs:
                src = img.get_attribute("src")
                title = img.get_attribute("title") or ""
                
                if "assinado" in src.lower() or "assinado" in title.lower():
                    return True
            
            classes = elemento.get_attribute("class") or ""
            if "assinado" in classes.lower():
                return True
                
        except:
            pass
        
        return False
    
    def _verificar_restricao(self, elemento) -> bool:
        try:
            parent = elemento.find_element(By.XPATH, "..")
            imgs = parent.find_elements(By.TAG_NAME, "img")
            
            for img in imgs:
                src = img.get_attribute("src")
                title = img.get_attribute("title") or ""
                
                if any(word in src.lower() or word in title.lower() 
                       for word in ["restrito", "sigiloso", "privado"]):
                    return True
            
            texto = elemento.text.lower()
            if any(word in texto for word in ["restrito", "sigiloso"]):
                return True
                
        except:
            pass
        
        return False
    
    def _extrair_data_documento(self, texto: str) -> str:
        padrao_data = re.search(r'(\d{2}/\d{2}/\d{4})', texto)
        if padrao_data:
            return padrao_data.group(1)
        
        padrao_data2 = re.search(r'(\d{2}\.\d{2}\.\d{4})', texto)
        if padrao_data2:
            return padrao_data2.group(1).replace(".", "/")
        
        return ""
