"""
Exemplo de Uso - Gerenciador de Credenciais para SEI
=====================================================

Este exemplo demonstra como usar o CredencialManager do integra-nuvem
para armazenar e recuperar credenciais do SEI de forma segura.

IMPORTANTE: As credenciais são criptografadas com AES (Fernet) e
vinculadas à máquina específica.
"""

from integra_nuvem.utils import CredencialManager, criar_gerenciador

def exemplo_basico():
    """Exemplo básico: salvar e carregar credenciais do SEI"""
    print("=" * 70)
    print("EXEMPLO 1: Uso Básico")
    print("=" * 70)
    print()

    # Criar gerenciador de credenciais
    manager = CredencialManager()

    # Verificar se já existem credenciais salvas
    if manager.has_credentials():
        print("✓ Credenciais encontradas!")
        creds = manager.load_credentials()

        print(f"  Usuário: {creds.get('usuario')}")
        print(f"  Órgão: {creds.get('orgao')}")
        print(f"  Senha: {'*' * 10}")
    else:
        print("ℹ️  Nenhuma credencial salva")
        print("\nSalvando credenciais de exemplo...")

        # Salvar credenciais do SEI
        credenciais_sei = {
            'usuario': 'usuario@exemplo.com',
            'senha': 'senha_super_secreta',
            'orgao': 'MGI'
        }

        if manager.save_credentials(credenciais_sei):
            print("✓ Credenciais salvas com segurança!")


def exemplo_validacao():
    """Exemplo: validar se as credenciais necessárias estão presentes"""
    print("\n" + "=" * 70)
    print("EXEMPLO 2: Validação de Credenciais")
    print("=" * 70)
    print()

    manager = CredencialManager()

    # Campos obrigatórios para login no SEI
    campos_obrigatorios = ['usuario', 'senha', 'orgao']

    if manager.validate_credentials(campos_obrigatorios):
        print("✓ Todas as credenciais necessárias estão presentes!")
    else:
        print("❌ Credenciais incompletas. Campos obrigatórios:")
        print(f"  {', '.join(campos_obrigatorios)}")


def exemplo_atualizacao():
    """Exemplo: atualizar apenas alguns campos"""
    print("\n" + "=" * 70)
    print("EXEMPLO 3: Atualização Parcial")
    print("=" * 70)
    print()

    manager = CredencialManager()

    # Atualizar apenas o órgão (mantém usuário e senha)
    print("Atualizando apenas o órgão...")
    manager.update_credentials({'orgao': 'NOVO_ORGAO'})

    # Verificar
    creds = manager.load_credentials()
    print(f"✓ Órgão atualizado para: {creds.get('orgao')}")


def exemplo_uso_com_sei():
    """Exemplo: fluxo completo de uso com automação SEI"""
    print("\n" + "=" * 70)
    print("EXEMPLO 4: Fluxo Completo com SEI")
    print("=" * 70)
    print()

    manager = CredencialManager()

    # 1. Verificar se tem credenciais
    if not manager.has_credentials():
        print("📝 Primeira vez usando? Vamos salvar suas credenciais!")

        # Aqui você pediria ao usuário (em produção)
        # Por enquanto, usar valores de exemplo
        credenciais = {
            'usuario': input("Usuário (email): ") or "usuario@exemplo.com",
            'senha': input("Senha: ") or "senha123",
            'orgao': input("Órgão (MGI): ") or "MGI"
        }

        manager.save_credentials(credenciais)
        print("✓ Credenciais salvas!")

    # 2. Carregar credenciais
    creds = manager.load_credentials()

    # 3. Usar com automação SEI (simulado)
    print("\n🤖 Iniciando automação do SEI...")
    print(f"  Usuário: {creds['usuario']}")
    print(f"  Órgão: {creds['orgao']}")
    print("  Senha: [protegida]")

    # Aqui você usaria as credenciais com selenium
    # from integra_nuvem.sei import login
    # resultado = login.fazer_login(driver, creds['usuario'], creds['senha'], creds['orgao'])

    print("✓ Login simulado com sucesso!")


def exemplo_multiplas_contas():
    """Exemplo: gerenciar múltiplas contas usando app_name diferente"""
    print("\n" + "=" * 70)
    print("EXEMPLO 5: Múltiplas Contas")
    print("=" * 70)
    print()

    # Conta principal
    manager_principal = CredencialManager(app_name="SEI_PRINCIPAL")
    manager_principal.save_credentials({
        'usuario': 'usuario1@exemplo.com',
        'senha': 'senha1',
        'orgao': 'MGI'
    })
    print("✓ Conta principal salva")

    # Conta secundária
    manager_secundaria = CredencialManager(app_name="SEI_BACKUP")
    manager_secundaria.save_credentials({
        'usuario': 'usuario2@exemplo.com',
        'senha': 'senha2',
        'orgao': 'MGI'
    })
    print("✓ Conta backup salva")

    # Usar conta principal
    creds_principal = manager_principal.load_credentials()
    print(f"\nUsando conta principal: {creds_principal['usuario']}")

    # Limpar contas de teste
    manager_principal.clear_all()
    manager_secundaria.clear_all()
    print("\n✓ Contas de teste limpas")


def exemplo_seguranca():
    """Exemplo: demonstrar segurança do armazenamento"""
    print("\n" + "=" * 70)
    print("EXEMPLO 6: Segurança")
    print("=" * 70)
    print()

    manager = CredencialManager()

    # Obter informações sobre onde ficam armazenadas
    info = manager.obter_info()

    print("📁 Informações de armazenamento:")
    print(f"  Diretório: {info['config_dir']}")
    print(f"  Arquivo de credenciais: {info['credentials_file']}")
    print(f"  Arquivo de chave: (oculto)")
    print()
    print("🔒 Segurança:")
    print("  ✓ Criptografia AES (Fernet)")
    print("  ✓ Chave derivada da máquina (PBKDF2)")
    print("  ✓ 100.000 iterações no hash")
    print("  ✓ Credenciais vinculadas a este servidor")
    print()
    print("⚠️  IMPORTANTE:")
    print("  - Credenciais NÃO funcionam em outra máquina")
    print("  - Arquivo criptografado pode ser backupeado com segurança")
    print("  - Mas só pode ser descriptografado nesta máquina")


if __name__ == "__main__":
    print()
    print("╔══════════════════════════════════════════════════════════════════════╗")
    print("║                                                                      ║")
    print("║        EXEMPLOS DE USO - GERENCIADOR DE CREDENCIAIS SEI             ║")
    print("║                      INTEGRA-NUVEM                                   ║")
    print("║                                                                      ║")
    print("╚══════════════════════════════════════════════════════════════════════╝")
    print()

    # Executar exemplos
    exemplo_basico()
    exemplo_validacao()
    exemplo_atualizacao()
    exemplo_uso_com_sei()
    exemplo_multiplas_contas()
    exemplo_seguranca()

    print("\n" + "=" * 70)
    print("PRÓXIMOS PASSOS:")
    print("=" * 70)
    print()
    print("1. Integrar com a interface web")
    print("2. Criar endpoint API para gerenciar credenciais")
    print("3. Usar credenciais no login automático do SEI")
    print("4. Implementar refresh de credenciais")
    print()
    print("=" * 70)
    print()
