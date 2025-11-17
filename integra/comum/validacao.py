# -*- coding: utf-8 -*-
"""
Módulo de validação de dados comuns em sistemas governamentais brasileiros
"""

import re
from datetime import datetime
from typing import Optional


class Validador:
    """
    Classe com métodos de validação de dados brasileiros

    Inclui validações para:
    - CPF
    - CNPJ
    - Matrícula SIAPE
    - Número de processo
    - Datas e períodos
    - E-mail
    """

    # Mapeamento de situações funcionais para quantidade de dígitos esperados
    SITUACOES_SIAPE = {
        'aposentado': 7,
        'aposentada': 7,
        'instituidor': 7,
        'instituidora': 7,
        'pensionista': 8,
    }

    # Mapeamento mês -> número
    MESES = {
        'jan': 1, 'fev': 2, 'mar': 3, 'abr': 4,
        'mai': 5, 'jun': 6, 'jul': 7, 'ago': 8,
        'set': 9, 'out': 10, 'nov': 11, 'dez': 12
    }

    @staticmethod
    def _normalizar_situacao_funcional(situacao: str) -> str:
        """
        Normaliza a situação funcional para comparação.

        Args:
            situacao: Situação funcional (com qualquer capitalização)

        Returns:
            Situação normalizada em minúsculas e sem espaços extras
        """
        return situacao.strip().lower()

    @staticmethod
    def _obter_digitos_esperados(situacao_funcional: str) -> Optional[int]:
        """
        Obtém a quantidade de dígitos esperados para uma situação funcional.

        Args:
            situacao_funcional: Situação funcional do servidor

        Returns:
            Quantidade de dígitos esperados (7 ou 8) ou None se situação desconhecida
        """
        situacao_normalizada = Validador._normalizar_situacao_funcional(situacao_funcional)
        return Validador.SITUACOES_SIAPE.get(situacao_normalizada)

    @staticmethod
    def validar_matricula_siape(
        matricula: str,
        situacao_funcional: Optional[str] = None
    ) -> bool:
        """
        Valida formato de matrícula SIAPE considerando situação funcional.

        Regras:
        - Aposentado/Aposentada/Instituidor: 7 dígitos
        - Pensionista: 8 dígitos
        - Zeros à esquerda são contabilizados

        Args:
            matricula: String com matrícula SIAPE
            situacao_funcional: Situação funcional do servidor (opcional)
                               Se não fornecido, valida apenas se tem 7 ou 8 dígitos numéricos

        Returns:
            True se válido, False caso contrário

        Examples:
            >>> Validador.validar_matricula_siape("1234567", "Aposentado")
            True
            >>> Validador.validar_matricula_siape("0012345", "Aposentada")
            True
            >>> Validador.validar_matricula_siape("12345678", "Pensionista")
            True
            >>> Validador.validar_matricula_siape("1234567", "Pensionista")
            False
        """
        # Remove caracteres não numéricos
        matricula_limpa = re.sub(r'\D', '', matricula)

        # Verifica se contém apenas dígitos
        if not matricula_limpa.isdigit():
            return False

        # Se não foi fornecida situação funcional, valida apenas tamanho genérico
        if situacao_funcional is None:
            return len(matricula_limpa) in [7, 8]

        # Obtém quantidade de dígitos esperados para a situação
        digitos_esperados = Validador._obter_digitos_esperados(situacao_funcional)

        # Se situação não é reconhecida, retorna False
        if digitos_esperados is None:
            return False

        # Valida se tem a quantidade correta de dígitos
        return len(matricula_limpa) == digitos_esperados

    @staticmethod
    def validar_cpf(cpf: str) -> bool:
        """
        Valida CPF brasileiro

        Args:
            cpf: String com CPF (com ou sem formatação)

        Returns:
            True se válido, False caso contrário
        """
        # Remove caracteres não numéricos
        cpf = re.sub(r'\D', '', cpf)

        # Verifica se tem 11 dígitos
        if len(cpf) != 11:
            return False

        # Verifica se todos os dígitos são iguais
        if cpf == cpf[0] * 11:
            return False

        # Valida primeiro dígito verificador
        soma = sum(int(cpf[i]) * (10 - i) for i in range(9))
        digito1 = 11 - (soma % 11)
        digito1 = 0 if digito1 > 9 else digito1

        if int(cpf[9]) != digito1:
            return False

        # Valida segundo dígito verificador
        soma = sum(int(cpf[i]) * (11 - i) for i in range(10))
        digito2 = 11 - (soma % 11)
        digito2 = 0 if digito2 > 9 else digito2

        return int(cpf[10]) == digito2

    @staticmethod
    def validar_cnpj(cnpj: str) -> bool:
        """
        Valida CNPJ brasileiro

        Args:
            cnpj: String com CNPJ (com ou sem formatação)

        Returns:
            True se válido, False caso contrário
        """
        # Remove caracteres não numéricos
        cnpj = re.sub(r'\D', '', cnpj)

        # Verifica se tem 14 dígitos
        if len(cnpj) != 14:
            return False

        # Verifica se todos os dígitos são iguais
        if cnpj == cnpj[0] * 14:
            return False

        # Valida primeiro dígito verificador
        peso = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
        soma = sum(int(cnpj[i]) * peso[i] for i in range(12))
        digito1 = 11 - (soma % 11)
        digito1 = 0 if digito1 > 9 else digito1

        if int(cnpj[12]) != digito1:
            return False

        # Valida segundo dígito verificador
        peso = [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
        soma = sum(int(cnpj[i]) * peso[i] for i in range(13))
        digito2 = 11 - (soma % 11)
        digito2 = 0 if digito2 > 9 else digito2

        return int(cnpj[13]) == digito2

    @staticmethod
    def validar_numero_processo(numero: str) -> bool:
        """
        Valida formato de número de processo (padrão NUP)
        Formato: 12345.678910/2024-11

        Args:
            numero: String com número do processo

        Returns:
            True se válido, False caso contrário
        """
        # Padrão NUP: XXXXX.XXXXXX/XXXX-XX
        padrao = r'^\d{5}\.\d{6}/\d{4}-\d{2}$'
        return bool(re.match(padrao, numero))

    @staticmethod
    def validar_email(email: str) -> bool:
        """
        Valida formato de e-mail

        Args:
            email: String com e-mail

        Returns:
            True se válido, False caso contrário
        """
        padrao = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        return bool(re.match(padrao, email))

    @staticmethod
    def validar_data(data: str, formato: str = "%d/%m/%Y") -> bool:
        """
        Valida se string é uma data válida

        Args:
            data: String com data
            formato: Formato esperado da data (padrão brasileiro: dd/mm/yyyy)

        Returns:
            True se válido, False caso contrário
        """
        try:
            datetime.strptime(data, formato)
            return True
        except ValueError:
            return False

    @staticmethod
    def formatar_cpf(cpf: str) -> str:
        """
        Formata CPF no padrão XXX.XXX.XXX-XX

        Args:
            cpf: String com CPF (apenas números)

        Returns:
            CPF formatado
        """
        cpf = re.sub(r'\D', '', cpf)
        if len(cpf) != 11:
            raise ValueError("CPF deve ter 11 dígitos")
        return "{}.{}.{}-{}".format(cpf[:3], cpf[3:6], cpf[6:9], cpf[9:])

    @staticmethod
    def formatar_cnpj(cnpj: str) -> str:
        """
        Formata CNPJ no padrão XX.XXX.XXX/XXXX-XX

        Args:
            cnpj: String com CNPJ (apenas números)

        Returns:
            CNPJ formatado
        """
        cnpj = re.sub(r'\D', '', cnpj)
        if len(cnpj) != 14:
            raise ValueError("CNPJ deve ter 14 dígitos")
        return "{}.{}.{}/{}-{}".format(cnpj[:2], cnpj[2:5], cnpj[5:8], cnpj[8:12], cnpj[12:])

    @staticmethod
    def formatar_matricula_siape(matricula: str, situacao_funcional: Optional[str] = None) -> str:
        """
        Formata matrícula SIAPE com zeros à esquerda.

        Regras:
        - Aposentado/Aposentada/Instituidor: 7 dígitos
        - Pensionista: 8 dígitos
        - Se situação não informada: usa tamanho atual (mínimo 7)

        Args:
            matricula: String ou int com matrícula SIAPE
            situacao_funcional: Situação funcional para determinar quantidade de dígitos

        Returns:
            Matrícula formatada com zeros à esquerda

        Raises:
            ValueError: Se matrícula inválida

        Examples:
            >>> Validador.formatar_matricula_siape("154197", "Aposentado")
            '0154197'
            >>> Validador.formatar_matricula_siape("154197")
            '0154197'
            >>> Validador.formatar_matricula_siape(154197)
            '0154197'
        """
        # Converter para string e remover espaços
        matricula_str = str(matricula).strip()

        # Remover caracteres não numéricos
        matricula_limpa = re.sub(r'\D', '', matricula_str)

        # Validar se contém apenas dígitos
        if not matricula_limpa or not matricula_limpa.isdigit():
            raise ValueError("Matrícula deve conter apenas dígitos. Recebido: '{}'".format(matricula))

        # Define quantidade de dígitos baseado na situação
        if situacao_funcional:
            digitos = Validador._obter_digitos_esperados(situacao_funcional)
            if digitos is None:
                raise ValueError("Situação funcional '{}' não reconhecida".format(situacao_funcional))
        else:
            # Se não forneceu situação, usa o tamanho atual (mínimo 7)
            digitos = max(7, len(matricula_limpa))

        # Validar tamanho máximo
        if len(matricula_limpa) > digitos:
            raise ValueError("Matrícula não pode ter mais de {} dígitos. Recebido: '{}'".format(
                digitos, matricula_limpa
            ))

        # Formatar com zeros à esquerda
        return matricula_limpa.zfill(digitos)

    @staticmethod
    def limpar_caracteres_especiais(texto: str) -> str:
        """
        Remove caracteres especiais e acentos de um texto

        Args:
            texto: String para limpar

        Returns:
            String limpa
        """
        import unicodedata
        texto_normalizado = unicodedata.normalize('NFKD', texto)
        return ''.join(c for c in texto_normalizado if not unicodedata.combining(c))

    @staticmethod
    def formatar_upag(upag: str) -> str:
        """
        Formata UPAG com zeros à esquerda (9 dígitos).

        UPAG (Unidade Pagadora) sempre tem 9 dígitos no SIAPE.

        Args:
            upag: String ou int com UPAG (ex: "1", "000000001", 1)

        Returns:
            UPAG formatada com 9 dígitos (ex: "000000001")

        Raises:
            ValueError: Se UPAG inválida (não numérica ou > 9 dígitos)

        Examples:
            >>> Validador.formatar_upag("1")
            '000000001'
            >>> Validador.formatar_upag("123")
            '000000123'
            >>> Validador.formatar_upag(1)
            '000000001'
            >>> Validador.formatar_upag("000000001")
            '000000001'
        """
        # Converter para string e remover espaços
        upag_str = str(upag).strip()

        # Remover caracteres não numéricos
        upag_limpa = re.sub(r'\D', '', upag_str)

        # Validar se contém apenas dígitos
        if not upag_limpa or not upag_limpa.isdigit():
            raise ValueError("UPAG deve conter apenas dígitos. Recebido: '{}'".format(upag))

        # Validar tamanho máximo
        if len(upag_limpa) > 9:
            raise ValueError("UPAG não pode ter mais de 9 dígitos. Recebido: '{}'".format(upag_limpa))

        # Formatar com zeros à esquerda (9 dígitos)
        return upag_limpa.zfill(9)

    @staticmethod
    def formatar_orgao(orgao: str) -> str:
        """
        Formata código de órgão com zeros à esquerda (5 dígitos).

        Código de órgão sempre tem 5 dígitos no SIAPE.

        Args:
            orgao: String ou int com código do órgão (ex: "40806", 40806)

        Returns:
            Órgão formatado com 5 dígitos (ex: "40806")

        Raises:
            ValueError: Se órgão inválido (não numérico ou > 5 dígitos)

        Examples:
            >>> Validador.formatar_orgao("40806")
            '40806'
            >>> Validador.formatar_orgao("123")
            '00123'
            >>> Validador.formatar_orgao(40806)
            '40806'
        """
        # Converter para string e remover espaços
        orgao_str = str(orgao).strip()

        # Remover caracteres não numéricos
        orgao_limpa = re.sub(r'\D', '', orgao_str)

        # Validar se contém apenas dígitos
        if not orgao_limpa or not orgao_limpa.isdigit():
            raise ValueError("Órgão deve conter apenas dígitos. Recebido: '{}'".format(orgao))

        # Validar tamanho máximo
        if len(orgao_limpa) > 5:
            raise ValueError("Órgão não pode ter mais de 5 dígitos. Recebido: '{}'".format(orgao_limpa))

        # Formatar com zeros à esquerda (5 dígitos)
        return orgao_limpa.zfill(5)

    @staticmethod
    def validar_upag(upag: str) -> bool:
        """
        Valida se UPAG está no formato correto.

        Args:
            upag: String com UPAG

        Returns:
            True se válida, False caso contrário

        Examples:
            >>> Validador.validar_upag("000000001")
            True
            >>> Validador.validar_upag("1")
            True  # Será formatada posteriormente
            >>> Validador.validar_upag("abc")
            False
        """
        try:
            Validador.formatar_upag(upag)
            return True
        except ValueError:
            return False

    @staticmethod
    def validar_orgao(orgao: str) -> bool:
        """
        Valida se código de órgão está no formato correto.

        Args:
            orgao: String com código do órgão

        Returns:
            True se válido, False caso contrário

        Examples:
            >>> Validador.validar_orgao("40806")
            True
            >>> Validador.validar_orgao("123")
            True  # Será formatado posteriormente
            >>> Validador.validar_orgao("abc")
            False
        """
        try:
            Validador.formatar_orgao(orgao)
            return True
        except ValueError:
            return False

    # ===== VALIDAÇÃO DE PERÍODOS =====

    @staticmethod
    def mes_para_numero(mes: str) -> int:
        """
        Converte mês (string) para número (1-12).

        Args:
            mes: Mês em formato de 3 letras ('jan', 'fev', etc)

        Returns:
            int: Número do mês (1-12)

        Raises:
            ValueError: Se mês for inválido

        Examples:
            >>> Validador.mes_para_numero('jan')
            1
            >>> Validador.mes_para_numero('dez')
            12
        """
        mes = mes.lower().strip()

        if mes not in Validador.MESES:
            raise ValueError(
                "Mes invalido: '{}'. Esperado: {}".format(
                    mes, ', '.join(Validador.MESES.keys())
                )
            )

        return Validador.MESES[mes]

    @staticmethod
    def numero_para_mes(numero: int) -> str:
        """
        Converte número (1-12) para mês (string).

        Args:
            numero: Número do mês (1-12)

        Returns:
            str: Mês em formato de 3 letras ('jan', 'fev', etc)

        Raises:
            ValueError: Se número for inválido

        Examples:
            >>> Validador.numero_para_mes(1)
            'jan'
            >>> Validador.numero_para_mes(12)
            'dez'
        """
        if not 1 <= numero <= 12:
            raise ValueError(
                "Numero de mes invalido: {}. Deve estar entre 1 e 12".format(numero)
            )

        # Reverter dicionário
        meses_reverso = {v: k for k, v in Validador.MESES.items()}
        return meses_reverso[numero]

    @staticmethod
    def calcular_diferenca_meses(
        mes_inicial: str,
        ano_inicial: str,
        mes_final: str,
        ano_final: str
    ) -> int:
        """
        Calcula total de meses entre duas datas (inclusive).

        Exemplo:
            jan/2024 a mar/2024 = 3 meses (jan, fev, mar)

        Args:
            mes_inicial: Mês inicial (formato: 'jan', 'fev', etc)
            ano_inicial: Ano inicial (formato: '2024' ou 2024)
            mes_final: Mês final (formato: 'jan', 'fev', etc)
            ano_final: Ano final (formato: '2024' ou 2024)

        Returns:
            int: Total de meses no período (inclusive)

        Raises:
            ValueError: Se mês ou ano inválido, ou se ordem cronológica incorreta

        Examples:
            >>> Validador.calcular_diferenca_meses('jan', '2024', 'mar', '2024')
            3
            >>> Validador.calcular_diferenca_meses('jan', '2019', 'feb', '2024')
            62
        """
        # Validar meses
        mes_inicial = mes_inicial.lower().strip()
        mes_final = mes_final.lower().strip()

        if mes_inicial not in Validador.MESES:
            raise ValueError("Mes inicial invalido: '{}'".format(mes_inicial))

        if mes_final not in Validador.MESES:
            raise ValueError("Mes final invalido: '{}'".format(mes_final))

        # Validar anos
        try:
            ano_ini = int(ano_inicial)
            ano_fim = int(ano_final)
        except (ValueError, TypeError):
            raise ValueError("Anos devem ser numericos")

        if not 1900 <= ano_ini <= 2100 or not 1900 <= ano_fim <= 2100:
            raise ValueError("Anos fora do intervalo valido (1900-2100)")

        # Converter meses para números
        mes_ini_num = Validador.mes_para_numero(mes_inicial)
        mes_fim_num = Validador.mes_para_numero(mes_final)

        # Validar ordem cronológica
        if ano_fim < ano_ini or (ano_fim == ano_ini and mes_fim_num < mes_ini_num):
            raise ValueError(
                "Data final ({}/{}) anterior a data inicial ({}/{})".format(
                    mes_final, ano_final, mes_inicial, ano_inicial
                )
            )

        # Calcular diferença total em meses
        total_meses = (ano_fim - ano_ini) * 12 + (mes_fim_num - mes_ini_num)

        # Adicionar 1 para incluir o mês inicial
        total_meses += 1

        return total_meses

    @staticmethod
    def validar_periodo_maior_cinco_anos(
        mes_inicial: str,
        ano_inicial: str,
        mes_final: str,
        ano_final: str
    ) -> bool:
        """
        Verifica se o período é maior ou igual a 5 anos (62 meses).

        O SIAPE considera período longo quando a diferença entre
        data inicial e final é de 62 meses ou mais.

        Args:
            mes_inicial: Mês inicial (formato: 'jan', 'fev', etc)
            ano_inicial: Ano inicial (formato: '2024' ou 2024)
            mes_final: Mês final (formato: 'jan', 'fev', etc)
            ano_final: Ano final (formato: '2024' ou 2024)

        Returns:
            bool: True se período >= 62 meses, False caso contrário

        Raises:
            ValueError: Se mês ou ano inválido, ou se ordem cronológica incorreta

        Examples:
            >>> Validador.validar_periodo_maior_cinco_anos('jan', '2019', 'feb', '2024')
            True
            >>> Validador.validar_periodo_maior_cinco_anos('jan', '2024', 'mar', '2024')
            False
        """
        total_meses = Validador.calcular_diferenca_meses(
            mes_inicial, ano_inicial, mes_final, ano_final
        )
        return total_meses >= 62


def validar(tipo: str, valor: str, **kwargs) -> bool:
    """
    Função auxiliar para validação rápida

    Uso:
        if validar('cpf', '123.456.789-10'):
            print("CPF válido")

        if validar('matricula_siape', '1234567', situacao_funcional='Aposentado'):
            print("Matrícula válida")

    Args:
        tipo: Tipo de validação ('cpf', 'cnpj', 'email', 'matricula_siape', etc)
        valor: Valor a ser validado
        **kwargs: Argumentos adicionais para o validador (ex: situacao_funcional)

    Returns:
        True se válido, False caso contrário
    """
    validador = Validador()
    metodo = "validar_{}".format(tipo)

    if hasattr(validador, metodo):
        return getattr(validador, metodo)(valor, **kwargs)
    else:
        raise ValueError("Tipo de validacao '{}' nao suportado".format(tipo))