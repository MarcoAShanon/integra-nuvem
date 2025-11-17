#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Módulo de utilitários de datas para o pacote INTEGRA.
Fornece classes para extrair, validar e manipular datas em diversos formatos.

Autor: Projeto INTEGRA
"""

import re
from datetime import datetime, date, timedelta
from typing import Union, Tuple, Optional, List


class ExtratorAnoMes:
    """
    Extrai ano e mês de datas em diversos formatos.

    Exemplo:
        >>> extrator = ExtratorAnoMes("15/03/2024")
        >>> extrator.extrair()
        (2024, 'MAR')
        >>> extrator = ExtratorAnoMes(date(2024, 3, 15))
        >>> extrator.extrair()
        (2024, 'MAR')
    """

    MESES_ABREV = ['JAN', 'FEV', 'MAR', 'ABR', 'MAI', 'JUN',
                   'JUL', 'AGO', 'SET', 'OUT', 'NOV', 'DEZ']

    def __init__(self, data: Union[str, date, datetime]):
        """
        Inicializa com uma data.

        Args:
            data: Data como string, date ou datetime
        """
        self.data = data

    def _limpar_e_validar_data(self, data_str: str) -> str:
        """
        Limpa e valida string de data.

        Args:
            data_str: String contendo a data

        Returns:
            String limpa e validada
        """
        # Remover espaços e caracteres extras
        data_limpa = re.sub(r'\s+', '', data_str)

        # Verificar se contém apenas números e separadores válidos
        if not re.match(r'^[\d/\-]+$', data_limpa):
            raise ValueError(f"Data contém caracteres inválidos: {data_str}")

        return data_limpa

    def _detectar_formato_data(self, data_str: str) -> str:
        """
        Detecta automaticamente o formato da string de data.

        Args:
            data_str: String com a data

        Returns:
            String com o formato strptime
        """
        data_limpa = self._limpar_e_validar_data(data_str)

        # Formato brasileiro: DD/MM/YYYY
        if re.match(r'^\d{1,2}/\d{1,2}/\d{4}$', data_limpa):
            return '%d/%m/%Y'

        # Formato brasileiro com ano abreviado: DD/MM/YY
        elif re.match(r'^\d{1,2}/\d{1,2}/\d{2}$', data_limpa):
            return '%d/%m/%y'

        # Formato ISO: YYYY-MM-DD
        elif re.match(r'^\d{4}-\d{1,2}-\d{1,2}$', data_limpa):
            return '%Y-%m-%d'

        else:
            raise ValueError(f"Formato de data não reconhecido: {data_str}")

    def extrair(self) -> Tuple[int, str]:
        """
        Extrai ano e mês da data.

        Returns:
            Tupla (ano, mes_abreviado)

        Raises:
            TypeError: Se o tipo não for suportado
            ValueError: Se o formato não for reconhecido
        """
        try:
            if isinstance(self.data, str):
                formato = self._detectar_formato_data(self.data)
                data_obj = datetime.strptime(self.data, formato)
                ano = data_obj.year
                mes_num = data_obj.month

            elif isinstance(self.data, (date, datetime)):
                ano = self.data.year
                mes_num = self.data.month

            else:
                raise TypeError(
                    "O argumento deve ser uma string ou um objeto date/datetime"
                )

            mes_str = self.MESES_ABREV[mes_num - 1]

            return ano, mes_str

        except ValueError as e:
            raise ValueError(f"Erro ao processar data '{self.data}': {e}")


class AnalisadorPeriodo:
    """
    Analisa períodos de datas em formato mês/ano.

    Exemplo:
        >>> analisador = AnalisadorPeriodo({'jan2023': 100, 'fev2023': 200})
        >>> inicio, fim = analisador.obter_limites()
        >>> print(inicio, fim)
        'jan2023' 'fev2023'
    """

    def __init__(self, dados_dict: dict):
        """
        Inicializa com dicionário de dados.

        Args:
            dados_dict: Dicionário com chaves no formato mesAno
        """
        self.dados_dict = dados_dict

    def obter_limites(self) -> Tuple[Optional[str], Optional[str]]:
        """
        Retorna o primeiro e último período do dicionário.

        Returns:
            Tupla (primeiro_periodo, ultimo_periodo)
        """
        # Filtrar chaves que não começam com prefixos especiais
        chaves_regulares = [
            key for key in self.dados_dict.keys()
            if not key.startswith(('Grat_', 'Total_', '_'))
        ]

        if not chaves_regulares:
            return None, None

        primeiro = chaves_regulares[0]
        ultimo = chaves_regulares[-1]

        return primeiro, ultimo


class ValidadorSequenciaMesAno:
    """
    Valida se uma sequência de meses/anos está correta e ordenada.

    Exemplo:
        >>> meses = ['JAN', 'FEV', 'MAR']
        >>> anos = ['2023', '2023', '2023']
        >>> validador = ValidadorSequenciaMesAno(meses, anos)
        >>> validador.validar()
        'Sequência correta.'
    """

    MESES = ['JAN', 'FEV', 'MAR', 'ABR', 'MAI', 'JUN',
             'JUL', 'AGO', 'SET', 'OUT', 'NOV', 'DEZ']

    def __init__(self, lista_meses: List[str], lista_anos: List[Union[str, int]]):
        """
        Inicializa com listas de meses e anos.

        Args:
            lista_meses: Lista de meses abreviados (ex: ['JAN', 'FEV'])
            lista_anos: Lista de anos (ex: ['2023', '2023'])
        """
        self.lista_meses = lista_meses
        self.lista_anos = [int(ano) for ano in lista_anos]

    def validar(self) -> str:
        """
        Valida a sequência de meses e anos.

        Returns:
            String com resultado da validação
        """
        # Verificar se as listas têm o mesmo tamanho
        if len(self.lista_meses) != len(self.lista_anos):
            return "As listas não têm o mesmo tamanho."

        # Validar cada mês
        for mes in self.lista_meses:
            if mes not in self.MESES:
                return f"Erro de digitação no mês: {mes}."

        # Validar cada ano
        for ano in self.lista_anos:
            if not (1900 <= ano <= 2100):
                return f"Erro de digitação no ano: {ano}."

        # Verificar sequência lógica
        for i in range(1, len(self.lista_meses)):
            indice_mes_atual = self.MESES.index(self.lista_meses[i])
            indice_mes_anterior = self.MESES.index(self.lista_meses[i - 1])
            ano_atual = self.lista_anos[i]
            ano_anterior = self.lista_anos[i - 1]

            # Verificar se sequência é válida
            if ano_atual < ano_anterior:
                return f"Erro detectado entre {self.lista_meses[i - 1]} {ano_anterior} e {self.lista_meses[i]} {ano_atual}."

            if ano_atual == ano_anterior:
                if indice_mes_atual <= indice_mes_anterior:
                    return f"Erro detectado entre {self.lista_meses[i - 1]} {ano_anterior} e {self.lista_meses[i]} {ano_atual}."

            # Se mudou de ano, deve ser janeiro
            if ano_atual != ano_anterior:
                if indice_mes_atual != 0:
                    return f"Erro detectado entre {self.lista_meses[i - 1]} {ano_anterior} e {self.lista_meses[i]} {ano_atual}."

        return "Sequência correta."


class CalculadorPeriodo:
    """
    Calcula períodos e diferenças entre datas.

    Exemplo:
        >>> calc = CalculadorPeriodo('jan', '2020', 'mar', '2025')
        >>> calc.eh_maior_que_5_anos()
        True
    """

    MESES_NUM = {
        'jan': 1, 'fev': 2, 'mar': 3, 'abr': 4, 'mai': 5, 'jun': 6,
        'jul': 7, 'ago': 8, 'set': 9, 'out': 10, 'nov': 11, 'dez': 12
    }

    def __init__(self, mes_inicial: str, ano_inicial: Union[str, int],
                 mes_final: str, ano_final: Union[str, int]):
        """
        Inicializa com período inicial e final.

        Args:
            mes_inicial: Mês inicial abreviado (ex: 'jan')
            ano_inicial: Ano inicial
            mes_final: Mês final abreviado (ex: 'dez')
            ano_final: Ano final
        """
        self.mes_inicial = mes_inicial.lower()
        self.ano_inicial = int(ano_inicial)
        self.mes_final = mes_final.lower()
        self.ano_final = int(ano_final)

    def calcular_total_meses(self) -> int:
        """
        Calcula o total de meses entre as datas.

        Returns:
            Total de meses (inclusive)
        """
        mes_inicial_num = self.MESES_NUM.get(self.mes_inicial, 1)
        mes_final_num = self.MESES_NUM.get(self.mes_final, 1)

        total_meses = (self.ano_final - self.ano_inicial) * 12 + \
                      (mes_final_num - mes_inicial_num) + 1

        return total_meses

    def eh_maior_que_5_anos(self) -> bool:
        """
        Verifica se o período é maior que 5 anos (62 meses).

        Returns:
            True se maior ou igual a 62 meses
        """
        return self.calcular_total_meses() >= 62

    def eh_maior_que_anos(self, anos: int) -> bool:
        """
        Verifica se o período é maior que N anos.

        Args:
            anos: Número de anos para comparação

        Returns:
            True se maior ou igual
        """
        return self.calcular_total_meses() >= (anos * 12)

    def obter_info_periodo(self) -> dict:
        """
        Obtém informações detalhadas sobre o período.

        Returns:
            Dicionário com informações
        """
        total_meses = self.calcular_total_meses()
        anos_completos = total_meses // 12
        meses_restantes = total_meses % 12

        return {
            'total_meses': total_meses,
            'anos_completos': anos_completos,
            'meses_restantes': meses_restantes,
            'maior_5_anos': self.eh_maior_que_5_anos(),
            'periodo_formatado': f"{self.mes_inicial}/{self.ano_inicial} até {self.mes_final}/{self.ano_final}"
        }


class ExtratorDados:
    """
    Extrai dados estruturados de dicionários no formato mesAno.

    Exemplo:
        >>> dados = {'jan2023': 100, 'fev2023': 200}
        >>> extrator = ExtratorDados(dados)
        >>> meses, anos, valores = extrator.extrair()
    """

    MESES_CONV = {
        'jan': 'JAN', 'fev': 'FEV', 'mar': 'MAR', 'abr': 'ABR',
        'mai': 'MAI', 'jun': 'JUN', 'jul': 'JUL', 'ago': 'AGO',
        'set': 'SET', 'out': 'OUT', 'nov': 'NOV', 'dez': 'DEZ'
    }

    def __init__(self, dados_dict: dict):
        """
        Inicializa com dicionário de dados.

        Args:
            dados_dict: Dicionário no formato {'mesAno': valor}
        """
        self.dados_dict = dados_dict

    def extrair(self) -> Tuple[List[str], List[str], List]:
        """
        Extrai listas de meses, anos e valores.

        Returns:
            Tupla (lista_meses, lista_anos, lista_valores)
        """
        meses = []
        anos = []
        valores = []

        for chave, valor in self.dados_dict.items():
            # Ignorar chaves especiais
            if chave.startswith(('Grat_', 'Total_', '_')):
                continue

            # Separar mês e ano
            # Formato esperado: mes2023 ou mes23
            mes_parte = chave[:3].lower()
            ano_parte = chave[3:]

            # Converter mês
            mes_convertido = self.MESES_CONV.get(mes_parte, mes_parte.upper())
            meses.append(mes_convertido)

            # Normalizar ano para 4 dígitos
            if len(ano_parte) == 2:
                ano_int = int(ano_parte)
                if ano_int > 50:
                    ano_parte = '19' + ano_parte
                else:
                    ano_parte = '20' + ano_parte

            anos.append(ano_parte)
            valores.append(valor)

        return meses, anos, valores


class ConversorMesAnoData:
    """
    Converte strings mes/ano para objetos datetime.

    Exemplo:
        >>> conv = ConversorMesAnoData()
        >>> data = conv.converter("JAN/2024")
        >>> print(data)
        2024-01-01 00:00:00
    """

    MESES = {
        'JAN': 1, 'FEV': 2, 'MAR': 3, 'ABR': 4, 'MAI': 5, 'JUN': 6,
        'JUL': 7, 'AGO': 8, 'SET': 9, 'OUT': 10, 'NOV': 11, 'DEZ': 12
    }

    @staticmethod
    def converter(mes_ano_str: str) -> Optional[datetime]:
        """
        Converte string MES/ANO para datetime.

        Args:
            mes_ano_str: String no formato "MES/ANO" ou "MESANO"

        Returns:
            Objeto datetime ou None se inválido
        """
        if not mes_ano_str or str(mes_ano_str).lower() == 'nan':
            return None

        try:
            # Verificar se tem barra separando mês e ano
            if '/' in mes_ano_str:
                mes, ano = mes_ano_str.split('/')
            else:
                # Formato MESANO (ex: OUT2022)
                mes = mes_ano_str[:3].upper()
                ano = mes_ano_str[3:]

            # Normalizar ano para 4 dígitos
            if len(ano) == 2:
                ano_int = int(ano)
                if ano_int > 50:
                    ano = '19' + ano
                else:
                    ano = '20' + ano

            # Obter número do mês
            mes_num = ConversorMesAnoData.MESES.get(mes.upper())
            if mes_num is None:
                return None

            return datetime(int(ano), mes_num, 1)

        except (ValueError, AttributeError):
            return None

    @staticmethod
    def formatar(data: datetime, com_barra: bool = True) -> str:
        """
        Formata datetime para string MES/ANO.

        Args:
            data: Objeto datetime
            com_barra: Se deve incluir barra separadora

        Returns:
            String formatada
        """
        meses_inv = {v: k for k, v in ConversorMesAnoData.MESES.items()}
        mes_str = meses_inv[data.month]

        if com_barra:
            return f"{mes_str}/{data.year}"
        else:
            return f"{mes_str}{data.year}"


# Funções de conveniência
def extrair_ano_mes(data: Union[str, date, datetime]) -> Tuple[int, str]:
    """Atalho para ExtratorAnoMes"""
    return ExtratorAnoMes(data).extrair()


def validar_sequencia_mes_ano(meses: List[str], anos: List[Union[str, int]]) -> str:
    """Atalho para ValidadorSequenciaMesAno"""
    return ValidadorSequenciaMesAno(meses, anos).validar()


def calcular_periodo(mes_ini: str, ano_ini: Union[str, int],
                     mes_fim: str, ano_fim: Union[str, int]) -> dict:
    """Atalho para CalculadorPeriodo.obter_info_periodo()"""
    return CalculadorPeriodo(mes_ini, ano_ini, mes_fim, ano_fim).obter_info_periodo()


# Testes
if __name__ == "__main__":
    print("=== Teste de Utilitários de Datas INTEGRA ===\n")

    # Teste ExtratorAnoMes
    print("1. Extrator de Ano e Mês:")
    ano, mes = extrair_ano_mes("15/03/2024")
    print(f"   '15/03/2024' → Ano: {ano}, Mês: {mes}")
    ano, mes = extrair_ano_mes(date.today())
    print(f"   Hoje → Ano: {ano}, Mês: {mes}\n")

    # Teste AnalisadorPeriodo
    print("2. Analisador de Período:")
    dados = {'jan2023': 100, 'fev2023': 200, 'mar2023': 300}
    analisador = AnalisadorPeriodo(dados)
    inicio, fim = analisador.obter_limites()
    print(f"   Dados: {list(dados.keys())}")
    print(f"   Período: {inicio} até {fim}\n")

    # Teste ValidadorSequenciaMesAno
    print("3. Validador de Sequência:")
    meses = ['JAN', 'FEV', 'MAR']
    anos = ['2023', '2023', '2023']
    resultado = validar_sequencia_mes_ano(meses, anos)
    print(f"   Sequência: {meses} / {anos}")
    print(f"   Resultado: {resultado}\n")

    # Teste CalculadorPeriodo
    print("4. Calculador de Período:")
    info = calcular_periodo('jan', '2020', 'mar', '2025')
    print(f"   Período: {info['periodo_formatado']}")
    print(f"   Total de meses: {info['total_meses']}")
    print(f"   Anos completos: {info['anos_completos']} anos e {info['meses_restantes']} meses")
    print(f"   Maior que 5 anos? {info['maior_5_anos']}\n")

    # Teste ExtratorDados
    print("5. Extrator de Dados:")
    dados_teste = {'jan2023': 100, 'fev2023': 200, 'mar2023': 300}
    extrator = ExtratorDados(dados_teste)
    meses_ext, anos_ext, valores_ext = extrator.extrair()
    print(f"   Dados: {dados_teste}")
    print(f"   Meses: {meses_ext}")
    print(f"   Anos: {anos_ext}")
    print(f"   Valores: {valores_ext}\n")

    # Teste ConversorMesAnoData
    print("6. Conversor Mês/Ano para Data:")
    conv = ConversorMesAnoData()
    data_conv = conv.converter("JAN/2024")
    print(f"   'JAN/2024' → {data_conv}")
    print(f"   Data atual formatada → {conv.formatar(datetime.now())}")

    print("\n=== Testes concluídos ===")