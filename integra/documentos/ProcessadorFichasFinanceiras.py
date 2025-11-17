"""
ProcessadorFichasFinanceiras - v1.3
====================================
Processa fichas financeiras SIAPE/eSIAPE em formato PDF, extraindo:
- Metadados (período, emissão, servidor/beneficiário, instituidor, órgão, situação)
- Rubricas detalhadas com valores mensais
- Totais (bruto, descontos, líquido)
- Validação automática de cálculos

Suporta fichas de:
- Aposentados (formato com pipes, situação "02 - APOSENTADO")
- Instituidor de Pensão (formato com pipes, situação "15 - INSTITUIDOR PENSAO")
- Pensionistas (formato sem pipes, beneficiário + instituidor)

Output: Dados estruturados em JSON para uso em documentos SEI

Changelog v1.3:
- ✅ NOVO: _extrair_e_mapear_totais_com_pipes() - Extração com mapeamento por posição de coluna
- ✅ NOVO: _extrair_e_mapear_totais_sem_pipes_v2() - Extração usando padrão de rubricas
- ✅ NOVO: _detectar_meses_com_dados() - Detecta quais meses contêm valores
- ✅ CORREÇÃO CRÍTICA: Totais agora mapeiam corretamente para meses, mesmo com colunas vazias
- ✅ CORREÇÃO CRÍTICA: _converter_valor_monetario() agora extrai valores mesmo com texto extra (rodapés de página)
- ✅ CORREÇÃO: Regex mais flexível para detectar linhas de totais em pensionista (suporta "T O T A L" com espaços)
- ✅ CORREÇÃO: Detecção de linhas com espaços extras removidos
- ✅ Mapeamento por POSIÇÃO de coluna (pipes) ao invés de sequencial
- ✅ Análise de rubricas para determinar padrão de meses em pensionistas
- ✅ Logs de debug detalhados para facilitar troubleshooting
- ✅ Código mais robusto e preciso, lida com anomalias do PDF (rodapés colados)

Changelog v1.2:
- ✅ NOVO: Distinção entre APOSENTADO e INSTITUIDOR (tipo_ficha separado)
- ✅ NOVO: Campo situacao_servidor captura código e descrição completa
- ✅ NOVO: Constante TIPO_INSTITUIDOR
- ✅ Instituidor e Aposentado usam mesma lógica de parsing (formato idêntico)
- ✅ Output JSON inclui situacao_servidor para auditoria

Changelog v1.1:
- ✅ Melhor identificação de Instituidor vs Aposentado
- ✅ Tratamento de rubricas sem tipo R/D (coluna vazia)
- ✅ Segmentação aprimorada de fichas de pensionista (por ano + semestre)
- ✅ Detecção inteligente de semestre pelos meses presentes
- ✅ Mapeamento robusto de valores para períodos
- ✅ Novo método: obter_estatisticas_detalhadas()
- ✅ Logs mais detalhados para debugging

Changelog v1.0:
- ✅ Versão inicial modularizada do projeto INTEGRA
- ✅ Extração universal para aposentados e pensionistas
- ✅ Segmentação automática por período/semestre
- ✅ Validação de cálculos mensais (bruto - descontos = líquido)
- ✅ Export para JSON estruturado
- ✅ Callback de log integrado (compatível com PyQt6)
- ✅ Type hints completos

Autor: Sistema INTEGRA
Data: 2025-01-10
"""

import PyPDF2
import re
from typing import Dict, List, Optional, Any, Callable
from dataclasses import dataclass
import json


# ===== DATACLASSES =====

@dataclass
class RubricaSIAPE:
    """Representa uma rubrica individual do SIAPE"""
    codigo: str
    nome: str
    tipo_rd: Optional[str]  # R (Rendimento), D (Desconto) ou None
    sequencia: str
    valores_mensais: Dict[str, float]


@dataclass
class TotaisSIAPE:
    """Representa os totais de uma ficha SIAPE"""
    bruto: Dict[str, float]
    descontos: Dict[str, float]
    liquido: Dict[str, float]


@dataclass
class FichaSIAPE:
    """Representa uma ficha financeira SIAPE completa"""
    tipo_ficha: str  # "APOSENTADO", "INSTITUIDOR" ou "PENSIONISTA"
    periodo: str
    data_emissao: str
    servidor_beneficiario: Dict[str, str]
    instituidor: Optional[Dict[str, str]]
    responsavel_emissao: Dict[str, str]
    orgao: Dict[str, str]
    rubricas: List[RubricaSIAPE]
    totais: TotaisSIAPE
    situacao_servidor: Optional[str] = None  # Ex: "15 - INSTITUIDOR PENSAO", "02 - APOSENTADO"


# ===== CLASSE PRINCIPAL =====

class ProcessadorFichasFinanceiras:
    """
    Processador universal para fichas financeiras SIAPE/eSIAPE

    Extrai dados estruturados de PDFs de fichas financeiras para uso
    em cálculos e geração de documentos no SEI.
    """

    # ===== CONSTANTES =====
    TIPO_APOSENTADO = "APOSENTADO"
    TIPO_INSTITUIDOR = "INSTITUIDOR"
    TIPO_PENSIONISTA = "PENSIONISTA"

    MESES_1_SEMESTRE = ['janeiro', 'fevereiro', 'marco', 'abril', 'maio', 'junho']
    MESES_2_SEMESTRE = ['julho', 'agosto', 'setembro', 'outubro', 'novembro', 'dezembro']

    PATTERN_CODIGO_RUBRICA = r'^\d{5}$'
    PATTERN_VALOR_MONETARIO = r'^[\d\.,]+$'

    TOLERANCIA_CALCULO = 0.01  # Tolerância para validação de cálculos (R$ 0,01)

    def __init__(self, callback_log: Optional[Callable[[str, str], None]] = None):
        """
        Inicializa o processador de fichas financeiras

        Args:
            callback_log: Função callback para logging (mensagem, nivel)
                         Níveis: "info", "warning", "error", "debug"
        """
        self.callback_log = callback_log
        self.fichas_extraidas: List[FichaSIAPE] = []

    # ===== MÉTODO PÚBLICO PRINCIPAL =====

    def processar_pdf(self, caminho_pdf: str) -> List[Dict[str, Any]]:
        """
        Processa PDF de fichas financeiras SIAPE/eSIAPE

        Args:
            caminho_pdf: Caminho absoluto para o arquivo PDF

        Returns:
            Lista de dicionários com dados estruturados das fichas

        Raises:
            FileNotFoundError: Arquivo PDF não encontrado
            Exception: Erro durante processamento
        """
        try:
            self.log(f"Iniciando processamento: {caminho_pdf}", "info")

            # Extração do texto completo
            texto_completo = self._extrair_texto_pdf(caminho_pdf)
            self.log(f"Texto extraído: {len(texto_completo)} caracteres", "debug")

            # Identificação do tipo de ficha
            tipo_ficha = self._identificar_tipo_ficha(texto_completo)
            self.log(f"Tipo identificado: {tipo_ficha}", "info")

            # Segmentação por período
            fichas_texto = self._segmentar_fichas(texto_completo, tipo_ficha)
            self.log(f"Fichas segmentadas: {len(fichas_texto)}", "info")

            # Processamento individual
            self.fichas_extraidas = []
            for i, texto_ficha in enumerate(fichas_texto):
                self.log(f"Processando ficha {i + 1}/{len(fichas_texto)}", "info")
                dados_ficha = self._processar_ficha_individual(texto_ficha, tipo_ficha)
                if dados_ficha:
                    self.fichas_extraidas.append(dados_ficha)

            self.log(f"✅ Processamento concluído: {len(self.fichas_extraidas)} fichas extraídas", "info")
            return [self._ficha_para_dict(ficha) for ficha in self.fichas_extraidas]

        except FileNotFoundError:
            self.log(f"❌ Arquivo não encontrado: {caminho_pdf}", "error")
            raise
        except Exception as e:
            self.log(f"❌ Erro ao processar PDF: {str(e)}", "error")
            raise

    # ===== MÉTODOS DE EXTRAÇÃO DE TEXTO =====

    def _extrair_texto_pdf(self, caminho_pdf: str) -> str:
        """
        Extrai texto completo do PDF usando pdfplumber (mais robusto)

        v1.4: Fallback para PyPDF2 se pdfplumber não disponível
        """
        texto_completo = ""

        # ✅ TENTATIVA 1: pdfplumber (mais robusto para PDFs grandes)
        try:
            import pdfplumber

            self.log("Usando pdfplumber para extracao", "debug")

            with pdfplumber.open(caminho_pdf) as pdf:
                total_paginas = len(pdf.pages)
                self.log("Total de paginas: {}".format(total_paginas), "debug")

                for i, pagina in enumerate(pdf.pages):
                    try:
                        texto_pagina = pagina.extract_text()

                        if texto_pagina:
                            texto_completo += texto_pagina + "\n\n"
                            self.log("Pagina {}/{} processada: {} caracteres".format(
                                i + 1, total_paginas, len(texto_pagina)
                            ), "debug")
                        else:
                            self.log("Pagina {}/{} sem texto".format(i + 1, total_paginas), "warning")

                    except Exception as e:
                        self.log("Erro na pagina {}: {}".format(i + 1, str(e)), "warning")
                        continue

            if texto_completo.strip():
                self.log("Extracao concluida (pdfplumber): {} caracteres".format(len(texto_completo)), "info")
                return texto_completo

        except ImportError:
            self.log("pdfplumber nao disponivel, usando PyPDF2", "warning")
        except Exception as e:
            self.log("Erro com pdfplumber: {}, tentando PyPDF2".format(str(e)), "warning")

        # ✅ FALLBACK: PyPDF2 (método anterior com proteção)
        try:
            import sys

            with open(caminho_pdf, 'rb') as arquivo:
                leitor_pdf = PyPDF2.PdfReader(arquivo)
                total_paginas = len(leitor_pdf.pages)
                self.log("Total de paginas (PyPDF2): {}".format(total_paginas), "debug")

                recursion_limit_original = sys.getrecursionlimit()

                try:
                    sys.setrecursionlimit(min(5000, recursion_limit_original * 2))

                    for i, pagina in enumerate(leitor_pdf.pages):
                        try:
                            texto_pagina = pagina.extract_text()

                            if texto_pagina:
                                texto_completo += texto_pagina + "\n\n"
                                self.log("Pagina {}/{} processada".format(i + 1, total_paginas), "debug")

                        except RecursionError:
                            self.log("Stack overflow na pagina {} - pulando".format(i + 1), "warning")
                            continue
                        except Exception as e:
                            self.log("Erro na pagina {}: {}".format(i + 1, str(e)), "warning")
                            continue

                finally:
                    sys.setrecursionlimit(recursion_limit_original)

            if not texto_completo.strip():
                raise Exception("Nenhum texto extraido do PDF")

            self.log("Extracao concluida (PyPDF2): {} caracteres".format(len(texto_completo)), "info")

        except Exception as e:
            self.log("Erro ao ler PDF: {}".format(str(e)), "error")
            raise

        return texto_completo

    # ===== MÉTODOS DE IDENTIFICAÇÃO =====

    def _identificar_tipo_ficha(self, texto: str) -> str:
        """
        Identifica tipo de ficha financeira

        Critérios:
        - PENSIONISTA: contém "BENEF:" ou "FICHA FINANCEIRA PENSIONISTA"
        - INSTITUIDOR: contém "INSTITUIDOR PENSAO" na situação do servidor
        - APOSENTADO: formato com pipes, sem indicadores acima

        Returns:
            "APOSENTADO", "INSTITUIDOR" ou "PENSIONISTA"
        """
        texto_upper = texto.upper()

        # Prioridade 1: Pensionista (tem beneficiário)
        if "BENEF:" in texto:
            return self.TIPO_PENSIONISTA

        if "FICHA FINANCEIRA PENSIONISTA" in texto_upper:
            return self.TIPO_PENSIONISTA

        # Prioridade 2: Instituidor (situação específica)
        if "INSTITUIDOR PENSAO" in texto_upper or "INSTITUIDOR DE PENSAO" in texto_upper:
            return self.TIPO_INSTITUIDOR

        # Prioridade 3: Aposentado (tem formato com pipes)
        if "Situação Servidor:" in texto and "APOSENTADO" in texto_upper:
            return self.TIPO_APOSENTADO

        # Default: Aposentado (formato com pipes genérico)
        return self.TIPO_APOSENTADO

    # ===== MÉTODOS DE SEGMENTAÇÃO =====

    def _segmentar_fichas(self, texto: str, tipo_ficha: str) -> List[str]:
        """Segmenta texto em fichas individuais baseado no tipo"""
        if tipo_ficha == self.TIPO_PENSIONISTA:
            return self._segmentar_fichas_pensionista(texto)
        else:
            return self._segmentar_fichas_aposentado(texto)

    def _segmentar_fichas_pensionista(self, texto: str) -> List[str]:
        """
        Segmenta fichas de pensionista por página/período

        Estratégia:
        1. Busca por "FICHA FINANCEIRA PENSIONISTA REFERENTE A XXXX"
        2. Agrupa páginas 1 e 2 do mesmo ano (1º e 2º semestre)
        3. Cada par de páginas = 1 ficha semestral
        """
        fichas = []

        # Padrão: linha com ano
        padrao_ano = re.compile(
            r'FICHA FINANCEIRA PENSIONISTA REFERENTE A (\d{4})'
        )

        # Encontra todos os anos
        anos_encontrados = {}
        for match in padrao_ano.finditer(texto):
            ano = match.group(1)
            posicao = match.start()

            if ano not in anos_encontrados:
                anos_encontrados[ano] = []
            anos_encontrados[ano].append(posicao)

        self.log(f"Anos encontrados: {list(anos_encontrados.keys())}", "debug")

        # Para cada ano, processa as páginas
        for ano in sorted(anos_encontrados.keys()):
            posicoes = sorted(anos_encontrados[ano])

            # Se tem 2+ ocorrências do mesmo ano, agrupa em pares
            if len(posicoes) >= 2:
                # Página 1 (1º semestre): JAN-JUN
                inicio_p1 = posicoes[0]
                fim_p1 = posicoes[1]
                ficha_1sem = texto[inicio_p1:fim_p1].strip()

                if 'JAN' in ficha_1sem and 'JUN' in ficha_1sem:
                    fichas.append(ficha_1sem)
                    self.log(f"Ficha {ano} - 1º Semestre: {len(ficha_1sem)} caracteres", "debug")

                # Página 2 (2º semestre): JUL-DEZ
                if len(posicoes) > 2:
                    fim_p2 = posicoes[2]
                else:
                    # Última ficha do arquivo
                    fim_p2 = texto.find('FICHA FINANCEIRA PENSIONISTA REFERENTE A', posicoes[1] + 100)
                    if fim_p2 == -1:
                        fim_p2 = len(texto)

                ficha_2sem = texto[posicoes[1]:fim_p2].strip()

                if 'JUL' in ficha_2sem and 'DEZ' in ficha_2sem:
                    fichas.append(ficha_2sem)
                    self.log(f"Ficha {ano} - 2º Semestre: {len(ficha_2sem)} caracteres", "debug")

            elif len(posicoes) == 1:
                # Apenas uma ocorrência - pega até próximo ano ou fim
                inicio = posicoes[0]

                # Busca próximo ano
                prox_ano = None
                for outro_ano in sorted(anos_encontrados.keys()):
                    if outro_ano > ano and anos_encontrados[outro_ano]:
                        prox_ano = anos_encontrados[outro_ano][0]
                        break

                fim = prox_ano if prox_ano else len(texto)
                ficha_unica = texto[inicio:fim].strip()

                fichas.append(ficha_unica)
                self.log(f"Ficha {ano} (única): {len(ficha_unica)} caracteres", "debug")

        # Fallback: se não encontrou nada, usa método antigo
        if not fichas:
            self.log("Usando fallback de segmentação por PAGINA", "warning")
            padrao_inicio = re.compile(
                r'SIAPE - SISTEMA INTEGRADO DE ADMINISTRACAO DE RECURSOS HUMANOS\s+PAGINA\s*:\s*\d+'
            )

            indices_fichas = [match.start() for match in padrao_inicio.finditer(texto)]
            indices_fichas.append(len(texto))

            for i in range(len(indices_fichas) - 1):
                ficha_texto = texto[indices_fichas[i]:indices_fichas[i + 1]].strip()
                if ficha_texto and 'PENSIONISTA' in ficha_texto:
                    fichas.append(ficha_texto)

        return fichas

    def _segmentar_fichas_aposentado(self, texto: str) -> List[str]:
        """Segmenta fichas de aposentado por semestre"""
        fichas = []

        padrao_semestre = re.compile(r'Ficha Financeira referente a: \d{4} - [12]º Semestre')
        indices_semestres = [match.start() for match in padrao_semestre.finditer(texto)]
        indices_semestres.append(len(texto))

        self.log(f"Encontrados {len(indices_semestres) - 1} semestres", "debug")

        for i in range(len(indices_semestres) - 1):
            ficha_semestre = texto[indices_semestres[i]:indices_semestres[i + 1]].strip()
            if ficha_semestre:
                fichas.append(ficha_semestre)

        return fichas

    # ===== MÉTODOS DE PROCESSAMENTO PRINCIPAL =====

    def _processar_ficha_individual(self, texto_ficha: str, tipo_ficha: str) -> Optional[FichaSIAPE]:
        """Processa uma ficha individual extraindo todos os dados"""
        try:
            self.log("Processando ficha {}: {} caracteres".format(tipo_ficha, len(texto_ficha)), "debug")

            # Extração de metadados
            periodo = self._extrair_periodo(texto_ficha, tipo_ficha)
            data_emissao = self._extrair_data_emissao(texto_ficha)
            servidor_beneficiario = self._extrair_dados_servidor_beneficiario(texto_ficha, tipo_ficha)
            situacao_servidor = self._extrair_situacao_servidor(texto_ficha)

            instituidor = None
            if tipo_ficha == self.TIPO_PENSIONISTA:
                instituidor = self._extrair_dados_instituidor(texto_ficha)

            responsavel = self._extrair_dados_responsavel(texto_ficha)
            orgao = self._extrair_dados_orgao(texto_ficha)

            # Extração de rubricas e totais (métodos específicos por tipo)
            # Instituidor usa mesma lógica de aposentado (formato com pipes)
            if tipo_ficha in [self.TIPO_APOSENTADO, self.TIPO_INSTITUIDOR]:
                rubricas = self._extrair_rubricas_aposentado(texto_ficha)
                totais = self._extrair_totais_aposentado(texto_ficha)
            else:
                # ✅ CORREÇÃO: Extrai rubricas UMA VEZ e passa como parâmetro
                rubricas = self._extrair_rubricas_pensionista(texto_ficha)
                totais = self._extrair_totais_pensionista(texto_ficha, rubricas)  # ← CORRIGIDO

            self.log("Rubricas extraidas: {}".format(len(rubricas)), "debug")

            return FichaSIAPE(
                tipo_ficha=tipo_ficha,
                periodo=periodo or "N/A",
                data_emissao=data_emissao or "N/A",
                servidor_beneficiario=servidor_beneficiario,
                instituidor=instituidor,
                responsavel_emissao=responsavel,
                orgao=orgao,
                rubricas=rubricas,
                totais=totais,
                situacao_servidor=situacao_servidor
            )

        except Exception as e:
            self.log("❌ Erro ao processar ficha: {}".format(str(e)), "error")
            import traceback
            self.log(traceback.format_exc(), "error")
            return None

    # ===== MÉTODOS DE EXTRAÇÃO DE METADADOS =====

    def _extrair_periodo(self, texto: str, tipo_ficha: str) -> Optional[str]:
        """
        Extrai período da ficha (ano e semestre)

        Estratégias:
        - Aposentado: busca "referente a: YYYY - Xº Semestre"
        - Pensionista: busca "REFERENTE A YYYY" e determina semestre pelos meses
        """
        if tipo_ficha == self.TIPO_PENSIONISTA:
            # Busca ano
            match_ano = re.search(r'REFERENTE A (\d{4})', texto)
            if match_ano:
                ano = match_ano.group(1)

                # Determina semestre pelos meses presentes
                tem_jan = 'JAN' in texto.upper()
                tem_jun = 'JUN' in texto.upper()
                tem_jul = 'JUL' in texto.upper()
                tem_dez = 'DEZ' in texto.upper()

                # 1º Semestre: tem JAN ou FEV e tem JUN, mas NÃO tem JUL/AGO
                if (tem_jan or 'FEV' in texto.upper()) and tem_jun and not tem_jul:
                    return f"{ano} - 1º Semestre"

                # 2º Semestre: tem JUL ou AGO e tem DEZ
                elif tem_jul and tem_dez:
                    return f"{ano} - 2º Semestre"

                # Ambos semestres presentes (ficha anual completa)
                elif tem_jan and tem_jun and tem_jul and tem_dez:
                    return f"{ano} - Ano Completo"

                # Apenas ano (não conseguiu determinar)
                else:
                    self.log(f"Não foi possível determinar semestre para {ano}", "warning")
                    return ano
            return None
        else:
            # Aposentado/Instituidor: formato explícito
            match = re.search(r'referente a: (\d{4} - [12]º Semestre)', texto)
            return match.group(1) if match else None

    def _extrair_data_emissao(self, texto: str) -> Optional[str]:
        """Extrai data de emissão da ficha"""
        patterns = [
            r'EMITIDO EM : (\d{2}[A-Z]{3}\d{4})',
            r'Emitido em: (\d{2}/\d{2}/\d{4})'
        ]
        for pattern in patterns:
            match = re.search(pattern, texto)
            if match:
                return match.group(1)
        return None

    def _extrair_dados_servidor_beneficiario(self, texto: str, tipo_ficha: str) -> Dict[str, str]:
        """Extrai dados do servidor ou beneficiário"""
        dados = {}

        if tipo_ficha == self.TIPO_PENSIONISTA:
            match = re.search(r'BENEF: (\d+) - ([A-Z\s]+?)(?=\s+BANCO)', texto)
            if match:
                dados['codigo'] = match.group(1)
                dados['nome'] = match.group(2).strip()
        else:
            match = re.search(r'Nome: (\d+) - ([A-Z\s]+?)(?=\s+Banco)', texto)
            if match:
                dados['matricula'] = match.group(1)
                dados['nome'] = match.group(2).strip()

        # Dados bancários
        banco_patterns = [
            r'BANCO/AGENCIA/C\.CORRENTE : ([\d\/\-]+)',
            r'Banco/Agência/C\. Corrente: ([\d\/\-]+)'
        ]
        for pattern in banco_patterns:
            banco_match = re.search(pattern, texto)
            if banco_match:
                dados['banco_agencia_conta'] = banco_match.group(1)
                break

        return dados

    def _extrair_dados_instituidor(self, texto: str) -> Dict[str, str]:
        """Extrai dados do instituidor (apenas para pensionistas)"""
        match = re.search(r'INST\.: (\d+) - ([A-Z\s]+)', texto)
        if match:
            return {'codigo': match.group(1), 'nome': match.group(2).strip()}
        return {}

    def _extrair_dados_responsavel(self, texto: str) -> Dict[str, str]:
        """Extrai dados do responsável pela emissão"""
        patterns = [
            r'NOME: ([A-Z\s]+)\s+MATRICULA: ([\d\-]+)\s+DATA: ([\d\/]+)',
            r'Nome: ([A-Z\s]+)\s+Matrícula: ([\d\-]+)\s+Data: ([\d\/]+)'
        ]

        for pattern in patterns:
            match = re.search(pattern, texto)
            if match:
                return {
                    'nome': match.group(1).strip(),
                    'matricula': match.group(2),
                    'data': match.group(3)
                }
        return {}

    def _extrair_dados_orgao(self, texto: str) -> Dict[str, str]:
        """Extrai dados do órgão"""
        patterns = [
            r'ORGAO : (\d+) - ([A-Z\.\s]+)',
            r'Órgão: (\d+) - ([A-Z\.\s]+?)(?=\s+Unid)'
        ]

        for pattern in patterns:
            match = re.search(pattern, texto)
            if match:
                return {'codigo': match.group(1), 'nome': match.group(2).strip()}
        return {}

    def _extrair_situacao_servidor(self, texto: str) -> Optional[str]:
        """
        Extrai situação do servidor (ex: '15 - INSTITUIDOR PENSAO', '02 - APOSENTADO')

        Returns:
            String com a situação completa ou None
        """
        patterns = [
            r'Situação Servidor:\s*(\d+\s*-\s*[A-Z\s]+?)(?=\s+Unid)',
            r'SituaÃƒÂ§ÃƒÂ£o Servidor:\s*(\d+\s*-\s*[A-Z\s]+?)(?=\s+Unid)'
        ]

        for pattern in patterns:
            match = re.search(pattern, texto)
            if match:
                return match.group(1).strip()

        return None

    # ===== MÉTODOS DE EXTRAÇÃO DE RUBRICAS - APOSENTADO =====

    def _extrair_rubricas_aposentado(self, texto: str) -> List[RubricaSIAPE]:
        """
        Extrai rubricas de fichas de aposentado (formato com pipes |)

        Formato exemplo:
        12345 | Nome Rubrica | R | 0 | 1.234,56 | 1.234,56 | ...
        """
        rubricas = []
        linhas = texto.split('\n')

        inicio_tabela = -1
        meses = []

        # Localiza cabeçalho da tabela
        for i, linha in enumerate(linhas):
            if ('Rubrica|' in linha and 'R/D|' in linha and
                    ('JAN' in linha or 'JUL' in linha)):
                inicio_tabela = i + 1

                if 'JAN' in linha and 'FEV' in linha:
                    meses = self.MESES_1_SEMESTRE
                elif 'JUL' in linha and 'AGO' in linha:
                    meses = self.MESES_2_SEMESTRE
                break

        if inicio_tabela == -1:
            self.log("Tabela de rubricas de aposentado não encontrada", "warning")
            return rubricas

        # Processa linhas de rubricas
        for i in range(inicio_tabela, len(linhas)):
            linha = linhas[i].strip()

            # Fim da tabela
            if ('*****' in linha and 'TOTAL' in linha) or linha.startswith('*'):
                break

            if not linha or len(linha) < 10:
                continue

            # Valida linha de rubrica (com pipes e código 5 dígitos)
            if '|' in linha and re.match(r'^\d{5}\s*\|', linha):
                rubrica = self._processar_linha_rubrica_aposentado(linha, meses)
                if rubrica:
                    rubricas.append(rubrica)

        return rubricas

    def _processar_linha_rubrica_aposentado(self, linha: str, meses: List[str]) -> Optional[RubricaSIAPE]:
        """
        Processa uma linha individual de rubrica de aposentado/instituidor

        Trata casos especiais:
        - Coluna R/D vazia (apenas espaços)
        - Sequência vazia ou não informada
        """
        try:
            # Split por pipes
            partes = [p.strip() for p in linha.split('|')]

            if len(partes) < 6:  # Mínimo: Código, Nome, R/D, Seq, + valores
                return None

            codigo = partes[0].strip()
            if not re.match(self.PATTERN_CODIGO_RUBRICA, codigo):
                return None

            nome = partes[1].strip()

            # Tipo R/D: pode estar vazio (apenas espaços)
            tipo_rd_raw = partes[2].strip()
            tipo_rd = tipo_rd_raw if tipo_rd_raw in ['R', 'D'] else None

            # Sequência: pode estar vazia
            sequencia_raw = partes[3].strip()
            sequencia = sequencia_raw if sequencia_raw and sequencia_raw.isdigit() else "0"

            # Valores mensais começam na posição 4
            valores_mensais = {}
            valores_partes = partes[4:]

            for j, mes in enumerate(meses):
                if j < len(valores_partes):
                    valor_str = valores_partes[j].strip()
                    valores_mensais[mes] = self._converter_valor_monetario(valor_str)
                else:
                    valores_mensais[mes] = 0.0

            return RubricaSIAPE(
                codigo=codigo,
                nome=nome,
                tipo_rd=tipo_rd,
                sequencia=sequencia,
                valores_mensais=valores_mensais
            )

        except Exception as e:
            self.log(f"Erro ao processar linha de aposentado: {str(e)}", "warning")
            return None

    # ===== MÉTODOS DE EXTRAÇÃO DE RUBRICAS - PENSIONISTA =====

    def _extrair_rubricas_pensionista(self, texto: str) -> List[RubricaSIAPE]:
        """
        Extrai rubricas de fichas de pensionista (formato sem pipes)

        Formato exemplo:
        12345 Nome Rubrica R 0 1.234,56 1.234,56 ...
        """
        rubricas = []
        linhas = texto.split('\n')
        self.log(f"Processando {len(linhas)} linhas (pensionista)", "debug")

        inicio_tabela = -1
        meses = []

        # Localiza cabeçalho
        for i, linha in enumerate(linhas):
            linha_upper = linha.upper()
            if (' R U B R I C A' in linha_upper and 'R/D' in linha_upper and 'SEQ' in linha_upper):
                self.log(f"Cabeçalho encontrado na linha {i}", "debug")

                if 'JAN' in linha_upper and 'FEV' in linha_upper:
                    meses = self.MESES_1_SEMESTRE
                elif 'JUL' in linha_upper and 'AGO' in linha_upper:
                    meses = self.MESES_2_SEMESTRE

                # Próxima linha não-separadora
                for j in range(i + 1, len(linhas)):
                    if not linhas[j].strip().startswith('-') and linhas[j].strip():
                        inicio_tabela = j
                        break
                break

        # Fallback: busca direta por códigos de rubrica
        if inicio_tabela == -1:
            self.log("Usando fallback para encontrar rubricas", "debug")

            # Determina meses pelo conteúdo
            if 'JAN' in texto.upper() and 'FEV' in texto.upper():
                meses = self.MESES_1_SEMESTRE
            elif 'JUL' in texto.upper() and 'AGO' in texto.upper():
                meses = self.MESES_2_SEMESTRE
            elif '2º Semestre' in texto or 'JUL' in texto:
                meses = self.MESES_2_SEMESTRE
            else:
                meses = self.MESES_1_SEMESTRE

            # Primeira linha com código de rubrica
            for i, linha in enumerate(linhas):
                if re.match(r'^\d{5}\s', linha.strip()):
                    inicio_tabela = i
                    self.log(f"Primeira rubrica na linha {i}", "debug")
                    break

        if inicio_tabela == -1:
            self.log("Nenhuma tabela de rubricas encontrada (pensionista)", "warning")
            return rubricas

        # Processa linhas de rubricas
        for i in range(inicio_tabela, len(linhas)):
            linha = linhas[i].strip()

            # Fim da tabela
            if ('TOTAL' in linha.upper() and '*' in linha) or linha.startswith('*'):
                self.log(f"Fim da tabela na linha {i}", "debug")
                break

            if (not linha or linha.startswith('_') or linha.startswith('-') or len(linha) < 10):
                continue

            if re.match(r'^\d{5}\s', linha):
                rubrica = self._processar_linha_rubrica_pensionista(linha, meses)
                if rubrica:
                    rubricas.append(rubrica)
                    self.log(f"Rubrica: {rubrica.codigo} - {rubrica.nome}", "debug")

        self.log(f"Total rubricas pensionista: {len(rubricas)}", "debug")
        return rubricas

    def _processar_linha_rubrica_pensionista(self, linha: str, meses: List[str]) -> Optional[RubricaSIAPE]:
        """Processa uma linha individual de rubrica de pensionista"""
        try:
            linha = linha.strip()
            partes = linha.split()

            if len(partes) < 3 or not re.match(self.PATTERN_CODIGO_RUBRICA, partes[0]):
                return None

            codigo = partes[0]

            # Extrai nome da rubrica
            nome_partes = []
            i = 1

            while i < len(partes):
                parte_atual = partes[i]

                # R ou D isolado = tipo
                if parte_atual in ['R', 'D'] and (i == len(partes) - 1 or partes[i + 1] not in ['R', 'D']):
                    break

                # Número isolado ou seguido de valor = sequência
                if re.match(r'^\d+$', parte_atual):
                    if i < len(partes) - 1 and re.match(self.PATTERN_VALOR_MONETARIO, partes[i + 1]):
                        break
                    if i == len(partes) - 1:
                        break

                nome_partes.append(parte_atual)
                i += 1

            nome = ' '.join(nome_partes)

            # Tipo R/D
            tipo_rd = None
            if i < len(partes) and partes[i] in ['R', 'D']:
                tipo_rd = partes[i]
                i += 1

            # Sequência
            sequencia = "0"
            if i < len(partes) and re.match(r'^\d+$', partes[i]):
                sequencia = partes[i]
                i += 1

            # Valores monetários
            valores_brutos = partes[i:]
            valores_mensais = {mes: 0.0 for mes in meses}

            for j, valor_str in enumerate(valores_brutos):
                if j < len(meses) and re.match(self.PATTERN_VALOR_MONETARIO, valor_str):
                    valores_mensais[meses[j]] = self._converter_valor_monetario(valor_str)

            return RubricaSIAPE(
                codigo=codigo,
                nome=nome,
                tipo_rd=tipo_rd,
                sequencia=sequencia,
                valores_mensais=valores_mensais
            )

        except Exception as e:
            self.log(f"Erro ao processar linha pensionista: {str(e)}", "warning")
            return None

    # ===== MÉTODOS DE EXTRAÇÃO DE TOTAIS =====

    def _extrair_totais_aposentado(self, texto: str) -> TotaisSIAPE:
        """
        Extrai totais de fichas de aposentado (formato com pipes |)

        Usa o novo método otimizado que mapeia diretamente para meses
        """
        totais = TotaisSIAPE(bruto={}, descontos={}, liquido={})
        linhas = texto.split('\n')

        for linha in linhas:
            linha = linha.strip()

            if '*****' in linha and '|TOTAL' in linha:
                if 'BRUTO' in linha.upper():
                    totais.bruto = self._extrair_e_mapear_totais_com_pipes(linha, texto)
                elif 'DESCONTO' in linha.upper():
                    totais.descontos = self._extrair_e_mapear_totais_com_pipes(linha, texto)
                elif 'LÍQUIDO' in linha.upper() or 'LIQUIDO' in linha.upper():
                    totais.liquido = self._extrair_e_mapear_totais_com_pipes(linha, texto)

        return totais

    def _extrair_totais_pensionista(
            self,
            texto: str,
            rubricas: Optional[List[RubricaSIAPE]] = None  # ✅ NOVO parâmetro
    ) -> TotaisSIAPE:
        """
        Extrai totais de fichas de pensionista (formato sem pipes)

        Usa análise de rubricas para determinar padrão de meses

        Args:
            texto: Texto da ficha
            rubricas: Lista de rubricas já extraídas (evita duplicação de processamento)

        Returns:
            TotaisSIAPE com os totais

        NOTA: Se rubricas não for fornecido, faz extração temporária (fallback).
        É recomendado sempre passar as rubricas para evitar processamento duplicado.
        """
        totais = TotaisSIAPE(bruto={}, descontos={}, liquido={})
        linhas = texto.split('\n')

        # ✅ CORREÇÃO: Usa rubricas recebidas ou extrai se necessário (fallback)
        if rubricas is None:
            self.log("Extraindo rubricas para detectar meses (fallback)", "debug")
            rubricas = self._extrair_rubricas_pensionista(texto)
        else:
            self.log("Usando rubricas ja extraidas (otimizado)", "debug")

        meses_com_dados = self._detectar_meses_com_dados(rubricas)

        self.log("Meses com dados detectados: {}".format(meses_com_dados), "debug")

        for linha in linhas:
            linha_original = linha
            linha = linha.strip()

            # Remove espaços extras para detectar TOTAL (formato pensionista: T O T A L)
            linha_sem_espacos = re.sub(r'\s+', '', linha.upper())

            if '*' in linha and 'TOTAL' in linha_sem_espacos:
                self.log("Linha de total encontrada: {}...".format(linha[:80]), "debug")

                if 'BRUTO' in linha_sem_espacos:
                    totais.bruto = self._extrair_e_mapear_totais_sem_pipes_v2(
                        linha, texto, meses_com_dados
                    )
                    self.log("Total BRUTO extraido: {}".format(totais.bruto), "debug")

                elif 'DESCONTO' in linha_sem_espacos:
                    totais.descontos = self._extrair_e_mapear_totais_sem_pipes_v2(
                        linha, texto, meses_com_dados
                    )
                    self.log("Total DESCONTOS extraido: {}".format(totais.descontos), "debug")

                elif 'LIQUIDO' in linha_sem_espacos:
                    totais.liquido = self._extrair_e_mapear_totais_sem_pipes_v2(
                        linha, texto, meses_com_dados
                    )
                    self.log("Total LIQUIDO extraido: {}".format(totais.liquido), "debug")

        return totais

    def _detectar_meses_com_dados(self, rubricas: List[RubricaSIAPE]) -> List[str]:
        """
        Detecta quais meses têm dados baseado nas rubricas extraídas

        Args:
            rubricas: Lista de rubricas já extraídas

        Returns:
            Lista de meses que contêm valores não-zero
        """
        if not rubricas:
            self.log("Nenhuma rubrica para detectar meses", "warning")
            return []

        # Analisa a primeira rubrica para ver quais meses têm dados
        primeira_rubrica = rubricas[0]
        meses_com_dados = []

        self.log(f"Analisando rubrica {primeira_rubrica.codigo} para detectar meses", "debug")

        for mes, valor in primeira_rubrica.valores_mensais.items():
            if valor != 0.0:
                meses_com_dados.append(mes)
                self.log(f"  Mês {mes}: R$ {valor:.2f} ✓", "debug")
            else:
                self.log(f"  Mês {mes}: R$ 0.00 (vazio)", "debug")

        return meses_com_dados

    def _extrair_e_mapear_totais_sem_pipes_v2(
        self,
        linha: str,
        texto: str,
        meses_com_dados: List[str]
    ) -> Dict[str, float]:
        """
        Versão 2: Extrai totais usando informação de quais meses têm dados

        Args:
            linha: Linha de totais
            texto: Texto completo
            meses_com_dados: Lista de meses que contêm valores

        Returns:
            Dicionário {mes: valor} mapeado corretamente
        """
        # Determina todos os meses do semestre
        texto_upper = texto.upper()
        if 'JAN' in texto_upper and 'FEV' in texto_upper and 'JUL' not in texto_upper:
            todos_meses = self.MESES_1_SEMESTRE
        elif 'JUL' in texto_upper and 'AGO' in texto_upper:
            todos_meses = self.MESES_2_SEMESTRE
        else:
            todos_meses = self.MESES_1_SEMESTRE

        # Inicializa todos com zero
        mapeamento = {mes: 0.0 for mes in todos_meses}

        # Se não detectou meses com dados, usa método antigo como fallback
        if not meses_com_dados:
            self.log("Sem meses detectados, usando fallback", "warning")
            return self._extrair_e_mapear_totais_sem_pipes(linha, texto)

        # Extrai valores da linha
        # Formato pensionista: **** T O T A L  B R U T O **** valores...
        # Remove asteriscos e texto até os números
        parte_limpa = re.sub(r'\*+.*?[A-Z\s]+ *\*+', '', linha).strip()
        self.log(f"Linha limpa: '{parte_limpa[:100]}'", "debug")

        matches = re.findall(r'[\d\.,]+', parte_limpa)
        self.log(f"Valores encontrados: {matches}", "debug")

        valores = []
        for match in matches:
            valor = self._converter_valor_monetario(match)
            if valor is not None:
                valores.append(valor)

        self.log(f"Valores convertidos: {valores}", "debug")
        self.log(f"Meses com dados: {meses_com_dados}", "debug")

        # Mapeia valores apenas para os meses que têm dados
        for i, mes in enumerate(meses_com_dados):
            if i < len(valores) and mes in mapeamento:
                mapeamento[mes] = valores[i]
                self.log(f"  {mes} = R$ {valores[i]:.2f}", "debug")

        return mapeamento

    def _extrair_e_mapear_totais_com_pipes(self, linha: str, texto: str) -> Dict[str, float]:
        """
        Extrai e mapeia totais para meses (formato com pipes - servidor ativo/instituidor)

        Estratégia CORRIGIDA:
        1. Remove o prefixo **** TOTAL XXXX ****
        2. Divide por pipes | mantendo a ordem das colunas
        3. Identifica quais colunas contêm valores (detecta posição correta)
        4. Mapeia cada coluna para o mês correspondente

        Args:
            linha: Linha contendo os totais
            texto: Texto completo da ficha (para determinar semestre)

        Returns:
            Dicionário {mes: valor} com os totais mapeados
        """
        # Determina semestre baseado no texto
        texto_upper = texto.upper()
        if 'JAN' in texto_upper and 'FEV' in texto_upper and 'JUL' not in texto_upper:
            meses = self.MESES_1_SEMESTRE
        elif 'JUL' in texto_upper and 'AGO' in texto_upper:
            meses = self.MESES_2_SEMESTRE
        else:
            meses = self.MESES_1_SEMESTRE

        mapeamento = {mes: 0.0 for mes in meses}

        # Remove asteriscos do início
        parte_limpa = re.sub(r'^\*+[^|]*\|', '', linha).strip()

        # Divide por pipes mantendo colunas vazias
        colunas = parte_limpa.split('|')

        # ✅ Log resumido
        self.log("Linha original: {}...".format(linha[:120]), "debug")
        self.log("Total de colunas encontradas: {}".format(len(colunas)), "debug")

        # Formato da linha de totais após remover asteriscos e dividir:
        # [0] = "TOTAL BRUTO " / "TOTAL DESCONTOS " / etc
        # [1] = vazio (coluna R/D)
        # [2] = vazio (coluna Seq)
        # [3] = valor JAN ou vazio
        # [4] = valor FEV ou vazio
        # [5] = valor MAR ou vazio
        # ... e assim por diante
        idx_inicio_meses = 3  # Valores dos meses começam na coluna 3

        # Mapeia cada coluna de valor para o mês correspondente
        valores_encontrados = []
        for i, mes in enumerate(meses):
            idx_coluna = idx_inicio_meses + i

            if idx_coluna < len(colunas):
                coluna_valor = colunas[idx_coluna].strip()

                # Se a coluna tem valor, converte
                if coluna_valor and re.search(r'[\d\.,]+', coluna_valor):
                    valor = self._converter_valor_monetario(coluna_valor)
                    mapeamento[mes] = valor
                    valores_encontrados.append("{}=R${:.2f}".format(mes[:3], valor))

        # ✅ Log resumido final
        if valores_encontrados:
            self.log("Valores extraidos: {}".format(", ".join(valores_encontrados)), "debug")
        else:
            self.log("Nenhum valor encontrado nesta linha", "debug")

        return mapeamento

    def _extrair_e_mapear_totais_sem_pipes(self, linha: str, texto: str) -> Dict[str, float]:
        """
        Extrai e mapeia totais (FALLBACK para quando não há rubricas)

        Método mantido como fallback para casos edge
        """
        texto_upper = texto.upper()
        if 'JAN' in texto_upper and 'FEV' in texto_upper and 'JUL' not in texto_upper:
            meses = self.MESES_1_SEMESTRE
        elif 'JUL' in texto_upper and 'AGO' in texto_upper:
            meses = self.MESES_2_SEMESTRE
        else:
            meses = self.MESES_1_SEMESTRE

        mapeamento = {mes: 0.0 for mes in meses}

        # Remove asteriscos e texto até os números (mais flexível para pensionista)
        parte_limpa = re.sub(r'\*+.*?[A-Z\s]+ *\*+', '', linha).strip()
        matches = re.findall(r'[\d\.,]+', parte_limpa)

        valores = []
        for match in matches:
            valor = self._converter_valor_monetario(match)
            if valor is not None:
                valores.append(valor)

        for i, mes in enumerate(meses):
            if i < len(valores):
                mapeamento[mes] = valores[i]

        return mapeamento

    # ===== MÉTODOS AUXILIARES =====

    def _converter_valor_monetario(self, valor_str: str) -> float:
        """
        Converte string monetária para float

        Extrai o primeiro padrão válido de valor monetário da string,
        ignorando texto adicional (como rodapés de página).

        Args:
            valor_str: String no formato "1.234,56" ou similar (pode ter texto extra)

        Returns:
            Valor float ou 0.0 se conversão falhar
        """
        if not valor_str:
            return 0.0

        try:
            # Primeiro, tenta match exato (string inteira é um valor)
            if re.match(self.PATTERN_VALOR_MONETARIO, valor_str):
                valor_limpo = valor_str.replace('.', '').replace(',', '.')
                return float(valor_limpo)

            # Se falhou, busca o primeiro padrão de valor monetário na string
            # Padrão: dígitos com pontos/vírgulas (ex: 1.234,56 ou 123,45)
            match = re.search(r'(\d{1,3}(?:\.\d{3})*,\d{2}|\d+,\d{2})', valor_str)
            if match:
                valor_extraido = match.group(1)
                valor_limpo = valor_extraido.replace('.', '').replace(',', '.')
                return float(valor_limpo)

            # Fallback: tenta apenas números com vírgula
            match = re.search(r'(\d+,\d+)', valor_str)
            if match:
                valor_extraido = match.group(1)
                valor_limpo = valor_extraido.replace(',', '.')
                return float(valor_limpo)

            return 0.0

        except (ValueError, AttributeError):
            return 0.0

    def _ficha_para_dict(self, ficha: FichaSIAPE) -> Dict[str, Any]:
        """Converte objeto FichaSIAPE para dicionário"""
        return {
            'tipo_ficha': ficha.tipo_ficha,
            'situacao_servidor': ficha.situacao_servidor,
            'periodo': ficha.periodo,
            'data_emissao': ficha.data_emissao,
            'servidor_beneficiario': ficha.servidor_beneficiario,
            'instituidor': ficha.instituidor,
            'responsavel_emissao': ficha.responsavel_emissao,
            'orgao': ficha.orgao,
            'rubricas': [
                {
                    'codigo': r.codigo,
                    'nome': r.nome,
                    'tipo_rd': r.tipo_rd,
                    'sequencia': r.sequencia,
                    'valores_mensais': r.valores_mensais
                }
                for r in ficha.rubricas
            ],
            'totais': {
                'bruto': ficha.totais.bruto,
                'descontos': ficha.totais.descontos,
                'liquido': ficha.totais.liquido
            }
        }

    def log(self, mensagem: str, nivel: str = "info") -> None:
        """
        Sistema de log com callback ou print

        Args:
            mensagem: Mensagem a ser logada
            nivel: Nível do log ("info", "warning", "error", "debug")
        """
        if self.callback_log:
            self.callback_log(mensagem, nivel)
        else:
            print(f"[{nivel.upper()}] {mensagem}")

    # ===== MÉTODOS PÚBLICOS DE UTILIDADE =====

    def verificar_calculos(self, codigos_rubricas: Optional[List[str]] = None) -> Dict[str, Any]:
        """
        Verifica cálculos das fichas extraídas (Bruto - Descontos = Líquido)

        Args:
            codigos_rubricas: Lista opcional de códigos para filtrar verificação

        Returns:
            Dicionário com resultados da verificação
        """
        if not self.fichas_extraidas:
            return {"erro": "Nenhuma ficha extraída para verificar"}

        verificacoes = []

        for ficha in self.fichas_extraidas:
            verificacao_ficha = {
                'periodo': ficha.periodo,
                'tipo': ficha.tipo_ficha,
                'rubricas_verificadas': [],
                'totais_verificados': {},
                'inconsistencias': []
            }

            # Filtro de rubricas
            rubricas_para_verificar = ficha.rubricas
            if codigos_rubricas:
                rubricas_para_verificar = [r for r in ficha.rubricas if r.codigo in codigos_rubricas]

            # Resumo de rubricas
            for rubrica in rubricas_para_verificar:
                verificacao_ficha['rubricas_verificadas'].append({
                    'codigo': rubrica.codigo,
                    'nome': rubrica.nome,
                    'tipo_rd': rubrica.tipo_rd,
                    'valores_mensais': rubrica.valores_mensais,
                    'total_rubrica': sum(rubrica.valores_mensais.values())
                })

            # Verificação de cálculos mensais
            for mes in ficha.totais.bruto.keys():
                if mes in ficha.totais.descontos and mes in ficha.totais.liquido:
                    bruto = ficha.totais.bruto[mes]
                    desconto = ficha.totais.descontos[mes]
                    liquido_informado = ficha.totais.liquido[mes]
                    liquido_calculado = bruto - desconto
                    diferenca = abs(liquido_informado - liquido_calculado)

                    verificacao_ficha['totais_verificados'][mes] = {
                        'bruto': bruto,
                        'descontos': desconto,
                        'liquido_informado': liquido_informado,
                        'liquido_calculado': liquido_calculado,
                        'diferenca': diferenca,
                        'correto': diferenca < self.TOLERANCIA_CALCULO
                    }

                    if diferenca >= self.TOLERANCIA_CALCULO:
                        verificacao_ficha['inconsistencias'].append(
                            f"Mês {mes}: Líquido informado {liquido_informado:.2f} != "
                            f"Líquido calculado {liquido_calculado:.2f} (diferença: R$ {diferenca:.2f})"
                        )

            verificacoes.append(verificacao_ficha)

        return {
            'total_fichas_verificadas': len(verificacoes),
            'verificacoes': verificacoes
        }

    def obter_resumo_extracao(self) -> Dict[str, Any]:
        """
        Retorna resumo executivo da extração

        Returns:
            Dicionário com estatísticas da extração
        """
        if not self.fichas_extraidas:
            return {"total_fichas": 0, "status": "Nenhuma ficha extraída"}

        tipos = [ficha.tipo_ficha for ficha in self.fichas_extraidas]
        periodos = [ficha.periodo for ficha in self.fichas_extraidas]
        total_rubricas = sum(len(ficha.rubricas) for ficha in self.fichas_extraidas)

        return {
            "total_fichas": len(self.fichas_extraidas),
            "tipos_ficha": list(set(tipos)),
            "periodos": periodos,
            "total_rubricas": total_rubricas,
            "servidor_principal": (
                self.fichas_extraidas[0].servidor_beneficiario.get('nome', 'N/A')
                if self.fichas_extraidas else 'N/A'
            ),
            "status": "Extração concluída com sucesso"
        }

    def obter_estatisticas_detalhadas(self) -> Dict[str, Any]:
        """
        Retorna estatísticas detalhadas sobre a extração

        Útil para debugging e validação de qualidade

        Returns:
            Dicionário com estatísticas completas
        """
        if not self.fichas_extraidas:
            return {"erro": "Nenhuma ficha extraída"}

        stats = {
            'total_fichas': len(self.fichas_extraidas),
            'fichas_por_tipo': {},
            'fichas_por_periodo': {},
            'rubricas_por_ficha': [],
            'rubricas_sem_tipo': 0,
            'valores_totais': {
                'bruto_total': 0.0,
                'descontos_total': 0.0,
                'liquido_total': 0.0
            }
        }

        for ficha in self.fichas_extraidas:
            # Contagem por tipo
            tipo = ficha.tipo_ficha
            stats['fichas_por_tipo'][tipo] = stats['fichas_por_tipo'].get(tipo, 0) + 1

            # Contagem por período
            periodo = ficha.periodo
            stats['fichas_por_periodo'][periodo] = stats['fichas_por_periodo'].get(periodo, 0) + 1

            # Rubricas por ficha
            stats['rubricas_por_ficha'].append({
                'periodo': periodo,
                'quantidade': len(ficha.rubricas)
            })

            # Rubricas sem tipo R/D
            for rubrica in ficha.rubricas:
                if rubrica.tipo_rd is None:
                    stats['rubricas_sem_tipo'] += 1

            # Totais acumulados
            for valor in ficha.totais.bruto.values():
                stats['valores_totais']['bruto_total'] += valor
            for valor in ficha.totais.descontos.values():
                stats['valores_totais']['descontos_total'] += valor
            for valor in ficha.totais.liquido.values():
                stats['valores_totais']['liquido_total'] += valor

        return stats

    def salvar_json(self, caminho_saida: str) -> bool:
        """
        Salva dados extraídos em arquivo JSON

        Args:
            caminho_saida: Caminho do arquivo de saída

        Returns:
            True se salvou com sucesso, False caso contrário
        """
        try:
            dados_dict = [self._ficha_para_dict(ficha) for ficha in self.fichas_extraidas]

            with open(caminho_saida, 'w', encoding='utf-8') as arquivo:
                json.dump(dados_dict, arquivo, indent=2, ensure_ascii=False)

            self.log(f"✅ Dados salvos em: {caminho_saida}", "info")
            return True

        except Exception as e:
            self.log(f"❌ Erro ao salvar JSON: {str(e)}", "error")
            return False