#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Módulo de formatadores de dados para o pacote INTEGRA.
Fornece classes para normalizar e formatar valores monetários, tempo, CPF, etc.

Autor: Projeto INTEGRA
"""

import re
import unicodedata
from typing import Union, Tuple, Optional


class NormalizadorTexto:
    """
    Normaliza strings removendo acentos, caracteres especiais e padronizando formato.

    Exemplo:
        >>> norm = NormalizadorTexto()
        >>> norm.normalizar("José da Silva")
        'JOSE DA SILVA'
        >>> norm.normalizar(["Araújo", "São Paulo"])
        ['ARAUJO', 'SAO PAULO']
    """

    @staticmethod
    def normalizar(text: Union[str, list]) -> Union[str, list]:
        """
        Normaliza texto ou lista de textos.

        Args:
            text: String ou lista de strings para normalizar

        Returns:
            Texto normalizado ou lista de textos normalizados
        """
        if isinstance(text, list):
            return [NormalizadorTexto._normalizar_string(s) for s in text]
        else:
            return NormalizadorTexto._normalizar_string(text)

    @staticmethod
    def _normalizar_string(text: str) -> str:
        """
        Normaliza uma string individual.

        - Converte para maiúsculas
        - Remove acentos
        - Remove caracteres especiais
        - Mantém apenas letras e espaços
        """
        # Converter para maiúsculas
        text = text.upper()

        # Substituir Ç por C
        text = text.replace('Ç', 'C')

        # Remover acentos usando normalização NFD
        text = ''.join(
            char for char in unicodedata.normalize('NFD', text)
            if unicodedata.category(char) != 'Mn'
        )

        # Remover caracteres especiais (manter apenas letras e espaços)
        text = ''.join(
            char for char in text if char.isalpha() or char.isspace()
        )

        return text


class FormatadorMonetario:
    """
    Formata e normaliza valores monetários.

    Exemplo:
        >>> fmt = FormatadorMonetario()
        >>> fmt.normalizar("R$ 1.234,56")
        '1234.56'
        >>> fmt.formatar(1234.56)
        'R$ 1.234,56'
    """

    @staticmethod
    def normalizar(valor_str: str) -> str:
        """
        Normaliza string monetária para formato numérico (string).

        Args:
            valor_str: String com valor monetário (ex: "R$ 1.234,56")

        Returns:
            String numérica (ex: "1234.56")
        """
        if not valor_str or str(valor_str).strip() == "":
            return "0.00"

        # Remover símbolos monetários e espaços
        caracteres_indesejados = ['R$', '€', '$', '¥', '£', ' ']
        valor_limpo = str(valor_str)

        for caractere in caracteres_indesejados:
            valor_limpo = valor_limpo.replace(caractere, '')

        # Remover tudo exceto dígitos e vírgula/ponto
        valor_limpo = ''.join(c for c in valor_limpo if c.isdigit() or c in '.,')

        # Se tiver vírgula e ponto, assumir formato brasileiro (1.234,56)
        if ',' in valor_limpo and '.' in valor_limpo:
            # Remover pontos (separadores de milhares)
            valor_limpo = valor_limpo.replace('.', '')
            # Substituir vírgula por ponto (decimal)
            valor_limpo = valor_limpo.replace(',', '.')
        # Se tiver apenas vírgula, assumir que é decimal
        elif ',' in valor_limpo:
            valor_limpo = valor_limpo.replace(',', '.')

        try:
            # Converter para float e depois para string com 2 casas decimais
            valor_float = float(valor_limpo) / 100 if '.' not in valor_limpo else float(valor_limpo)
            return f"{valor_float:.2f}"
        except ValueError:
            return "0.00"

    @staticmethod
    def formatar(valor: Union[float, int, str],
                 incluir_simbolo: bool = True,
                 simbolo: str = "R$") -> str:
        """
        Formata valor numérico como moeda brasileira.

        Args:
            valor: Valor numérico
            incluir_simbolo: Se deve incluir o símbolo da moeda
            simbolo: Símbolo da moeda

        Returns:
            String formatada (ex: "R$ 1.234,56")
        """
        try:
            valor_float = float(valor)
        except (ValueError, TypeError):
            valor_float = 0.0

        # Formatar com separadores brasileiros
        valor_formatado = f"{valor_float:,.2f}".replace(',', 'X').replace('.', ',').replace('X', '.')

        if incluir_simbolo:
            return f"{simbolo} {valor_formatado}"
        return valor_formatado

    @staticmethod
    def dividir_para_siape(valor: Union[str, float]) -> Tuple[str, str]:
        """
        Divide valor monetário em parte inteira e decimal para SIAPE.

        Args:
            valor: Valor monetário como string ou float

        Returns:
            Tupla (parte_inteira, parte_decimal)

        Exemplo:
            >>> FormatadorMonetario.dividir_para_siape("R$ 1.234,56")
            ('1234', '56')
        """
        # Normalizar primeiro
        valor_normalizado = FormatadorMonetario.normalizar(str(valor))

        # Separar por ponto decimal
        partes = valor_normalizado.split('.')
        numero_esquerda = partes[0]
        numero_direita = partes[1] if len(partes) > 1 else '00'

        # Garantir que a parte direita tenha 2 dígitos
        numero_direita = numero_direita.ljust(2, '0')[:2]

        return numero_esquerda, numero_direita


class FormatadorTempo:
    """
    Formata tempo em segundos para formato legível.

    Exemplo:
        >>> fmt = FormatadorTempo()
        >>> fmt.formatar(3665)
        '1h 1min 5seg'
        >>> fmt.formatar(125)
        '2min 5seg'
    """

    @staticmethod
    def formatar(tempo_segundos: Union[int, float]) -> str:
        """
        Formata tempo em segundos para formato legível.

        Args:
            tempo_segundos: Tempo total em segundos

        Returns:
            String formatada (ex: "1h 30min 45seg")
        """
        tempo_segundos = int(tempo_segundos)

        horas = tempo_segundos // 3600
        minutos = (tempo_segundos % 3600) // 60
        segundos = tempo_segundos % 60

        if horas > 0:
            return f'{horas}h {minutos}min {segundos}seg'
        elif minutos > 0:
            return f'{minutos}min {segundos}seg'
        else:
            return f'{segundos}seg'

    @staticmethod
    def para_segundos(tempo_str: str) -> int:
        """
        Converte string de tempo formatado para segundos.

        Args:
            tempo_str: String formatada (ex: "1h 30min 45seg")

        Returns:
            Total de segundos
        """
        total = 0

        # Extrair horas
        match_horas = re.search(r'(\d+)h', tempo_str)
        if match_horas:
            total += int(match_horas.group(1)) * 3600

        # Extrair minutos
        match_minutos = re.search(r'(\d+)min', tempo_str)
        if match_minutos:
            total += int(match_minutos.group(1)) * 60

        # Extrair segundos
        match_segundos = re.search(r'(\d+)seg', tempo_str)
        if match_segundos:
            total += int(match_segundos.group(1))

        return total


class FormatadorCPF:
    """
    Formata e valida CPF.

    Exemplo:
        >>> fmt = FormatadorCPF()
        >>> fmt.formatar("12345678901")
        '123.456.789-01'
        >>> fmt.validar("123.456.789-01")
        False
    """

    @staticmethod
    def formatar(cpf: Union[str, int]) -> str:
        """
        Formata CPF no padrão 000.000.000-00.

        Args:
            cpf: CPF como string ou int

        Returns:
            CPF formatado
        """
        # Remover caracteres não numéricos
        cpf_limpo = ''.join(filter(str.isdigit, str(cpf)))

        # Preencher com zeros à esquerda se necessário
        cpf_limpo = cpf_limpo.zfill(11)

        # Formatar
        return f"{cpf_limpo[:3]}.{cpf_limpo[3:6]}.{cpf_limpo[6:9]}-{cpf_limpo[9:]}"

    @staticmethod
    def limpar(cpf: str) -> str:
        """
        Remove formatação do CPF, retornando apenas dígitos.

        Args:
            cpf: CPF formatado

        Returns:
            CPF apenas com dígitos
        """
        return ''.join(filter(str.isdigit, cpf))

    @staticmethod
    def validar(cpf: Union[str, int]) -> bool:
        """
        Valida CPF segundo algoritmo oficial.

        Args:
            cpf: CPF para validar

        Returns:
            True se válido, False caso contrário
        """
        cpf_limpo = FormatadorCPF.limpar(str(cpf))

        # CPF deve ter 11 dígitos
        if len(cpf_limpo) != 11:
            return False

        # CPF não pode ter todos os dígitos iguais
        if len(set(cpf_limpo)) == 1:
            return False

        # Calcular primeiro dígito verificador
        soma = sum(int(cpf_limpo[i]) * (10 - i) for i in range(9))
        resto = soma % 11
        digito1 = 0 if resto < 2 else 11 - resto

        if int(cpf_limpo[9]) != digito1:
            return False

        # Calcular segundo dígito verificador
        soma = sum(int(cpf_limpo[i]) * (11 - i) for i in range(10))
        resto = soma % 11
        digito2 = 0 if resto < 2 else 11 - resto

        if int(cpf_limpo[10]) != digito2:
            return False

        return True


class FormatadorCNPJ:
    """
    Formata e valida CNPJ.

    Exemplo:
        >>> fmt = FormatadorCNPJ()
        >>> fmt.formatar("12345678000195")
        '12.345.678/0001-95'
    """

    @staticmethod
    def formatar(cnpj: Union[str, int]) -> str:
        """
        Formata CNPJ no padrão 00.000.000/0000-00.

        Args:
            cnpj: CNPJ como string ou int

        Returns:
            CNPJ formatado
        """
        cnpj_limpo = ''.join(filter(str.isdigit, str(cnpj)))
        cnpj_limpo = cnpj_limpo.zfill(14)

        return f"{cnpj_limpo[:2]}.{cnpj_limpo[2:5]}.{cnpj_limpo[5:8]}/{cnpj_limpo[8:12]}-{cnpj_limpo[12:]}"

    @staticmethod
    def limpar(cnpj: str) -> str:
        """
        Remove formatação do CNPJ.

        Args:
            cnpj: CNPJ formatado

        Returns:
            CNPJ apenas com dígitos
        """
        return ''.join(filter(str.isdigit, cnpj))

    @staticmethod
    def validar(cnpj: Union[str, int]) -> bool:
        """
        Valida CNPJ segundo algoritmo oficial.

        Args:
            cnpj: CNPJ para validar

        Returns:
            True se válido, False caso contrário
        """
        cnpj_limpo = FormatadorCNPJ.limpar(str(cnpj))

        # CNPJ deve ter 14 dígitos
        if len(cnpj_limpo) != 14:
            return False

        # CNPJ não pode ter todos os dígitos iguais
        if len(set(cnpj_limpo)) == 1:
            return False

        # Calcular primeiro dígito verificador
        pesos1 = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
        soma1 = sum(int(cnpj_limpo[i]) * pesos1[i] for i in range(12))
        digito1 = 0 if soma1 % 11 < 2 else 11 - (soma1 % 11)

        if int(cnpj_limpo[12]) != digito1:
            return False

        # Calcular segundo dígito verificador
        pesos2 = [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
        soma2 = sum(int(cnpj_limpo[i]) * pesos2[i] for i in range(13))
        digito2 = 0 if soma2 % 11 < 2 else 11 - (soma2 % 11)

        if int(cnpj_limpo[13]) != digito2:
            return False

        return True


class ExtratorNumerais:
    """
    Extrai apenas numerais de uma string.

    Exemplo:
        >>> ext = ExtratorNumerais("ABC123XYZ456")
        >>> ext.extrair()
        '123456'
    """

    def __init__(self, texto: str):
        """
        Inicializa com o texto.

        Args:
            texto: Texto contendo numerais
        """
        self.texto = texto

    def extrair(self) -> str:
        """
        Extrai apenas os dígitos do texto.

        Returns:
            String contendo apenas dígitos
        """
        return ''.join(filter(str.isdigit, self.texto))


# Funções de conveniência
def normalizar_texto(texto: Union[str, list]) -> Union[str, list]:
    """Atalho para NormalizadorTexto.normalizar()"""
    return NormalizadorTexto.normalizar(texto)


def formatar_moeda(valor: Union[float, int, str], simbolo: str = "R$") -> str:
    """Atalho para FormatadorMonetario.formatar()"""
    return FormatadorMonetario.formatar(valor, incluir_simbolo=True, simbolo=simbolo)


def normalizar_moeda(valor_str: str) -> str:
    """Atalho para FormatadorMonetario.normalizar()"""
    return FormatadorMonetario.normalizar(valor_str)


def formatar_tempo(segundos: Union[int, float]) -> str:
    """Atalho para FormatadorTempo.formatar()"""
    return FormatadorTempo.formatar(segundos)


def formatar_cpf(cpf: Union[str, int]) -> str:
    """Atalho para FormatadorCPF.formatar()"""
    return FormatadorCPF.formatar(cpf)


def validar_cpf(cpf: Union[str, int]) -> bool:
    """Atalho para FormatadorCPF.validar()"""
    return FormatadorCPF.validar(cpf)


def formatar_cnpj(cnpj: Union[str, int]) -> str:
    """Atalho para FormatadorCNPJ.formatar()"""
    return FormatadorCNPJ.formatar(cnpj)


def validar_cnpj(cnpj: Union[str, int]) -> bool:
    """Atalho para FormatadorCNPJ.validar()"""
    return FormatadorCNPJ.validar(cnpj)


# Testes
if __name__ == "__main__":
    print("=== Teste de Formatadores INTEGRA ===\n")

    # Teste NormalizadorTexto
    print("1. Normalizador de Texto:")
    print(f"   'José da Silva' → '{normalizar_texto('José da Silva')}'")
    print(f"   ['São Paulo', 'Araújo'] → {normalizar_texto(['São Paulo', 'Araújo'])}\n")

    # Teste FormatadorMonetario
    print("2. Formatador Monetário:")
    print(f"   'R$ 1.234,56' → '{normalizar_moeda('R$ 1.234,56')}'")
    print(f"   1234.56 → '{formatar_moeda(1234.56)}'")
    print(f"   Dividir 1234.56 → {FormatadorMonetario.dividir_para_siape(1234.56)}\n")

    # Teste FormatadorTempo
    print("3. Formatador de Tempo:")
    print(f"   3665 segundos → '{formatar_tempo(3665)}'")
    print(f"   125 segundos → '{formatar_tempo(125)}'")
    print(f"   45 segundos → '{formatar_tempo(45)}'\n")

    # Teste FormatadorCPF
    print("4. Formatador de CPF:")
    cpf_teste = "12345678901"
    print(f"   '{cpf_teste}' → '{formatar_cpf(cpf_teste)}'")
    print(f"   Válido? {validar_cpf(cpf_teste)}")
    cpf_valido = "11144477735"  # CPF válido para teste
    print(f"   '{cpf_valido}' → '{formatar_cpf(cpf_valido)}'")
    print(f"   Válido? {validar_cpf(cpf_valido)}\n")

    # Teste FormatadorCNPJ
    print("5. Formatador de CNPJ:")
    cnpj_teste = "12345678000195"
    print(f"   '{cnpj_teste}' → '{formatar_cnpj(cnpj_teste)}'")
    print(f"   Válido? {validar_cnpj(cnpj_teste)}\n")

    # Teste ExtratorNumerais
    print("6. Extrator de Numerais:")
    texto_teste = "ABC123XYZ456"
    extrator = ExtratorNumerais(texto_teste)
    print(f"   '{texto_teste}' → '{extrator.extrair()}'")

    print("\n=== Testes concluídos ===")