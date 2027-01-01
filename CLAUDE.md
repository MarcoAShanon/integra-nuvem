# INTEGRA-NUVEM

Automação (RPA) de sistemas do governo federal: SEI e eSIAPE (web, Selenium) e SIAPE
(terminal 3270, pywinauto). Código, docstrings, logs, commits e respostas em português do Brasil.

## Mapa do repositório

| Pasta | Papel | Onde roda |
|---|---|---|
| `integra_nuvem/` | Pacote cloud/headless. **Código novo de nuvem entra aqui.** | Linux |
| `integra/` | Pacote desktop original. Única implementação de SIAPE 3270 e eSIAPE. | `siape/` exige Windows |
| `web/app.py` | Servidor FastAPI principal: API, dashboard e credenciais | Linux |
| `src/` | Versão anterior de `integra_nuvem/`, com vários módulos idênticos. Não evoluir. | Linux |
| `test_*.py`, `teste_*.py`, `debug_*.py` na raiz | Scripts manuais, não são testes automatizados | |

Há módulos do SEI duplicados entre `integra/`, `integra_nuvem/` e `src/`. Ao corrigir um,
verifique se o mesmo defeito existe nos outros e avise; não replique a correção sem combinar.

## Comandos

```bash
pip install -e . && pip install -r requirements-dev.txt cryptography
python web/app.py                  # porta 8001 (web/README.md ainda cita 8000)
flake8 --select E722 integra integra_nuvem web   # except sem tipo
```

- Não use `pip install -r requirements.txt` no Linux: inclui `pywin32` e outros pacotes de Windows.
- `pytest` hoje não coleta nenhum teste. Não diga que "os testes passam" com base nisso.

## Cuidado: ações com efeito real

- **Não execute** os scripts da raiz nem de `examples/` sem pedido explícito: vários acessam o
  SEI real, alguns com as credenciais do `.env`.
- `tests/test_credenciais_api.py` é um script que **apaga as credenciais salvas** do servidor em
  `localhost:8001`.
- Passos que gravam no sistema: `_confirmar_lancamento()` em `integra/siape/grinbenef.py`,
  `_confirmar_criacao()` em `integra/siape/GriaproAdm.py`, e a exclusão e confirmação de prazo em
  `sei/controle_prazos.py`. Não altere a sequência de teclas ou cliques deles sem combinar.
- `BREAKPOINTS_SEGURANCA.md` descreve pausas para validação humana antes do `C` (Ciente), mas elas
  **não estão** em `_confirmar_lancamento()`. Não presuma que exista conferência manual.
- Nunca repita automaticamente uma ação de gravação cujo resultado é desconhecido: pode duplicar o
  lançamento. Consulte o estado no sistema antes.

## Convenções

- Orientação a objetos: uma classe por tela ou fluxo, recebendo o `driver` ou a conexão do terminal
  no construtor. Objetos com estado (driver, sessão, terminal) são esperados.
- Type hints e docstrings em métodos públicos. Linhas de até 100 colunas (black e isort).
- Log com `logging.getLogger(__name__)` em `integra_nuvem/`; em `integra/`, siga o `callback_log` ou
  o `criar_logger` já usado no módulo. Evite `print()` em código novo.
- Exceções: capture o tipo específico. Nunca `except:` nem `except Exception: pass`. Em `integra/sei/`
  use as classes de `sei_exceptions.py`.
- Muitos métodos retornam `bool` para indicar falha: **sempre verifique o retorno**. Não troque
  `bool` por exceção em método existente sem ajustar quem o chama.
- Selenium: prefira `WebDriverWait` com condição a `time.sleep()`. `ChromeConfig` já define espera
  implícita de 10 s, que se soma à explícita. O SEI usa iframes: confira o contexto antes de buscar
  elementos.
- Terminal 3270: o tempo de resposta varia; confirme pelo texto da tela, não só pela pausa.

## Dados e segredos

- Nunca versione dados reais: CPF, nome, matrícula SIAPE, número de processo, HTML ou captura de
  tela do SEI. Em exemplos use valores fictícios, como `00000.000000/0000-00`.
- Credenciais só no `.env` (ignorado pelo Git) ou no `CredencialManager`. Não as registre em log.

## Agentes de revisão

- `silent-failure-hunter`: falhas engolidas ou sucesso falso em automações.
- `python-reviewer`: revisão geral do diff em Python.
