# -*- coding: utf-8 -*-
"""
FormatadorValoresSiape - v1.0
==============================
Conversor genérico de valores para o formato aceito pelo SIAPE/GRINBENEF

Este módulo é REUTILIZÁVEL para todos os objetos:
- 0242: Per Capita
- 0241: Auxílio Alimentação
- 0099: Abono de Permanência
- E qualquer outro objeto que precise lançamento no SIAPE

Funcionalidades:
- ✅ Converte valores float para formato SIAPE (reais, centavos separados)
- ✅ Formata meses para 3 letras maiúsculas (JAN, FEV, MAR...)
- ✅ Gera JSON padronizado para consumo pelo GrinbenefSiape
- ✅ Gera dicionário Python para uso direto
- ✅ Salva JSON em arquivo com estrutura flexível
- ✅ Suporte a beneficiário + instituidor (pensionistas)
- ✅ Callback de log consistente com padrão INTEGRA

Formato de Saída SIAPE:
- reais: string sem zeros à esquerda, sem separador de milhar ("91", "1234")
- centavos: string sempre 2 dígitos ("59", "00", "05")
- mes: string 3 letras maiúsculas ("JAN", "FEV", "MAR")
- ano: string 4 dígitos ("2024")

Autor: Sistema INTEGRA
Data: 2025-10-15
Localização: integra/utils/FormatadorValoresSiape.py
"""

import json
from datetime import datetime
from typing import Dict, List, Optional, Any, Callable, Union
from pathlib import Path


class FormatadorValoresSiape:
    """
    Formatador genérico de valores para o formato SIAPE/GRINBENEF

    Converte registros de cálculo (de qualquer objeto) para o formato
    específico exigido pelo SIAPE no comando GRINBENEF.
    """

    # ===== CONSTANTES =====
    MESES_ABREV = {
        1: 'JAN', 2: 'FEV', 3: 'MAR', 4: 'ABR',
        5: 'MAI', 6: 'JUN', 7: 'JUL', 8: 'AGO',
        9: 'SET', 10: 'OUT', 11: 'NOV', 12: 'DEZ'
    }

    def __init__(
            self,
            registros: List[Dict],
            processo_sei: str,
            codigo_objeto: str,
            descricao_objeto: str,
            beneficiario_nome: str,
            beneficiario_siape: str,
            situacao_funcional: str = "Aposentado",
            instituidor_siape: Optional[str] = None,
            periodo_inicio: Optional[str] = None,
            periodo_fim: Optional[str] = None,
            callback_log: Optional[Callable[[str, str], None]] = None
    ):
        """
        Inicializa o formatador

        Args:
            registros: Lista de registros com valores mensais
                Estrutura esperada de cada registro:
                {
                    'mes_num': int (1-12),
                    'ano': int (2024),
                    'valor_corrigido': float (91.59),
                    'dias_proporcionais': int (17) [opcional]
                }
            processo_sei: Número do processo SEI
            codigo_objeto: Código do objeto SIAPE (ex: "0242")
            descricao_objeto: Descrição do objeto (ex: "Per Capita - Saúde Suplementar")
            beneficiario_nome: Nome completo do beneficiário
            beneficiario_siape: Matrícula SIAPE do beneficiário
            situacao_funcional: Situação funcional (Aposentado, Pensionista, etc)
            instituidor_siape: Matrícula SIAPE do instituidor (opcional, para pensionistas)
            periodo_inicio: Data início período (DD/MM/AAAA) [opcional]
            periodo_fim: Data fim período (DD/MM/AAAA) [opcional]
            callback_log: Função callback para logging
        """
        self.registros = registros
        self.processo_sei = str(processo_sei)
        self.codigo_objeto = str(codigo_objeto)
        self.descricao_objeto = str(descricao_objeto)
        self.beneficiario_nome = str(beneficiario_nome)
        self.beneficiario_siape = str(beneficiario_siape)
        self.situacao_funcional = str(situacao_funcional)
        self.instituidor_siape = str(instituidor_siape) if instituidor_siape else None
        self.periodo_inicio = periodo_inicio
        self.periodo_fim = periodo_fim
        self.callback_log = callback_log

        self.log("Formatador inicializado para objeto {0}".format(self.codigo_objeto), "info")
        self.log("Beneficiario: {0} (SIAPE: {1})".format(
            self.beneficiario_nome, self.beneficiario_siape
        ), "info")
        if self.instituidor_siape:
            self.log("Instituidor SIAPE: {0}".format(self.instituidor_siape), "info")

    # ===== MÉTODOS PRINCIPAIS =====

    def gerar_dict(self) -> Dict[str, Any]:
        """
        Gera dicionário Python no formato SIAPE

        Returns:
            Dict com estrutura padronizada para GRINBENEF
        """
        self.log("Gerando dicionario no formato SIAPE...", "info")

        # Processar valores mensais
        valores_mensais = []
        total_geral = 0.0

        for registro in self.registros:
            valor_formatado = self._formatar_valor_siape(registro)
            valores_mensais.append(valor_formatado)
            total_geral += registro.get('valor_corrigido', 0.0)

        # Formatar total
        total_formatado = self._separar_reais_centavos(total_geral)

        # Montar estrutura completa
        resultado = {
            'processo_sei': self.processo_sei,
            'objeto': self.codigo_objeto,
            'descricao_objeto': self.descricao_objeto,
            'beneficiario': {
                'nome': self.beneficiario_nome,
                'siape': self.beneficiario_siape,
                'situacao_funcional': self.situacao_funcional,
                'siape_instituidor': self.instituidor_siape
            },
            'valores_mensais': valores_mensais,
            'total': {
                'reais': total_formatado['reais'],
                'centavos': total_formatado['centavos'],
                'valor_total': total_geral
            },
            'metadados': {
                'data_geracao': datetime.now().strftime('%Y-%m-%dT%H:%M:%S'),
                'quantidade_meses': len(valores_mensais),
                'origem': self.__class__.__name__
            }
        }

        # Adicionar período se fornecido
        if self.periodo_inicio and self.periodo_fim:
            resultado['periodo'] = {
                'inicio': self.periodo_inicio,
                'fim': self.periodo_fim
            }

        self.log("Dicionario gerado com {0} meses".format(len(valores_mensais)), "success")
        self.log("Total: R$ {0:,.2f}".format(total_geral), "info")

        return resultado

    def gerar_json(self) -> str:
        """
        Gera string JSON no formato SIAPE

        Returns:
            String JSON formatada
        """
        dict_resultado = self.gerar_dict()
        return json.dumps(dict_resultado, ensure_ascii=False, indent=2)

    def salvar_json(self, caminho: Optional[Union[str, Path]] = None) -> str:
        """
        Salva JSON em arquivo

        Args:
            caminho: Caminho do arquivo (opcional)
                Se None, gera nome automático: valores_siape_{objeto}_{siape}.json

        Returns:
            Caminho completo do arquivo salvo
        """
        if caminho is None:
            # Gerar nome automático
            nome_arquivo = "valores_siape_{0}_{1}.json".format(
                self.codigo_objeto,
                self.beneficiario_siape
            )
            caminho = Path.cwd() / nome_arquivo

        caminho = Path(caminho)

        # Criar diretório se não existir
        caminho.parent.mkdir(parents=True, exist_ok=True)

        # Salvar
        with open(caminho, 'w', encoding='utf-8') as f:
            f.write(self.gerar_json())

        self.log("JSON salvo em: {0}".format(caminho), "success")
        return str(caminho)

    # ===== MÉTODOS AUXILIARES =====

    def _formatar_valor_siape(self, registro: Dict) -> Dict[str, Any]:
        """
        Formata um registro individual para o formato SIAPE

        Args:
            registro: Dict com dados do mês

        Returns:
            Dict formatado para SIAPE
        """
        mes_num = registro.get('mes_num', 1)
        ano = registro.get('ano', 2024)
        valor_total = registro.get('valor_corrigido', 0.0)

        # Separar reais e centavos
        valores_separados = self._separar_reais_centavos(valor_total)

        # Formatar mês
        mes_abrev = self.MESES_ABREV.get(mes_num, 'JAN')

        # Montar resultado
        resultado = {
            'mes': mes_abrev,
            'mes_numero': mes_num,
            'ano': str(ano),
            'reais': valores_separados['reais'],
            'centavos': valores_separados['centavos'],
            'valor_total': valor_total
        }

        # Adicionar dias proporcionais se existir
        if 'dias_proporcionais' in registro:
            resultado['dias_proporcionais'] = registro['dias_proporcionais']

        return resultado

    def _separar_reais_centavos(self, valor: float) -> Dict[str, str]:
        """
        Separa valor em reais e centavos no formato SIAPE

        IMPORTANTE:
        - reais: sem zeros à esquerda, sem separador de milhar
        - centavos: sempre 2 dígitos (00, 05, 59, etc)

        Exemplos:
        - 91.59   → reais="91",   centavos="59"
        - 100.00  → reais="100",  centavos="00"
        - 1234.50 → reais="1234", centavos="50"
        - 5.07    → reais="5",    centavos="07"

        Args:
            valor: Valor em float

        Returns:
            Dict com 'reais' e 'centavos' como strings
        """
        # Garantir valor positivo
        valor = abs(valor)

        # Separar parte inteira e decimal
        reais = int(valor)
        centavos = round((valor - reais) * 100)

        # Ajuste para casos de arredondamento (99.999 → 100.00)
        if centavos >= 100:
            reais += 1
            centavos = 0

        # Formatar como strings
        reais_str = str(reais)  # Sem zeros à esquerda, sem separador
        centavos_str = "{0:02d}".format(centavos)  # Sempre 2 dígitos

        return {
            'reais': reais_str,
            'centavos': centavos_str
        }

    def log(self, mensagem: str, nivel: str = "info"):
        """Sistema de log com callback ou print"""
        if self.callback_log:
            self.callback_log(mensagem, nivel)
        else:
            print("[{0}] {1}".format(nivel.upper(), mensagem))

    # ===== MÉTODOS DE VALIDAÇÃO =====

    def validar_registros(self) -> tuple:
        """
        Valida estrutura dos registros

        Returns:
            Tupla (valido: bool, erros: List[str])
        """
        erros = []

        if not self.registros:
            erros.append("Lista de registros vazia")
            return False, erros

        campos_obrigatorios = ['mes_num', 'ano', 'valor_corrigido']

        for i, registro in enumerate(self.registros):
            for campo in campos_obrigatorios:
                if campo not in registro:
                    erros.append("Registro {0}: campo '{1}' ausente".format(i, campo))

            # Validar tipos
            if 'mes_num' in registro:
                mes = registro['mes_num']
                if not isinstance(mes, int) or mes < 1 or mes > 12:
                    erros.append("Registro {0}: mes_num invalido ({1})".format(i, mes))

            if 'valor_corrigido' in registro:
                valor = registro['valor_corrigido']
                if not isinstance(valor, (int, float)) or valor < 0:
                    erros.append("Registro {0}: valor_corrigido invalido ({1})".format(i, valor))

        if erros:
            self.log("Validacao falhou: {0} erros encontrados".format(len(erros)), "error")
            for erro in erros:
                self.log("  - {0}".format(erro), "error")
            return False, erros

        self.log("Validacao OK: {0} registros validos".format(len(self.registros)), "success")
        return True, []

    def obter_resumo(self) -> Dict[str, Any]:
        """
        Retorna resumo dos dados formatados

        Returns:
            Dict com estatísticas
        """
        total = sum(r.get('valor_corrigido', 0.0) for r in self.registros)
        anos = list(set(r.get('ano', 0) for r in self.registros))

        return {
            'quantidade_meses': len(self.registros),
            'total_geral': total,
            'anos_presentes': sorted(anos),
            'objeto': self.codigo_objeto,
            'beneficiario_siape': self.beneficiario_siape,
            'tem_instituidor': self.instituidor_siape is not None
        }