# Módulo GeradorPDFDocumento

## Visão Geral

Módulo integrado ao pacote `integra.sei` para geração automatizada de PDFs de documentos do sistema SEI.

## Características

### ✅ Otimizações Implementadas

1. **Uso de Path**: Todas as operações de caminho usam `pathlib.Path` para compatibilidade
2. **String formatting**: Usa `.format()` em vez de f-strings para PyInstaller
3. **Logging otimizado**: Sistema de callback para logging flexível
4. **Monitoramento inteligente**: Detecta downloads em múltiplas pastas
5. **Retry automático**: Aguarda downloads com timeout configurável
6. **Gestão de recursos**: Criação automática de pastas necessárias

### 🎯 Funcionalidades

- Geração de PDFs de documentos SEI
- Configuração automática do Chrome para downloads
- Monitoramento em múltiplas pastas (temp + Downloads do usuário)
- Renomeação automática com protocolo
- Movimentação para pasta de destino
- Debug detalhado em caso de timeout

## Instalação

O módulo já está integrado ao pacote `integra`:

```python
from integra.sei import GeradorPDFDocumento
```

## Uso Básico

```python
from integra.sei import GeradorPDFDocumento

# Criar instância
gerador = GeradorPDFDocumento(
    navegador=driver,              # WebDriver do Selenium
    pasta_destino="./pdfs",        # Onde salvar o PDF final
    documento="Nota Técnica",      # Texto para localizar documento
    protocolo="1234567",           # Protocolo para nomear arquivo
    callback_log=funcao_callback   # Opcional: função de logging
)

# Gerar PDF
arquivo_final = gerador.gerar_pdf()

if arquivo_final:
    print("PDF gerado: {}".format(arquivo_final))
```

## Callback de Logging

```python
def callback_log(mensagem: str, tipo: str = "info"):
    """
    Tipos aceitos: 'info', 'success', 'warning', 'error'
    """
    prefixos = {
        "info": "[INFO]",
        "success": "[OK]",
        "warning": "[AVISO]",
        "error": "[ERRO]"
    }
    print("{} {}".format(prefixos.get(tipo, "[INFO]"), mensagem))
```

## Fluxo de Operação

1. **Configuração inicial**
   - Cria pastas necessárias (destino + temp)
   - Configura Chrome para downloads na pasta temp

2. **Navegação**
   - Clica no documento na árvore
   - Aciona "Gerar Arquivo PDF"
   - Navega entre iframes
   - Clica no botão "Gerar"

3. **Download**
   - Monitora múltiplas pastas simultaneamente
   - Aguarda conclusão (timeout: 45s)
   - Detecta arquivos recentes

4. **Processamento**
   - Renomeia com protocolo
   - Move para pasta de destino
   - Valida arquivo final

## Gerenciamento de Pastas

### Pastas Monitoradas

1. **Pasta temporária**: `./temp_downloads` (principal)
2. **Downloads do usuário**: `~/Downloads` (fallback)
3. **Downloads alternativos**: `~/downloads` (fallback)

### Criação Automática

```python
# Cria automaticamente se não existirem
pasta_destino_final/
temp_downloads/
```

## Tratamento de Erros

### Timeout no Download

```python
# Após 45 segundos sem sucesso:
- Log detalhado das pastas monitoradas
- Lista de arquivos encontrados
- Timestamps e diferenças
- Exception levantada
```

### Falha na Configuração

```python
# Se CDP falhar:
- Tenta via JavaScript
- Emite warning se ambos falharem
- Continua execução
```

## Dependências

- `selenium`: Automação web
- `pathlib`: Manipulação de caminhos
- `integra.sei.documentos_arvore`: Navegação em documentos
- `integra.sei.icones_barra_processo`: Clique em ícones
- `integra.sei.iframes`: Navegação entre iframes
- `integra.utils.tempo`: Tempos aleatórios

## Exemplos

### Exemplo Completo

Ver arquivo: `exemplo_gerador_pdf_documento.py`

### Validação

Para testar as importações:

```bash
python teste_validacao_gerador_pdf.py
```

## Performance

### Otimizações para PyInstaller

- ✅ Sem f-strings
- ✅ Usa `Path.cwd()` em vez de `Path(__file__)`
- ✅ `.format()` para strings
- ✅ Imports explícitos

### Tempos Médios

- Configuração: < 1s
- Navegação: 3-5s
- Download: 5-15s
- Processamento: < 1s
- **Total**: 10-25s

## Limitações

1. Requer navegador já autenticado no SEI
2. Depende da estrutura HTML do SEI
3. Timeout fixo de 45s para downloads
4. Chrome DevTools Protocol pode não estar disponível

## Troubleshooting

### PDF não baixado

1. Verificar configuração do Chrome
2. Validar permissões de pasta
3. Aumentar timeout
4. Verificar logs detalhados

### Arquivo não encontrado

1. Verificar texto do documento
2. Validar iframe correto
3. Aguardar carregamento completo

### Erro ao mover arquivo

1. Verificar permissões
2. Validar pasta destino
3. Remover arquivo existente

## Changelog

### v1.0.0 (17/11/2024)
- Implementação inicial
- Otimizações para PyInstaller
- Sistema de logging com callback
- Monitoramento multi-pasta
- Tratamento robusto de erros

## Próximas Melhorias

- [ ] Timeout configurável
- [ ] Retry automático em falhas
- [ ] Suporte a múltiplos documentos
- [ ] Cache de configurações
- [ ] Métricas de performance
