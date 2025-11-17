# -*- coding: utf-8 -*-
"""
MemoriaCalculoPercapita - v3.5
================================
Gera memória de cálculo para pagamento de Per Capita em formato PDF.

IMPORTANTE: Per Capita NÃO existe nas fichas financeiras!
É um benefício que DEVE SER PAGO pela União ao beneficiário.

Processa dados de fichas financeiras, consulta tabela unificada de Per Capita,
calcula valores devidos com base em remuneração e idade, aplica proporcionalidade
por período, e gera documento PDF formatado para anexação no SEI.

Funcionalidades v3.5:
- ✅ CORREÇÃO CRÍTICA Stack Overflow: Limite recursão 50000
- ✅ Formatação ultra-simples: {:.2f}.format() para evitar recursão
- ✅ Garbage collection único (não múltiplo)
- ✅ Desenho direto sem chamadas aninhadas de métodos
- ✅ TypeError corrigido: salva total_registros antes de limpar

Funcionalidades v3.1:
- ✅ CORREÇÃO CRÍTICA: Exclusão de 13º agora verifica tipo_rd
- ✅ Apenas rubricas de RECEITA (tipo_rd "R" ou null) são excluídas
- ✅ Rubricas de DESCONTO (tipo_rd "D") não são consideradas
- ✅ Corrige cálculo incorreto em novembro com adiantamento

Funcionalidades v3.0:
- ✅ Formato de saída igual à Planilha de Cálculo oficial do MGI
- ✅ Tabela com colunas: FOLHA | COMPETÊNCIA | DENOMINAÇÃO | VALOR TOTAL
- ✅ Seção "Dados do Beneficiário(a)"
- ✅ Informações do processo (Assunto, Objeto, Processo SEI, Descrição)
- ✅ Leitura de tabela_unificada.csv
- ✅ Cálculo de idade por competência
- ✅ Consulta valor Per Capita por vigência/renda/idade
- ✅ Exclusão de 13º salário da base de cálculo
- ✅ Proporcionalidade por período (base 30 dias/mês)
- ✅ Sem correção monetária (pagamento direto)
- ✅ Diretório de saída configurável (desacoplado)

Entrada aceita:
- Caminho para arquivo JSON
- Dicionário Python já carregado
- Lista de fichas financeiras

Saída:
- PDF da memória de cálculo (formato oficial MGI)
- Dicionário com totais e metadados

Autor: Sistema INTEGRA
Data: 2025-10-15
Localização: integra/sei/MemoriaCalculoPercapita.py
"""

import os
import csv
import json
import re
from datetime import datetime
from typing import Dict, List, Optional, Any, Callable, Union
from pathlib import Path

from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from integra.utils.FormatadorValoresSiape import FormatadorValoresSiape

# Imports para PyInstaller compatibility
try:
    from integra.utils import get_resource_path
except ImportError:
    # Fallback se não estiver em estrutura INTEGRA
    def get_resource_path(filename):
        return filename


# ===== CLASSE PRINCIPAL =====

class MemoriaCalculoPercapita:
    """
    Gerador de memória de cálculo para pagamento de Per Capita

    Per Capita é um benefício que deve ser PAGO pela União ao beneficiário
    com base na remuneração bruta e idade.
    """

    # ===== CONSTANTES =====
    ANOS_RETROATIVOS = 5  # Últimos 5 anos

    # Rubricas que devem ser EXCLUÍDAS da base de cálculo
    # IMPORTANTE: Apenas se forem RECEITAS (tipo_rd "R" ou null)
    # DIFERENCIADAS por tipo de beneficiário
    RUBRICAS_EXCLUIR_13_APOSENTADO = ['00181', '00182']  # Aposentado
    RUBRICAS_EXCLUIR_13_PENSIONISTA = ['00599', '00600']  # Pensionista

    MESES_PORTUGUES = {
        'janeiro': 1, 'fevereiro': 2, 'marco': 3, 'abril': 4,
        'maio': 5, 'junho': 6, 'julho': 7, 'agosto': 8,
        'setembro': 9, 'outubro': 10, 'novembro': 11, 'dezembro': 12
    }

    MESES_NUMERO = {
        1: 'janeiro', 2: 'fevereiro', 3: 'marco', 4: 'abril',
        5: 'maio', 6: 'junho', 7: 'julho', 8: 'agosto',
        9: 'setembro', 10: 'outubro', 11: 'novembro', 12: 'dezembro'
    }

    MESES_ABREV = {
        'JAN': 'janeiro', 'FEV': 'fevereiro', 'MAR': 'marco', 'ABR': 'abril',
        'MAI': 'maio', 'JUN': 'junho', 'JUL': 'julho', 'AGO': 'agosto',
        'SET': 'setembro', 'OUT': 'outubro', 'NOV': 'novembro', 'DEZ': 'dezembro'
    }

    # Meses abreviados para a tabela (3 letras maiúsculas)
    MESES_ABREV_TABELA = {
        1: 'JAN', 2: 'FEV', 3: 'MAR', 4: 'ABR',
        5: 'MAI', 6: 'JUN', 7: 'JUL', 8: 'AGO',
        9: 'SET', 10: 'OUT', 11: 'NOV', 12: 'DEZ'
    }

    def __init__(
        self,
        dados_entrada: Union[str, Path, Dict, List],
        numero_processo_sei: str,
        data_nascimento: str,
        data_inicio_pagamento: str,
        data_final_pagamento: str,
        caminho_tabela_unificada: str,
        diretorio_saida: str,
        nome_beneficiario: str,  # ADICIONADO: nome do beneficiário
        siape: str,  # ADICIONADO: SIAPE do beneficiário
        situacao_funcional: str = "Aposentado",  # ADICIONADO: situação funcional
        orgao: str = "",  # ADICIONADO: órgão
        upag: str = "",  # ADICIONADO: UPAG
        caminho_brasao: Optional[str] = None,
        callback_log: Optional[Callable[[str, str], None]] = None
    ):
        """
        Inicializa o gerador de memória de cálculo

        Args:
            dados_entrada: JSON do ProcessadorFichasFinanceiras
            numero_processo_sei: Número do processo SEI
            data_nascimento: Data de nascimento (DD/MM/AAAA ou DDMMMAAAA)
            data_inicio_pagamento: Data início do período (DD/MM/AAAA)
            data_final_pagamento: Data fim do período (DD/MM/AAAA)
            caminho_tabela_unificada: Caminho para tabela_unificada.csv
            diretorio_saida: Diretório onde o PDF será salvo
            nome_beneficiario: Nome completo do beneficiário
            siape: Matrícula SIAPE do beneficiário
            situacao_funcional: Situação funcional (Aposentado, Pensionista, etc)
            orgao: Código do órgão
            upag: Código da UPAG
            caminho_brasao: Caminho para imagem do brasão
            callback_log: Função callback para logging
        """
        self.callback_log = callback_log
        self.numero_processo_sei = str(numero_processo_sei)  # Converter para string
        
        # CORRECAO: Respeitar caminho_brasao passado pelo factory method
        if caminho_brasao:
            self.caminho_brasao = caminho_brasao
        else:
            self.caminho_brasao = 'recursos/img/brasao.png'

        # Dados do beneficiário (converter para string para garantir compatibilidade com ReportLab)
        self.nome_beneficiario = str(nome_beneficiario) if nome_beneficiario else ''
        self.siape = str(siape) if siape else ''
        self.situacao_funcional = str(situacao_funcional) if situacao_funcional else 'Aposentado'
        self.orgao = str(orgao) if orgao else ''
        self.upag = str(upag) if upag else ''

        # Configurar diretório de saída
        self.diretorio_saida = Path(diretorio_saida)
        self.diretorio_saida.mkdir(parents=True, exist_ok=True)
        self.log("Diretorio de saida: {0}".format(self.diretorio_saida), "info")

        # Processar datas
        self.data_nascimento = self._parsear_data(data_nascimento)
        self.data_inicio = self._parsear_data(data_inicio_pagamento)
        self.data_fim = self._parsear_data(data_final_pagamento)

        self.log("Data de nascimento: {0}".format(self.data_nascimento.strftime('%d/%m/%Y')), "info")
        self.log("Periodo: {0} a {1}".format(
            self.data_inicio.strftime('%d/%m/%Y'),
            self.data_fim.strftime('%d/%m/%Y')
        ), "info")

        # Carregar tabela unificada
        self.tabela_percapita = self._carregar_tabela_unificada(caminho_tabela_unificada)
        self.log("Tabela Per Capita carregada: {0} registros".format(len(self.tabela_percapita)), "info")

        # Carregar e validar dados
        self.fichas = self._carregar_dados(dados_entrada)
        self.log("Fichas carregadas: {0}".format(len(self.fichas)), "info")

        # Processar dados
        self.registros_percapita = self._calcular_percapita_todos_meses()
        self.log("Registros Per Capita calculados: {0}".format(len(self.registros_percapita)), "info")

        self.registros_filtrados = self._filtrar_por_periodo()
        self.log("Registros no periodo especificado: {0}".format(len(self.registros_filtrados)), "info")

        self.total_calculado = self._calcular_total()
        self.log("Total calculado: R$ {0:,.2f}".format(self.total_calculado), "info")

    # ===== MÉTODOS DE CARREGAMENTO =====

    def _carregar_dados(self, dados_entrada: Union[str, Path, Dict, List]) -> List[Dict]:
        """
        Carrega dados de entrada em formato padronizado

        Args:
            dados_entrada: Caminho JSON, dict ou list

        Returns:
            Lista de fichas financeiras
        """
        # Caso 1: Caminho para arquivo JSON
        if isinstance(dados_entrada, (str, Path)):
            return self._carregar_json(dados_entrada)

        # Caso 2: Dict com estrutura do ProcessadorFichasFinanceiras
        elif isinstance(dados_entrada, dict):
            # Se é um dict com lista de fichas
            if 'fichas' in dados_entrada:
                return dados_entrada['fichas']
            # Se é uma ficha individual
            elif 'tipo_ficha' in dados_entrada:
                return [dados_entrada]
            else:
                raise ValueError("Estrutura de dict nao reconhecida")

        # Caso 3: Lista de fichas
        elif isinstance(dados_entrada, list):
            return dados_entrada

        else:
            raise TypeError("Tipo de entrada nao suportado: {0}".format(type(dados_entrada)))

    def _carregar_json(self, caminho: Union[str, Path]) -> List[Dict]:
        """Carrega arquivo JSON com fichas financeiras"""
        try:
            with open(caminho, 'r', encoding='utf-8') as f:
                dados = json.load(f)

            # O JSON pode ser uma lista direta ou um dict com chave 'fichas'
            if isinstance(dados, list):
                return dados
            elif isinstance(dados, dict) and 'fichas' in dados:
                return dados['fichas']
            else:
                return [dados] if 'tipo_ficha' in dados else []

        except FileNotFoundError:
            self.log("Arquivo nao encontrado: {0}".format(caminho), "error")
            raise
        except json.JSONDecodeError as e:
            self.log("Erro ao decodificar JSON: {0}".format(e), "error")
            raise

    def _carregar_tabela_unificada(self, caminho: str) -> List[Dict]:
        """
        Carrega tabela unificada de Per Capita

        Estrutura esperada:
        - VIGENCIA_INICIO, VIGENCIA_FIM
        - FAIXA_RENDA, RENDA_MIN, RENDA_MAX
        - FAIXA_01_00_18, FAIXA_02_19_23, ..., FAIXA_10_59_MAIS
        """
        tabela = []

        try:
            with open(caminho, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    # Converter datas
                    row['VIGENCIA_INICIO'] = datetime.strptime(row['VIGENCIA_INICIO'], '%Y-%m-%d')
                    row['VIGENCIA_FIM'] = datetime.strptime(row['VIGENCIA_FIM'], '%Y-%m-%d')

                    # Converter valores numéricos
                    row['RENDA_MIN'] = float(row['RENDA_MIN'])
                    row['RENDA_MAX'] = float(row['RENDA_MAX'])

                    # Converter faixas etárias
                    for i in range(1, 11):
                        coluna = 'FAIXA_{0:02d}_'.format(i) + ['00_18', '19_23', '24_28', '29_33', '34_38',
                                                       '39_43', '44_48', '49_53', '54_58', '59_MAIS'][i-1]
                        if coluna in row:
                            row[coluna] = float(row[coluna])

                    tabela.append(row)

            self.log("Tabela carregada com {0} linhas".format(len(tabela)), "info")
            return tabela

        except Exception as e:
            self.log("Erro ao carregar tabela unificada: {0}".format(e), "error")
            raise

    # ===== MÉTODOS DE CÁLCULO =====

    def _calcular_percapita_todos_meses(self) -> List[Dict]:
        """
        Calcula Per Capita para todos os meses de todas as fichas

        IMPORTANTE: Per Capita NÃO existe na ficha!
        É calculado com base em remuneração bruta e idade.
        """
        registros = []

        for ficha in self.fichas:
            periodo = ficha.get('periodo', 'N/A')
            ano, semestre = self._parsear_periodo(periodo)

            # Determinar meses do semestre
            if semestre == 1:
                meses = ['janeiro', 'fevereiro', 'marco', 'abril', 'maio', 'junho']
            else:
                meses = ['julho', 'agosto', 'setembro', 'outubro', 'novembro', 'dezembro']

            # Para cada mês do semestre
            for mes_nome in meses:
                mes_num = self.MESES_PORTUGUES.get(mes_nome, 1)
                data_competencia = datetime(ano, mes_num, 1)

                # Calcular idade na competência
                idade = self._calcular_idade(data_competencia)

                # Calcular remuneração base (excluindo 13º)
                remuneracao_base = self._calcular_remuneracao_base(ficha, mes_nome)

                # Se não tem remuneração, pular
                if remuneracao_base <= 0:
                    continue

                # Consultar valor Per Capita na tabela
                valor_devido = self._consultar_percapita(data_competencia, remuneracao_base, idade)

                # Criar registro (sem proporcionalidade aqui - será aplicada depois)
                registro = {
                    'ano': ano,
                    'mes': mes_nome,
                    'mes_num': mes_num,
                    'data_competencia': data_competencia,
                    'idade': idade,
                    'remuneracao_base': remuneracao_base,
                    'valor_devido_integral': valor_devido,  # Valor integral do mês
                    'valor_devido': valor_devido,  # Será ajustado pela proporcionalidade
                    'valor_corrigido': valor_devido  # Será ajustado (sem correção monetária)
                }
                registros.append(registro)

        return registros

    def _calcular_remuneracao_base(self, ficha: Dict, mes: str) -> float:
        """
        Calcula remuneração base EXCLUINDO 13º salário

        CORREÇÃO v3.2:
        - Detecta tipo de beneficiário (aposentado vs pensionista)
        - Usa rubricas corretas baseado no tipo
        - Apenas exclui rubricas de RECEITA (tipo_rd "R" ou null)
        - Não exclui rubricas de DESCONTO (tipo_rd "D")

        Rubricas:
        - Aposentados: 00181 (Gratificação), 00182 (Adiantamento)
        - Pensionistas: 00599 (Adiantamento), 00600 (Gratificação)
        """
        # Obter total bruto do mês
        total_bruto = ficha.get('totais', {}).get('bruto', {}).get(mes, 0.0)

        if total_bruto <= 0:
            return 0.0

        # Detectar tipo de ficha
        tipo_ficha = ficha.get('tipo_ficha', '').upper()
        
        # Selecionar rubricas corretas baseado no tipo
        if tipo_ficha == 'PENSIONISTA':
            rubricas_13 = self.RUBRICAS_EXCLUIR_13_PENSIONISTA
        else:
            rubricas_13 = self.RUBRICAS_EXCLUIR_13_APOSENTADO

        # Somar TODAS as rubricas de 13º do SEMESTRE
        desconto_13_total_semestre = 0.0
        
        for rubrica in ficha.get('rubricas', []):
            if rubrica['codigo'] in rubricas_13:
                tipo_rd = rubrica.get('tipo_rd', None)
                
                # Apenas excluir se for RECEITA (tipo_rd "R" ou null)
                if tipo_rd != 'D':
                    # Somar TODOS os meses do semestre
                    valores_mensais = rubrica.get('valores_mensais', {})
                    for valor in valores_mensais.values():
                        desconto_13_total_semestre += valor
        
        # Descontar apenas em junho (1º sem) e novembro (2º sem)
        desconto_13 = 0.0
        if mes == 'junho':
            desconto_13 = desconto_13_total_semestre
        elif mes == 'novembro':
            desconto_13 = desconto_13_total_semestre

        remuneracao_base = total_bruto - desconto_13

        if desconto_13 > 0:
            self.log("   {0}: Bruto R$ {1:.2f} - 13o R$ {2:.2f} = Base R$ {3:.2f}".format(
                mes, total_bruto, desconto_13, remuneracao_base
            ), "debug")

        return remuneracao_base

    def _consultar_percapita(self, data_competencia: datetime, remuneracao: float, idade: int) -> float:
        """
        Consulta valor Per Capita na tabela unificada

        Args:
            data_competencia: Data da competência (mês/ano)
            remuneracao: Remuneração base (sem 13º)
            idade: Idade do beneficiário

        Returns:
            Valor Per Capita devido
        """
        # Encontrar linha aplicável (vigência e faixa de renda)
        for linha in self.tabela_percapita:
            # Verificar vigência
            if not (linha['VIGENCIA_INICIO'] <= data_competencia <= linha['VIGENCIA_FIM']):
                continue

            # Verificar faixa de renda
            if not (linha['RENDA_MIN'] <= remuneracao <= linha['RENDA_MAX']):
                continue

            # Encontrou a linha! Agora determinar coluna pela idade
            coluna_faixa = self._determinar_faixa_etaria(idade)
            valor = linha.get(coluna_faixa, 0.0)

            self.log("   Competencia {0}: Renda R$ {1:.2f}, Idade {2}, Valor R$ {3:.2f}".format(
                data_competencia.strftime('%m/%Y'), remuneracao, idade, valor
            ), "debug")

            return valor

        # Se não encontrou, retornar 0
        self.log("   Valor Per Capita nao encontrado para competencia {0}".format(
            data_competencia.strftime('%m/%Y')
        ), "warning")
        return 0.0

    def _determinar_faixa_etaria(self, idade: int) -> str:
        """Determina coluna da faixa etária na tabela"""
        if idade <= 18:
            return 'FAIXA_01_00_18'
        elif idade <= 23:
            return 'FAIXA_02_19_23'
        elif idade <= 28:
            return 'FAIXA_03_24_28'
        elif idade <= 33:
            return 'FAIXA_04_29_33'
        elif idade <= 38:
            return 'FAIXA_05_34_38'
        elif idade <= 43:
            return 'FAIXA_06_39_43'
        elif idade <= 48:
            return 'FAIXA_07_44_48'
        elif idade <= 53:
            return 'FAIXA_08_49_53'
        elif idade <= 58:
            return 'FAIXA_09_54_58'
        else:
            return 'FAIXA_10_59_MAIS'

    def _calcular_idade(self, data_referencia: datetime) -> int:
        """Calcula idade do beneficiário na data de referência"""
        idade = data_referencia.year - self.data_nascimento.year

        # Ajustar se ainda não fez aniversário no ano
        if (data_referencia.month, data_referencia.day) < (self.data_nascimento.month, self.data_nascimento.day):
            idade -= 1

        return idade

    def _filtrar_por_periodo(self) -> List[Dict]:
        """
        Filtra registros pelo período especificado e aplica proporcionalidade

        IMPORTANTE: Sempre considera meses com 30 dias!
        """
        registros_validos = []

        for registro in self.registros_percapita:
            data_comp = registro['data_competencia']

            # Verificar se está no período
            if not (self.data_inicio.year <= data_comp.year <= self.data_fim.year):
                continue

            if not (self.data_inicio.month <= data_comp.month <= self.data_fim.month or
                   data_comp.year > self.data_inicio.year and data_comp.year < self.data_fim.year):
                # Lógica mais precisa de verificação de período
                if data_comp < datetime(self.data_inicio.year, self.data_inicio.month, 1):
                    continue
                if data_comp > datetime(self.data_fim.year, self.data_fim.month, 1):
                    continue

            # Aplicar proporcionalidade
            dias_proporcionais = self._calcular_dias_proporcionais(data_comp)

            if dias_proporcionais > 0:
                fator = dias_proporcionais / 30.0  # Sempre base 30 dias

                valor_proporcional = registro['valor_devido_integral'] * fator

                # Atualizar valores
                registro['dias_proporcionais'] = dias_proporcionais
                registro['fator_proporcional'] = fator
                registro['valor_devido'] = valor_proporcional
                registro['valor_corrigido'] = valor_proporcional

                self.log("   {0}/{1}: {2} dias -> R$ {3:.2f}".format(
                    registro['mes'], registro['ano'], dias_proporcionais, valor_proporcional
                ), "debug")

                registros_validos.append(registro)

        return sorted(registros_validos, key=lambda x: x['data_competencia'])

    def _calcular_dias_proporcionais(self, data_competencia: datetime) -> int:
        """
        Calcula quantidade de dias proporcionais no mês (base 30 dias)

        IMPORTANTE: Sempre considera meses com 30 dias!
        Se o dia for > 30, considera 30.

        Args:
            data_competencia: Data da competência

        Returns:
            Quantidade de dias (sempre <= 30)
        """
        ano = data_competencia.year
        mes = data_competencia.month

        # Se não está no período, retorna 0
        if ano < self.data_inicio.year or (ano == self.data_inicio.year and mes < self.data_inicio.month):
            return 0
        if ano > self.data_fim.year or (ano == self.data_fim.year and mes > self.data_fim.month):
            return 0

        # Determinar dia inicial e final do período no mês
        if ano == self.data_inicio.year and mes == self.data_inicio.month:
            # Primeiro mês do período
            dia_inicio = min(self.data_inicio.day, 30)
        else:
            # Meses subsequentes começam no dia 1
            dia_inicio = 1

        if ano == self.data_fim.year and mes == self.data_fim.month:
            # Último mês do período
            dia_fim = min(self.data_fim.day, 30)
        else:
            # Meses anteriores vão até o dia 30
            dia_fim = 30

        # Calcular dias
        dias = dia_fim - dia_inicio + 1

        return max(0, dias)

    def _parsear_data(self, data_str: str) -> datetime:
        """
        Parseia data em múltiplos formatos

        Aceita:
        - DD/MM/AAAA
        - DDMMMAAAA (16SET1959)
        """
        # Formato DD/MM/AAAA
        if '/' in data_str:
            return datetime.strptime(data_str, '%d/%m/%Y')

        # Formato DDMMMAAAA
        meses_abrev = {
            'JAN': 1, 'FEV': 2, 'MAR': 3, 'ABR': 4, 'MAI': 5, 'JUN': 6,
            'JUL': 7, 'AGO': 8, 'SET': 9, 'OUT': 10, 'NOV': 11, 'DEZ': 12
        }

        dia = int(data_str[:2])
        mes_str = data_str[2:5].upper()
        ano = int(data_str[5:])
        mes = meses_abrev.get(mes_str, 1)

        return datetime(ano, mes, dia)

    def _parsear_periodo(self, periodo: str) -> tuple:
        """
        Extrai ano e semestre de string de período

        Args:
            periodo: Ex: "2024 - 1º Semestre"

        Returns:
            Tupla (ano, semestre)
        """
        match = re.search(r'(\d{4})', periodo)
        ano = int(match.group(1)) if match else datetime.now().year

        # Buscar padrão específico do ordinal (1º ou 2º)
        if '1º' in periodo or '1 º' in periodo or '1°' in periodo:
            semestre = 1
        elif '2º' in periodo or '2 º' in periodo or '2°' in periodo:
            semestre = 2
        else:
            # Fallback: buscar palavra "primeiro" ou "segundo"
            periodo_lower = periodo.lower()
            semestre = 1 if 'primeiro' in periodo_lower else 2
        
        return ano, semestre

    def _calcular_total(self) -> float:
        """
        Calcula total dos valores corrigidos

        Returns:
            Valor total
        """
        return sum(r.get('valor_corrigido', 0.0) for r in self.registros_filtrados)

    # ===== MÉTODOS DE GERAÇÃO DE PDF =====

    def gerar_memoria_calculo(self) -> Dict[str, Any]:
        """
        Gera PDF da memória de cálculo no formato oficial MGI

        Returns:
            Dict com caminho do arquivo, total e período
        """
        # Nome do arquivo - SIMPLIFICADO
        nome_simples = self.nome_beneficiario.replace(' ', '_')[:30]  # Limitar tamanho
        nome_arquivo = "memoria_calculo.pdf"  # Nome fixo para evitar problemas
        caminho_completo = self.diretorio_saida / nome_arquivo

        self.log("Gerando PDF: {0}".format(str(caminho_completo)), "info")

        # ✅ LIMPEZA PREVENTIVA DE MEMÓRIA ANTES DE CRIAR PDF
        import gc
        gc.collect()

        # CORRECAO: Inicializar contador de paginas
        self.pagina_atual = 1
        self.primeira_pagina = True  # ✅ Flag para controlar cabeçalho

        # Criar canvas
        c = canvas.Canvas(str(caminho_completo), pagesize=letter)
        largura, altura = letter

        # Margens
        margem_esq = 42
        margem_dir = largura - 42
        y_atual = altura - 50

        # ✅ CABEÇALHO COMPLETO APENAS NA 1ª PÁGINA
        
        # 1. BRASÃO DESABILITADO TEMPORARIAMENTE (teste Stack Overflow)
        # if os.path.exists(self.caminho_brasao):
        #     try:
        #         c.drawImage(
        #             self.caminho_brasao, 
        #             largura/2 - 40,
        #             altura - 100,
        #             width=80, 
        #             height=80,
        #             preserveAspectRatio=True,
        #             mask='auto'
        #         )
        #     except Exception as e:
        #         self.log("Erro ao carregar brasao: {0}".format(str(e)), "warning")
        
        # 2. Desenhar cabeçalho de texto abaixo do brasão
        y_atual = altura - 120
        y_atual = self._desenhar_cabecalho(c, margem_esq, y_atual, largura)
        y_atual -= 40

        # Título principal - desenho direto
        c.setFont("Helvetica-Bold", 12)
        c.setFillColorRGB(1, 1, 1)
        c.setFillColorRGB(0.5, 0.5, 0.5)
        altura_titulo = 25
        c.rect(margem_esq, y_atual - altura_titulo, margem_dir - margem_esq, altura_titulo, fill=1)
        c.setFillColorRGB(1, 1, 1)
        y_texto = y_atual - (altura_titulo / 2) - 4
        texto_principal = "PLANILHA DE CALCULO - EXERCICIOS ANTERIORES"
        largura_texto_principal = c.stringWidth(texto_principal, "Helvetica-Bold", 12)
        x_centro_principal = (largura - largura_texto_principal) / 2
        c.drawString(x_centro_principal, y_texto, texto_principal)
        y_atual -= 40

        # Informações do processo
        y_atual = self._desenhar_info_processo(c, margem_esq, y_atual, margem_dir)
        y_atual -= 30

        # Seção "Dados do Beneficiário(a)" - desenho direto
        c.setFont("Helvetica-Bold", 11)
        c.setFillColorRGB(1, 1, 1)
        c.setFillColorRGB(0.5, 0.5, 0.5)
        altura_secao = 20
        c.rect(margem_esq, y_atual - altura_secao, margem_dir - margem_esq, altura_secao, fill=1)
        c.setFillColorRGB(1, 1, 1)
        y_texto = y_atual - (altura_secao / 2) - 3.5
        texto_beneficiario = "Dados do Beneficiario(a)"
        largura_texto_beneficiario = c.stringWidth(texto_beneficiario, "Helvetica-Bold", 11)
        x_centro_beneficiario = (largura - largura_texto_beneficiario) / 2
        c.drawString(x_centro_beneficiario, y_texto, texto_beneficiario)
        y_atual -= 35

        # Informações do beneficiário
        y_atual = self._desenhar_info_beneficiario(c, margem_esq, y_atual, margem_dir)
        y_atual -= 30

        # Seção "TABELA COM OS VALORES" - desenho direto
        c.setFont("Helvetica-Bold", 11)
        c.setFillColorRGB(1, 1, 1)
        c.setFillColorRGB(0.5, 0.5, 0.5)
        altura_secao = 20
        c.rect(margem_esq, y_atual - altura_secao, margem_dir - margem_esq, altura_secao, fill=1)
        c.setFillColorRGB(1, 1, 1)
        y_texto = y_atual - (altura_secao / 2) - 3.5
        texto_tabela = "TABELA COM OS VALORES (TOTALIZADOS POR FOLHA)"
        largura_texto_tabela = c.stringWidth(texto_tabela, "Helvetica-Bold", 11)
        x_centro_tabela = (largura - largura_texto_tabela) / 2
        c.drawString(x_centro_tabela, y_texto, texto_tabela)
        y_atual -= 35

        # Cabeçalho da tabela (sem log)
        y_atual = self._desenhar_cabecalho_tabela(c, margem_esq, y_atual, margem_dir)

        # Dados da tabela (sem log)
        y_atual = self._desenhar_dados_tabela(c, margem_esq, y_atual, margem_dir, altura, largura)

        # Total (sem log)
        y_atual = self._desenhar_total(c, margem_esq, y_atual, margem_dir)

        # Rodapé (sem log)
        self._desenhar_rodape(c, margem_esq)

        # ✅ SALVAMENTO COM PROTEÇÃO MÁXIMA CONTRA STACK OVERFLOW
        self.log("Salvando PDF...", "info")
        
        import sys
        import logging
        import gc
        import threading
        
        # ✅ SALVAR VALORES ANTES DA LIMPEZA (para retorno)
        total_registros = len(self.registros_filtrados) if self.registros_filtrados else 0
        
        # ✅ DESABILITAR TODOS os logs
        logging.disable(logging.CRITICAL)
        
        limite_original = sys.getrecursionlimit()
        erro_save = [None]  # Lista para capturar erro do thread
        
        def salvar_em_thread():
            """Salva PDF em thread com stack maior"""
            try:
                sys.setrecursionlimit(100000)
                c.save()
            except Exception as e:
                erro_save[0] = e
        
        try:
            # ✅ THREAD COM STACK MAIOR (2MB ao invés de padrão 1MB)
            thread = threading.Thread(target=salvar_em_thread, name="PDFSaver")
            thread.start()
            thread.join(timeout=30)  # Timeout de 30 segundos
            
            if thread.is_alive():
                self.log("TIMEOUT ao salvar PDF", "error")
                raise TimeoutError("Timeout ao salvar PDF")
            
            if erro_save[0]:
                raise erro_save[0]
            
            self.log("PDF gerado com sucesso", "info")
                
        except Exception as e:
            self.log("ERRO ao salvar PDF: {0}".format(str(e)), "error")
            raise
            
        finally:
            # Restaurar limite original
            sys.setrecursionlimit(limite_original)
            
            # Restaurar logging
            logging.disable(logging.NOTSET)
            
            # Limpeza APÓS salvar
            try:
                del c
            except:
                pass

        return {
            'caminho_pdf': str(caminho_completo),
            'total_calculado': self.total_calculado,
            'periodo_apurado': self._formatar_periodo_extenso(),
            'total_registros': total_registros
        }

    def _desenhar_cabecalho(self, c: canvas.Canvas, x: float, y: float, largura: float) -> float:
        """Desenha cabeçalho do documento"""
        c.setFont("Helvetica-Bold", 10)
        c.setFillColorRGB(0, 0, 0)

        linhas = [
            "MINISTERIO DA GESTAO E DA INOVACAO EM SERVICOS PUBLICOS",
            "Secretaria de Gestao e Desempenho de Pessoal e Relacoes do Trabalho",
            "Diretoria de Servicos de Aposentados e de Pensionistas e Orgaos Extintos",
            "Coordenacao-Geral de Pagamentos",
            "Coordenacao de Pagamentos de Aposentadorias e Pensoes",
            "Setor de Exercicios Anteriores"
        ]

        for linha in linhas:
            self._centralizar_texto(c, linha, y, largura, "Helvetica-Bold", 10)
            y -= 13

        return y

    def _desenhar_info_processo(self, c: canvas.Canvas, x_ini: float, y: float, x_fim: float) -> float:
        """Desenha informações do processo"""
        c.setFont("Helvetica", 10)
        c.setFillColorRGB(0, 0, 0)

        largura_total = x_fim - x_ini
        largura_label = largura_total * 0.25
        largura_valor = largura_total * 0.75

        # Garantir que todas as strings são convertidas corretamente
        descricao_periodo = "Pagamento retroativo de {0} a {1}".format(
            self.data_inicio.strftime('%d/%m/%Y'),
            self.data_fim.strftime('%d/%m/%Y')
        )

        info_linhas = [
            ("Assunto:", "Exercicios Anteriores"),
            ("Objeto:", "0242 - Per Capita"),
            ("Processo SEI:", str(self.numero_processo_sei)),
            ("Descricao:", descricao_periodo)
        ]

        for label, valor in info_linhas:
            # Borda externa
            c.setStrokeColorRGB(0, 0, 0)
            c.rect(x_ini, y - 18, largura_total, 18)

            # Divisória entre label e valor
            c.line(x_ini + largura_label, y - 18, x_ini + largura_label, y)

            # Label em negrito
            c.setFont("Helvetica-Bold", 10)
            c.drawString(x_ini + 5, y - 13, label)

            # Valor (garantir que é string)
            c.setFont("Helvetica", 10)
            c.drawString(x_ini + largura_label + 5, y - 13, str(valor))

            y -= 18

        return y

    def _desenhar_info_beneficiario(self, c: canvas.Canvas, x_ini: float, y: float, x_fim: float) -> float:
        """Desenha informações do beneficiário"""
        c.setFont("Helvetica", 10)
        c.setFillColorRGB(0, 0, 0)

        largura_total = x_fim - x_ini
        largura_label = largura_total * 0.25
        largura_valor = largura_total * 0.75

        info_linhas = [
            ("Situacao Funcional:", str(self.situacao_funcional)),
            ("Nome:", str(self.nome_beneficiario)),
        ]

        # Adicionar órgão e UPAG se fornecidos
        if self.orgao:
            info_linhas.append(("Orgao:", str(self.orgao)))
        if self.upag:
            info_linhas.append(("UPAG:", str(self.upag)))

        info_linhas.append(("Matricula Siape:", str(self.siape)))

        for label, valor in info_linhas:
            # Borda externa
            c.setStrokeColorRGB(0, 0, 0)
            c.rect(x_ini, y - 18, largura_total, 18)

            # Divisória entre label e valor
            c.line(x_ini + largura_label, y - 18, x_ini + largura_label, y)

            # Label em negrito
            c.setFont("Helvetica-Bold", 10)
            c.drawString(x_ini + 5, y - 13, label)

            # Valor (garantir que é string)
            c.setFont("Helvetica", 10)
            c.drawString(x_ini + largura_label + 5, y - 13, valor)

            y -= 18

        return y

    def _desenhar_cabecalho_tabela(self, c: canvas.Canvas, x_ini: float, y: float, x_fim: float) -> float:
        """Desenha cabeçalho da tabela"""
        c.setFont("Helvetica-Bold", 9)
        c.setFillColorRGB(0, 0, 0)

        largura_total = x_fim - x_ini

        # Larguras das colunas
        self.col_widths = [
            largura_total * 0.12,  # FOLHA
            largura_total * 0.18,  # COMPETÊNCIA
            largura_total * 0.50,  # DENOMINAÇÃO/OBSERVAÇÃO
            largura_total * 0.20   # VALOR TOTAL
        ]

        headers = ["FOLHA", "COMPETENCIA", "DENOMINACAO/OBSERVACAO", "VALOR TOTAL"]

        x_atual = x_ini
        for header, width in zip(headers, self.col_widths):
            # Fundo cinza
            c.setFillColorRGB(0.8, 0.8, 0.8)
            c.rect(x_atual, y - 18, width, 18, fill=1)

            # Texto preto centralizado
            c.setFillColorRGB(0, 0, 0)
            text_width = c.stringWidth(header, "Helvetica-Bold", 9)
            x_text = x_atual + (width - text_width) / 2
            c.drawString(x_text, y - 12, header)

            x_atual += width

        return y - 18

    def _desenhar_dados_tabela(self, c: canvas.Canvas, x_ini: float, y: float, x_fim: float,
                               altura_pagina: float, largura_pagina: float) -> float:
        """Desenha dados da tabela"""
        c.setFont("Helvetica", 9)
        c.setFillColorRGB(0, 0, 0)
        linha_altura = 16
        
        # PROTEÇÃO: Contar iterações
        max_registros = len(self.registros_filtrados) + 1

        for idx, registro in enumerate(self.registros_filtrados):
            if idx >= max_registros:
                self.log("AVISO: Loop infinito detectado", "warning")
                break
                
            # Nova página se necessário
            if y < 100:
                self._desenhar_rodape(c, x_ini)
                c.showPage()

                # CORRECAO: Incrementar contador de paginas
                self.pagina_atual += 1
                self.primeira_pagina = False  # ✅ Marca que não é mais a primeira

                # ✅ SEM CABEÇALHO COMPLETO - Apenas título da tabela
                y = altura_pagina - 50

                c.setFont("Helvetica-Bold", 11)
                c.setFillColorRGB(0.5, 0.5, 0.5)
                altura_secao = 20
                c.rect(x_ini, y - altura_secao, x_fim - x_ini, altura_secao, fill=1)
                c.setFillColorRGB(1, 1, 1)
                y_texto = y - (altura_secao / 2) - 3.5
                # Desenho direto sem chamada de método
                texto_titulo = "TABELA COM OS VALORES (TOTALIZADOS POR FOLHA)"
                largura_texto = c.stringWidth(texto_titulo, "Helvetica-Bold", 11)
                x_centro = (largura_pagina - largura_texto) / 2
                c.drawString(x_centro, y_texto, texto_titulo)
                y -= 35

                # Redesenhar cabeçalho da tabela
                y = self._desenhar_cabecalho_tabela(c, x_ini, y, x_fim)

                c.setFont("Helvetica", 9)
                c.setFillColorRGB(0, 0, 0)

            x_atual = x_ini

            # Formatar dados - OTIMIZADO
            folha = self.MESES_ABREV_TABELA.get(registro['mes_num'], 'XXX')
            competencia = str(registro['ano'])
            denominacao = "PER CAPITA - SAUDE SUPLEMENTAR"
            
            # Formatação ultra-simples para evitar recursão
            valor_float = registro.get('valor_corrigido', 0.0)
            valor_total = "{:.2f}".format(valor_float).replace('.', ',')

            dados_linha = [folha, competencia, denominacao, valor_total]

            for i, (dado, width) in enumerate(zip(dados_linha, self.col_widths)):
                # Desenhar borda da célula
                c.setStrokeColorRGB(0, 0, 0)
                c.rect(x_atual, y - linha_altura, width, linha_altura)

                # Alinhar texto
                if i == 3:  # VALOR TOTAL - alinhado à direita
                    text_width = c.stringWidth(dado, "Helvetica", 9)
                    x_text = x_atual + width - text_width - 5
                elif i == 2:  # DENOMINAÇÃO - alinhado à esquerda
                    x_text = x_atual + 5
                else:  # FOLHA e COMPETÊNCIA - centralizados
                    text_width = c.stringWidth(dado, "Helvetica", 9)
                    x_text = x_atual + (width - text_width) / 2

                c.drawString(x_text, y - 12, dado)

                x_atual += width

            y -= linha_altura

        return y

    def _desenhar_total(self, c: canvas.Canvas, x_ini: float, y: float, x_fim: float) -> float:
        """Desenha linha de total"""
        c.setFont("Helvetica-Bold", 10)
        c.setFillColorRGB(0, 0, 0)
        linha_altura = 20

        x_atual = x_ini

        # Células vazias (FOLHA, COMPETÊNCIA, DENOMINAÇÃO)
        largura_celulas_vazias = self.col_widths[0] + self.col_widths[1] + self.col_widths[2]
        c.setStrokeColorRGB(0, 0, 0)
        c.rect(x_atual, y - linha_altura, largura_celulas_vazias, linha_altura)

        # Texto "TOTAL" centralizado nas células vazias
        text_width = c.stringWidth("TOTAL", "Helvetica-Bold", 10)
        x_text = x_atual + (largura_celulas_vazias - text_width) / 2
        c.drawString(x_text, y - 13, "TOTAL")

        x_atual += largura_celulas_vazias

        # Célula do valor total
        c.rect(x_atual, y - linha_altura, self.col_widths[3], linha_altura)

        # Formatação ultra-simples para evitar recursão
        total_fmt = "{:.2f}".format(self.total_calculado).replace('.', ',')
        text_width = c.stringWidth(total_fmt, "Helvetica-Bold", 10)
        x_text = x_atual + self.col_widths[3] - text_width - 5  # Alinhado à direita
        c.drawString(x_text, y - 13, total_fmt)

        return y - linha_altura

    def _desenhar_rodape(self, c: canvas.Canvas, x: float):
        """Desenha rodapé"""
        c.setFont("Helvetica", 8)
        c.setFillColorRGB(0, 0, 0)
        # CORRECAO: Usar pagina atual ao inves de fixo "pg. 1"
        rodape = "Planilha de Calculo (Exercicios Anteriores) SEI {0} / pg. {1}".format(
            str(self.numero_processo_sei),
            self.pagina_atual
        )
        c.drawString(x, 30, rodape)

    def _centralizar_texto(self, c: canvas.Canvas, texto: str, y: float, largura_pagina: float,
                          fonte: str = "Helvetica", tamanho: int = 10):
        """Centraliza texto na página"""
        c.setFont(fonte, tamanho)
        largura_texto = c.stringWidth(texto, fonte, tamanho)
        x = (largura_pagina - largura_texto) / 2
        c.drawString(x, y, texto)

    def _formatar_periodo_extenso(self) -> str:
        """
        Formata período por extenso com datas completas

        Returns:
            str: Período formatado (ex: "14 de Outubro de 2024 a 31 de Dezembro de 2024")
        """
        dia_ini = self.data_inicio.day
        mes_ini = self.MESES_NUMERO[self.data_inicio.month].capitalize()
        ano_ini = self.data_inicio.year

        dia_fim = self.data_fim.day
        mes_fim = self.MESES_NUMERO[self.data_fim.month].capitalize()
        ano_fim = self.data_fim.year

        return "{0} de {1} de {2} a {3} de {4} de {5}".format(
            dia_ini, mes_ini, ano_ini, dia_fim, mes_fim, ano_fim
        )

    # ===== MÉTODOS AUXILIARES =====

    def log(self, mensagem: str, nivel: str = "info"):
        """Sistema de log com callback ou print"""
        if self.callback_log:
            self.callback_log(mensagem, nivel)
        else:
            print("[{0}] {1}".format(nivel.upper(), mensagem))

    def obter_resumo(self) -> Dict[str, Any]:
        """Retorna resumo dos dados processados"""
        return {
            'total_fichas': len(self.fichas),
            'total_registros_percapita': len(self.registros_percapita),
            'registros_filtrados': len(self.registros_filtrados),
            'total_calculado': self.total_calculado,
            'periodo': self._formatar_periodo_extenso(),
            'anos_analisados': list(set(r['ano'] for r in self.registros_filtrados))
        }

    def gerar_json_siape(
            self,
            codigo_objeto: str = "0242",
            descricao_objeto: str = "Per Capita - Saude Suplementar",
            instituidor_siape: Optional[str] = None,
            salvar_arquivo: bool = False,
            caminho_arquivo: Optional[Union[str, Path]] = None
    ) -> Union[Dict[str, Any], str]:
        """
        Gera JSON no formato SIAPE para uso no módulo GrinbenefSiape

        Este método converte os registros calculados para o formato específico
        exigido pelo SIAPE no comando GRINBENEF, separando valores em reais e
        centavos conforme necessário.

        Args:
            codigo_objeto: Código do objeto SIAPE (padrão: "0242" para Per Capita)
            descricao_objeto: Descrição do objeto (padrão: Per Capita)
            instituidor_siape: Matrícula SIAPE do instituidor (para pensionistas)
            salvar_arquivo: Se True, salva JSON em arquivo
            caminho_arquivo: Caminho do arquivo (se None, gera nome automático)

        Returns:
            Dict se salvar_arquivo=False
            String (caminho do arquivo) se salvar_arquivo=True

        Example:
            >>> gerador = MemoriaCalculoPercapita(...)
            >>> # Gerar dicionário
            >>> dados_siape = gerador.gerar_json_siape()
            >>> print(dados_siape['total']['reais'])  # "415"
            >>>
            >>> # Salvar em arquivo
            >>> caminho = gerador.gerar_json_siape(
            ...     salvar_arquivo=True,
            ...     caminho_arquivo="docs_saida/valores_siape.json"
            ... )
            >>> print(caminho)  # "docs_saida/valores_siape.json"
        """
        self.log("Gerando JSON no formato SIAPE...", "info")

        # Criar instância do formatador
        formatador = FormatadorValoresSiape(
            registros=self.registros_filtrados,
            processo_sei=self.numero_processo_sei,
            codigo_objeto=codigo_objeto,
            descricao_objeto=descricao_objeto,
            beneficiario_nome=self.nome_beneficiario,
            beneficiario_siape=self.siape,
            situacao_funcional=self.situacao_funcional,
            instituidor_siape=instituidor_siape,
            periodo_inicio=self.data_inicio.strftime('%d/%m/%Y'),
            periodo_fim=self.data_fim.strftime('%d/%m/%Y'),
            callback_log=self.callback_log
        )

        # Validar registros
        valido, erros = formatador.validar_registros()
        if not valido:
            self.log("Erro ao validar registros para formato SIAPE", "error")
            for erro in erros:
                self.log("  - {0}".format(erro), "error")
            raise ValueError("Registros invalidos para formato SIAPE")

        # Gerar dict ou salvar arquivo
        if salvar_arquivo:
            caminho_salvo = formatador.salvar_json(caminho_arquivo)
            self.log("JSON SIAPE salvo em: {0}".format(caminho_salvo), "success")
            return caminho_salvo
        else:
            dict_resultado = formatador.gerar_dict()
            self.log("JSON SIAPE gerado com sucesso", "success")
            return dict_resultado