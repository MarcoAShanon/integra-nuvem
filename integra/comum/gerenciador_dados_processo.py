# -*- coding: utf-8 -*-
"""
Módulo: GerenciadorDadosProcesso
Descrição: Gerencia JSON unificado de dados do processo
Autor: INTEGRA Project
Data: 17/10/2025
Versão: 3.5 - Integrado com GerenciadorCaminhos

Funcionalidades:
- Cria JSON inicial com dados do formulário
- Atualiza JSON com dados do e-SIAPE
- Atualiza JSON com dados financeiros
- Atualiza JSON com processo administrativo
- Usa estrutura organizada: documentos/controle/{processo}/
- Mantém histórico de atualizações

Exemplo de uso:
    >>> gerenciador = GerenciadorDadosProcesso(
    ...     numero_processo="19975.043490/2024-25",
    ...     callback_log=print
    ... )
    >>>
    >>> # Fase 1: Dados do formulário
    >>> gerenciador.criar_inicial(dados_formulario)
    >>>
    >>> # Fase 2: Adicionar dados e-SIAPE
    >>> gerenciador.atualizar_esiape(dados_esiape)
    >>>
    >>> # Fase 3: Adicionar dados financeiros
    >>> gerenciador.atualizar_valores_mensais(valores_mensais)
    >>>
    >>> # Fase 4: Adicionar processo administrativo
    >>> gerenciador.atualizar_processo_administrativo("19975.043490/24-37")
"""

import json
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional, Callable, Any


class GerenciadorDadosProcesso:
    """
    Gerencia JSON unificado de dados do processo.

    Centraliza criação e atualização de dados, garantindo que tudo
    seja salvo na pasta correta usando GerenciadorCaminhos.

    Attributes:
        numero_processo: Número do processo SEI
        diretorio_processo: Path para pasta de controle do processo
        caminho_json: Path para arquivo dados_processo.json
        callback_log: Função de callback para logs

    Example:
        >>> gerenciador = GerenciadorDadosProcesso("19975.043490/2024-25")
        >>> gerenciador.criar_inicial(dados_form)
        >>> gerenciador.atualizar_esiape(dados_esiape)
    """

    # Nome do arquivo JSON unificado
    NOME_ARQUIVO = "dados_processo.json"

    def __init__(
            self,
            numero_processo: str,
            callback_log: Optional[Callable[[str, str], None]] = None
    ):
        """
        Inicializa o gerenciador de dados.

        Args:
            numero_processo: Número do processo SEI (ex: "19975.043490/2024-25")
            callback_log: Função para logging

        Example:
            >>> gerenciador = GerenciadorDadosProcesso("19975.043490/2024-25")
        """
        self.numero_processo = numero_processo
        self.callback_log = callback_log

        # Importar GerenciadorCaminhos
        from integra.comum.gerenciador_caminhos import GerenciadorCaminhos

        # Criar instância do gerenciador de caminhos
        self.caminhos = GerenciadorCaminhos()

        # Normalizar número do processo (substituir / por _)
        numero_normalizado = numero_processo.replace("/", "_")

        # Obter pasta de controle usando GerenciadorCaminhos
        self.diretorio_processo = self.caminhos.controle(numero_normalizado)

        # Caminho do JSON unificado
        self.caminho_json = self.caminhos.arquivo_dados_processo(numero_normalizado)

        self.log("Gerenciador inicializado", "debug")
        self.log("  Processo: {}".format(numero_processo), "debug")
        self.log("  Pasta: {}".format(self.diretorio_processo), "debug")

    # ===== CRIAÇÃO INICIAL =====

    def inicializar_dados(self, dados_formulario: Dict[str, Any]) -> bool:
        """
        Cria JSON inicial com dados do formulário SEI.

        Args:
            dados_formulario: Dados extraídos do formulário

        Returns:
            bool: True se criou com sucesso
        """
        try:
            self.log("Criando JSON inicial...", "info")

            # ✅ PROCESSAR COTA PARTE (para pensionistas)
            situacao_funcional = dados_formulario.get('situacao_funcional', '').strip()
            cota_parte_bruto = dados_formulario.get('cota_parte_percentual', '')
            
            # Para PENSIONISTA: sempre usar 100,00 dividido
            if situacao_funcional.upper() == 'PENSIONISTA':
                cota_esquerda = "100"
                cota_direita = "00"
                self.log("✅ Pensionista detectado - Cota Parte: 100,00", "info")
            else:
                # Não é pensionista - cota parte não se aplica
                cota_esquerda = ""
                cota_direita = ""
            
            # ✅ CORRIGIDO: Usar nome diferente para não sobrescrever parâmetro
            estrutura_json = {
                "processo": {
                    "sei": self.numero_processo,
                    "administrativo": None
                },
                "orgao_upag": {
                    "orgao": dados_formulario.get('orgao', ''),
                    "upag": dados_formulario.get('upag', '')
                },
                "beneficiario": {
                    "nome": dados_formulario.get('nome_beneficiario', ''),
                    "siape": dados_formulario.get('matricula_siape', ''),
                    "situacao_funcional": dados_formulario.get('situacao_funcional', ''),
                    "data_nascimento": dados_formulario.get('data_nascimento', ''),
                    "cpf": dados_formulario.get('cpf', ''),
                    "email": dados_formulario.get('email', ''),
                    "endereco": {
                        "logradouro": dados_formulario.get('logradouro', ''),
                        "numero": dados_formulario.get('numero', ''),
                        "complemento": dados_formulario.get('complemento', ''),
                        "bairro": dados_formulario.get('bairro', ''),
                        "municipio": dados_formulario.get('municipio', ''),
                        "cep": dados_formulario.get('cep', ''),
                        "uf": dados_formulario.get('uf', '')
                    }
                },
                "instituidor": {
                    "nome": dados_formulario.get('nome_instituidor'),
                    "siape": dados_formulario.get('mat_siape_inst')
                },
                "pagamento": {
                    "objeto": self._extrair_codigo_objeto(
                        dados_formulario.get('objeto_pagamento', '')
                    ),
                    "descricao_objeto": dados_formulario.get('objeto_pagamento', ''),
                    "data_inicio": dados_formulario.get('data_inicio_pagamento', ''),
                    "data_fim": dados_formulario.get('data_final_pagamento', ''),
                    "cota_parte": "",  # Mantém vazio por compatibilidade
                    "cota_esquerda": cota_esquerda,  # ✅ NOVO: Parte inteira (100)
                    "cota_direita": cota_direita      # ✅ NOVO: Parte decimal (00)
                },
                "valores_mensais": [],
                "periodo": {},
                "total": {},
                "arquivos": {},
                "metadados": {
                    "data_criacao": datetime.now().isoformat(),
                    "ultima_atualizacao": datetime.now().isoformat(),
                    "versao": "3.5",
                    "origem": "INTEGRA"
                }
            }

            # Salvar JSON
            self._salvar_json(estrutura_json)  # ✅ Usar estrutura_json

            self.log("JSON inicial criado: {}".format(self.caminho_json), "success")
            return True

        except Exception as e:
            self.log("Erro ao criar JSON inicial: {}".format(e), "error")
            import traceback
            self.log(traceback.format_exc(), "debug")  # ✅ Adicionar traceback
            return False

    # ===== ATUALIZAÇÕES =====

    def atualizar_esiape(self, dados_esiape: Dict[str, Any]) -> bool:
        """
        Atualiza JSON com dados do e-SIAPE.

        Args:
            dados_esiape: Dados extraídos do e-SIAPE

        Returns:
            bool: True se atualizou com sucesso

        Example:
            >>> dados = {
            ...     'nome': 'LUCIA ROMAR BARBEIRA',
            ...     'cpf': '89689500759',
            ...     'email': 'ROMARLUC@YAHOO.COM'
            ... }
            >>> gerenciador.atualizar_esiape(dados)
        """
        try:
            self.log("Atualizando JSON com dados e-SIAPE...", "info")

            # Carregar JSON existente
            dados = self._carregar_json()

            # Atualizar campos do beneficiário
            dados['beneficiario'].update({
                'nome': dados_esiape.get('nome', dados['beneficiario']['nome']),
                'cpf': dados_esiape.get('cpf', dados['beneficiario']['cpf']),
                'data_nascimento': dados_esiape.get('data_nascimento', dados['beneficiario']['data_nascimento']),
                'email': dados_esiape.get('email', dados['beneficiario']['email']),
                'endereco': {
                    'logradouro': dados_esiape.get('logradouro', dados['beneficiario']['endereco']['logradouro']),
                    'numero': dados_esiape.get('numero', dados['beneficiario']['endereco']['numero']),
                    'complemento': dados_esiape.get('complemento', dados['beneficiario']['endereco']['complemento']),
                    'bairro': dados_esiape.get('bairro', dados['beneficiario']['endereco']['bairro']),
                    'municipio': dados_esiape.get('municipio', dados['beneficiario']['endereco']['municipio']),
                    'cep': dados_esiape.get('cep', dados['beneficiario']['endereco']['cep']),
                    'uf': dados_esiape.get('uf', dados['beneficiario']['endereco']['uf'])
                }
            })

            # Atualizar metadados
            dados['metadados']['ultima_atualizacao'] = datetime.now().isoformat()

            # Salvar
            self._salvar_json(dados)

            self.log("JSON atualizado com dados e-SIAPE", "success")
            return True

        except Exception as e:
            self.log("Erro ao atualizar e-SIAPE: {}".format(e), "error")
            return False

    def _separar_reais_centavos(self, valor: float) -> tuple:
        """
        Separa valor float em reais e centavos (strings).

        Args:
            valor: Valor em float (ex: 124.33)

        Returns:
            tuple: (reais, centavos) como strings (ex: ("124", "33"))

        Example:
            >>> self._separar_reais_centavos(124.33)
            ('124', '33')
            >>> self._separar_reais_centavos(6838.14)
            ('6838', '14')
        """
        # Arredondar para 2 casas decimais
        valor_arredondado = round(valor, 2)

        # Separar em reais e centavos
        reais = int(valor_arredondado)
        centavos = int(round((valor_arredondado - reais) * 100))

        # Retornar como strings
        return str(reais), "{:02d}".format(centavos)

    def _converter_mes_para_sigla(self, mes_nome: str) -> str:
        """
        Converte nome completo do mês para sigla de 3 letras.

        Args:
            mes_nome: Nome do mês ('setembro', 'outubro', etc.)

        Returns:
            str: Sigla do mês ('SET', 'OUT', etc.)

        Example:
            >>> self._converter_mes_para_sigla('setembro')
            'SET'
        """
        mapeamento = {
            'janeiro': 'JAN', 'fevereiro': 'FEV', 'marco': 'MAR',
            'abril': 'ABR', 'maio': 'MAI', 'junho': 'JUN',
            'julho': 'JUL', 'agosto': 'AGO', 'setembro': 'SET',
            'outubro': 'OUT', 'novembro': 'NOV', 'dezembro': 'DEZ'
        }

        # Normalizar para minúsculas
        mes_lower = mes_nome.lower().strip()

        # Se já é sigla, retorna em maiúsculas
        if len(mes_lower) == 3:
            return mes_lower.upper()

        # Converter nome completo para sigla
        return mapeamento.get(mes_lower, mes_nome.upper()[:3])

    def atualizar_valores_mensais(
            self,
            valores_mensais: List[Dict[str, Any]],
            total: Optional[Dict[str, Any]] = None
    ) -> bool:
        """
        Atualiza JSON com valores mensais (dados financeiros).

        Args:
            valores_mensais: Lista de dicionários com valores por mês
            total: Dicionário com totais (opcional)

        Returns:
            bool: True se atualizou com sucesso

        Example:
            >>> valores = [
            ...     {
            ...         'mes': 'OUT', 'ano': '2024',
            ...         'reais': '91', 'centavos': '59'
            ...     }
            ... ]
            >>> total = {'reais': '414', 'centavos': '85'}
            >>> gerenciador.atualizar_valores_mensais(valores, total)
        """
        try:
            self.log("Atualizando JSON com valores mensais...", "info")

            # Carregar JSON existente
            dados = self._carregar_json()

            # Processar valores mensais
            valores_processados = []

            for valor in valores_mensais:
                # ✅ Converter nome do mês para sigla
                mes_original = valor.get('mes', '')
                mes_sigla = self._converter_mes_para_sigla(mes_original)

                # ✅ Obter valor total (CORRIGIDO: busca valor_devido primeiro)
                valor_total = valor.get('valor_devido') or valor.get('valor_total', 0.0)

                # ✅ Separar em reais e centavos
                reais, centavos = self._separar_reais_centavos(valor_total)

                valores_processados.append({
                    'mes': mes_sigla,
                    'ano': valor.get('ano', ''),
                    'valor_reais': reais,
                    'valor_centavos': centavos,
                    'valor_total': valor_total,
                    'dias_proporcionais': valor.get('dias_proporcionais')
                })

            dados['valores_mensais'] = valores_processados

            # Calcular período
            if valores_processados:
                from integra.comum.validacao import Validador

                primeiro = valores_processados[0]
                ultimo = valores_processados[-1]

                mes_inicial = primeiro['mes']
                ano_inicial = primeiro['ano']
                mes_final = ultimo['mes']
                ano_final = ultimo['ano']

                total_meses = Validador.calcular_diferenca_meses(
                    mes_inicial, ano_inicial, mes_final, ano_final
                )

                maior_cinco_anos = Validador.validar_periodo_maior_cinco_anos(
                    mes_inicial, ano_inicial, mes_final, ano_final
                )

                dados['periodo'] = {
                    'mes_inicial': mes_inicial,
                    'ano_inicial': ano_inicial,
                    'mes_final': mes_final,
                    'ano_final': ano_final,
                    'total_meses': total_meses,
                    'maior_cinco_anos': maior_cinco_anos
                }

            # Atualizar total
            if total:
                valor_total_geral = total.get('valor_total', 0.0)
                reais_total, centavos_total = self._separar_reais_centavos(valor_total_geral)

                dados['total'] = {
                    'valor_reais': reais_total,
                    'valor_centavos': centavos_total,
                    'valor_total': valor_total_geral
                }

            # Atualizar metadados
            dados['metadados']['ultima_atualizacao'] = datetime.now().isoformat()

            # Salvar
            self._salvar_json(dados)

            self.log("JSON atualizado com {} meses".format(len(valores_processados)), "success")
            return True

        except Exception as e:
            self.log("Erro ao atualizar valores mensais: {}".format(e), "error")
            return False

    def atualizar_processo_administrativo(self, processo_adm: str) -> bool:
        """
        Atualiza JSON com número do processo administrativo.

        Args:
            processo_adm: Número do processo administrativo SIAPE

        Returns:
            bool: True se atualizou com sucesso

        Example:
            >>> gerenciador.atualizar_processo_administrativo("19975.043490/24-37")
        """
        try:
            self.log("Atualizando JSON com processo administrativo...", "info")

            # Carregar JSON existente
            dados = self._carregar_json()

            # Atualizar processo administrativo
            dados['processo']['administrativo'] = processo_adm

            # Atualizar metadados
            dados['metadados']['ultima_atualizacao'] = datetime.now().isoformat()

            # Salvar
            self._salvar_json(dados)

            self.log("Processo administrativo atualizado: {}".format(processo_adm), "success")
            return True

        except Exception as e:
            self.log("Erro ao atualizar processo administrativo: {}".format(e), "error")
            return False

    def registrar_arquivo(self, tipo: str, nome_arquivo: str) -> bool:
        """
        Registra arquivo gerado no JSON.

        Args:
            tipo: Tipo do arquivo (dados_pessoais, fichas, memoria)
            nome_arquivo: Nome do arquivo

        Returns:
            bool: True se registrou com sucesso

        Example:
            >>> gerenciador.registrar_arquivo("dados_pessoais", "dados_pessoais.pdf")
        """
        try:
            # Carregar JSON existente
            dados = self._carregar_json()

            # Registrar arquivo
            dados['arquivos'][tipo] = nome_arquivo

            # Atualizar metadados
            dados['metadados']['ultima_atualizacao'] = datetime.now().isoformat()

            # Salvar
            self._salvar_json(dados)

            self.log("Arquivo registrado: {} = {}".format(tipo, nome_arquivo), "debug")
            return True

        except Exception as e:
            self.log("Erro ao registrar arquivo: {}".format(e), "error")
            return False

    # ===== LEITURA =====

    def carregar_dados(self) -> Optional[Dict[str, Any]]:
        """
        Carrega dados do JSON.

        Returns:
            Dict com dados ou None se erro

        Example:
            >>> dados = gerenciador.carregar_dados()
            >>> print(dados['processo']['sei'])
            19975.043490/2024-25
        """
        try:
            return self._carregar_json()
        except Exception as e:
            self.log("Erro ao carregar dados: {}".format(e), "error")
            return None

    def obter_caminho_arquivo(self, tipo: str) -> Optional[Path]:
        """
        Obtém caminho completo de um arquivo registrado.

        Args:
            tipo: Tipo do arquivo

        Returns:
            Path do arquivo ou None se não encontrado

        Example:
            >>> caminho = gerenciador.obter_caminho_arquivo("memoria_calculo")
            >>> print(caminho)
            /path/to/documentos/saida/19975.043490_2024-25/memoria_calculo.pdf
        """
        try:
            dados = self._carregar_json()
            nome_arquivo = dados['arquivos'].get(tipo)

            if not nome_arquivo:
                return None

            # Usar GerenciadorCaminhos para obter pasta correta
            numero_normalizado = self.numero_processo.replace("/", "_")

            # Arquivos ficam na pasta de saída
            return self.caminhos.saida(numero_normalizado) / nome_arquivo

        except Exception as e:
            self.log("Erro ao obter caminho: {}".format(e), "error")
            return None

    # ===== CHECKPOINTS =====

    def obter_dados_esiape(self) -> Dict[str, Any]:
        """
        Retorna dados do e-SIAPE salvos no JSON.

        Returns:
            Dict com dados do beneficiário do e-SIAPE ou dict vazio se não existir

        Example:
            >>> dados_esiape = gerenciador.obter_dados_esiape()
            >>> print(dados_esiape.get('cpf'))
            89689500759
        """
        try:
            dados = self._carregar_json()
            beneficiario = dados.get('beneficiario', {})

            # Retornar dados do beneficiário com endereço "achatado"
            endereco = beneficiario.get('endereco', {})

            return {
                'nome': beneficiario.get('nome', ''),
                'cpf': beneficiario.get('cpf', ''),
                'siape': beneficiario.get('siape', ''),
                'data_nascimento': beneficiario.get('data_nascimento', ''),
                'email': beneficiario.get('email', ''),
                'logradouro': endereco.get('logradouro', ''),
                'numero': endereco.get('numero', ''),
                'complemento': endereco.get('complemento', ''),
                'bairro': endereco.get('bairro', ''),
                'municipio': endereco.get('municipio', ''),
                'cep': endereco.get('cep', ''),
                'uf': endereco.get('uf', '')
            }

        except FileNotFoundError:
            self.log("JSON ainda não criado", "debug")
            return {}
        except Exception as e:
            self.log("Erro ao obter dados e-SIAPE: {}".format(e), "error")
            return {}

    def verificar_checkpoint(self, nome_checkpoint: str) -> bool:
        """
        Verifica se um checkpoint específico foi concluído.

        Args:
            nome_checkpoint: Nome do checkpoint a verificar

        Returns:
            bool: True se checkpoint foi concluído, False caso contrário

        Example:
            >>> if gerenciador.verificar_checkpoint('esiape_aberto'):
            ...     print("e-SIAPE já foi aberto")
        """
        try:
            dados = self._carregar_json()
            checkpoints = dados.get('checkpoints', {})
            return checkpoints.get(nome_checkpoint, False)

        except FileNotFoundError:
            self.log("JSON ainda não criado", "debug")
            return False
        except Exception as e:
            self.log("Erro ao verificar checkpoint: {}".format(e), "error")
            return False

    def salvar_checkpoint(self, nome_checkpoint: str, valor: bool = True) -> bool:
        """
        Salva status de um checkpoint.

        Args:
            nome_checkpoint: Nome do checkpoint
            valor: Status do checkpoint (True = concluído, False = pendente)

        Returns:
            bool: True se salvou com sucesso

        Example:
            >>> gerenciador.salvar_checkpoint('esiape_aberto', True)
            >>> gerenciador.salvar_checkpoint('dados_extraidos', True)
        """
        try:
            dados = self._carregar_json()

            # Criar seção de checkpoints se não existir
            if 'checkpoints' not in dados:
                dados['checkpoints'] = {}

            # Salvar checkpoint
            dados['checkpoints'][nome_checkpoint] = valor

            # Atualizar metadados
            dados['metadados']['ultima_atualizacao'] = datetime.now().isoformat()

            # Salvar
            self._salvar_json(dados)

            self.log("Checkpoint salvo: {} = {}".format(nome_checkpoint, valor), "debug")
            return True

        except Exception as e:
            self.log("Erro ao salvar checkpoint: {}".format(e), "error")
            return False

    # ===== MÉTODOS PRIVADOS =====

    def _salvar_json(self, dados: Dict[str, Any]) -> None:
        """Salva dados no JSON com logs detalhados."""
        try:
            self.log("🔍 Salvando JSON em: {}".format(self.caminho_json), "debug")
            self.log("🔍 Dados a salvar: {} keys".format(len(dados.keys())), "debug")

            # Garantir que o diretório existe
            self.caminho_json.parent.mkdir(parents=True, exist_ok=True)

            with open(self.caminho_json, 'w', encoding='utf-8') as f:
                json.dump(dados, f, ensure_ascii=False, indent=2)

            # Verificar se foi salvo
            if self.caminho_json.exists():
                tamanho = self.caminho_json.stat().st_size
                self.log("✅ JSON salvo com sucesso! Tamanho: {} bytes".format(tamanho), "debug")
            else:
                self.log("❌ JSON NÃO foi salvo!", "error")

        except Exception as e:
            self.log("❌ Erro ao salvar JSON: {}".format(e), "error")
            import traceback
            self.log(traceback.format_exc(), "error")
            raise  # Re-lançar exceção para propagar o erro

    def _carregar_json(self) -> Dict[str, Any]:
        """Carrega dados do JSON."""
        if not self.caminho_json.exists():
            raise FileNotFoundError("JSON não encontrado: {}".format(self.caminho_json))

        with open(self.caminho_json, 'r', encoding='utf-8') as f:
            return json.load(f)

    def _extrair_codigo_objeto(self, objeto_completo: str) -> str:
        """Extrai código de 4 dígitos do objeto."""
        import re
        match = re.match(r'^(\d{4})', objeto_completo.strip())
        return match.group(1) if match else ''

    def log(self, mensagem: str, nivel: str = "info"):
        """Registra log via callback ou print."""
        if self.callback_log:
            self.callback_log(mensagem, nivel)
        else:
            prefixo = {
                "info": "INFO",
                "success": "SUCCESS",
                "warning": "WARNING",
                "error": "ERROR",
                "debug": "DEBUG"
            }.get(nivel, "LOG")
            print("[{}] {}".format(prefixo, mensagem))