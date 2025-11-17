#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Teste Automatizado - API de Credenciais
========================================

Testa todos os endpoints de gerenciamento de credenciais do INTEGRA-NUVEM.

Uso:
    python tests/test_credenciais_api.py
"""

import requests
import json
from typing import Dict, Any

# Configuração
BASE_URL = "http://localhost:8001"
API_URL = f"{BASE_URL}/api/credenciais"


class TesteCredenciaisAPI:
    """Classe para testar os endpoints de credenciais"""

    def __init__(self):
        self.resultados = []
        self.erros = []

    def log_sucesso(self, mensagem: str):
        """Registra um teste bem-sucedido"""
        print(f"✓ {mensagem}")
        self.resultados.append(("SUCESSO", mensagem))

    def log_erro(self, mensagem: str):
        """Registra um erro de teste"""
        print(f"✗ {mensagem}")
        self.erros.append(mensagem)
        self.resultados.append(("ERRO", mensagem))

    def imprimir_resposta(self, response: requests.Response):
        """Imprime detalhes da resposta HTTP"""
        print(f"  Status: {response.status_code}")
        try:
            print(f"  Resposta: {json.dumps(response.json(), indent=2, ensure_ascii=False)}")
        except:
            print(f"  Resposta: {response.text}")

    def teste_1_limpar_inicial(self) -> bool:
        """Teste 1: Limpar credenciais existentes"""
        print("\n" + "="*70)
        print("TESTE 1: Limpar credenciais existentes (se houver)")
        print("="*70)

        try:
            response = requests.delete(API_URL)
            self.imprimir_resposta(response)

            if response.status_code == 200:
                self.log_sucesso("Credenciais limpas ou nenhuma para limpar")
                return True
            else:
                self.log_erro(f"Falha ao limpar credenciais: {response.status_code}")
                return False
        except Exception as e:
            self.log_erro(f"Erro ao limpar credenciais: {str(e)}")
            return False

    def teste_2_status_vazio(self) -> bool:
        """Teste 2: Verificar status quando não há credenciais"""
        print("\n" + "="*70)
        print("TESTE 2: Verificar status sem credenciais")
        print("="*70)

        try:
            response = requests.get(f"{API_URL}/status")
            self.imprimir_resposta(response)

            if response.status_code == 200:
                data = response.json()
                if not data.get("has_credentials"):
                    self.log_sucesso("Status correto: sem credenciais")
                    return True
                else:
                    self.log_erro("Status incorreto: indica credenciais existentes")
                    return False
            else:
                self.log_erro(f"Falha ao verificar status: {response.status_code}")
                return False
        except Exception as e:
            self.log_erro(f"Erro ao verificar status: {str(e)}")
            return False

    def teste_3_validar_vazio(self) -> bool:
        """Teste 3: Validar credenciais quando não há nenhuma"""
        print("\n" + "="*70)
        print("TESTE 3: Validar sem credenciais")
        print("="*70)

        try:
            response = requests.get(f"{API_URL}/validar")
            self.imprimir_resposta(response)

            if response.status_code == 200:
                data = response.json()
                if not data.get("is_valid"):
                    self.log_sucesso("Validação correta: credenciais inválidas")
                    return True
                else:
                    self.log_erro("Validação incorreta: indica credenciais válidas")
                    return False
            else:
                self.log_erro(f"Falha ao validar: {response.status_code}")
                return False
        except Exception as e:
            self.log_erro(f"Erro ao validar: {str(e)}")
            return False

    def teste_4_salvar_credenciais(self) -> bool:
        """Teste 4: Salvar novas credenciais"""
        print("\n" + "="*70)
        print("TESTE 4: Salvar credenciais")
        print("="*70)

        credenciais = {
            "usuario": "teste@exemplo.com",
            "senha": "senha_teste_123",
            "orgao": "MGI"
        }

        try:
            response = requests.post(
                API_URL,
                json=credenciais,
                headers={"Content-Type": "application/json"}
            )
            self.imprimir_resposta(response)

            if response.status_code == 200:
                data = response.json()
                if data.get("status") == "sucesso":
                    self.log_sucesso("Credenciais salvas com sucesso")
                    return True
                else:
                    self.log_erro(f"Status inesperado: {data.get('status')}")
                    return False
            else:
                self.log_erro(f"Falha ao salvar credenciais: {response.status_code}")
                return False
        except Exception as e:
            self.log_erro(f"Erro ao salvar credenciais: {str(e)}")
            return False

    def teste_5_status_com_credenciais(self) -> bool:
        """Teste 5: Verificar status após salvar credenciais"""
        print("\n" + "="*70)
        print("TESTE 5: Verificar status com credenciais")
        print("="*70)

        try:
            response = requests.get(f"{API_URL}/status")
            self.imprimir_resposta(response)

            if response.status_code == 200:
                data = response.json()
                if (data.get("has_credentials") and
                    data.get("usuario") == "teste@exemplo.com" and
                    data.get("orgao") == "MGI" and
                    data.get("is_valid")):
                    self.log_sucesso("Status correto: credenciais presentes e válidas")
                    return True
                else:
                    self.log_erro("Status incorreto após salvar")
                    return False
            else:
                self.log_erro(f"Falha ao verificar status: {response.status_code}")
                return False
        except Exception as e:
            self.log_erro(f"Erro ao verificar status: {str(e)}")
            return False

    def teste_6_validar_com_credenciais(self) -> bool:
        """Teste 6: Validar credenciais salvas"""
        print("\n" + "="*70)
        print("TESTE 6: Validar credenciais salvas")
        print("="*70)

        try:
            response = requests.get(f"{API_URL}/validar")
            self.imprimir_resposta(response)

            if response.status_code == 200:
                data = response.json()
                if data.get("is_valid") and data.get("has_credentials"):
                    self.log_sucesso("Validação correta: credenciais válidas")
                    return True
                else:
                    self.log_erro("Validação incorreta após salvar")
                    return False
            else:
                self.log_erro(f"Falha ao validar: {response.status_code}")
                return False
        except Exception as e:
            self.log_erro(f"Erro ao validar: {str(e)}")
            return False

    def teste_7_atualizar_credenciais(self) -> bool:
        """Teste 7: Atualizar credenciais existentes"""
        print("\n" + "="*70)
        print("TESTE 7: Atualizar credenciais")
        print("="*70)

        credenciais_novas = {
            "usuario": "usuario_atualizado@exemplo.com",
            "senha": "nova_senha_456",
            "orgao": "OUTRO_ORGAO"
        }

        try:
            response = requests.put(
                API_URL,
                json=credenciais_novas,
                headers={"Content-Type": "application/json"}
            )
            self.imprimir_resposta(response)

            if response.status_code == 200:
                data = response.json()
                if data.get("status") == "sucesso":
                    self.log_sucesso("Credenciais atualizadas com sucesso")
                    return True
                else:
                    self.log_erro(f"Status inesperado: {data.get('status')}")
                    return False
            else:
                self.log_erro(f"Falha ao atualizar credenciais: {response.status_code}")
                return False
        except Exception as e:
            self.log_erro(f"Erro ao atualizar credenciais: {str(e)}")
            return False

    def teste_8_verificar_atualizacao(self) -> bool:
        """Teste 8: Verificar se atualização foi efetivada"""
        print("\n" + "="*70)
        print("TESTE 8: Verificar atualização")
        print("="*70)

        try:
            response = requests.get(f"{API_URL}/status")
            self.imprimir_resposta(response)

            if response.status_code == 200:
                data = response.json()
                if (data.get("usuario") == "usuario_atualizado@exemplo.com" and
                    data.get("orgao") == "OUTRO_ORGAO"):
                    self.log_sucesso("Atualização verificada: dados corretos")
                    return True
                else:
                    self.log_erro("Atualização não refletida nos dados")
                    return False
            else:
                self.log_erro(f"Falha ao verificar atualização: {response.status_code}")
                return False
        except Exception as e:
            self.log_erro(f"Erro ao verificar atualização: {str(e)}")
            return False

    def teste_9_limpar_final(self) -> bool:
        """Teste 9: Limpar credenciais ao final"""
        print("\n" + "="*70)
        print("TESTE 9: Limpar credenciais (limpeza final)")
        print("="*70)

        try:
            response = requests.delete(API_URL)
            self.imprimir_resposta(response)

            if response.status_code == 200:
                data = response.json()
                if data.get("status") == "sucesso":
                    self.log_sucesso("Credenciais removidas com sucesso")
                    return True
                else:
                    self.log_erro(f"Status inesperado: {data.get('status')}")
                    return False
            else:
                self.log_erro(f"Falha ao limpar credenciais: {response.status_code}")
                return False
        except Exception as e:
            self.log_erro(f"Erro ao limpar credenciais: {str(e)}")
            return False

    def teste_10_verificar_limpeza(self) -> bool:
        """Teste 10: Verificar se limpeza foi efetivada"""
        print("\n" + "="*70)
        print("TESTE 10: Verificar limpeza")
        print("="*70)

        try:
            response = requests.get(f"{API_URL}/status")
            self.imprimir_resposta(response)

            if response.status_code == 200:
                data = response.json()
                if not data.get("has_credentials"):
                    self.log_sucesso("Limpeza verificada: sem credenciais")
                    return True
                else:
                    self.log_erro("Limpeza não efetivada: ainda há credenciais")
                    return False
            else:
                self.log_erro(f"Falha ao verificar limpeza: {response.status_code}")
                return False
        except Exception as e:
            self.log_erro(f"Erro ao verificar limpeza: {str(e)}")
            return False

    def executar_todos_testes(self):
        """Executa todos os testes em sequência"""
        print("\n╔══════════════════════════════════════════════════════════════════════╗")
        print("║                                                                      ║")
        print("║        TESTE AUTOMATIZADO - API DE CREDENCIAIS                       ║")
        print("║                   INTEGRA-NUVEM                                      ║")
        print("║                                                                      ║")
        print("╚══════════════════════════════════════════════════════════════════════╝")
        print(f"\nEndpoint testado: {API_URL}")

        # Executar testes
        testes = [
            self.teste_1_limpar_inicial,
            self.teste_2_status_vazio,
            self.teste_3_validar_vazio,
            self.teste_4_salvar_credenciais,
            self.teste_5_status_com_credenciais,
            self.teste_6_validar_com_credenciais,
            self.teste_7_atualizar_credenciais,
            self.teste_8_verificar_atualizacao,
            self.teste_9_limpar_final,
            self.teste_10_verificar_limpeza,
        ]

        for teste in testes:
            teste()

        # Relatório final
        self.imprimir_relatorio()

    def imprimir_relatorio(self):
        """Imprime relatório final dos testes"""
        print("\n" + "="*70)
        print("RELATÓRIO FINAL")
        print("="*70)

        total = len(self.resultados)
        sucessos = len([r for r in self.resultados if r[0] == "SUCESSO"])
        erros = len(self.erros)

        print(f"\nTotal de testes: {total}")
        print(f"✓ Sucessos: {sucessos}")
        print(f"✗ Erros: {erros}")

        if erros == 0:
            print("\n🎉 TODOS OS TESTES PASSARAM! 🎉")
            print("\n✓ API de credenciais está funcionando corretamente")
            print("✓ Todos os endpoints responderam como esperado")
            print("✓ Fluxo completo de gerenciamento de credenciais validado")
        else:
            print("\n⚠️  ALGUNS TESTES FALHARAM")
            print("\nErros encontrados:")
            for erro in self.erros:
                print(f"  - {erro}")

        print("\n" + "="*70)
        print()


def main():
    """Função principal"""
    teste = TesteCredenciaisAPI()
    teste.executar_todos_testes()


if __name__ == "__main__":
    main()
