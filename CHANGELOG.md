# CHANGELOG - INTEGRA-NUVEM

Todas as mudanças notáveis deste projeto serão documentadas neste arquivo.

---

## [0.2.0] - 2025-11-16

### 🎉 Adicionado

- **Identificação automática de unidade após login**
  - Novo módulo `integra_nuvem/sei/unidade.py`
  - Classe `IdentificadorUnidadeSEI` para identificar unidade atual
  - Função `obter_unidade_atual_sei()` de conveniência
  - Função `fazer_login_sei_completo()` que retorna login + unidade

- **Interface Web Publicada**
  - URL em produção: http://integra.theleducacao.com.br
  - Landing page moderna e responsiva
  - Dashboard funcional com visualização de unidade
  - Nginx configurado como reverse proxy
  - Systemd service com auto-start

### 🔧 Corrigido

- **Listagem de processos completamente refeita**
  - XPath do botão de visualização detalhada corrigido: `//a[contains(@onclick, "trocarVisualizacao")]`
  - XPath da tabela de processos corrigido: `//table[@id="tblProcessosRecebidos"]//tr[@id]`
  - Extração de dados adaptada para funcionar SEM visualização detalhada
  - Parsing de informações via regex nos atributos HTML (`onmouseover`)
  - Tratamento de modal overlays que bloqueavam cliques
  - Fechamento de telas de aviso reativado

- **Endpoint /login atualizado**
  - Agora retorna informações completas da unidade
  - Resposta inclui: `{ status, sessao_id, usuario, orgao, unidade: { nome, sigla } }`

- **Endpoint /status/{sessao_id} corrigido**
  - Removida tentativa de serializar objeto WebDriver
  - Retorna apenas dados serializáveis
  - Inclui informações da unidade

### 📊 Testes

- ✅ `debug_html_sei.py` - Análise de estrutura HTML do SEI
- ✅ `test_listar_processos_corrigido.py` - 100 processos listados com sucesso
- ✅ `test_login_com_unidade.py` - Identificação de unidade validada

### 📝 Documentação

- README.md atualizado com:
  - Seção de Interface Web
  - Status do projeto atualizado (60% completo)
  - Funcionalidades principais expandidas
  - Notas de desenvolvimento da sessão
  - Roadmap de adaptação atualizado

### 🚀 Deploy

- Serviço `integra-nuvem.service` reiniciado com sucesso
- Configuração Nginx validada
- Auto-start habilitado e testado

---

## [0.1.0] - 2024-11-12

### 🎉 Adicionado

- Estrutura inicial do projeto INTEGRA-NUVEM
- Módulo de login no SEI (`integra_nuvem/sei/login.py`)
- Módulo de seleção de unidade (`integra_nuvem/sei/selecao_unidade.py`)
- Módulo de tratamento de avisos (`integra_nuvem/sei/tela_aviso.py`)
- Módulo de navegação em iframes (`integra_nuvem/sei/core/iframes.py`)
- API REST básica com FastAPI
- Configuração de browser headless Chrome
- Scripts de teste iniciais

### 🔧 Funcionalidades

- Login automático no SEI
- Listagem de unidades disponíveis
- Seleção de unidade
- Tratamento de telas de aviso/alertas
- Navegação em iframes do SEI

---

## Formato do Changelog

Baseado em [Keep a Changelog](https://keepachangelog.com/pt-BR/1.0.0/)

### Tipos de mudanças

- `Adicionado` para novas funcionalidades
- `Alterado` para mudanças em funcionalidades existentes
- `Obsoleto` para funcionalidades que serão removidas
- `Removido` para funcionalidades removidas
- `Corrigido` para correções de bugs
- `Segurança` para vulnerabilidades corrigidas
