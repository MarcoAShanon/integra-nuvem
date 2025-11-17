"""
MemoriaCalculoPercapitaFPDF - v4.0
===================================
Gerador de memória de cálculo usando FPDF (substitui ReportLab)

MOTIVAÇÃO: ReportLab causa Stack Overflow intermitente no Windows
devido à recursão profunda durante c.save()

VANTAGENS FPDF:
- Sem recursão profunda
- Mais rápido
- Menor uso de memória
- API mais simples

Autor: Sistema INTEGRA
Data: 2025-11-13
"""

import os
from datetime import datetime
from typing import Dict, List, Optional, Any, Callable, Union
from pathlib import Path
from fpdf import FPDF
import json

# Import da classe original para reutilizar lógica de cálculo
from integra.sei.MemoriaCalculoPercapita import MemoriaCalculoPercapita as MemoriaBase


class PDFMemoriaCalculo(FPDF):
    """PDF customizado para memória de cálculo"""
    
    def __init__(self, processo_sei: str, caminho_brasao: str = None):
        super().__init__(orientation='P', unit='mm', format='Letter')
        self.processo_sei = processo_sei
        self.caminho_brasao = caminho_brasao
        self.set_auto_page_break(auto=True, margin=15)
        
    def header(self):
        """Cabeçalho apenas na primeira página"""
        if self.page_no() == 1:
            # Brasão centralizado no topo
            if self.caminho_brasao and os.path.exists(self.caminho_brasao):
                try:
                    # Calcular posição central (largura Letter = 215.9mm)
                    largura_brasao = 25  # mm
                    x_centro = (215.9 - largura_brasao) / 2
                    
                    # FPDF suporta: JPG, PNG (sem alpha), GIF
                    self.image(self.caminho_brasao, x=x_centro, y=10, w=largura_brasao)
                except Exception:
                    # Se falhar, continua sem o brasão (não interrompe geração do PDF)
                    pass
            
    def footer(self):
        """Rodapé em todas as páginas"""
        self.set_y(-15)
        self.set_font('Arial', '', 8)
        rodape = "Planilha de Calculo (Exercicios Anteriores) SEI {0} / pg. {1}".format(
            self.processo_sei,
            self.page_no()
        )
        self.cell(0, 10, rodape, 0, 0, 'L')


class MemoriaCalculoPercapitaFPDF(MemoriaBase):
    """
    Versão com FPDF - Substitui ReportLab
    
    Herda toda lógica de cálculo da classe base
    Apenas sobrescreve o método de geração de PDF
    """
    
    @classmethod
    def from_json(cls, caminho_json: Union[str, Path], diretorio_saida: Union[str, Path]):
        """
        Factory method para criar instância a partir de JSON completo
        
        Args:
            caminho_json: Caminho para dados_processo.json
            diretorio_saida: Diretório onde o PDF será salvo
            
        Returns:
            MemoriaCalculoPercapitaFPDF: Instância configurada
        """
        with open(caminho_json, 'r', encoding='utf-8') as f:
            dados = json.load(f)
        
        # Extrair parâmetros do JSON
        beneficiario = dados.get('beneficiario', {})
        instituidor = dados.get('instituidor', {})
        pagamento = dados.get('pagamento', {})
        processo = dados.get('processo', {})
        
        # Determinar qual usar (beneficiário ou instituidor)
        if beneficiario:
            nome = beneficiario.get('nome', '')
            siape = beneficiario.get('siape', '')
            data_nascimento = beneficiario.get('data_nascimento', '')
            situacao = beneficiario.get('situacao_funcional', 'Aposentado')
        else:
            nome = instituidor.get('nome', '')
            siape = instituidor.get('siape', '')
            data_nascimento = instituidor.get('data_nascimento', '')
            situacao = 'Instituidor'
        
        # Caminho das fichas financeiras (arquivo correto!)
        fichas_path = Path(diretorio_saida) / "fichas_financeiras_fichas.json"
        
        # Caminho da tabela unificada
        tabela_path = Path(caminho_json).parent.parent.parent / "entrada" / "csv" / "tabela_unificada.csv"
        
        # Caminho do brasão (ABSOLUTO!)
        # caminho_json está em: documentos/controle/{processo}/dados_processo.json
        # brasão está em: recursos/img/brasao.png (raiz do projeto integra-exante)
        # Subir: dados_processo.json -> {processo} -> controle -> documentos -> raiz
        brasao_path = Path(caminho_json).parent.parent.parent.parent / "recursos" / "img" / "brasao.png"
        
        # Usar caminho absoluto se existir
        brasao_str = str(brasao_path.resolve()) if brasao_path.exists() else None
        
        # Criar instância
        instancia = cls(
            dados_entrada=str(fichas_path),  # ✅ Usar fichas, não dados_processo
            numero_processo_sei=processo.get('sei', ''),
            data_nascimento=data_nascimento,
            data_inicio_pagamento=pagamento.get('data_inicio', ''),
            data_final_pagamento=pagamento.get('data_fim', ''),
            caminho_tabela_unificada=str(tabela_path),
            diretorio_saida=str(diretorio_saida),
            nome_beneficiario=nome,
            siape=siape,
            situacao_funcional=situacao,
            caminho_brasao=brasao_str  # ✅ Caminho absoluto
        )
        
        # ✅ Adicionar atributos que faltam para o PDF
        instancia.assunto = "Exercícios Anteriores - Per Capita"
        instancia.objeto_codigo = pagamento.get('objeto', '0242')
        instancia.objeto_descricao = pagamento.get('descricao_objeto', 'Per Capita - Saude Suplementar')
        instancia.descricao_processo = "Pagamento de Per Capita referente ao período de {0} a {1}".format(
            pagamento.get('data_inicio', ''),
            pagamento.get('data_fim', '')
        )
        
        return instancia
    
    def gerar_memoria_calculo(self) -> Dict[str, Any]:
        """
        Gera PDF da memória de cálculo usando FPDF
        
        Returns:
            Dict com caminho do arquivo, total e período
        """
        # Nome do arquivo
        nome_arquivo = "memoria_calculo.pdf"
        caminho_completo = self.diretorio_saida / nome_arquivo
        
        # Log suprimido - nível DEBUG
        
        # Salvar total_registros antes de qualquer modificação
        total_registros = len(self.registros_filtrados) if self.registros_filtrados else 0
        
        # Criar PDF com brasão
        pdf = PDFMemoriaCalculo(
            processo_sei=str(self.numero_processo_sei),
            caminho_brasao=self.caminho_brasao
        )
        pdf.add_page()
        
        # === CABEÇALHO ===
        self._desenhar_cabecalho_fpdf(pdf)
        
        # === TÍTULO PRINCIPAL ===
        pdf.set_fill_color(128, 128, 128)
        pdf.set_text_color(255, 255, 255)
        pdf.set_font('Arial', 'B', 12)
        pdf.cell(0, 10, 'PLANILHA DE CALCULO - EXERCICIOS ANTERIORES', 0, 1, 'C', fill=True)
        pdf.ln(5)
        
        # === INFORMAÇÕES DO PROCESSO ===
        self._desenhar_info_processo_fpdf(pdf)
        pdf.ln(5)
        
        # === DADOS DO BENEFICIÁRIO ===
        pdf.set_fill_color(128, 128, 128)
        pdf.set_text_color(255, 255, 255)
        pdf.set_font('Arial', 'B', 11)
        pdf.cell(0, 8, 'Dados do Beneficiario(a)', 0, 1, 'C', fill=True)
        pdf.ln(2)
        
        self._desenhar_info_beneficiario_fpdf(pdf)
        pdf.ln(5)
        
        # === TABELA DE VALORES ===
        pdf.set_fill_color(128, 128, 128)
        pdf.set_text_color(255, 255, 255)
        pdf.set_font('Arial', 'B', 11)
        pdf.cell(0, 8, 'TABELA COM OS VALORES (TOTALIZADOS POR FOLHA)', 0, 1, 'C', fill=True)
        pdf.ln(2)
        
        self._desenhar_tabela_fpdf(pdf)
        
        # === SALVAR ===
        try:
            pdf.output(str(caminho_completo))
            # Log suprimido - nível DEBUG
        except Exception as e:
            self.log("ERRO ao salvar PDF: {0}".format(str(e)), "error")
            raise
        
        return {
            'caminho_pdf': str(caminho_completo),
            'total_calculado': self.total_calculado,
            'periodo_apurado': self._formatar_periodo_extenso(),
            'total_registros': total_registros
        }
    
    def _desenhar_cabecalho_fpdf(self, pdf: FPDF):
        """Desenha cabeçalho do órgão (abaixo do brasão)"""
        # Se tem brasão, deixar espaço para ele (brasão tem ~25mm de altura)
        if self.caminho_brasao and os.path.exists(self.caminho_brasao):
            pdf.ln(30)  # Espaço para o brasão
        
        pdf.set_font('Arial', 'B', 10)
        pdf.set_text_color(0, 0, 0)
        
        linhas = [
            "MINISTERIO DA GESTAO E DA INOVACAO EM SERVICOS PUBLICOS",
            "SECRETARIA DE GESTAO E DESEMPENHO DE PESSOAL",
            "COORDENACAO-GERAL DE SAUDE E PREVIDENCIA DO SERVIDOR",
            "COORDENACAO DE ADICIONAIS, INDENIZACOES E OUTROS BENEFICIOS"
        ]
        
        for linha in linhas:
            pdf.cell(0, 5, linha, 0, 1, 'C')
        
        pdf.ln(3)
    
    def _desenhar_info_processo_fpdf(self, pdf: FPDF):
        """Desenha informações do processo"""
        pdf.set_font('Arial', '', 9)
        pdf.set_text_color(0, 0, 0)
        
        # Usar atributos com fallback para valores padrão
        assunto = getattr(self, 'assunto', 'Exercicios Anteriores - Per Capita')
        objeto_codigo = getattr(self, 'objeto_codigo', '0242')
        objeto_descricao = getattr(self, 'objeto_descricao', 'Per Capita - Saude Suplementar')
        descricao_processo = getattr(self, 'descricao_processo', 
            "Pagamento de Per Capita referente ao período de {0} a {1}".format(
                self.data_inicio.strftime('%d/%m/%Y'),
                self.data_fim.strftime('%d/%m/%Y')
            )
        )
        
        info_processo = [
            ("Assunto:", assunto),
            ("Objeto:", "{0} - {1}".format(objeto_codigo, objeto_descricao)),
            ("Processo SEI:", str(self.numero_processo_sei)),
            ("Descricao:", descricao_processo)
        ]
        
        for label, valor in info_processo:
            pdf.set_font('Arial', 'B', 9)
            pdf.cell(40, 5, label, 0, 0, 'L')
            pdf.set_font('Arial', '', 9)
            pdf.multi_cell(0, 5, valor, 0, 'L')
    
    def _desenhar_info_beneficiario_fpdf(self, pdf: FPDF):
        """Desenha informações do beneficiário"""
        pdf.set_font('Arial', '', 9)
        
        info_beneficiario = [
            ("Nome:", self.nome_beneficiario),
            ("SIAPE:", self.siape),
            ("Situacao:", self.situacao_funcional),
            ("Periodo:", self._formatar_periodo_extenso())
        ]
        
        for label, valor in info_beneficiario:
            pdf.set_font('Arial', 'B', 9)
            pdf.cell(40, 5, label, 0, 0, 'L')
            pdf.set_font('Arial', '', 9)
            pdf.cell(0, 5, valor, 0, 1, 'L')
    
    def _desenhar_tabela_fpdf(self, pdf: FPDF):
        """Desenha tabela de valores"""
        # Larguras das colunas (em mm)
        col_widths = [20, 30, 90, 30]  # FOLHA, COMPETÊNCIA, DENOMINAÇÃO, VALOR
        
        # === CABEÇALHO DA TABELA ===
        pdf.set_fill_color(200, 200, 200)
        pdf.set_text_color(0, 0, 0)
        pdf.set_font('Arial', 'B', 9)
        
        headers = ['FOLHA', 'COMPETENCIA', 'DENOMINACAO', 'VALOR TOTAL']
        for i, header in enumerate(headers):
            pdf.cell(col_widths[i], 8, header, 1, 0, 'C', fill=True)
        pdf.ln()
        
        # === DADOS ===
        pdf.set_font('Arial', '', 9)
        
        for registro in self.registros_filtrados:
            folha = self.MESES_ABREV_TABELA.get(registro['mes_num'], 'XXX')
            competencia = str(registro['ano'])
            denominacao = "PER CAPITA - SAUDE SUPLEMENTAR"
            valor = "{:.2f}".format(registro.get('valor_corrigido', 0.0)).replace('.', ',')
            
            # Verificar quebra de página
            if pdf.get_y() > 240:
                pdf.add_page()
                # Redesenhar cabeçalho da tabela
                pdf.set_fill_color(200, 200, 200)
                pdf.set_font('Arial', 'B', 9)
                for i, header in enumerate(headers):
                    pdf.cell(col_widths[i], 8, header, 1, 0, 'C', fill=True)
                pdf.ln()
                pdf.set_font('Arial', '', 9)
            
            # Linha de dados
            pdf.cell(col_widths[0], 6, folha, 1, 0, 'C')
            pdf.cell(col_widths[1], 6, competencia, 1, 0, 'C')
            pdf.cell(col_widths[2], 6, denominacao, 1, 0, 'L')
            pdf.cell(col_widths[3], 6, valor, 1, 1, 'R')
        
        # === TOTAL ===
        pdf.set_font('Arial', 'B', 10)
        largura_celulas_vazias = sum(col_widths[:3])
        pdf.cell(largura_celulas_vazias, 8, 'TOTAL', 1, 0, 'C')
        
        total_fmt = "{:.2f}".format(self.total_calculado).replace('.', ',')
        pdf.cell(col_widths[3], 8, total_fmt, 1, 1, 'R')
