#!/usr/bin/env python3
"""
Teste para acessar o SEI, ativar visualização detalhada e listar
todos os números de processo da primeira página.
"""
import sys
import os
import time
import json
import re
import random
from datetime import datetime, timedelta

# Adicionar caminhos necessários
sys.path.insert(0, os.path.dirname(__file__))

from src.core.sei_login import LoginSEI, StatusLogin
from src.core.tela_aviso import TelaAviso
from src.drivers.selenium_config import SeleniumConfig

from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import (
    TimeoutException,
    NoAlertPresentException,
    UnexpectedAlertPresentException,
    NoSuchElementException,
    ElementClickInterceptedException
)
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class VisualizacaoDetalhada:
    """
    Classe para ativar a visualização detalhada de processos no SEI.
    Adaptada do pacote integra para uso no integra-nuvem.
    """

    def __init__(self, driver):
        self.driver = driver
        self.logger = logging.getLogger(__name__)

    def _tempo_aleatorio(self, min_sec: float = 0.5, max_sec: float = 1.5) -> float:
        """Gera um tempo aleatório para simular comportamento humano."""
        return random.uniform(min_sec, max_sec)

    def _tratar_alerta(self) -> bool:
        """Trata alertas JavaScript se existirem."""
        try:
            alert = self.driver.switch_to.alert
            texto = alert.text
            logger.info(f"⚠️  Alerta detectado: {texto}")
            alert.accept()
            time.sleep(1)
            return True
        except NoAlertPresentException:
            return False

    def visualizar_detalhado(self) -> bool:
        """
        Ativa a visualização detalhada na lista de processos do SEI.
        """
        logger.info('Ativando visualização detalhada...')
        time.sleep(self._tempo_aleatorio())

        try:
            # Tratar possíveis alertas primeiro
            if self._tratar_alerta():
                # Se tratou alerta, aguardar página recarregar
                time.sleep(3)

            # Procurar pelo link específico de visualização detalhada
            botao_detalhado = None

            # Estratégia 1: Procurar pelo onclick específico
            xpaths = [
                '//a[contains(@onclick, "trocarVisualizacao") and contains(@onclick, "D")]',
                '//a[contains(text(), "Visualização detalhada")]',
                '//a[contains(text(), "detalhada")]',
                '//a[@class="ancoraPadraoPreta" and contains(text(), "Visualização")]'
            ]

            for xpath in xpaths:
                try:
                    logger.info(f'Tentando XPath: {xpath}')
                    botao_detalhado = WebDriverWait(self.driver, 5).until(
                        EC.element_to_be_clickable((By.XPATH, xpath))
                    )
                    if botao_detalhado:
                        logger.info(f'✓ Link encontrado com XPath: {xpath}')
                        break
                except TimeoutException:
                    continue

            if not botao_detalhado:
                # Salvar screenshot para debug
                try:
                    os.makedirs("/root/integra-nuvem/logs", exist_ok=True)
                    screenshot_path = "/root/integra-nuvem/logs/debug_botao_nao_encontrado.png"
                    self.driver.save_screenshot(screenshot_path)
                    logger.error(f'Screenshot salvo em: {screenshot_path}')
                except:
                    pass
                raise Exception("Botão de visualização detalhada não encontrado com nenhuma estratégia")

            botao_detalhado.click()
            logger.info('Visualização detalhada ativada com sucesso!')
            time.sleep(self._tempo_aleatorio())

            # Tratar alertas após o clique
            self._tratar_alerta()

            return True

        except TimeoutException:
            logger.error("Botão de visualização detalhada não encontrado ou não clicável.")
            logger.error("Verifique se você está na tela de lista de processos.")
            return False

        except UnexpectedAlertPresentException as e:
            logger.warning(f'Alerta inesperado capturado: {str(e)}')
            # Tentar tratar o alerta e retornar sucesso
            self._tratar_alerta()
            return True

        except Exception as e:
            logger.error(f'Erro inesperado ao ativar visualização detalhada: {str(e)}')
            # Tentar tratar alertas antes de falhar
            try:
                self._tratar_alerta()
            except:
                pass
            return False


class PaginadorSEI:
    """
    Gerencia navegação entre páginas de resultados no SEI.
    Adaptado do pacote integra para uso no integra-nuvem.
    """

    def __init__(self, driver):
        """
        Inicializa o paginador.

        Args:
            driver: Instância do Selenium WebDriver
        """
        self.driver = driver
        self._xpath_botao = '//*[@id="lnkInfraProximaPaginaSuperior"]/img'

    def tem_proxima_pagina(self):
        """
        Verifica se botão de próxima página existe.

        Returns:
            bool: True se botão existe, False caso contrário
        """
        try:
            botao = self.driver.find_element(By.XPATH, self._xpath_botao)
            # Verificar se o botão está visível e habilitado
            return botao.is_displayed() and botao.is_enabled()
        except NoSuchElementException:
            return False

    def clicar_proxima(self):
        """
        Clica no botão de próxima página.

        Returns:
            bool: True se clique foi bem-sucedido, False caso contrário
        """
        try:
            botao = self.driver.find_element(By.XPATH, self._xpath_botao)
            botao.click()
            logger.info('   📄 Navegando para próxima página...')
            time.sleep(2)  # Aguardar página carregar
            return True
        except (NoSuchElementException, ElementClickInterceptedException) as e:
            logger.warning(f'   ⚠️  Não foi possível clicar na próxima página: {e}')
            return False


def extrair_numeros_processos(driver):
    """
    Extrai todos os números de processo da página atual.

    Padrão de número de processo SEI: XXXXX.XXXXXX/XXXX-XX
    Exemplo: 19975.123456/2024-10
    """
    processos = []

    try:
        # Padrão de número de processo do SEI
        padrao_processo = re.compile(r'\d{5}\.\d{6}/\d{4}-\d{2}')

        # Buscar todos os links na página
        links = driver.find_elements(By.TAG_NAME, "a")

        numeros_vistos = set()

        for link in links:
            texto = link.text.strip()

            # Verificar se o texto corresponde ao padrão de processo
            if padrao_processo.match(texto):
                if texto not in numeros_vistos:
                    numeros_vistos.add(texto)
                    processos.append({
                        'numero': texto,
                        'link': link.get_attribute('href')
                    })

        return processos

    except Exception as e:
        logger.error(f"Erro ao extrair números de processo: {e}")
        return []

print(f"\n{'='*70}")
print(f"TESTE: VISUALIZAÇÃO DETALHADA - TODAS AS PÁGINAS")
print(f"{'='*70}\n")

driver = None
try:
    # Iniciar contagem de tempo
    tempo_inicio = time.time()

    # 1. Criar driver
    print("1️⃣  Criando driver Chrome headless...")
    selenium_config = SeleniumConfig()
    driver = selenium_config.criar_driver()
    print("   ✓ Driver criado\n")

    # 2. Login
    print("2️⃣  Fazendo login no SEI...")
    login = LoginSEI(driver)
    status_login = login.logar()

    if status_login != StatusLogin.SUCESSO:
        raise Exception(f"Falha no login: {status_login.value}")

    tempo_apos_login = time.time()
    tempo_login = tempo_apos_login - tempo_inicio
    print(f"   ✓ Login realizado com sucesso! (tempo: {tempo_login:.2f}s)\n")

    # 3. Fechar avisos
    print("3️⃣  Verificando telas de aviso...")
    tela_aviso = TelaAviso(driver)
    tela_aviso.fechar_tela_aviso_sei()
    time.sleep(2)
    print("   ✓ Avisos tratados\n")

    # 4. Verificar se já estamos na página de controle após login
    print("4️⃣  Verificando página atual...")
    time.sleep(2)

    url_controle = "https://colaboragov.sei.gov.br/sei/controlador.php?acao=procedimento_controlar"

    try:
        url_atual = driver.current_url
        print(f"   URL atual: {url_atual}")

        if "procedimento_controlar" in url_atual:
            print("   ✓ Já estamos na página de controle de processos!\n")
        else:
            print("   🔄 Navegando para página de controle...")
            driver.execute_script("window.location.href = 'controlador.php?acao=procedimento_controlar'")
            time.sleep(5)
            print("   ✓ Navegação concluída\n")
    except Exception as e:
        print(f"   ⚠️  Erro: {e}")
        print("   🔄 Tentando navegação direta...")
        driver.get(url_controle)
        time.sleep(3)

    # 5. Tentar ativar visualização detalhada (opcional)
    print("5️⃣  Tentando ativar visualização detalhada...")
    visualizacao = VisualizacaoDetalhada(driver)

    if visualizacao.visualizar_detalhado():
        print("   ✓ Visualização detalhada ativada com sucesso!\n")
        # Aguardar a página recarregar com a visualização detalhada
        time.sleep(3)
    else:
        print("   ⚠️  Visualização detalhada não ativada, continuando mesmo assim...\n")

    tempo_apos_visualizacao = time.time()
    tempo_ate_visualizacao = tempo_apos_visualizacao - tempo_inicio

    # 6. Extrair números de processo de TODAS as páginas
    print("6️⃣  Extraindo números de processo de todas as páginas...\n")

    tempo_inicio_extracao = time.time()
    todos_processos = []
    pagina_atual = 1
    paginador = PaginadorSEI(driver)

    # Limite de segurança para evitar loops infinitos
    MAX_PAGINAS = 100

    while pagina_atual <= MAX_PAGINAS:
        print(f"   📄 Processando página {pagina_atual}...")

        # Extrair processos da página atual
        processos_pagina = extrair_numeros_processos(driver)

        if processos_pagina:
            print(f"   ✅ {len(processos_pagina)} processos encontrados na página {pagina_atual}")
            todos_processos.extend(processos_pagina)
        else:
            print(f"   ⚠️  Nenhum processo encontrado na página {pagina_atual}")

        # Verificar se existe próxima página
        if paginador.tem_proxima_pagina():
            if paginador.clicar_proxima():
                pagina_atual += 1
                time.sleep(2)  # Aguardar página carregar
            else:
                print("   ⚠️  Não foi possível navegar para próxima página, encerrando...")
                break
        else:
            print(f"   ℹ️  Não há mais páginas. Total de {pagina_atual} página(s) processada(s)")
            break

    # Calcular tempos
    tempo_fim = time.time()
    tempo_total = tempo_fim - tempo_inicio
    tempo_extracao = tempo_fim - tempo_inicio_extracao
    tempo_desde_login = tempo_fim - tempo_apos_login

    # 7. Exibir resultados
    print(f"\n{'='*70}")
    print(f"📊 RESULTADO FINAL")
    print(f"{'='*70}")
    print(f"✅ Total de páginas processadas: {pagina_atual}")
    print(f"✅ Total de processos encontrados: {len(todos_processos)}")
    print(f"{'='*70}\n")

    # Exibir métricas de tempo
    print(f"⏱️  MÉTRICAS DE TEMPO")
    print(f"{'='*70}")
    print(f"⏰ Tempo total (início até fim): {tempo_total:.2f}s ({tempo_total/60:.2f} min)")
    print(f"🔐 Tempo do login: {tempo_login:.2f}s")
    print(f"📊 Tempo até visualização detalhada: {tempo_ate_visualizacao:.2f}s")
    print(f"📄 Tempo de extração (todas as páginas): {tempo_extracao:.2f}s")
    print(f"🚀 Tempo desde login até último processo: {tempo_desde_login:.2f}s ({tempo_desde_login/60:.2f} min)")

    if pagina_atual > 0:
        tempo_medio_por_pagina = tempo_extracao / pagina_atual
        print(f"📈 Tempo médio por página: {tempo_medio_por_pagina:.2f}s")

    if len(todos_processos) > 0:
        tempo_medio_por_processo = tempo_extracao / len(todos_processos)
        print(f"⚡ Tempo médio por processo: {tempo_medio_por_processo:.3f}s")

    print(f"{'='*70}\n")

    if todos_processos:
        # Mostrar primeiros 20 processos
        print("📋 PRIMEIROS 20 PROCESSOS:\n")
        for i, proc in enumerate(todos_processos[:20], 1):
            print(f"{i:3d}. {proc['numero']}")

        # Mostrar últimos 20 processos se houver mais de 20
        if len(todos_processos) > 20:
            print(f"\n{'='*70}")
            print("📋 ÚLTIMOS 20 PROCESSOS:\n")
            inicio = len(todos_processos) - 19
            for i, proc in enumerate(todos_processos[-20:], inicio):
                print(f"{i:3d}. {proc['numero']}")

        # Salvar resultado em JSON
        resultado = {
            "total_paginas": pagina_atual,
            "total_processos": len(todos_processos),
            "metricas_tempo": {
                "tempo_total_segundos": round(tempo_total, 2),
                "tempo_total_minutos": round(tempo_total / 60, 2),
                "tempo_login_segundos": round(tempo_login, 2),
                "tempo_ate_visualizacao_segundos": round(tempo_ate_visualizacao, 2),
                "tempo_extracao_segundos": round(tempo_extracao, 2),
                "tempo_desde_login_segundos": round(tempo_desde_login, 2),
                "tempo_desde_login_minutos": round(tempo_desde_login / 60, 2),
                "tempo_medio_por_pagina_segundos": round(tempo_medio_por_pagina, 2) if pagina_atual > 0 else 0,
                "tempo_medio_por_processo_segundos": round(tempo_medio_por_processo, 3) if len(todos_processos) > 0 else 0
            },
            "processos": todos_processos
        }

        # Criar diretório de logs se não existir
        os.makedirs("/root/integra-nuvem/logs", exist_ok=True)

        arquivo_saida = "/root/integra-nuvem/logs/processos_todas_paginas.json"
        with open(arquivo_saida, "w") as f:
            json.dump(resultado, f, ensure_ascii=False, indent=2)

        print(f"\n{'='*70}")
        print(f"✅ TESTE CONCLUÍDO COM SUCESSO!")
        print(f"📄 Resultado completo salvo em: logs/processos_todas_paginas.json")
        print(f"{'='*70}\n")
    else:
        print("⚠️  Nenhum processo encontrado")

except Exception as e:
    print(f"\n❌ ERRO: {e}\n")
    import traceback
    traceback.print_exc()

finally:
    if driver:
        print("🔚 Fechando driver...")
        driver.quit()
        print("✓ Driver fechado\n")
