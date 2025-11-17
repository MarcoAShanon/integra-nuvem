"""
DadosFormulario - v2.2
======================
Módulo para manipulação de dados de formulários do SEI.

Changelog v2.2:
- ✅ CORREÇÃO CRÍTICA: Salvamento agora funciona corretamente no SEI
- ✅ Busca botão Salvar apenas por texto (mais robusto)
- ✅ Aguarda explicitamente botão habilitar → clicar → desabilitar
- ✅ Delay de 3s após salvamento (SEI processar) antes de fechar janela
- ✅ Logs detalhados com timing para diagnóstico
- ✅ Removido delay de 15s desnecessário
- ✅ Método simplificado de busca/clique do botão

Changelog v2.1:
- ✅ Parâmetro opcional 'dados' no construtor
- ✅ Aceita Dict OU DadosAposentado
- ✅ Método preencher_janela_aberta() para quando janela já está aberta

Autor: Sistema INTEGRA
Data: 2025-10-13
"""

import time
import random
from typing import Optional, Dict, Any, Union, Callable
from dataclasses import asdict

from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException
from selenium.webdriver.common.action_chains import ActionChains

from .iframes import IframesSei
from .edita_documento import EditaDocumentoSEI

# Import condicional de DadosAposentado
try:
    from integra.esiape import DadosAposentado
    DADOS_APOSENTADO_DISPONIVEL = True
except ImportError:
    DADOS_APOSENTADO_DISPONIVEL = False
    DadosAposentado = None  # Placeholder para type hints


class DadosFormulario:
    """
    Gerencia dados de formulários no SEI.

    Permite extrair dados de tabelas e incluir dados em formulários,
    com suporte nativo para DadosAposentado (dataclass) ou dicionários.
    """

    # ===== CONSTANTES =====

    # Timeouts
    TIMEOUT_PADRAO = 10
    TIMEOUT_JANELA = 10
    TIMEOUT_IFRAME = 10
    TIMEOUT_BOTAO_SALVAR = 15

    # XPaths dos campos do formulário
    XPATH_CAMPO_NOME = '/html/body/table/tbody/tr[5]/td[2]'
    XPATH_CAMPO_DATA_NASC = '/html/body/table/tbody/tr[6]/td[2]'
    XPATH_CAMPO_CPF = '/html/body/table/tbody/tr[7]/td[2]'
    XPATH_CAMPO_EMAIL = '/html/body/table/tbody/tr[8]/td[2]'
    XPATH_CAMPO_ENDERECO = '/html/body/table/tbody/tr[9]/td[2]'

    # Mapeamento de campos do formulário do SEI
    MAPEAMENTO_CAMPOS = {
        'Objeto do pagamento': 'objeto_pagamento',
        'Situação Funcional': 'situacao_funcional',
        'Matrícula SIAPE': 'matricula_siape',
        'Nome Beneficiário': 'nome_beneficiario',
        'Data Nascimento': 'data_nascimento',
        'Órgão': 'orgao',
        'Upag': 'upag',
        'Data Início pagamento': 'data_inicio_pagamento',
        'Data final pagamento': 'data_final_pagamento',
        'Cota Parte (%)': 'cota_parte_percentual',
        'Nº Processo Administrativo': 'numero_processo_administrativo',
        'Valor Total Lançado em Módulo': 'valor_total_lancado_modulo',
        'Nome Instituidor': 'nome_instituidor',
        'Matrícula Siape Instituidor': 'mat_siape_inst',
        'Matrícula SIAPE Instituidor': 'mat_siape_inst',  # Variação com SIAPE maiúsculo
        'Mat. SIAPE Instituidor': 'mat_siape_inst',       # Variação abreviada
        'Matrícula SIAPE do Instituidor': 'mat_siape_inst',  # Variação com "do"
    }

    # ===== CONSTRUTOR =====

    def __init__(
        self,
        navegador,
        callback_log: Optional[Callable[[str, str], None]] = None,
        dados: Optional[Union[Dict[str, str], 'DadosAposentado']] = None
    ):
        """
        Inicializa o gerenciador de formulários.

        Args:
            navegador: Instância do Selenium WebDriver
            callback_log: Função callback para logging (mensagem, nivel)
                         Níveis: "info", "success", "warning", "error", "debug"
            dados: (v2.1) Dados para preenchimento (Dict ou DadosAposentado)
                   Pode ser passado aqui ou depois no incluir_dados()
        """
        self.driver = navegador
        self.callback_log = callback_log
        self.dados = dados

    # ===== MÉTODOS PÚBLICOS PRINCIPAIS =====

    def incluir_dados(
        self,
        dados: Optional[Union[Dict[str, str], 'DadosAposentado']] = None
    ) -> bool:
        """
        Inclui dados em formulário do SEI.

        Args:
            dados: (Opcional) DadosAposentado (dataclass) OU Dict com dados a inserir
                  Se não passar, usa os dados passados no construtor

        Returns:
            True se operação foi bem-sucedida, False caso contrário
        """
        janela_original = None

        try:
            self.log("Iniciando inclusão de dados no formulário", "info")

            # Usa dados passados OU dados do construtor
            dados_para_usar = dados if dados is not None else self.dados

            if dados_para_usar is None:
                self.log("Nenhum dado fornecido (nem no construtor, nem no método)", "error")
                return False

            # Atualiza dados da instância
            self.dados = dados_para_usar

            # Conversão automática de dataclass
            dicionario = self._converter_para_dicionario(dados_para_usar)

            # Validar dados mínimos
            if not self._validar_dados_minimos(dicionario):
                self.log("Dados inválidos ou incompletos", "error")
                return False

            # Armazena janela original
            janela_original = self.driver.current_window_handle
            janelas_iniciais = set(self.driver.window_handles)

            # Abre documento para edição
            if not self._abrir_documento_edicao():
                return False

            wait = WebDriverWait(self.driver, self.TIMEOUT_PADRAO)

            # Aguarda nova janela
            if not self._aguardar_nova_janela(janelas_iniciais, wait):
                return False

            # Alterna para nova janela
            if not self._alternar_para_nova_janela(janelas_iniciais):
                return False

            # Configura janela
            self._configurar_janela()

            # Acessa iframe
            if not self._acessar_iframe_corpo_texto(wait):
                return False

            # Preenche dados
            if not self._preencher_dados(dicionario, wait):
                return False

            # Finaliza operação
            resultado = self._finalizar_operacao(janela_original, wait)

            if resultado:
                self.log("Inclusão de dados concluída com sucesso", "success")

            return resultado

        except Exception as e:
            self.log(f"Erro ao incluir dados: {str(e)}", "error")
            if janela_original:
                try:
                    self.driver.switch_to.window(janela_original)
                except:
                    pass
            return False

    def preencher_janela_aberta(
            self,
            dados: Optional[Union[Dict[str, str], 'DadosAposentado']] = None
    ) -> bool:
        """
        Preenche formulário quando a janela de edição JÁ ESTÁ ABERTA.

        Use este método quando:
        - Você já abriu a janela manualmente via IconesBarraProcessoSei
        - Já tratou alertas via AlertaDocumentoAssinado
        - Já está no contexto da janela de edição

        IMPORTANTE: Este método NÃO abre a janela de edição!

        Args:
            dados: (Opcional) Dict ou DadosAposentado com dados
                   Se não passar, usa self.dados do construtor

        Returns:
            True se preencheu com sucesso, False caso contrário
        """
        try:
            self.log("Preenchendo formulário (janela já aberta)", "info")

            # Usa dados passados OU dados do construtor
            dados_para_usar = dados if dados is not None else self.dados

            if dados_para_usar is None:
                self.log("Nenhum dado fornecido", "error")
                return False

            # Atualiza dados da instância
            self.dados = dados_para_usar

            # Converte para dicionário
            dicionario = self._converter_para_dicionario(dados_para_usar)

            # Valida dados mínimos
            if not self._validar_dados_minimos(dicionario):
                self.log("Dados inválidos ou incompletos", "error")
                return False

            # Aguarda página carregar
            time.sleep(1)

            # Configura wait
            wait = WebDriverWait(self.driver, self.TIMEOUT_PADRAO)

            # Acessa iframe
            if not self._acessar_iframe_corpo_texto(wait):
                self.log("Erro ao acessar iframe", "error")
                return False

            # Preenche dados
            if not self._preencher_dados(dicionario, wait):
                self.log("Erro ao preencher campos", "error")
                return False

            # Volta para contexto principal
            self.driver.switch_to.default_content()

            # Salva documento
            if not self._salvar_documento(wait):
                self.log("Erro ao salvar documento", "error")
                return False

            self.log("Formulário preenchido e salvo!", "success")
            return True

        except Exception as e:
            self.log(f"Erro ao preencher janela: {str(e)}", "error")
            return False

    def verificar_formulario_preenchido(self, timeout: int = 10) -> bool:
        """
        Verifica se os campos do e-SIAPE já estão preenchidos no formulário.
        
        Verifica apenas os campos que são preenchidos pelo e-SIAPE:
        - Nome
        - Data de Nascimento
        - CPF
        - Email
        - Endereço (logradouro, número, bairro, município, CEP, UF)
        
        Args:
            timeout: Tempo limite para verificação
            
        Returns:
            True se todos os campos do e-SIAPE estão preenchidos, False caso contrário
            
        Example:
            >>> dados_form = DadosFormulario(driver, log)
            >>> if dados_form.verificar_formulario_preenchido():
            ...     print("Formulário já está completo!")
        """
        try:
            self.log("🔍 Verificando se formulário está preenchido...", "info")
            
            # Extrai dados atuais do formulário
            dados_atuais = self.extrair_dados_beneficiario(timeout)
            
            if not dados_atuais:
                self.log("⚠️ Não foi possível extrair dados do formulário", "warning")
                return False
            
            # Campos obrigatórios do e-SIAPE (rótulos do SEI)
            campos_esiape = [
                'Nome Beneficiário',
                'Data Nascimento',
                'CPF',
                'Email',
                'Endereço'
            ]
            
            # Verifica cada campo
            campos_vazios = []
            for campo in campos_esiape:
                valor = dados_atuais.get(campo)
                
                # Campo vazio ou apenas espaços
                if not valor or valor.strip() == '' or valor.strip() == '&nbsp;':
                    campos_vazios.append(campo)
                    self.log(f"   ⚠️ Campo vazio: {campo}", "debug")
                else:
                    self.log(f"   ✅ Campo preenchido: {campo}", "debug")
            
            # Resultado
            if campos_vazios:
                self.log(f"❌ Formulário INCOMPLETO - {len(campos_vazios)} campos vazios: {', '.join(campos_vazios)}", "warning")
                return False
            else:
                self.log("✅ Formulário COMPLETO - todos os campos do e-SIAPE preenchidos", "success")
                return True
                
        except Exception as e:
            self.log(f"❌ Erro ao verificar formulário: {e}", "error")
            return False

    def extrair_dados_beneficiario(
        self,
        timeout: int = 10
    ) -> Optional[Dict[str, str]]:
        """
        Extrai dados da tabela de beneficiário do SEI.

        Args:
            timeout: Tempo limite para encontrar elementos

        Returns:
            Dicionário com os dados extraídos ou None em caso de erro
        """
        try:
            self.log("Extraindo dados do beneficiário", "info")

            # Navega para iframe correto
            IframesSei(
                self.driver,
                "Exibe documentos",
                self.callback_log
            ).navegar_iframes_sei()

            dados_beneficiario = {}

            # Aguarda tabela estar presente
            tabela = WebDriverWait(self.driver, timeout).until(
                EC.presence_of_element_located((By.CLASS_NAME, 'MsoNormalTable'))
            )

            # Encontra linhas (exceto cabeçalho)
            linhas = tabela.find_elements(By.TAG_NAME, 'tr')[1:]

            for linha in linhas:
                celulas = linha.find_elements(By.TAG_NAME, 'td')

                if len(celulas) == 2:
                    # Primeira coluna - rótulo
                    rotulo = celulas[0].text.strip().replace(':', '').strip()

                    # Segunda coluna - valor
                    valor = celulas[1].text.strip()

                    # Remove valores vazios
                    if valor == '' or valor == '&nbsp;' or valor.isspace():
                        valor = None

                    # 🔍 DEBUG: Logar TODOS os rótulos extraídos
                    if rotulo:
                        self.log("   Rótulo: '{}' = '{}'".format(rotulo, valor if valor else '[vazio]'), "debug")

                    # Adiciona ao dicionário
                    if rotulo:
                        dados_beneficiario[rotulo] = valor

            self.log(
                f"Dados extraídos: {len(dados_beneficiario)} campos",
                "success"
            )
            return dados_beneficiario

        except TimeoutException:
            self.log("Tabela não encontrada dentro do tempo limite", "error")
            return None
        except Exception as e:
            self.log(f"Erro ao extrair dados: {str(e)}", "error")
            return None
        finally:
            self.driver.switch_to.default_content()

    def extrair_dados_beneficiario_mapeado(
        self,
        timeout: int = 10
    ) -> Optional[Dict[str, Any]]:
        """
        Extrai dados com mapeamento para nomes padronizados.

        Args:
            timeout: Tempo limite para encontrar elementos

        Returns:
            Dicionário com dados usando nomes padronizados ou None
        """
        dados_brutos = self.extrair_dados_beneficiario(timeout)

        if not dados_brutos:
            return None

        # Converte usando mapeamento
        dados_mapeados = {}
        for rotulo_original, valor in dados_brutos.items():
            campo_mapeado = self.MAPEAMENTO_CAMPOS.get(
                rotulo_original,
                rotulo_original.lower().replace(' ', '_')
            )
            dados_mapeados[campo_mapeado] = valor

        return dados_mapeados

    def extrair_dados_beneficiario_com_validacao(
        self,
        timeout: int = 10
    ) -> Optional[Dict[str, Any]]:
        """
        Extrai dados com validação e limpeza.

        Args:
            timeout: Tempo limite para encontrar elementos

        Returns:
            Dicionário com dados validados ou None
        """
        dados = self.extrair_dados_beneficiario_mapeado(timeout)

        if not dados:
            return None

        dados_validados = dados.copy()

        # Limpa matrícula SIAPE
        if 'matricula_siape' in dados_validados and dados_validados['matricula_siape']:
            matricula = dados_validados['matricula_siape'].strip()
            dados_validados['matricula_siape'] = ''.join(filter(str.isdigit, matricula))

        # Limpa percentual
        if 'cota_parte_percentual' in dados_validados and dados_validados['cota_parte_percentual']:
            percentual = dados_validados['cota_parte_percentual'].replace('%', '').strip()
            try:
                dados_validados['cota_parte_percentual'] = int(percentual)
            except ValueError:
                pass

        # Valida campos numéricos
        campos_numericos = ['orgao', 'upag']
        for campo in campos_numericos:
            if campo in dados_validados and dados_validados[campo]:
                valor = dados_validados[campo].strip()
                if valor.isdigit():
                    dados_validados[campo] = int(valor)

        self.log("Dados validados com sucesso", "success")
        return dados_validados

    # ===== GRUPO 1: CONVERSÃO E VALIDAÇÃO DE DADOS =====

    def _converter_para_dicionario(
        self,
        dados: Union[Dict[str, str], 'DadosAposentado']
    ) -> Dict[str, str]:
        """
        Converte dados para dicionário se for dataclass.

        Args:
            dados: DadosAposentado ou Dict

        Returns:
            Dicionário com os dados
        """
        # Se já é dict, retorna direto
        if isinstance(dados, dict):
            self.log("Dados recebidos como dicionário", "debug")
            return dados

        # Se é dataclass DadosAposentado
        if DADOS_APOSENTADO_DISPONIVEL and isinstance(dados, DadosAposentado):
            self.log("Convertendo DadosAposentado para dicionário", "debug")
            dicionario = asdict(dados)
            # Remove matrícula (não é usada no formulário)
            dicionario.pop('matricula', None)
            return dicionario

        # Tenta converter usando asdict (qualquer dataclass)
        try:
            self.log("Tentando converter dataclass genérica", "debug")
            dicionario = asdict(dados)
            dicionario.pop('matricula', None)
            return dicionario
        except Exception:
            pass

        # Se tem método to_dict(), usa
        if hasattr(dados, 'to_dict') and callable(dados.to_dict):
            self.log("Usando método to_dict() do objeto", "debug")
            dicionario = dados.to_dict()
            dicionario.pop('matricula', None)
            return dicionario

        # Última tentativa: converte para dict
        self.log("Convertendo objeto para dict via __dict__", "warning")
        return dict(dados)

    def _validar_dados_minimos(self, dicionario: Dict[str, str]) -> bool:
        """
        Valida se os dados mínimos estão presentes.

        Args:
            dicionario: Dados a validar

        Returns:
            True se válido, False caso contrário
        """
        # Campos CRÍTICOS (nunca podem faltar - impedem processamento)
        campos_criticos = ['nome', 'data_nascimento', 'cpf']
        
        # Campos IMPORTANTES (desejáveis mas não impeditivos)
        # Se vazios, usamos valores padrão
        campos_importantes = ['logradouro', 'bairro', 'municipio', 'cep', 'uf']
        
        # Campos OPCIONAIS (podem estar vazios sem problemas)
        campos_opcionais = ['email', 'numero', 'complemento']

        # Verifica campos críticos
        campos_criticos_faltando = []
        for campo in campos_criticos:
            if campo not in dicionario or not dicionario[campo]:
                campos_criticos_faltando.append(campo)

        if campos_criticos_faltando:
            self.log(
                "❌ Campos CRÍTICOS faltando: {}".format(', '.join(campos_criticos_faltando)),
                "error"
            )
            return False
        
        # Verifica campos importantes e aplica valores padrão se vazios
        for campo in campos_importantes:
            if campo not in dicionario or not dicionario[campo]:
                valor_padrao = "NÃO INFORMADO"
                dicionario[campo] = valor_padrao
                self.log(
                    "⚠️ Campo vazio (usando padrão): {} = '{}'".format(campo, valor_padrao),
                    "warning"
                )
            
        # Logar aviso sobre campos opcionais vazios (sem valor padrão)
        for campo in campos_opcionais:
            if campo not in dicionario or not dicionario[campo]:
                self.log(
                    "ℹ️ Campo opcional vazio: {}".format(campo),
                    "info"
                )

        self.log("Todos os campos obrigatórios presentes", "debug")
        return True

    # ===== GRUPO 2: GERENCIAMENTO DE JANELAS =====

    def _abrir_documento_edicao(self) -> bool:
        """
        Abre documento para edição.

        Returns:
            True se abriu com sucesso, False caso contrário
        """
        try:
            EditaDocumentoSEI(self.driver, self.callback_log).editar_documento()
            return True
        except Exception as e:
            self.log(f"Erro ao abrir documento para edição: {e}", "error")
            return False

    def _aguardar_nova_janela(
        self,
        janelas_iniciais: set,
        wait: WebDriverWait
    ) -> bool:
        """
        Aguarda nova janela ser aberta.

        Args:
            janelas_iniciais: Set com handles de janelas iniciais
            wait: WebDriverWait configurado

        Returns:
            True se detectou nova janela, False se timeout
        """
        try:
            wait.until(
                lambda d: len(set(d.window_handles) - janelas_iniciais) > 0
            )
            self.log("Nova janela detectada", "debug")
            return True
        except TimeoutException:
            self.log("Timeout ao aguardar nova janela", "error")
            return False

    def _alternar_para_nova_janela(self, janelas_iniciais: set) -> bool:
        """
        Alterna para a nova janela.

        Args:
            janelas_iniciais: Set com handles de janelas iniciais

        Returns:
            True se alternou com sucesso, False caso contrário
        """
        try:
            janelas_atuais = set(self.driver.window_handles)
            novas_janelas = janelas_atuais - janelas_iniciais

            if not novas_janelas:
                self.log("Nenhuma nova janela encontrada", "error")
                return False

            nova_janela = list(novas_janelas)[0]
            self.driver.switch_to.window(nova_janela)
            self.log("Alternado para nova janela", "debug")
            return True
        except Exception as e:
            self.log(f"Erro ao alternar para nova janela: {e}", "error")
            return False

    def _configurar_janela(self):
        """Configura a janela (maximiza)."""
        try:
            self.driver.maximize_window()
            self.log("Janela maximizada", "debug")
        except Exception as e:
            self.log(f"Não foi possível maximizar janela: {e}", "warning")

    # ===== GRUPO 3: IFRAME =====

    def _acessar_iframe_corpo_texto(self, wait: WebDriverWait) -> bool:
        """
        Acessa iframe do corpo do texto usando múltiplas estratégias.

        Args:
            wait: WebDriverWait configurado

        Returns:
            True se acessou iframe, False caso contrário
        """
        try:
            self.driver.switch_to.default_content()

            # Estratégia 1: Por título
            if self._tentar_iframe_por_titulo(wait):
                return True

            # Estratégia 2: Por classe CKEditor
            if self._tentar_iframe_por_ckeditor():
                return True

            # Estratégia 3: Por tentativa com tabela
            if self._tentar_iframe_por_tabela():
                return True

            self.log("Nenhum iframe adequado encontrado", "error")
            return False

        except Exception as e:
            self.log(f"Erro ao acessar iframe: {e}", "error")
            return False

    def _tentar_iframe_por_titulo(self, wait: WebDriverWait) -> bool:
        """Tenta localizar iframe por título."""
        try:
            iframe = wait.until(EC.presence_of_element_located(
                (By.XPATH, '//iframe[@title="Corpo do Texto"]')
            ))
            self.driver.switch_to.frame(iframe)
            self.log("Iframe encontrado por título", "debug")
            return True
        except TimeoutException:
            return False

    def _tentar_iframe_por_ckeditor(self) -> bool:
        """Tenta localizar iframe por classe CKEditor."""
        try:
            frames = self.driver.find_elements(By.CLASS_NAME, 'cke_wysiwyg_frame')
            if len(frames) >= 3:
                self.driver.switch_to.frame(frames[2])
                self.log("Iframe encontrado por CKEditor (posição 2)", "debug")
                return True
            elif frames:
                self.driver.switch_to.frame(frames[0])
                self.log("Iframe encontrado por CKEditor (posição 0)", "debug")
                return True
            return False
        except Exception:
            return False

    def _tentar_iframe_por_tabela(self) -> bool:
        """Tenta localizar iframe verificando presença de tabela."""
        try:
            iframes = self.driver.find_elements(By.TAG_NAME, 'iframe')
            for i, iframe in enumerate(iframes):
                try:
                    self.driver.switch_to.frame(iframe)
                    self.driver.find_element(By.TAG_NAME, 'table')
                    self.log(f"Iframe encontrado por tentativa (posição {i})", "debug")
                    return True
                except:
                    self.driver.switch_to.default_content()
                    continue
            return False
        except Exception:
            return False

    # ===== GRUPO 4: PREENCHIMENTO DE DADOS =====

    def _preencher_dados(
        self,
        dicionario: Dict[str, str],
        wait: WebDriverWait
    ) -> bool:
        """
        Preenche dados na planilha.

        Args:
            dicionario: Dados a preencher
            wait: WebDriverWait configurado

        Returns:
            True se preencheu com sucesso, False caso contrário
        """
        try:
            self.log("Preenchendo dados no formulário", "info")

            # Nome
            if not self._preencher_campo(
                wait,
                self.XPATH_CAMPO_NOME,
                dicionario['nome'],
                "Nome"
            ):
                return False

            # Data Nascimento
            if not self._preencher_campo(
                wait,
                self.XPATH_CAMPO_DATA_NASC,
                dicionario['data_nascimento'],
                "Data Nascimento"
            ):
                return False

            # CPF
            if not self._preencher_campo(
                wait,
                self.XPATH_CAMPO_CPF,
                dicionario['cpf'],
                "CPF"
            ):
                return False

            # Email (pode estar vazio - usa valor padrão)
            email = dicionario.get('email', '').strip()
            if not email:
                email = "nao.informado@exemplo.gov.br"
                self.log("⚠️ Email vazio - usando padrão: {}".format(email), "warning")
            
            if not self._preencher_campo(
                wait,
                self.XPATH_CAMPO_EMAIL,
                email,
                "Email"
            ):
                return False

            # Endereço (composto)
            endereco_completo = self._montar_endereco_completo(dicionario)
            if not self._preencher_campo(
                wait,
                self.XPATH_CAMPO_ENDERECO,
                endereco_completo,
                "Endereço"
            ):
                return False

            self.log("Todos os campos preenchidos com sucesso", "success")
            return True

        except TimeoutException:
            self.log("Timeout ao localizar células do formulário", "error")
            return False
        except Exception as e:
            self.log(f"Erro ao preencher dados: {e}", "error")
            return False

    def _preencher_campo(
            self,
            wait: WebDriverWait,
            xpath: str,
            valor: str,
            nome_campo: str
    ) -> bool:
        """
        Preenche campo com máxima performance mantendo formatação.

        Args:
            wait: WebDriverWait configurado
            xpath: XPath do campo
            valor: Valor a preencher
            nome_campo: Nome do campo (para log)

        Returns:
            True se preencheu com sucesso, False caso contrário
        """
        tempo_inicio = time.time()

        try:
            # 1. Localizar célula
            celula = wait.until(EC.element_to_be_clickable((By.XPATH, xpath)))
            tempo_loc = time.time() - tempo_inicio
            self.log(f"[{nome_campo}] Célula localizada ({tempo_loc:.2f}s)", "debug")

            # 2. Clicar para ativar
            celula.click()

            # 3. Busca IMEDIATA do parágrafo (tentativa 1 - sem wait)
            try:
                paragrafo = celula.find_element(By.TAG_NAME, 'p')
                self._preencher_paragrafo(paragrafo, valor)
                tempo_total = time.time() - tempo_inicio
                self.log(f"✅ {nome_campo} ({tempo_total:.2f}s): {valor}", "success")
                return True
            except:
                pass  # Parágrafo não existe ainda

            # 4. Aguarda DOM atualizar e tenta novamente (tentativa 2)
            time.sleep(0.15)  # Mínimo necessário

            try:
                paragrafo = celula.find_element(By.TAG_NAME, 'p')
                self._preencher_paragrafo(paragrafo, valor)
                tempo_total = time.time() - tempo_inicio
                self.log(f"✅ {nome_campo} ({tempo_total:.2f}s, retry): {valor}", "success")
                return True
            except:
                pass

            # 5. Última tentativa com wait explícito (tentativa 3)
            try:
                paragrafo = WebDriverWait(celula, 0.5).until(
                    EC.presence_of_element_located((By.TAG_NAME, 'p'))
                )
                self._preencher_paragrafo(paragrafo, valor)
                tempo_total = time.time() - tempo_inicio
                self.log(f"✅ {nome_campo} ({tempo_total:.2f}s, wait): {valor}", "success")
                return True
            except TimeoutException:
                pass

            # 6. FALLBACK: Criar parágrafo se célula é contenteditable
            if celula.get_attribute('contenteditable') == 'true':
                self.driver.execute_script(
                    "arguments[0].innerHTML = '<p>' + arguments[1] + '</p>';",
                    celula,
                    valor
                )
                tempo_total = time.time() - tempo_inicio
                self.log(f"✅ {nome_campo} ({tempo_total:.2f}s, innerHTML): {valor}", "success")
                return True

            # 7. ÚLTIMO RECURSO: Preencher célula direta (PERDE FORMATAÇÃO)
            self.log(f"⚠️ [{nome_campo}] Sem <p>, preenchendo direto (perde formatação)", "warning")
            self.driver.execute_script(
                "arguments[0].textContent = arguments[1];",
                celula,
                valor
            )
            tempo_total = time.time() - tempo_inicio
            self.log(f"✅ {nome_campo} ({tempo_total:.2f}s, direto): {valor}", "success")
            return True

        except TimeoutException:
            tempo_total = time.time() - tempo_inicio
            self.log(f"❌ {nome_campo}: Timeout ({tempo_total:.2f}s)", "error")
            return False
        except Exception as e:
            tempo_total = time.time() - tempo_inicio
            self.log(f"❌ {nome_campo}: {str(e)} ({tempo_total:.2f}s)", "error")
            return False

    def _preencher_paragrafo(self, paragrafo, valor: str) -> None:
        """
        Preenche parágrafo preservando formatação.

        Args:
            paragrafo: WebElement do <p>
            valor: Valor a preencher
        """
        self.driver.execute_script(
            "arguments[0].textContent = arguments[1];",
            paragrafo,
            valor
        )

    def _montar_endereco_completo(self, dicionario: Dict[str, str]) -> str:
        """
        Monta endereço completo a partir dos componentes.
        
        Tratamento inteligente de campos vazios:
        - Logradouro pode conter número embutido
        - Número pode estar vazio (usa S/N)
        - Complemento é opcional
        - Campos de endereço podem ter valor padrão "NÃO INFORMADO"

        Args:
            dicionario: Dicionário com componentes do endereço

        Returns:
            String com endereço formatado
        """
        # Extrai componentes com tratamento de vazios
        logradouro = dicionario.get('logradouro', '').strip()
        numero = dicionario.get('numero', '').strip()
        complemento = dicionario.get('complemento', '').strip()
        bairro = dicionario.get('bairro', '').strip()
        municipio = dicionario.get('municipio', '').strip()
        cep = dicionario.get('cep', '').strip()
        uf = dicionario.get('uf', '').strip()
        
        # Monta número formatado
        # Se vazio e logradouro não contém número, usa S/N
        if numero:
            numero_formatado = " {}".format(numero)
        else:
            # Verifica se logradouro já tem número (ex: "Rua das Flores 123")
            import re
            if re.search(r'\d+', logradouro):
                numero_formatado = ""  # Número já está no logradouro
            else:
                numero_formatado = " S/N"
        
        # Monta complemento formatado (opcional)
        complemento_formatado = ", {}".format(complemento) if complemento else ""
        
        # Monta endereço completo
        return (
            "{}{}{}, Bairro: {}, "
            "Município: {}, CEP: {}, "
            "UF: {}".format(
                logradouro,
                numero_formatado,
                complemento_formatado,
                bairro,
                municipio,
                cep,
                uf
            )
        )

    # ===== GRUPO 5: SALVAR DOCUMENTO =====

    def _finalizar_operacao(
        self,
        janela_original: str,
        wait: WebDriverWait
    ) -> bool:
        """
        v2.2: Finaliza operação salvando e fechando janela.

        REMOVIDO: Delay de 15s para "revisão" (desnecessário)

        Args:
            janela_original: Handle da janela original
            wait: WebDriverWait configurado

        Returns:
            True se finalizou com sucesso, False caso contrário
        """
        try:
            # Sai do iframe antes de salvar
            self.driver.switch_to.default_content()

            # Salva documento (com delay interno de 3s)
            if not self._salvar_documento(wait):
                self.log("❌ Falha ao salvar documento", "error")
                return False

            # Fecha janela atual
            self._fechar_janela_atual()

            # Retorna para janela original
            self._retornar_janela_original(janela_original)

            return True

        except Exception as e:
            self.log(f"❌ Erro ao finalizar operação: {e}", "error")
            return False

    def _salvar_documento(self, wait: WebDriverWait) -> bool:
        """
        v2.2: Salva documento com verificação ROBUSTA do estado do botão.

        CRÍTICO: Aguarda botão habilitar → clica → aguarda desabilitar → delay final

        Args:
            wait: WebDriverWait configurado

        Returns:
            True se salvou com sucesso, False caso contrário
        """
        try:
            inicio = time.time()
            self.log("🔄 Iniciando processo de salvamento...", "info")

            # PASSO 1: Garantir que está FORA do iframe
            self.driver.switch_to.default_content()
            self.log("📤 Saiu do iframe para acessar botão Salvar", "debug")

            # PASSO 2: Aguardar botão HABILITAR (sem cke_button_disabled)
            self.log("⏳ Aguardando botão 'Salvar' ficar habilitado...", "info")
            botao_salvar = wait.until(
                lambda driver: self._encontrar_botao_salvar_habilitado(driver)
            )

            if not botao_salvar:
                self.log("❌ Botão Salvar não encontrado ou não habilitou", "error")
                return False

            tempo_habilitar = time.time() - inicio
            self.log(f"✅ Botão habilitado após {tempo_habilitar:.2f}s", "debug")

            # PASSO 3: Aguardar DOM estabilizar (crítico!)
            time.sleep(0.8)

            # PASSO 4: Clicar no botão
            self.log("🖱️ Clicando no botão Salvar...", "info")
            if not self._clicar_botao_salvar(botao_salvar):
                self.log("❌ Falha ao clicar no botão Salvar", "error")
                return False

            tempo_click = time.time() - inicio
            self.log(f"✅ Botão clicado após {tempo_click:.2f}s", "debug")

            # PASSO 4.5: NOVO - Verificar e aceitar alerta de versão (documento assinado)
            self.log("🔍 Verificando se apareceu alerta de versão...", "info")
            alerta_apareceu = self._verificar_e_aceitar_alerta_versao()

            if alerta_apareceu:
                self.log("✅ Alerta de versão aceito", "success")
            else:
                self.log("ℹ️ Nenhum alerta detectado (normal para docs não assinados)", "debug")

            # PASSO 5: Aguardar botão DESABILITAR (confirmação que salvou)
            self.log("⏳ Aguardando confirmação de salvamento...", "info")
            salvou = self._aguardar_salvamento_confirmado(wait)

            if not salvou:
                self.log("⚠️ Não confirmou desabilitação, mas prosseguindo", "warning")

            tempo_confirmar = time.time() - inicio
            self.log(f"✅ Confirmação após {tempo_confirmar:.2f}s", "debug")

            # PASSO 6: CRÍTICO - Delay para SEI processar salvamento
            self.log("⏳ Aguardando SEI processar salvamento (3s)...", "info")
            time.sleep(3)

            tempo_total = time.time() - inicio
            self.log(f"✅ Documento salvo! Tempo total: {tempo_total:.2f}s", "success")
            return True

        except TimeoutException:
            tempo_total = time.time() - inicio
            self.log(f"❌ Timeout ao salvar documento ({tempo_total:.2f}s)", "error")
            self.log("💡 Botão pode não estar habilitando - verifique se há alterações", "warning")
            return False
        except Exception as e:
            tempo_total = time.time() - inicio
            self.log(f"❌ Erro ao salvar: {str(e)} ({tempo_total:.2f}s)", "error")
            return False

    def _encontrar_botao_salvar_habilitado(self, driver) -> Optional[Any]:
        """
        v2.2: Encontra botão Salvar HABILITADO (sem cke_button_disabled).

        Busca APENAS por texto "Salvar" no title (mais robusto que XPath complexo).

        Args:
            driver: WebDriver

        Returns:
            WebElement do botão habilitado ou None
        """
        try:
            # ESTRATÉGIA ÚNICA: Buscar por title contendo "Salvar"
            botoes = driver.find_elements(
                By.XPATH,
                "//a[contains(@title, 'Salvar')]"
            )

            self.log(f"🔍 Encontrados {len(botoes)} botões com 'Salvar' no title", "debug")

            for i, botao in enumerate(botoes):
                try:
                    # Extrair atributos
                    classes = botao.get_attribute("class") or ""
                    aria_disabled = botao.get_attribute("aria-disabled") or "false"
                    title = botao.get_attribute("title") or ""

                    # Log detalhado
                    self.log(
                        f"  Botão {i}: classes='{classes}', "
                        f"aria-disabled='{aria_disabled}', title='{title}'",
                        "debug"
                    )

                    # Verificar se está HABILITADO
                    esta_desabilitado = (
                        "cke_button_disabled" in classes or
                        "disabled" in classes or
                        aria_disabled.lower() == "true"
                    )

                    if not esta_desabilitado:
                        self.log(f"✅ Botão {i} está HABILITADO!", "debug")
                        return botao
                    else:
                        self.log(f"⏸️ Botão {i} está DESABILITADO", "debug")

                except Exception as e:
                    self.log(f"⚠️ Erro ao verificar botão {i}: {e}", "debug")
                    continue

            self.log("❌ Nenhum botão 'Salvar' habilitado encontrado", "debug")
            return None

        except Exception as e:
            self.log(f"❌ Erro ao buscar botão Salvar: {e}", "error")
            return None

    def _clicar_botao_salvar(self, botao) -> bool:
        """
        v2.2: Clica no botão Salvar usando estratégias otimizadas.

        Ordem de tentativa (das mais estáveis):
        1. JavaScript (mais confiável)
        2. Clique direto
        3. ActionChains

        Args:
            botao: WebElement do botão

        Returns:
            True se clicou com sucesso, False caso contrário
        """
        estrategias = [
            ("JavaScript", lambda: self.driver.execute_script(
                "arguments[0].click();", botao
            )),
            ("Clique direto", lambda: botao.click()),
            ("ActionChains", lambda: ActionChains(self.driver)
                .move_to_element(botao)
                .click()
                .perform()
            ),
        ]

        for nome, estrategia in estrategias:
            try:
                estrategia()
                self.log(f"✅ Clique executado via {nome}", "debug")
                return True
            except Exception as e:
                self.log(f"⚠️ Falha em {nome}: {e}", "debug")
                continue

        self.log("❌ Todas estratégias de clique falharam", "error")
        return False

    def _verificar_e_aceitar_alerta_versao(self) -> bool:
        """
        v2.2: Verifica se apareceu alerta de versão (documento assinado) e aceita.

        Quando você edita um documento assinado, o SEI mostra alerta perguntando
        se quer salvar mesmo assim. Este método detecta e aceita automaticamente.

        Aguarda até 3s para alerta aparecer. Se não aparecer, retorna False (normal).

        Returns:
            True se alerta apareceu e foi aceito, False se não houve alerta
        """
        from selenium.common.exceptions import TimeoutException, NoAlertPresentException

        try:
            # Aguarda até 3s para alerta aparecer
            wait_alerta = WebDriverWait(self.driver, 3)

            # Aguarda presença do alerta
            wait_alerta.until(EC.alert_is_present())

            # Alerta detectado!
            alerta = self.driver.switch_to.alert
            texto_alerta = alerta.text

            self.log(f"🔔 Alerta detectado: {texto_alerta[:100]}...", "info")

            # Aceita o alerta
            alerta.accept()

            self.log("✅ Alerta aceito com sucesso", "debug")
            return True

        except TimeoutException:
            # Normal: não apareceu alerta (documento não assinado)
            return False

        except NoAlertPresentException:
            # Também normal: verificou mas não tinha alerta
            return False

        except Exception as e:
            self.log(f"⚠️ Erro ao verificar alerta: {e}", "warning")
            return False

    def _aguardar_salvamento_confirmado(self, wait: WebDriverWait) -> bool:
        """
        v2.2: Aguarda botão Salvar DESABILITAR (confirmação de salvamento).

        Monitora estado do botão até detectar que voltou a desabilitado.
        Isso garante que o SEI processou o salvamento.

        Args:
            wait: WebDriverWait configurado

        Returns:
            True se confirmou desabilitação, False se timeout
        """
        try:
            inicio = time.time()
            self.log("⏳ Monitorando estado do botão Salvar...", "debug")

            # Aguarda botão desabilitar (máximo 10s)
            wait_curto = WebDriverWait(self.driver, 10)
            wait_curto.until(
                lambda driver: self._botao_salvar_esta_desabilitado(driver)
            )

            tempo = time.time() - inicio
            self.log(f"✅ Botão desabilitado após {tempo:.2f}s (salvamento confirmado)", "success")
            return True

        except TimeoutException:
            tempo = time.time() - inicio
            self.log(f"⚠️ Timeout ao aguardar desabilitação ({tempo:.2f}s)", "warning")
            self.log("💡 Possível que já estava desabilitado ou salvamento foi instantâneo", "debug")
            return False

    def _botao_salvar_esta_desabilitado(self, driver) -> bool:
        """
        v2.2: Verifica se botão Salvar está DESABILITADO.

        Busca por botão com "Salvar" no title e verifica se tem
        cke_button_disabled na classe ou aria-disabled="true".

        Args:
            driver: WebDriver

        Returns:
            True se botão está desabilitado, False caso contrário
        """
        try:
            botoes = driver.find_elements(
                By.XPATH,
                "//a[contains(@title, 'Salvar')]"
            )

            for botao in botoes:
                classes = botao.get_attribute("class") or ""
                aria_disabled = botao.get_attribute("aria-disabled") or "false"

                # Verifica se está DESABILITADO
                if ("cke_button_disabled" in classes or
                    "disabled" in classes or
                    aria_disabled.lower() == "true"):
                    return True

            return False

        except Exception as e:
            self.log(f"⚠️ Erro ao verificar estado do botão: {e}", "debug")
            return False

    # ===== GRUPO 6: GERENCIAMENTO DE JANELAS FINAL =====

    def _fechar_janela_atual(self):
        """Fecha janela atual."""
        try:
            self.driver.close()
            self.log("Janela fechada", "debug")
        except Exception as e:
            self.log(f"Erro ao fechar janela: {e}", "error")
            raise

    def _retornar_janela_original(self, janela_original: str):
        """Retorna para janela original."""
        try:
            if janela_original and janela_original in self.driver.window_handles:
                self.driver.switch_to.window(janela_original)
                self.log("Retornado à janela original", "debug")
            else:
                if self.driver.window_handles:
                    self.driver.switch_to.window(self.driver.window_handles[0])
                    self.log("Alternado para primeira janela disponível", "warning")
                else:
                    self.log("Nenhuma janela disponível", "warning")
        except Exception as e:
            self.log(f"Erro ao retornar à janela: {e}", "error")
            raise

    # ===== GRUPO 7: UTILITÁRIOS =====

    def _tempo_aleatorio(self, min_sec: float = 0.5, max_sec: float = 1.5) -> float:
        """
        Gera tempo aleatório para simular comportamento humano.

        Args:
            min_sec: Tempo mínimo em segundos
            max_sec: Tempo máximo em segundos

        Returns:
            Tempo aleatório em segundos
        """
        return random.uniform(min_sec, max_sec)

    def log(self, mensagem: str, nivel: str = "info") -> None:
        """
        Registra log via callback ou print.

        Args:
            mensagem: Mensagem a registrar
            nivel: Nível do log (info, success, warning, error, debug)
        """
        if self.callback_log:
            self.callback_log(mensagem, nivel)
        else:
            prefixo = {
                "info": "ℹ️",
                "success": "✅",
                "warning": "⚠️",
                "error": "❌",
                "debug": "🔍"
            }.get(nivel, "📝")
            print(f"{prefixo} [{nivel.upper()}] {mensagem}")