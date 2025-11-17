#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Módulo de geradores de documentos para o pacote INTEGRA.
Gera documentos oficiais formatados em PDF para processos governamentais.

Autor: Projeto INTEGRA
"""

import os
from textwrap import wrap
from typing import Optional
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas


class GeradorDocumentoBase:
    """
    Classe base para geradores de documentos PDF.

    Fornece métodos comuns para formatação e geração de PDFs oficiais.
    """

    def __init__(self, caminho_imagem_brasao: Optional[str] = None):
        """
        Inicializa o gerador.

        Args:
            caminho_imagem_brasao: Caminho para imagem do brasão (opcional)
        """
        self.caminho_imagem = caminho_imagem_brasao

    def _desenhar_brasao(self, c: canvas.Canvas, x: int, y: int,
                         largura: int = 60, altura: int = 60):
        """
        Desenha o brasão da república no documento.

        Args:
            c: Canvas do ReportLab
            x, y: Coordenadas
            largura, altura: Dimensões da imagem
        """
        if self.caminho_imagem and os.path.exists(self.caminho_imagem):
            c.drawImage(self.caminho_imagem, x, y, width=largura, height=altura)

    def _desenhar_cabecalho_padrao(self, c: canvas.Canvas, x: int, y: int) -> int:
        """
        Desenha cabeçalho padrão do governo.

        Args:
            c: Canvas do ReportLab
            x, y: Coordenadas iniciais

        Returns:
            int: Posição Y após o cabeçalho
        """
        c.setFont("Helvetica-Bold", 12)

        linhas = [
            "MINISTÉRIO DA GESTÃO E DA INOVAÇÃO EM SERVIÇOS PÚBLICOS",
            "Secretaria de Gestão de Pessoas",
            "Diretoria de Centralização de Serviços de Inativos Pensionistas e Órgãos Extintos",
            "Coordenação-Geral de Pagamentos",
            "Coordenação de Pagamentos de Aposentadorias e Pensões",
            "Setor de Exercícios Anteriores"
        ]

        for linha in linhas:
            c.drawString(x, y, linha)
            y -= 15

        return y

    def _ajustar_tamanho_fonte(self, c: canvas.Canvas, texto: str,
                               largura_maxima: int, tamanho_max: int = 12,
                               tamanho_min: int = 10, fonte: str = 'Helvetica') -> int:
        """
        Ajusta tamanho da fonte para caber no espaço.

        Args:
            c: Canvas
            texto: Texto a ser ajustado
            largura_maxima: Largura máxima disponível
            tamanho_max: Tamanho máximo da fonte
            tamanho_min: Tamanho mínimo da fonte
            fonte: Nome da fonte

        Returns:
            int: Tamanho de fonte ajustado
        """
        tamanho = tamanho_max
        c.setFont(fonte, tamanho)

        while c.stringWidth(texto, fonte, tamanho) > largura_maxima and tamanho > tamanho_min:
            tamanho -= 1
            c.setFont(fonte, tamanho)

        return max(tamanho, tamanho_min)

    def _centralizar_texto(self, c: canvas.Canvas, texto: str, y: int,
                           largura_pagina: float, tamanho_fonte: int,
                           fonte: str = 'Helvetica'):
        """
        Centraliza texto na página.

        Args:
            c: Canvas
            texto: Texto a centralizar
            y: Posição Y
            largura_pagina: Largura da página
            tamanho_fonte: Tamanho da fonte
            fonte: Nome da fonte
        """
        largura_texto = c.stringWidth(texto, fonte, tamanho_fonte)
        x = (largura_pagina - largura_texto) / 2
        c.drawString(x, y, texto)

    def _justificar_texto(self, c: canvas.Canvas, texto: str,
                          x: int, y: int, max_width: int,
                          font_size: int) -> int:
        """
        Justifica texto respeitando largura máxima.

        Args:
            c: Canvas
            texto: Texto a justificar
            x, y: Coordenadas iniciais
            max_width: Largura máxima
            font_size: Tamanho da fonte

        Returns:
            int: Posição Y final
        """
        linhas = wrap(texto, 80)

        for i, linha in enumerate(linhas):
            palavras = linha.split()

            # Não justificar última linha ou linha com uma palavra
            if len(palavras) <= 1 or i == len(linhas) - 1:
                c.drawString(x, y, linha)
                y -= font_size * 1.2
                continue

            espaco_normal = c.stringWidth(" ", "Helvetica", font_size)
            largura_palavras = sum([c.stringWidth(p, "Helvetica", font_size) for p in palavras])
            espaco_total = max_width - largura_palavras
            espaco_adicional = espaco_total / (len(palavras) - 1) - espaco_normal

            x_temp = x
            for palavra in palavras[:-1]:
                c.drawString(x_temp, y, palavra)
                x_temp += c.stringWidth(palavra, "Helvetica", font_size) + espaco_normal + espaco_adicional

            c.drawString(x_temp, y, palavras[-1])
            y -= font_size * 1.2

        return y

    def _formatar_cpf(self, cpf: str) -> str:
        """
        Formata CPF no padrão 000.000.000-00.

        Args:
            cpf: CPF como string

        Returns:
            str: CPF formatado
        """
        cpf_limpo = ''.join(filter(str.isdigit, str(cpf)))
        cpf_preenchido = cpf_limpo.zfill(11)
        return f"{cpf_preenchido[:3]}.{cpf_preenchido[3:6]}.{cpf_preenchido[6:9]}-{cpf_preenchido[9:]}"


class GeradorDeclaracaoNaoAjuizamento(GeradorDocumentoBase):
    """
    Gera declaração de não ajuizamento de ação.

    Exemplo:
        >>> gerador = GeradorDeclaracaoNaoAjuizamento(
        ...     "João da Silva", "12345678901", "00001.000000/2024-00"
        ... )
        >>> caminho = gerador.gerar()
    """

    def __init__(self, nome_beneficiario: str, cpf: str,
                 processo: str, caminho_imagem_brasao: Optional[str] = None,
                 pasta_saida: str = "pdfs"):
        """
        Inicializa o gerador.

        Args:
            nome_beneficiario: Nome completo do beneficiário
            cpf: CPF do beneficiário
            processo: Número do processo SEI
            caminho_imagem_brasao: Caminho para imagem do brasão
            pasta_saida: Pasta onde salvar o PDF
        """
        super().__init__(caminho_imagem_brasao)
        self.nome_beneficiario = nome_beneficiario
        self.cpf = cpf
        self.processo = processo
        self.pasta_saida = pasta_saida

    def gerar(self) -> str:
        """
        Gera o PDF da declaração.

        Returns:
            str: Caminho completo do arquivo gerado
        """
        # Criar pasta se não existir
        os.makedirs(self.pasta_saida, exist_ok=True)

        # Nome do arquivo
        nome_arquivo = f"{self.nome_beneficiario.replace(' ', '_')}_{self.processo.replace('/', '_')}.pdf"
        caminho_completo = os.path.join(self.pasta_saida, nome_arquivo)

        # Criar canvas
        c = canvas.Canvas(caminho_completo, pagesize=letter)

        # Desenhar brasão
        self._desenhar_brasao(c, 42, 650)

        # Desenhar cabeçalho
        y_atual = self._desenhar_cabecalho_padrao(c, 110, 710)

        # Título
        c.setFont("Helvetica-Bold", 14)
        y_atual = 590
        c.drawString(250, y_atual, "DECLARAÇÃO")

        # Corpo do texto
        c.setFont("Helvetica", 12)
        y_atual = 540

        texto = (
            f"Eu {self.nome_beneficiario}, CPF nº {self._formatar_cpf(self.cpf)} "
            f"declaro para os devidos fins de cumprimento da Portaria Conjunta nº 2 "
            f"de 30 de novembro de 2012 do então Ministério do Planejamento Orçamento "
            f"e Gestão que não ajuizei e não ajuizarei ação judicial pleiteando a mesma "
            f"vantagem no curso do processo administrativo de pagamento de exercícios anteriores "
            f"de nº SEI {self.processo} com vistas a receber administrativamente o montante "
            f"a que faço jus na forma de pagamento de exercícios anteriores."
        )

        # Ajustar fonte se necessário
        tamanho_fonte = self._ajustar_tamanho_fonte(c, texto, 460, 12)
        c.setFont("Helvetica", tamanho_fonte)

        # Justificar texto
        y_atual = self._justificar_texto(c, texto, 72, y_atual, 460, tamanho_fonte)

        # Local e data
        y_atual -= 40
        c.drawString(72, y_atual, "Local: _____________________________ Data: ____/____/____")

        # Linha para assinatura
        y_atual -= 50
        c.line(100, y_atual, 500, y_atual)

        # Nome para assinatura
        y_atual -= 20
        self._centralizar_texto(c, self.nome_beneficiario, y_atual, letter[0], tamanho_fonte)

        c.save()

        return caminho_completo


class GeradorTermoCiencia(GeradorDocumentoBase):
    """
    Gera termo de ciência para desconto em folha.

    Exemplo:
        >>> gerador = GeradorTermoCiencia(
        ...     "Maria Santos", "98765432100", "00002.000000/2024-00", "12345678"
        ... )
        >>> caminho = gerador.gerar()
    """

    def __init__(self, nome_beneficiario: str, cpf: str,
                 processo: str, matricula: str,
                 caminho_imagem_brasao: Optional[str] = None,
                 pasta_saida: str = "pdfs"):
        """
        Inicializa o gerador.

        Args:
            nome_beneficiario: Nome completo do beneficiário
            cpf: CPF do beneficiário
            processo: Número do processo SEI
            matricula: Matrícula SIAPE
            caminho_imagem_brasao: Caminho para imagem do brasão
            pasta_saida: Pasta onde salvar o PDF
        """
        super().__init__(caminho_imagem_brasao)
        self.nome_beneficiario = nome_beneficiario
        self.cpf = cpf
        self.processo = processo
        self.matricula = matricula
        self.pasta_saida = pasta_saida

    def gerar(self) -> str:
        """
        Gera o PDF do termo de ciência.

        Returns:
            str: Caminho completo do arquivo gerado
        """
        # Criar pasta se não existir
        os.makedirs(self.pasta_saida, exist_ok=True)

        # Nome do arquivo
        nome_arquivo = f"Termo_{self.nome_beneficiario.replace(' ', '_')}_{self.processo.replace('/', '_')}.pdf"
        caminho_completo = os.path.join(self.pasta_saida, nome_arquivo)

        # Criar canvas
        c = canvas.Canvas(caminho_completo, pagesize=letter)

        # Desenhar brasão
        self._desenhar_brasao(c, 42, 650)

        # Desenhar cabeçalho
        c.setFont("Helvetica-Bold", 12)
        y_atual = 710
        c.drawString(110, y_atual, "MINISTÉRIO DA GESTÃO E DA INOVAÇÃO EM SERVIÇOS PÚBLICOS")
        y_atual -= 15
        c.drawString(110, y_atual, "Secretaria de Gestão de Pessoas")
        y_atual -= 15
        c.drawString(110, y_atual, "Diretoria de Centralização de Serviços de Inativos Pensionistas e Órgãos Extintos")
        y_atual -= 15
        c.drawString(110, y_atual, "Coordenação-Geral de Pagamentos")

        # Título
        c.setFont("Helvetica-Bold", 14)
        y_atual = 590
        c.drawString(250, y_atual, "Termo de Ciência")

        # Corpo do texto
        c.setFont("Helvetica", 12)
        y_atual = 540

        texto = (
            f"Eu {self.nome_beneficiario}, CPF nº {self._formatar_cpf(self.cpf)}, "
            f"matrícula SIAPE {self.matricula}, concordo com a implantação do desconto "
            f"relacionado ao processo administrativo {self.processo} de reposição ao erário "
            f"especificado nos autos, no valor correspondente a 10% do meu vencimento bruto, "
            f"nos termos do Art. 46 da lei 8112/90."
        )

        # Ajustar fonte
        tamanho_fonte = self._ajustar_tamanho_fonte(c, texto, 460, 12)
        c.setFont("Helvetica", tamanho_fonte)

        # Justificar texto
        y_atual = self._justificar_texto(c, texto, 72, y_atual, 460, tamanho_fonte)

        # Local e data
        y_atual -= 40
        c.drawString(72, y_atual, "Local: _____________________________ Data: ____/____/____")

        # Linha para assinatura
        y_atual -= 50
        c.line(100, y_atual, 500, y_atual)

        # Nome para assinatura
        y_atual -= 20
        self._centralizar_texto(c, self.nome_beneficiario, y_atual, letter[0], tamanho_fonte)

        c.save()

        return caminho_completo


# Funções de conveniência
def gerar_declaracao_nao_ajuizamento(nome: str, cpf: str, processo: str,
                                     pasta_saida: str = "pdfs",
                                     caminho_brasao: Optional[str] = None) -> str:
    """
    Atalho para gerar declaração de não ajuizamento.

    Args:
        nome: Nome do beneficiário
        cpf: CPF
        processo: Número do processo
        pasta_saida: Pasta de saída
        caminho_brasao: Caminho da imagem do brasão

    Returns:
        str: Caminho do arquivo gerado
    """
    gerador = GeradorDeclaracaoNaoAjuizamento(nome, cpf, processo, caminho_brasao, pasta_saida)
    return gerador.gerar()


def gerar_termo_ciencia(nome: str, cpf: str, processo: str, matricula: str,
                        pasta_saida: str = "pdfs",
                        caminho_brasao: Optional[str] = None) -> str:
    """
    Atalho para gerar termo de ciência.

    Args:
        nome: Nome do beneficiário
        cpf: CPF
        processo: Número do processo
        matricula: Matrícula SIAPE
        pasta_saida: Pasta de saída
        caminho_brasao: Caminho da imagem do brasão

    Returns:
        str: Caminho do arquivo gerado
    """
    gerador = GeradorTermoCiencia(nome, cpf, processo, matricula, caminho_brasao, pasta_saida)
    return gerador.gerar()


# Testes
if __name__ == "__main__":
    print("=== Teste de Geradores de Documentos INTEGRA ===\n")

    print("1. Gerador de Declaração de Não Ajuizamento:")
    print("   Uso: gerar_declaracao_nao_ajuizamento('Nome', 'CPF', 'Processo')\n")

    print("2. Gerador de Termo de Ciência:")
    print("   Uso: gerar_termo_ciencia('Nome', 'CPF', 'Processo', 'Matrícula')\n")

    # Teste real (comentado)
    # caminho = gerar_declaracao_nao_ajuizamento(
    #     "João da Silva Teste",
    #     "12345678901",
    #     "00001.000000/2024-00"
    # )
    # print(f"Arquivo gerado: {caminho}")

    print("=== Testes concluídos ===")