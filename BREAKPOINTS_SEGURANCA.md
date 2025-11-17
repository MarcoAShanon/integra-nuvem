# 🛡️ BREAKPOINTS DE SEGURANÇA - Sistema INTEGRA

## 🎯 OBJETIVO

Pausar o fluxo em pontos críticos para validação manual antes de confirmações irreversíveis no SIAPE.

---

## 📍 BREAKPOINTS ATIVOS

### **1. Breakpoint: Validação de Valores Mensais** ⚠️
**Localização:** `grinbenef.py` - Método `_confirmar_lancamento()` (linha ~850)  
**Situação:** Servidor, Aposentado, Reformado (SEM pensionistas)

**Momento:** Após lançar todos os valores mensais, ANTES de enviar 'C' (Ciente)

**Mensagem exibida:**
```
======================================================================
⚠️  PAUSA PARA VALIDAÇÃO - PRESSIONE QUALQUER TECLA
======================================================================
   → Verifique se os dados estão corretos no SIAPE
   → Após verificação, pressione ENTER para continuar
======================================================================
```

**Validações sugeridas:**
- ✅ Todos os meses foram preenchidos?
- ✅ Valores estão corretos (reais e centavos)?
- ✅ Total está correto na tela do SIAPE?
- ✅ Período está correto?

**Ações:**
- ✅ **Se correto:** ENTER → Sistema envia 'C' e confirma
- ❌ **Se incorreto:** Ctrl+C → Interrompe execução

---

### **2. Breakpoint: Validação de Cota Parte (Pensionistas)** ⚠️ **NOVO**
**Localização:** `grinbenef.py` - Método `_confirmar_lancamento()` (linha ~910)  
**Situação:** Pensionista (único ou múltiplos), QUALQUER objeto

**Momento:** Após lançar cotas parte, ANTES de enviar 'C' (Ciente)

**Mensagem exibida:**
```
======================================================================
⚠️  PAUSA DE SEGURANÇA - VALIDAÇÃO DE COTA PARTE
======================================================================

   → Verifique se as cotas foram lançadas CORRETAMENTE
   → Verifique se os valores estão nos campos CORRETOS
   → Exemplo esperado: '100 , 00' ou '025 , 00'

   ✅ Se tudo estiver correto: PRESSIONE ENTER para CONFIRMAR
   ❌ Se houver erro: FECHE o programa (Ctrl+C) e corrija

======================================================================
```

**Validações sugeridas:**
- ✅ Pensionista(s) foi(foram) selecionado(s) com 'X'?
- ✅ Cota parte está no campo correto? (ex: `100 , 00`)
- ✅ Valor não está desalinhado? (ex: `100 , __` com "00" fora)
- ✅ Para múltiplos pensionistas: todos têm cota?
- ✅ Total das cotas = 100%?

**Ações:**
- ✅ **Se correto:** ENTER → Sistema envia 'C' e confirma
- ❌ **Se incorreto:** Ctrl+C → Interrompe execução

---

## 🔄 FLUXO COM BREAKPOINTS

### **Servidor/Aposentado/Reformado (sem pensionistas):**
```
1. Lançar valores mensais
2. [BREAKPOINT 1] → Validação manual
3. ENTER para continuar
4. Sistema envia 'C'
5. Confirmação e saída
```

### **Pensionista (único ou múltiplos):**
```
1. Lançar valores mensais
2. Selecionar pensionista(s) com 'X'
3. Lançar cota parte
4. [BREAKPOINT 2] → Validação manual ← NOVO!
5. ENTER para continuar
6. Sistema envia 'C'
7. Confirmação e saída
```

---

## 📋 CHECKLIST DE VALIDAÇÃO

### **Para Valores Mensais (Breakpoint 1):**
```
□ Todos os meses preenchidos?
□ Valores corretos (reais + centavos)?
□ Total correto na tela?
□ Período correto?
```

### **Para Cota Parte (Breakpoint 2):**
```
□ Pensionista(s) selecionado(s)?
□ Cota no campo correto? (ex: '100 , 00')
□ Sem desalinhamento?
□ Múltiplos pensionistas: todos com cota?
□ Total das cotas = 100%?
```

---

## 🛑 COMO INTERROMPER EM CASO DE ERRO

### **Durante Breakpoint:**
1. **NÃO** pressione ENTER
2. Pressione **Ctrl+C** no terminal/console
3. Programa será interrompido
4. Tela do SIAPE ficará aberta para inspeção
5. Use F3 para sair manualmente

### **Se já passou do Breakpoint:**
- ❌ **Não há mais como interromper**
- Lançamento será confirmado no SIAPE
- **Por isso a validação manual é crítica!**

---

## 🎯 EXEMPLOS DE VALIDAÇÃO

### **Exemplo 1: Cota Parte CORRETA** ✅
```
Tela do SIAPE:
┌─────────────────────────────────────────┐
│ MATRICULA  BENEFICIARIO DE PENSAO      │
│ 06325289   CELIA VIRGINIA SANTOS FERN  │
│                                         │
│ VALOR PERCENTUAL    PERMITE PGTO       │
│      100    ,    00          0         │
│      ^^^         ^^                    │
│   Campo OK   Campo OK                  │
└─────────────────────────────────────────┘
```
**Ação:** ✅ ENTER para confirmar

---

### **Exemplo 2: Cota Parte INCORRETA** ❌
```
Tela do SIAPE:
┌─────────────────────────────────────────┐
│ MATRICULA  BENEFICIARIO DE PENSAO      │
│ 06325289   CELIA VIRGINIA SANTOS FERN  │
│                                         │
│ VALOR PERCENTUAL    PERMITE PGTO       │
│      100    ,    __          0         │
│                        ↓               │
│                       00 ← Aqui embaixo│
└─────────────────────────────────────────┘
```
**Ação:** ❌ Ctrl+C para interromper!

---

### **Exemplo 3: Múltiplos Pensionistas CORRETO** ✅
```
Tela do SIAPE:
┌─────────────────────────────────────────┐
│ MATRICULA  BENEFICIARIO        VALOR %  │
│ 06325289   CELIA VIRGINIA    050 , 00  │
│ 12345678   MARIA JOSE         050 , 00  │
│                               ─────────  │
│                          TOTAL: 100,00  │
└─────────────────────────────────────────┘
```
**Ação:** ✅ ENTER para confirmar

---

## ⚙️ COMO REMOVER BREAKPOINTS (PRODUÇÃO)

Quando tiver certeza do funcionamento, comente as linhas:

### **Breakpoint 1 (valores mensais):**
```python
# self.log("⚠️  PAUSA PARA VALIDAÇÃO...", "warning")
# input()  # ← Comentar esta linha
```

### **Breakpoint 2 (cota parte):**
```python
# self.log("⚠️  PAUSA DE SEGURANÇA...", "warning")
# input()  # ← Comentar esta linha
```

**OU** use uma flag de configuração:
```python
# No início da classe
DEBUG_MODE = True  # False em produção

# Nos breakpoints
if DEBUG_MODE:
    self.log("⚠️  PAUSA...", "warning")
    input()
```

---

## 📊 RESUMO

**Breakpoints Ativos:** 2  
**Localização:** `integra/siape/grinbenef.py`  
**Propósito:** Validação manual antes de confirmações irreversíveis  
**Status:** ✅ ATIVO (ambiente de teste)

**IMPORTANTE:** Breakpoints protegem contra:
- ❌ Lançamentos com valores errados
- ❌ Cotas desalinhadas
- ❌ Confirmações acidentais
- ❌ Erros não detectados automaticamente

**Use com atenção e valide SEMPRE antes de pressionar ENTER!** ⚠️

---

**Versão:** v2.7  
**Data:** 14/NOV/2025 23:55  
**Autor:** Sistema INTEGRA
