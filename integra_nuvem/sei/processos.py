"""
Módulo para capturar e gerenciar processos do SEI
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
        """
        Captura todos os processos visíveis na tela atual
        
        Returns:
            Lista de dicionários com informações dos processos
        """
        processos = []
        
        try:
            # Aguardar tabela de processos carregar
            self.wait.until(
                EC.presence_of_element_located((By.CLASS_NAME, "infraTable"))
            )
            
            # Buscar todas as linhas da tabela de processos
            linhas = self.driver.find_elements(
                By.XPATH, 
                "//table[@class='infraTable']//tr[@class='infraTrClara' or @class='infraTrEscura']"
            )
            
            print(f"📋 Encontradas {len(linhas)} linhas de processos")
            
            for linha in linhas:
                try:
                    # Extrair dados de cada coluna
                    colunas = linha.find_elements(By.TAG_NAME, "td")
                    
                    if len(colunas) >= 3:
                        processo_info = {
                            'numero': '',
                            'tipo': '',
                            'especificacao': '',
                            'interessados': '',
                            'observacoes': ''
                        }
                        
                        # Tentar extrair número do processo
                        links_processo = colunas[2].find_elements(By.TAG_NAME, "a")
                        if links_processo:
                            processo_info['numero'] = links_processo[0].text.strip()
                        
                        # Tentar extrair tipo
                        if len(colunas) > 3:
                            processo_info['tipo'] = colunas[3].text.strip()
                        
                        # Tentar extrair especificação
                        if len(colunas) > 4:
                            processo_info['especificacao'] = colunas[4].text.strip()
                        
                        # Tentar extrair interessados
                        if len(colunas) > 5:
                            processo_info['interessados'] = colunas[5].text.strip()
                        
                        if processo_info['numero']:  # Só adiciona se tiver número
                            processos.append(processo_info)
                            
                except Exception as e:
                    print(f"⚠️ Erro ao processar linha: {e}")
                    continue
            
            print(f"✅ {len(processos)} processos capturados com sucesso")
            
        except Exception as e:
            print(f"❌ Erro ao capturar processos: {e}")
        
        return processos
    
    def buscar_processo(self, numero_processo: str) -> bool:
        """
        Busca um processo específico pelo número
        
        Args:
            numero_processo: Número do processo a buscar
            
        Returns:
            True se encontrou e abriu o processo
        """
        try:
            # Limpar número do processo (remover caracteres especiais)
            numero_limpo = re.sub(r'[^\d]', '', numero_processo)
            
            # Tentar encontrar o link do processo
            links = self.driver.find_elements(
                By.XPATH,
                f"//a[contains(text(), '{numero_processo}')]"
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
        """Conta quantos processos estão atribuídos ao usuário"""
        try:
            # Buscar contador na tela
            contador = self.driver.find_element(
                By.XPATH,
                "//div[@id='divInfraAreaTelaD']//span[contains(@class, 'infraContador')]"
            )
            
            if contador:
                texto = contador.text
                # Extrair número do texto (ex: "30 processos")
                numeros = re.findall(r'\d+', texto)
                if numeros:
                    return int(numeros[0])
            
        except:
            pass
        
        # Se não encontrou contador, conta linhas da tabela
        return len(self.capturar_processos_tela())
