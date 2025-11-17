"""
Módulo para verificar disponibilidade e tempo de resposta de sistemas web.
"""

import logging
import time
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
import requests
from requests.exceptions import RequestException, Timeout, ConnectionError

# Desabilitar warnings de SSL
import urllib3
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)


@dataclass
class ResultadoVerificacao:
    """Resultado da verificação de um sistema"""
    url: str
    disponivel: bool
    tempo_resposta: float
    status_code: Optional[int] = None
    mensagem: str = ""


class VerificadorSistemas:
    """Verifica disponibilidade de sistemas web."""

    URLS_SISTEMAS = {
        'SEI': 'https://colaboragov.sei.gov.br/sip/modulos/MF/login_especial/login_especial.php?sigla_orgao_sistema=MGI&sigla_sistema=SEI',
        'ESIAPE': 'https://esiape.sigepe.gov.br/modsiape/servlet/StartCISPage?PAGEURL=/cisnatural/NatLogon.html&xciParameters.natsession=modsiape',
        'SIAPE': 'https://www1.siapenet.gov.br/orgao/Login.do?method=inicio',
        'SIGEPE': 'https://admsistema.sigepe.gov.br/sigepe-as-web/private/areaTrabalho/index.jsf'
    }

    def __init__(
        self,
        timeout: int = 30,
        tempo_maximo_aceitavel: float = 15.0,
        callback_log: Optional[callable] = None
    ):
        self.timeout = timeout
        self.tempo_maximo_aceitavel = tempo_maximo_aceitavel
        self.callback_log = callback_log
        self.logger = logging.getLogger(__name__)

    def log(self, mensagem: str, tipo: str = "info"):
        if self.callback_log:
            self.callback_log(mensagem, tipo)

        if tipo == "error":
            self.logger.error(mensagem)
        elif tipo == "warning":
            self.logger.warning(mensagem)
        else:
            self.logger.info(mensagem)

    def verificar_url(self, url: str, nome_sistema: str = "") -> ResultadoVerificacao:
        """Verifica uma URL específica."""
        nome = nome_sistema or url

        try:
            inicio = time.time()

            response = requests.get(
                url,
                timeout=self.timeout,
                allow_redirects=True,
                verify=False,  # Desabilita SSL
                headers={
                    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
                }
            )

            tempo_resposta = time.time() - inicio
            status_ok = response.status_code in [200, 301, 302, 401, 403, 500]

            if status_ok and tempo_resposta <= self.tempo_maximo_aceitavel:
                mensagem = f"OK ({tempo_resposta:.2f}s)"
                return ResultadoVerificacao(url, True, tempo_resposta, response.status_code, mensagem)
            elif status_ok:
                mensagem = f"Lento ({tempo_resposta:.2f}s)"
                return ResultadoVerificacao(url, True, tempo_resposta, response.status_code, mensagem)
            else:
                mensagem = f"Status {response.status_code}"
                return ResultadoVerificacao(url, False, tempo_resposta, response.status_code, mensagem)

        except Timeout:
            return ResultadoVerificacao(url, False, self.timeout, None, f"Timeout (>{self.timeout}s)")

        except requests.exceptions.SSLError:
            # SSL falhou mas sistema pode estar online
            return ResultadoVerificacao(
                url, True, 0, None,
                "SSL ignorado - sistema acessível via Selenium"
            )

        except ConnectionError as e:
            erro_str = str(e).lower()
            if "name or service" in erro_str:
                msg = "Sem internet ou DNS falhou"
            else:
                msg = "Erro de conexão"
            return ResultadoVerificacao(url, False, 0, None, msg)

        except Exception as e:
            return ResultadoVerificacao(url, False, 0, None, f"{type(e).__name__}")

    def verificar_sistemas(
        self,
        sistemas: List[str],
        continuar_com_avisos: bool = True
    ) -> Tuple[bool, Dict[str, ResultadoVerificacao]]:
        """Verifica múltiplos sistemas."""
        self.log("Verificando sistemas...", "info")

        resultados = {}
        algum_indisponivel = False

        for sistema in sistemas:
            if sistema not in self.URLS_SISTEMAS:
                continue

            url = self.URLS_SISTEMAS[sistema]
            self.log(f"Testando {sistema}...", "info")

            resultado = self.verificar_url(url, sistema)
            resultados[sistema] = resultado

            if resultado.disponivel:
                self.log(f"  {sistema}: {resultado.mensagem}", "success")
            else:
                self.log(f"  {sistema}: {resultado.mensagem}", "error")
                algum_indisponivel = True

        if algum_indisponivel:
            self.log("Alguns sistemas indisponíveis", "warning")
            pode_continuar = continuar_com_avisos
        else:
            self.log("Sistemas operacionais", "success")
            pode_continuar = True

        return pode_continuar, resultados

    def verificar_urls_customizadas(
        self,
        urls: Dict[str, str],
        continuar_com_avisos: bool = True
    ) -> Tuple[bool, Dict[str, ResultadoVerificacao]]:
        """Verifica URLs customizadas."""
        resultados = {}
        algum_indisponivel = False

        for nome, url in urls.items():
            resultado = self.verificar_url(url, nome)
            resultados[nome] = resultado

            if not resultado.disponivel:
                algum_indisponivel = True

        pode_continuar = not algum_indisponivel or continuar_com_avisos
        return pode_continuar, resultados