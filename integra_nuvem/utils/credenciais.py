#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Módulo para gerenciamento seguro de credenciais do sistema INTEGRA-NUVEM.
Implementa criptografia Fernet para armazenamento local protegido.

Adaptado de: integra/utils/credenciais.py
Autor: Projeto INTEGRA
Adaptação: INTEGRA-NUVEM (Cloud/Headless)
"""

import os
import json
import base64
import getpass
import socket
from typing import Optional, Dict, Any
from pathlib import Path
from cryptography.fernet import Fernet, InvalidToken
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC


class CredencialManager:
    """
    Gerenciador de credenciais com armazenamento criptografado.

    Utiliza criptografia Fernet (AES) para proteger credenciais
    salvas localmente. A chave é derivada de informações da máquina
    e usuário, vinculando as credenciais ao sistema específico.

    Exemplo:
        >>> manager = CredencialManager(app_name="MeuApp")
        >>> manager.save_credentials({'username': 'user', 'password': 'pass'})
        >>> creds = manager.load_credentials()
    """

    def __init__(self, app_name: str = "INTEGRA_NUVEM", logger=None):
        """
        Inicializa o gerenciador de credenciais.

        Args:
            app_name: Nome da aplicação (usado para nomear arquivos)
            logger: Instância de logger (opcional). Se None, usa print()
        """
        self.app_name = app_name
        self.logger = logger

        # Determinar diretórios
        self.config_dir = self._get_config_dir()
        self.credentials_file = self.config_dir / f"{app_name.lower()}_credentials.enc"
        self.key_file = self.config_dir / f"{app_name.lower()}_key.bin"

        # Criar diretório de configuração se não existir
        self._ensure_config_dir()

        # Inicializar criptografia
        self.key = self._get_or_create_key()
        self.cipher = Fernet(self.key)

    def _log(self, mensagem: str, nivel: str = "info"):
        """
        Registra mensagem no logger ou usa print como fallback.

        Args:
            mensagem: Mensagem a ser registrada
            nivel: Nível do log (info, warning, error)
        """
        if self.logger:
            if hasattr(self.logger, nivel):
                getattr(self.logger, nivel)(mensagem)
            else:
                self.logger.info(mensagem)
        elif nivel == "error":
            print(f"ERRO: {mensagem}")
        else:
            print(mensagem)

    def _get_config_dir(self) -> Path:
        """
        Determina o diretório de configuração apropriado para a plataforma.

        Returns:
            Path: Caminho para o diretório de configuração
        """
        if os.name == 'nt':  # Windows
            base_dir = Path(os.environ.get('APPDATA', '')) / self.app_name
        elif os.name == 'posix':
            if 'darwin' in os.sys.platform:  # macOS
                base_dir = Path.home() / 'Library' / 'Application Support' / self.app_name
            else:  # Linux
                base_dir = Path.home() / f'.{self.app_name.lower()}'
        else:
            # Fallback genérico
            base_dir = Path.home() / f'.{self.app_name.lower()}'

        return base_dir

    def _ensure_config_dir(self):
        """Garante que o diretório de configuração existe."""
        try:
            self.config_dir.mkdir(parents=True, exist_ok=True)
        except Exception as e:
            self._log(f"Erro ao criar diretório de configuração: {e}", "error")
            raise

    def _get_machine_identifier(self) -> str:
        """
        Gera identificador único baseado na máquina e usuário.

        Returns:
            str: Identificador da máquina + usuário
        """
        # Tentar obter do ambiente (Windows)
        machine_name = os.environ.get('COMPUTERNAME', '')
        user_name = os.environ.get('USERNAME', '')

        # Fallback para sistemas Unix
        if not machine_name:
            try:
                machine_name = socket.gethostname()
            except Exception:
                machine_name = 'unknown_host'

        if not user_name:
            try:
                user_name = getpass.getuser()
            except Exception:
                user_name = 'unknown_user'

        return f"{machine_name}_{user_name}_{self.app_name}"

    def _get_or_create_key(self) -> bytes:
        """
        Recupera a chave de criptografia existente ou cria uma nova.

        A chave é derivada usando PBKDF2 com informações da máquina,
        vinculando as credenciais ao sistema específico.

        Returns:
            bytes: Chave de criptografia Fernet
        """
        if self.key_file.exists():
            try:
                # Carregar chave existente
                with open(self.key_file, 'rb') as file:
                    key = file.read()
                self._log("Chave de criptografia carregada")
                return key
            except Exception as e:
                self._log(f"Erro ao carregar chave, gerando nova: {e}", "warning")

        # Gerar nova chave
        try:
            salt = os.urandom(16)
            kdf = PBKDF2HMAC(
                algorithm=hashes.SHA256(),
                length=32,
                salt=salt,
                iterations=100000,
            )

            # Senha baseada em identificador da máquina
            identifier = self._get_machine_identifier()
            password = identifier.encode()
            key = base64.urlsafe_b64encode(kdf.derive(password))

            # Salvar a chave
            with open(self.key_file, 'wb') as file:
                file.write(key)

            self._log(f"Nova chave de criptografia gerada em: {self.key_file}")
            return key

        except Exception as e:
            self._log(f"Erro ao gerar chave de criptografia: {e}", "error")
            raise

    def save_credentials(self, credentials: Dict[str, Any]) -> bool:
        """
        Salva as credenciais de forma criptografada.

        Args:
            credentials: Dicionário com as credenciais a serem salvas

        Returns:
            bool: True se as credenciais foram salvas com sucesso

        Raises:
            ValueError: Se credentials não for um dicionário válido
        """
        if not isinstance(credentials, dict):
            raise ValueError("Credenciais devem ser um dicionário")

        if not credentials:
            self._log("Aviso: Tentativa de salvar credenciais vazias", "warning")
            return False

        try:
            # Converter para JSON e criptografar
            data = json.dumps(credentials, ensure_ascii=False).encode('utf-8')
            encrypted_data = self.cipher.encrypt(data)

            # Garantir que o diretório existe
            self._ensure_config_dir()

            # Salvar no arquivo
            with open(self.credentials_file, 'wb') as file:
                file.write(encrypted_data)

            self._log(f"Credenciais salvas em: {self.credentials_file}")
            return True

        except Exception as e:
            self._log(f"Erro ao salvar credenciais: {e}", "error")
            return False

    def load_credentials(self) -> Optional[Dict[str, Any]]:
        """
        Carrega as credenciais salvas anteriormente.

        Returns:
            dict: Dicionário com as credenciais ou None se não houver
                 ou ocorrer um erro
        """
        if not self.credentials_file.exists():
            self._log("Nenhuma credencial salva encontrada")
            return None

        try:
            # Ler e descriptografar
            with open(self.credentials_file, 'rb') as file:
                encrypted_data = file.read()

            decrypted_data = self.cipher.decrypt(encrypted_data)
            credentials = json.loads(decrypted_data.decode('utf-8'))

            self._log("Credenciais carregadas com sucesso")
            return credentials

        except InvalidToken:
            self._log("Erro: Token de criptografia inválido. Credenciais podem ter sido criadas em outra máquina.",
                      "error")
            return None
        except json.JSONDecodeError as e:
            self._log(f"Erro ao decodificar credenciais: {e}", "error")
            return None
        except Exception as e:
            self._log(f"Erro ao carregar credenciais: {e}", "error")
            return None

    def update_credentials(self, updates: Dict[str, Any]) -> bool:
        """
        Atualiza credenciais existentes parcialmente.

        Args:
            updates: Dicionário com campos a serem atualizados

        Returns:
            bool: True se a atualização foi bem-sucedida
        """
        # Carregar credenciais existentes
        current = self.load_credentials() or {}

        # Atualizar com novos valores
        current.update(updates)

        # Salvar
        return self.save_credentials(current)

    def clear_credentials(self) -> bool:
        """
        Remove as credenciais salvas.

        Returns:
            bool: True se o arquivo de credenciais foi removido com sucesso
        """
        if not self.credentials_file.exists():
            self._log("Nenhuma credencial para remover")
            return True

        try:
            self.credentials_file.unlink()
            self._log(f"Credenciais removidas: {self.credentials_file}")
            return True
        except Exception as e:
            self._log(f"Erro ao remover credenciais: {e}", "error")
            return False

    def clear_all(self) -> bool:
        """
        Remove tanto as credenciais quanto a chave de criptografia.

        Returns:
            bool: True se ambos foram removidos com sucesso
        """
        success = True

        if self.credentials_file.exists():
            try:
                self.credentials_file.unlink()
                self._log("Credenciais removidas")
            except Exception as e:
                self._log(f"Erro ao remover credenciais: {e}", "error")
                success = False

        if self.key_file.exists():
            try:
                self.key_file.unlink()
                self._log("Chave de criptografia removida")
            except Exception as e:
                self._log(f"Erro ao remover chave: {e}", "error")
                success = False

        return success

    def has_credentials(self) -> bool:
        """
        Verifica se existem credenciais salvas.

        Returns:
            bool: True se existem credenciais salvas
        """
        return self.credentials_file.exists()

    def get_credential(self, key: str, default: Any = None) -> Any:
        """
        Obtém um campo específico das credenciais.

        Args:
            key: Nome do campo a ser recuperado
            default: Valor padrão se o campo não existir

        Returns:
            Valor do campo ou default
        """
        credentials = self.load_credentials()
        if credentials:
            return credentials.get(key, default)
        return default

    def validate_credentials(self, required_fields: list) -> bool:
        """
        Valida se as credenciais contêm todos os campos obrigatórios.

        Args:
            required_fields: Lista de campos obrigatórios

        Returns:
            bool: True se todos os campos estão presentes e não vazios
        """
        credentials = self.load_credentials()
        if not credentials:
            return False

        for field in required_fields:
            if field not in credentials or not credentials[field]:
                self._log(f"Campo obrigatório ausente ou vazio: {field}", "warning")
                return False

        return True

    def obter_info(self) -> Dict[str, Any]:
        """
        Obtém informações sobre o gerenciador de credenciais.

        Returns:
            dict: Informações do gerenciador
        """
        return {
            'app_name': self.app_name,
            'config_dir': str(self.config_dir),
            'credentials_file': str(self.credentials_file),
            'has_credentials': self.has_credentials(),
            'key_file_exists': self.key_file.exists(),
        }


# Função de conveniência para criar gerenciador com logger do INTEGRA-NUVEM
def criar_gerenciador(app_name: str = "INTEGRA_NUVEM", logger=None) -> CredencialManager:
    """
    Cria uma instância de CredencialManager com configuração padrão.

    Args:
        app_name: Nome da aplicação
        logger: Logger opcional (pode ser instância de integra.comum.logger)

    Returns:
        CredencialManager: Instância configurada
    """
    return CredencialManager(app_name=app_name, logger=logger)


# Exemplo de uso
if __name__ == "__main__":
    print("=== Teste do CredencialManager INTEGRA-NUVEM ===\n")

    # Criar gerenciador
    manager = CredencialManager(app_name="INTEGRA_TEST")

    # Mostrar informações
    info = manager.obter_info()
    print("Informações do gerenciador:")
    for key, value in info.items():
        print(f"  {key}: {value}")

    # Testar salvar credenciais
    print("\nTestando salvar credenciais...")
    test_creds = {
        'username': 'usuario_teste',
        'password': 'senha_teste',
        'token': 'token_teste',
        'sistema': 'SEI'
    }

    if manager.save_credentials(test_creds):
        print("✓ Credenciais salvas com sucesso")

    # Testar carregar credenciais
    print("\nTestando carregar credenciais...")
    loaded = manager.load_credentials()
    if loaded:
        print("✓ Credenciais carregadas:")
        for key, value in loaded.items():
            if 'password' in key.lower() or 'token' in key.lower():
                print(f"  {key}: {'*' * len(str(value))}")
            else:
                print(f"  {key}: {value}")

    # Testar atualização parcial
    print("\nTestando atualização parcial...")
    if manager.update_credentials({'token': 'novo_token'}):
        print("✓ Credenciais atualizadas")

    # Testar validação
    print("\nTestando validação...")
    is_valid = manager.validate_credentials(['username', 'password'])
    print(f"✓ Credenciais válidas: {is_valid}")

    # Limpar tudo
    print("\nLimpando dados de teste...")
    if manager.clear_all():
        print("✓ Dados removidos com sucesso")

    print("\n=== Teste concluído ===")