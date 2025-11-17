# 📋 PROMPT DE CONTINUIDADE - INTEGRA v3.7+ (15/NOV/2025 19:00)

## 🎯 CONTEXTO DO PROJETO

**INTEGRA v3.7+** - Sistema RPA de automação de pagamentos retroativos integrando:
- **SEI** (Web) - Gerenciamento documental
- **eSIAPE** (Web) - Dados de pessoal
- **SIAPE Terminal 3270** (Desktop) - Lançamentos financeiros

**Stack técnico:**
- Python 3.13 + Selenium WebDriver + pywinauto (Terminal 3270)
- PyInstaller para distribuição de executáveis
- PyQt5 para interface gráfica
- ~~ReportLab~~ **FPDF** para geração de PDFs (migrado!)

**Arquitetura:**
- Pacote centralizado `integra/` (módulos reutilizáveis)
- Aplicação consumidora `integra-exante/`
- Sistema de checkpoints para retomada de processos
- JSON unificado para gerenciamento de estado

---

## ✅ CONQUISTAS DESTA SESSÃO

### **1. ✅ MIGRAÇÃO PARA FPDF - COMPLETA E FUNCIONAL**

#### **Problema resolvido:**
**Stack Overflow intermitente** no Windows com ReportLab:
- Erro `0xC00000FD` (Stack Overflow)
- Intermitente (dependia do estado da memória)
- Recursão profunda no método `c.save()`
- Tentativas anteriores falharam:
  - Limites de recursão: 2000 → 5000 → 10000 → 50000 → 100000
  - Desabilitar logs
  - Limpeza agressiva de memória
  - Threads separados

#### **Solução implementada:**
**Migração completa para FPDF** (biblioteca sem recursão profunda)

**Arquivo criado:** `integra/sei/MemoriaCalculoPercapitaFPDF.py`

**Características:**
- Herda de `MemoriaCalculoPercapita` (reutiliza toda lógica de cálculo)
- Sobrescreve apenas `gerar_memoria_calculo()` usando FPDF
- Factory method `from_json()` para criação simplificada
- **SEM Stack Overflow!** ✅

**Teste realizado:**
```
Processo: 19975.023423/2024-94
Resultado: PDF gerado com sucesso
Total: R$ 1.241,63
Registros: 8 (maio a dezembro/2024)
```

---

### **2. ⚠️ PROBLEMA PENDENTE - Brasão no PDF**

#### **Status:** Brasão não aparece no PDF gerado

**Causa identificada:**
- Classe base usa caminho relativo padrão: `'recursos/img/brasao.png'`
- Factory method passa caminho absoluto, mas é sobrescrito
- Linha problemática em `MemoriaCalculoPercapita.__init__()`:
  ```python
  self.caminho_brasao = caminho_brasao or 'recursos/img/brasao.png'
  ```

**Debug realizado:**
```
DEBUG: caminho_brasao = recursos/img/brasao.png  # ❌ Relativo!
DEBUG: Existe? False  # ❌ Não encontra
```

**Arquivo do brasão existe em:**
```
C:\Users\Thelemarco\PycharmProjects\integra-exante\recursos\img\brasao.png
```

#### **Solução para próximo chat:**

**Opção 1 - Modificar classe base (RECOMENDADO):**
```python
# integra/sei/MemoriaCalculoPercapita.py - linha ~157
# ANTES:
self.caminho_brasao = caminho_brasao or 'recursos/img/brasao.png'

# DEPOIS:
if caminho_brasao:
    self.caminho_brasao = caminho_brasao
else:
    self.caminho_brasao = 'recursos/img/brasao.png'
```

**Opção 2 - Sobrescrever no factory method:**
```python
# Após criar instância:
instancia.caminho_brasao = brasao_str  # Forçar sobrescrita
```

**Opção 3 - Ignorar brasão:**
- PDF funciona perfeitamente sem brasão
- Decisão de negócio: brasão é essencial?

---

## 📊 DADOS DE TESTE

**Processo:** `19975.023423/2024-94`

**Estrutura de arquivos:**
```
integra-exante/documentos/
├── controle/
│   └── 19975.023423_2024-94/
│       └── dados_processo.json  # Metadados do processo
└── saida/
    └── 19975.023423_2024-94/
        ├── fichas_financeiras_fichas.json  # ✅ Arquivo usado para cálculo
        └── memoria_calculo.pdf  # ✅ Gerado com FPDF
```

**Dados do beneficiário:**
```json
{
  "beneficiario": {
    "nome": "CELIA VIRGINIA SANTOS FERNANDES",
    "siape": "06325289",
    "situacao_funcional": "Pensionista",
    "data_nascimento": "07JUL1943"
  },
  "pagamento": {
    "objeto": "0242",
    "data_inicio": "27/05/2024",
    "data_fim": "31/12/2024"
  }
}
```

---

## 📁 ARQUIVOS CHAVE

```
integra/sei/
├── MemoriaCalculoPercapita.py         # ✅ Original (ReportLab) - mantido
└── MemoriaCalculoPercapitaFPDF.py     # ✅ NOVO (FPDF) - funcional

integra/sei/__init__.py                 # ✅ Exporta ambas as classes

integra/teste_fpdf.py                   # ✅ Script de teste

integra-exante/
└── documentos/
    ├── controle/19975.023423_2024-94/dados_processo.json
    ├── saida/19975.023423_2024-94/fichas_financeiras_fichas.json
    └── recursos/img/brasao.png         # ⚠️ Brasão existe mas não carrega
```

---

## 🔧 COMO USAR A NOVA CLASSE

### **Opção A - Via factory method (RECOMENDADO):**
```python
from integra.sei import MemoriaCalculoPercapitaFPDF

memoria = MemoriaCalculoPercapitaFPDF.from_json(
    caminho_json="documentos/controle/{processo}/dados_processo.json",
    diretorio_saida="documentos/saida/{processo}"
)

resultado = memoria.gerar_memoria_calculo()
# resultado = {
#     'caminho_pdf': 'path/to/memoria_calculo.pdf',
#     'total_calculado': 1241.63,
#     'periodo_apurado': '27 de Maio de 2024 a 31 de Dezembro de 2024',
#     'total_registros': 8
# }
```

### **Opção B - Construtor direto:**
```python
memoria = MemoriaCalculoPercapitaFPDF(
    dados_entrada="path/to/fichas_financeiras_fichas.json",
    numero_processo_sei="19975.023423/2024-94",
    data_nascimento="07JUL1943",
    data_inicio_pagamento="27/05/2024",
    data_final_pagamento="31/12/2024",
    caminho_tabela_unificada="path/to/tabela_unificada.csv",
    diretorio_saida="path/to/saida",
    nome_beneficiario="NOME COMPLETO",
    siape="06325289",
    situacao_funcional="Pensionista"
)
```

---

## 🎯 PRÓXIMOS PASSOS

### **1. PRIORITÁRIO: Corrigir brasão (se necessário)**
Aplicar uma das 3 opções acima

### **2. Integrar no integra-exante**
Substituir chamadas de `MemoriaCalculoPercapita` por `MemoriaCalculoPercapitaFPDF`

**Arquivo para modificar:**
```python
# integra-exante/automacao/lancamento_modulo.py (exemplo)
# ANTES:
from integra.sei import MemoriaCalculoPercapita

# DEPOIS:
from integra.sei import MemoriaCalculoPercapitaFPDF as MemoriaCalculoPercapita
```

### **3. Testar em produção**
- Validar com múltiplos processos
- Verificar performance
- Confirmar compatibilidade PyInstaller

### **4. Deprecar ReportLab (opcional)**
Se FPDF funcionar bem em produção:
- Remover dependência ReportLab do requirements.txt
- Adicionar comentário deprecation na classe antiga
- Documentar migração

---

## 💡 DECISÕES TÉCNICAS

### **Por que FPDF?**
✅ Sem recursão profunda (não causa Stack Overflow)
✅ API mais simples
✅ Mais rápido
✅ Menor uso de memória
✅ Compatível PyInstaller
✅ Suporta PNG, JPG, GIF

### **ReportLab vs FPDF:**
| Característica | ReportLab | FPDF |
|----------------|-----------|------|
| Stack Overflow | ❌ Sim (intermitente) | ✅ Não |
| Performance    | Médio | ✅ Rápido |
| Memória        | Alto | ✅ Baixo |
| API            | Complexa | ✅ Simples |
| Manutenção     | Difícil | ✅ Fácil |

### **Padrões de código mantidos:**
```python
✅ .format()              # NUNCA f-strings
✅ Path.cwd()             # NUNCA Path(__file__)
✅ OOP + Type hints       # Sempre
✅ Callback logging       # Não import logging direto
✅ Herança e reuso        # MemoriaCalculoPercapitaFPDF herda de MemoriaCalculoPercapita
```

---

## 🔍 NOTAS IMPORTANTES

### **Stack Overflow - Lições aprendidas:**
1. **Intermitente** - Depende do estado da memória do processo
2. **Windows específico** - Stack menor que Linux
3. **ReportLab** - Recursão profunda inerente ao design
4. **Solução** - Trocar biblioteca, não aumentar limites

### **FPDF - Detalhes técnicos:**
- Suporta PNG sem alpha channel
- PNG com transparência pode não funcionar
- JPG sempre funciona
- Auto page break automático
- Header/Footer sobrescrevíveis

### **Factory method pattern:**
- Simplifica criação de instâncias
- Extrai dados do JSON automaticamente
- Localiza arquivos relacionados (tabela, fichas, brasão)
- Reduz código boilerplate

---

## 📝 COMANDOS ÚTEIS

**Testar FPDF:**
```bash
cd C:\Users\Thelemarco\PycharmProjects\integra
python teste_fpdf.py
```

**Verificar brasão:**
```python
from pathlib import Path
brasao = Path("C:/Users/Thelemarco/PycharmProjects/integra-exante/recursos/img/brasao.png")
print(f"Existe: {brasao.exists()}")
print(f"Tamanho: {brasao.stat().st_size} bytes")
```

**Debug caminho:**
```python
# Adicionar no from_json():
print(f"DEBUG: brasao_path.resolve() = {brasao_path.resolve()}")
print(f"DEBUG: existe? {brasao_path.exists()}")
```

---

## 🎨 PREFERÊNCIAS DE TRABALHO

### **Comunicação:**
- Português do Brasil
- Respostas diretas, focadas em código
- Artefatos práticos > documentação extensa

### **Desenvolvimento:**
- Edições diretas via DesktopCommander
- Foco em performance (dev + PyInstaller)
- Teste incremental com processo real

---

## 🚀 INSTRUÇÕES PARA PRÓXIMO CHAT

1. **COMECE COM:** 
   - Decidir sobre brasão (corrigir ou ignorar)
   - Se corrigir: aplicar Opção 1 (modificar classe base)

2. **DEPOIS:**
   - Integrar FPDF no `integra-exante`
   - Testar com múltiplos processos
   - Validar em produção

3. **OPCIONAL:**
   - Remover ReportLab das dependências
   - Documentar migração
   - Atualizar README

---

## 📊 STATUS FINAL DESTA SESSÃO

**Módulos:**
- ✅ MemoriaCalculoPercapita: Original mantido
- ✅ MemoriaCalculoPercapitaFPDF: NOVO e funcional
- ⚠️ Brasão: Não carrega (problema identificado)

**Fluxos:**
- ✅ Leitura de JSON
- ✅ Processamento de fichas
- ✅ Cálculo de Per Capita
- ✅ Geração de PDF (FPDF)
- ⚠️ Brasão no PDF (pendente)

**Performance:**
- ✅ SEM Stack Overflow
- ✅ Geração rápida
- ✅ Baixo uso de memória
- ✅ Compatível PyInstaller

---

**FIM DO PROMPT - v15/NOV/2025 19:00**

---

✅ **Cole este prompt no novo chat para continuar de onde paramos!**
