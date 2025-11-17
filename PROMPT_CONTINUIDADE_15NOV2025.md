# 📋 PROMPT DE CONTINUIDADE - INTEGRA v3.7+ (15/NOV/2025 01:00)

## 🎯 CONTEXTO DO PROJETO

**INTEGRA v3.7+** - Sistema RPA de automação de pagamentos retroativos integrando:
- **SEI** (Web) - Gerenciamento documental
- **eSIAPE** (Web) - Dados de pessoal
- **SIAPE Terminal 3270** (Desktop) - Lançamentos financeiros

**Stack técnico:**
- Python 3.13 + Selenium WebDriver + pywinauto (Terminal 3270)
- PyInstaller para distribuição de executáveis
- PyQt5 para interface gráfica
- ReportLab para geração de PDFs

**Arquitetura:**
- Pacote centralizado `integra/` (módulos reutilizáveis)
- Aplicação consumidora `integra-exante/`
- Sistema de checkpoints para retomada de processos
- JSON unificado para gerenciamento de estado

---

## ✅ CONQUISTAS DESTA SESSÃO

### **1. ✅ Módulo GRINBENEF - COMPLETO E FUNCIONANDO**

#### **Fluxo Pensionista Implementado:**
```
1. Lançamento valores mensais (já existia)
2. ENTER → Navega para tela "BENEFICIÁRIOS DE PENSÃO"
3. Seleção automática de pensionista(s) com 'X'
4. ENTER → Navega para tela de cota parte
5. Lançamento cota parte com padding (100,00 ou 025,00)
6. ENTER → Confirma cotas
7. Confirmação com 'C'
8. ENTER → Finaliza
9. F3 F3 F3 F2 → Retorna ao menu COMANDO
```

#### **Métodos Criados:**
- `_verificar_tem_pensionistas()` - Detecção universal (qualquer objeto)
- `_selecionar_pensionistas()` - Busca e marca com 'X'
- `_lancar_cota_parte()` - Lança cotas com padding correto
- `_obter_matriculas_pensionistas()` - Extrai matrículas do JSON
- `_obter_cotas_pensionistas()` - Extrai cotas do JSON

#### **Correções Aplicadas:**
- ✅ Auto-tab Terminal 3270: Padding 3 dígitos (100 → "100", 25 → "025")
- ✅ Remoção de TAB manual entre campo inteiro e decimal
- ✅ Breakpoints removidos (testado e aprovado)
- ✅ Sequência de saída corrigida (F3 F3 F3 F2)
- ✅ Detecção universal: funciona com QUALQUER objeto

**Arquivo:** `integra/siape/grinbenef.py` (v2.8)

---

### **2. ✅ PDF Memória de Cálculo - Brasão e Cabeçalho**

#### **Correções Aplicadas:**
- ✅ Brasão aparece na 1ª página (topo central)
- ✅ Cabeçalho completo apenas na 1ª página
- ✅ Páginas seguintes: apenas título da tabela

#### **Ordem de Desenho:**
```
1. Brasão (posição fixa: y = altura - 100)
2. Cabeçalho de texto (abaixo do brasão)
3. Título principal
4. Informações do processo
5. Dados do beneficiário
6. Tabela de valores
```

**Arquivo:** `integra/sei/MemoriaCalculoPercapita.py` (v3.3)

---

## ⚠️ PROBLEMA ATUAL - PRIORITÁRIO

### **TypeError no Retorno de `gerar_memoria_calculo()`**

**Erro:**
```python
TypeError: object of type 'NoneType' has no len()
File "MemoriaCalculoPercapita.py", line 819, in gerar_memoria_calculo
    'total_registros': len(self.registros_filtrados)
```

**Causa:** Limpeza agressiva de memória antes do retorno

**Código Problemático (linha ~750-770):**
```python
# ✅ LIMPEZA AGRESSIVA DE MEMÓRIA ANTES DE SALVAR
try:
    # Limpar referências que não são mais necessárias
    if hasattr(self, 'registros_filtrados'):
        self.registros_filtrados = None  # ❌ Limpa ANTES do retorno!
    if hasattr(self, 'registros_percapita'):
        self.registros_percapita = None
    if hasattr(self, 'fichas'):
        self.fichas = None
    if hasattr(self, 'tabela_percapita'):
        self.tabela_percapita = None
except:
    pass
```

**Retorno que precisa do valor (linha ~815-820):**
```python
return {
    'caminho_pdf': str(caminho_completo),
    'total_calculado': self.total_calculado,
    'periodo_apurado': self._formatar_periodo_extenso(),
    'total_registros': len(self.registros_filtrados)  # ❌ ERRO AQUI!
}
```

---

### **✅ SOLUÇÃO PARA APLICAR NO PRÓXIMO CHAT:**

#### **Opção 1: Salvar Valor Antes de Limpar (RECOMENDADO)**
```python
# ANTES da limpeza agressiva (linha ~745)
total_registros = len(self.registros_filtrados)

# ... limpeza ...

# RETORNO (linha ~815)
return {
    'caminho_pdf': str(caminho_completo),
    'total_calculado': self.total_calculado,
    'periodo_apurado': self._formatar_periodo_extenso(),
    'total_registros': total_registros  # ✅ Usa variável salva
}
```

#### **Opção 2: Limpar DEPOIS do Retorno**
```python
# SALVAR PDF (linha ~730-800)
c.save()

# RETORNAR RESULTADO (linha ~815-820)
resultado = {
    'caminho_pdf': str(caminho_completo),
    'total_calculado': self.total_calculado,
    'periodo_apurado': self._formatar_periodo_extenso(),
    'total_registros': len(self.registros_filtrados)  # ✅ Ainda existe
}

# ✅ LIMPAR DEPOIS DO RETORNO
self.registros_filtrados = None
self.registros_percapita = None
self.fichas = None
self.tabela_percapita = None

return resultado
```

#### **Opção 3: Não Limpar Essas Variáveis**
```python
# Comentar limpeza de registros_filtrados
# if hasattr(self, 'registros_filtrados'):
#     self.registros_filtrados = None

# Manter limpeza das outras
if hasattr(self, 'registros_percapita'):
    self.registros_percapita = None
if hasattr(self, 'fichas'):
    self.fichas = None
if hasattr(self, 'tabela_percapita'):
    self.tabela_percapita = None
```

**RECOMENDAÇÃO:** Use **Opção 1** (salvar valor antes de limpar)

---

## 🔧 CORREÇÃO RÁPIDA PARA APLICAR

**Arquivo:** `integra/sei/MemoriaCalculoPercapita.py`

**Localização:** Método `gerar_memoria_calculo()` - Linha ~745-820

**Edição:**
```python
# Linha ~745 (ADICIONAR ANTES DA LIMPEZA)
total_registros = len(self.registros_filtrados) if self.registros_filtrados else 0

# ... código de limpeza e salvamento ...

# Linha ~815-820 (MODIFICAR RETORNO)
return {
    'caminho_pdf': str(caminho_completo),
    'total_calculado': self.total_calculado,
    'periodo_apurado': self._formatar_periodo_extenso(),
    'total_registros': total_registros  # ✅ USA VARIÁVEL SALVA
}
```

---

## 📊 DADOS DE TESTE

**Processo:** `19975.023423/2024-94`

```json
{
  "beneficiario": {
    "nome": "CELIA VIRGINIA SANTOS FERNANDES",
    "siape": "06325289",
    "situacao_funcional": "Pensionista"
  },
  "instituidor": {
    "nome": "ROGER FERNANDES",
    "siape": "6843640"
  },
  "pagamento": {
    "objeto": "0242",
    "cota_esquerda": "100",
    "cota_direita": "00"
  },
  "valores_mensais": [
    {"mes": "MAI", "ano": 2024, "valor_total": 23.208},
    {"mes": "JUN", "ano": 2024, "valor_total": 174.06},
    {"mes": "JUL", "ano": 2024, "valor_total": 174.06},
    {"mes": "AGO", "ano": 2024, "valor_total": 174.06},
    {"mes": "SET", "ano": 2024, "valor_total": 174.06},
    {"mes": "OUT", "ano": 2024, "valor_total": 174.06},
    {"mes": "NOV", "ano": 2024, "valor_total": 174.06},
    {"mes": "DEZ", "ano": 2024, "valor_total": 174.06}
  ],
  "total": {"valor_total": 1241.628}
}
```

---

## 📁 ARQUIVOS CHAVE

```
integra/siape/grinbenef.py (v2.8)
├─ ✅ Fluxo pensionista completo
├─ ✅ Auto-tab corrigido
├─ ✅ Breakpoints removidos
└─ ✅ Saída corrigida (F3 F3 F3 F2)

integra/sei/MemoriaCalculoPercapita.py (v3.3)
├─ ✅ Brasão na 1ª página
├─ ✅ Cabeçalho apenas na 1ª
├─ ⚠️ Stack Overflow: Limite 2000/5000/10000
└─ ❌ BUG: TypeError no retorno (linha ~819)

integra-exante/automacao/lancamento_modulo.py
└─ ✅ Sem modificações necessárias
```

---

## 🎯 PRÓXIMOS PASSOS

### **1. PRIORITÁRIO: Corrigir TypeError no PDF**
Aplicar correção da Opção 1 (salvar `total_registros` antes de limpar)

### **2. Testar Stack Overflow**
Validar se limite 2000/5000/10000 resolve o problema

### **3. Se Stack Overflow Persistir:**
- Considerar usar **PyFPDF** ao invés de ReportLab
- Ou simplificar estrutura do PDF (remover elementos complexos)

### **4. Após PDF OK:**
- Implementar módulo GRCOSITPRO (impressão de comprovante)
- Integração completa do fluxo

---

## 💡 DECISÕES TÉCNICAS

### **Padrões de Código (PyInstaller)**
```python
✅ .format()           # NUNCA f-strings
✅ Path.cwd()          # NUNCA Path(__file__) ou resolve()
✅ "06325289"          # Strings com zeros à esquerda (8 dígitos)
✅ "025"               # Padding 3 dígitos para auto-tab Terminal 3270
✅ OOP + Type hints    # Sempre
✅ Callback logging    # Não import logging direto
```

### **Terminal 3270**
- **Auto-tab:** Campos preenchidos completamente fazem TAB automático
- **Padding:** Sempre 3 dígitos para valores inteiros (025, 050, 100)
- **Sequência saída:** F3 F3 F3 F2 para retornar ao menu COMANDO

### **Performance**
- WebDrivers isolados (um para SEI/eSIAPE, outro para SIAPE)
- Garbage collection estratégico (antes de criar canvas + antes de salvar)
- Logs otimizados (progresso a cada 25%)
- Limite recursão: 2000 → 5000 → 10000 (três níveis)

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

### **Estilo de Código:**
- OOP com 20-40 métodos especializados por classe
- Type hints completos
- Docstrings concisas
- Constantes organizadas no topo

---

## 🚀 INSTRUÇÕES PARA PRÓXIMO CHAT

1. **COMECE COM:** Aplicar correção do TypeError (Opção 1)
2. **TESTE:** Gerar PDF e verificar se funciona
3. **SE Stack Overflow persistir:** Considerar alternativas (PyFPDF)
4. **APÓS PDF OK:** Avançar para módulo GRCOSITPRO

---

## 📊 STATUS FINAL DESTA SESSÃO

**Módulos:**
- ✅ GRINBENEF: COMPLETO (v2.8)
- ⚠️ MemoriaCalculoPercapita: BUG no retorno (v3.3)
- ⏳ GRCOSITPRO: PENDENTE

**Fluxos:**
- ✅ Lançamento valores mensais
- ✅ Seleção pensionista(s)
- ✅ Lançamento cota parte
- ✅ Confirmação e saída
- ⚠️ Geração PDF (TypeError)

**Performance:**
- ✅ Auto-tab Terminal 3270 corrigido
- ✅ Padding 3 dígitos implementado
- ✅ Sequência saída corrigida
- ⚠️ Stack Overflow ainda presente

---

**FIM DO PROMPT - v15/NOV/2025 01:00**

---

✅ **Cole este prompt no novo chat para continuar de onde paramos!**
