"""
Módulo base para integrações HTTP entre sistemas
"""

import requests
import time
from typing import Dict, Any, Optional
from .logger import criar_logger


class IntegradorSistemas:
    """
    Classe base para integração com sistemas via HTTP/REST

    Funcionalidades:
    - Requisições HTTP com retry automático
    - Tratamento de erros padronizado
    - Logging integrado
    - Timeout configurável
    """

    def __init__(self, url_base: str, timeout: int = 30, max_tentativas: int = 3):
        """
        Inicializa o integrador

        Args:
            url_base: URL base da API (ex: https://api.sistema.gov.br)
            timeout: Timeout para requisições em segundos
            max_tentativas: Número máximo de tentativas em caso de falha
        """
        self.url_base = url_base.rstrip('/')
        self.timeout = timeout
        self.max_tentativas = max_tentativas
        self.sessao = requests.Session()
        self.logger = criar_logger(self.__class__.__name__)
        self.headers = {
            'User-Agent': 'INTEGRA/1.0',
            'Accept': 'application/json',
            'Content-Type': 'application/json'
        }

    def configurar_autenticacao(self, tipo: str, **kwargs):
        """
        Configura autenticação para as requisições

        Args:
            tipo: Tipo de autenticação ('bearer', 'basic', 'custom')
            **kwargs: Parâmetros adicionais (token, usuario, senha, etc)
        """
        if tipo == 'bearer':
            token = kwargs.get('token')
            self.headers['Authorization'] = f'Bearer {token}'
        elif tipo == 'basic':
            usuario = kwargs.get('usuario')
            senha = kwargs.get('senha')
            self.sessao.auth = (usuario, senha)
        elif tipo == 'custom':
            self.headers.update(kwargs.get('headers', {}))

        self.logger.info(f"Autenticação configurada: {tipo}")

    def fazer_requisicao(
            self,
            endpoint: str,
            metodo: str = "GET",
            dados: Optional[Dict] = None,
            params: Optional[Dict] = None,
            headers_adicionais: Optional[Dict] = None
    ) -> Any:
        """
        Realiza requisição HTTP com retry automático

        Args:
            endpoint: Endpoint da API (será concatenado com url_base)
            metodo: Método HTTP (GET, POST, PUT, DELETE)
            dados: Dados para enviar no body (JSON)
            params: Query parameters
            headers_adicionais: Headers adicionais para esta requisição

        Returns:
            Resposta da API (geralmente dict ou list)
        """
        url = f"{self.url_base}/{endpoint.lstrip('/')}"
        headers = {**self.headers, **(headers_adicionais or {})}

        self.logger.info(f"Requisição {metodo} para: {url}")

        for tentativa in range(1, self.max_tentativas + 1):
            try:
                response = self.sessao.request(
                    method=metodo,
                    url=url,
                    json=dados,
                    params=params,
                    headers=headers,
                    timeout=self.timeout
                )

                # Lança exceção para status codes de erro
                response.raise_for_status()

                self.logger.info(f"Requisição bem-sucedida: {response.status_code}")

                # Tentar retornar JSON, senão retornar texto
                try:
                    return response.json()
                except ValueError:
                    return response.text

            except requests.exceptions.Timeout:
                self.logger.warning(f"Timeout na tentativa {tentativa}/{self.max_tentativas}")
                if tentativa == self.max_tentativas:
                    raise
                time.sleep(2 ** tentativa)  # Backoff exponencial

            except requests.exceptions.HTTPError as e:
                self.logger.error(f"Erro HTTP {response.status_code}: {e}")
                raise

            except requests.exceptions.RequestException as e:
                self.logger.error(f"Erro na requisição (tentativa {tentativa}): {e}")
                if tentativa == self.max_tentativas:
                    raise
                time.sleep(2 ** tentativa)

    def get(self, endpoint: str, params: Optional[Dict] = None) -> Any:
        """Atalho para requisição GET"""
        return self.fazer_requisicao(endpoint, "GET", params=params)

    def post(self, endpoint: str, dados: Dict) -> Any:
        """Atalho para requisição POST"""
        return self.fazer_requisicao(endpoint, "POST", dados=dados)

    def put(self, endpoint: str, dados: Dict) -> Any:
        """Atalho para requisição PUT"""
        return self.fazer_requisicao(endpoint, "PUT", dados=dados)

    def delete(self, endpoint: str) -> Any:
        """Atalho para requisição DELETE"""
        return self.fazer_requisicao(endpoint, "DELETE")

    def validar_resposta(self, resposta: Dict, campos_obrigatorios: list = None) -> bool:
        """
        Valida estrutura básica da resposta

        Args:
            resposta: Dicionário com a resposta da API
            campos_obrigatorios: Lista de campos que devem estar presentes

        Returns:
            True se válida, False caso contrário
        """
        if not isinstance(resposta, dict):
            self.logger.error("Resposta não é um dicionário válido")
            return False

        if campos_obrigatorios:
            campos_faltantes = [c for c in campos_obrigatorios if c not in resposta]
            if campos_faltantes:
                self.logger.error(f"Campos obrigatórios ausentes: {campos_faltantes}")
                return False

        return True

    def fechar(self):
        """Fecha a sessão HTTP"""
        self.sessao.close()
        self.logger.info("Sessão HTTP fechada")