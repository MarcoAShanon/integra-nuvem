"""
Módulo corrigido para capturar processos do SEI
"""
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from typing import List, Dict
import re

class ProcessosSEI:
    """Classe para gerenciar processos no SEI"""
    
    def __init__(self, driver):
        self.driver = driver
        self.wait = WebDriverWait(driver, 10)
    
    def capturar_processos_tela(self) -> List[Dict]:
        """Captura todos os processos visíveis na tela atual"""
        processos = []
        
        try:
            # Aguardar tabelas carregarem
            self.wait.until(
                EC.presence_of_element_located((By.CLASS_NAME, "tabelaControle"))
            )
            
            # Buscar todos os links que parecem processos (formato: XXXXX.XXXXXX/XXXX-XX)
            links = self.driver.find_elements(By.TAG_NAME, "a")
            
            # Padrão de número de processo do SEI
            padrao_processo = re.compile(r'\d{5}\.\d{6}/\d{4}-\d{2}')
            
            for link in links:
                texto = link.text.strip()
                
                # Verificar se o texto corresponde ao padrão de processo
                if padrao_processo.match(texto):
                    # Tentar capturar mais informações do elemento pai
                    processo_info = {
                        'numero': texto,
                        'link': link.get_attribute('href'),
                        'tipo': '',
                        'especificacao': '',
                        'interessados': ''
                    }
                    
                    # Tentar pegar linha da tabela (tr) que contém este link
                    try:
                        linha = link.find_element(By.XPATH, "./ancestor::tr")
                        colunas = linha.find_elements(By.TAG_NAME, "td")
                        
                        # Extrair informações das colunas se disponível
                        if len(colunas) > 3:
                            # Geralmente: checkbox | ícone | processo | tipo | especificação | interessados
                            if len(colunas) > 3:
                                processo_info['tipo'] = colunas[3].text.strip()
                            if len(colunas) > 4:
                                processo_info['especificacao'] = colunas[4].text.strip()
                            if len(colunas) > 5:
                                processo_info['interessados'] = colunas[5].text.strip()
                    except:
                        pass  # Se não conseguir pegar informações extras, continua só com o número
                    
                    processos.append(processo_info)
            
            print(f"✅ {len(processos)} processos capturados")
            
        except Exception as e:
            print(f"❌ Erro ao capturar processos: {e}")
        
        return processos
    
    def buscar_processo(self, numero_processo: str) -> bool:
        """Busca e abre um processo específico"""
        try:
            # Buscar link do processo
            links = self.driver.find_elements(
                By.XPATH,
                f"//a[text()='{numero_processo}']"
            )
            
            if links:
                print(f"🔍 Processo {numero_processo} encontrado!")
                links[0].click()
                return True
            else:
                print(f"❌ Processo {numero_processo} não encontrado")
                return False
                
        except Exception as e:
            print(f"❌ Erro ao buscar processo: {e}")
            return False
    
    def contar_processos_atribuidos(self) -> int:
        """Conta quantos processos estão na tela"""
        processos = self.capturar_processos_tela()
        return len(processos)
