# Guard de início de sessão: plano de implementação

> **Para quem executa:** SUB-SKILL OBRIGATÓRIA: use superpowers:subagent-driven-development ou superpowers:executing-plans para implementar este plano tarefa a tarefa. Os passos usam caixas (`- [ ]`) para acompanhamento.

**Objetivo:** todo projeto novo traz um guard que, ao abrir ou retomar uma sessão, avança a `main` da pasta principal até a `origin/main`, sem bloquear e sem falar.

**Arquitetura:** o modelo `settings.json` do kit liga o evento `SessionStart` a `scripts/checks/guard start`. O invólucro `guard` ganha a política do `start` (nunca bloqueia, nunca fala) e o script novo `start` faz o avanço pelo git. O gerador passa a copiar o script.

**Tecnologia:** Python 3.14 pelo `uv`, só biblioteca padrão; `sh` no invólucro; `unittest`.

**Spec:** [ADR 0012](../../adr/0012-main-local-em-dia-por-hook-de-inicio-de-sessao.md).

## Restrições globais

- Scripts Python começam com `#!/usr/bin/env -S uv run --no-cache --script`, a linha `SPDX-License-Identifier: MIT`, o aviso de copyright e o bloco de metadados com `requires-python = "==3.14.*"` e `dependencies = []`.
- Conteúdo e mensagens em pt-BR; nomes de arquivos e de funções em inglês.
- A versão do plugin sobe de `0.2.7` para `0.2.8` em `plugins/nocode-sdd/.claude-plugin/plugin.json`.
- O hook é síncrono, com `"matcher": "startup|resume"` e `"timeout": 20`. O limite próprio do script é de 15 segundos, trocável por `NOCODE_SDD_START_TIMEOUT` (segundos, inteiro positivo; valor inválido volta ao padrão).
- O guard `start` sai sempre com 0 e não escreve nada em stdout nem em stderr, em qualquer situação.
- Sem commit durante a execução: o `AGENTS.md` do repositório pede commit só com pedido explícito do autor. `scripts/check` verde no fim.

## Foco de revisão

1. Alteração pendente na pasta principal num arquivo que a atualização toca: nada muda e a alteração fica intacta. Teste na tarefa 1.
2. Pasta principal em outra branch: nem a `main` nem a outra branch mudam. Teste na tarefa 1.
3. Remoto que não responde: o guard volta dentro do limite e a sessão começa. Teste na tarefa 1.
4. Sessão aberta numa cópia isolada: quem avança é a pasta principal, não a cópia. Teste na tarefa 1.
5. Máquina sem `uv`: o início de sessão não bloqueia nem fala; quem avisa é o `pretool`. Teste na tarefa 1.

## Estrutura de arquivos

| Arquivo | Ação | Responsabilidade |
|---|---|---|
| `plugins/nocode-sdd/kit/checks/start` | criar | Acha a pasta principal e roda o avanço direto |
| `plugins/nocode-sdd/kit/checks/guard` | alterar | Política de falha do `start` |
| `plugins/nocode-sdd/kit/templates/settings.json` | alterar | Liga o `SessionStart` ao guard |
| `plugins/nocode-sdd/scripts/scaffold` | alterar | Copia `checks/start` |
| `plugins/nocode-sdd/.claude-plugin/plugin.json` | alterar | Versão 0.2.8 |
| `tests/kit_helpers.py` | alterar | `add_origin`, `push_from_clone`, `start_hook` |
| `tests/test_kit_start.py` | criar | Testes do guard |
| `tests/test_scaffold.py` | alterar | Lista de copiados e ligação dos três guards |
| `tests/fixtures/scaffold/expected/.claude/settings.json` | alterar | Resultado esperado do gerador |
| `docs/design/v1/README.md` | alterar | Aponta este plano |
| `docs/design/v1/02-guias-e-sensores.md`, `04-arvore-e-kit.md` | alterar | Política de falha e tabela de eventos |

---

### Task 1: o guard `start`

**Arquivos:**
- Criar: `plugins/nocode-sdd/kit/checks/start`, `tests/test_kit_start.py`
- Alterar: `plugins/nocode-sdd/kit/checks/guard`, `tests/kit_helpers.py`

**Interfaces:**
- Produz, em `tests/kit_helpers.py`:
  - `add_origin(project) -> Path`: cria `<pai>/origin.git` como clone `--bare` do projeto, registra-o como `origin` e roda `git fetch origin`; devolve o caminho do bare.
  - `push_from_clone(origin, name="f.txt", content="novo\n") -> str`: clona `origin` numa pasta temporária irmã, grava o arquivo, faz commit e `git push origin main`; devolve o hash do commit enviado.
  - `start_hook(project, cwd=None, env=None, stdin=None) -> CompletedProcess`: roda `scripts/checks/guard start` com um evento `{"hook_event_name": "SessionStart", "source": "startup", "cwd": ...}` (ou `stdin`, quando dado); `env` é somado ao ambiente herdado.
- Produz, no kit: `scripts/checks/guard start`, lendo o evento em stdin.

- [ ] **Passo 1: escrever os testes, que falham**

Em `tests/test_kit_start.py`, classe `StartTest`, com `setUp` que cria o projeto (`make_project`) e a origem (`add_origin`). Todo teste confere `returncode == 0`, `stdout == ""` e `stderr == ""`. Os testes e o que mais conferem:

| Teste | Preparo | Confere |
|---|---|---|
| `test_main_atras_avanca` | `push_from_clone` | `HEAD` da pasta principal é o hash enviado |
| `test_sessao_em_copia_isolada_avanca_a_pasta_principal` | `add_worktree`, `push_from_clone`, `cwd` na cópia | `HEAD` da pasta principal é o hash enviado; `HEAD` da cópia não muda |
| `test_pasta_principal_em_outra_branch_nao_muda` | `git checkout -b outra`, `push_from_clone` | `main` e `outra` ficam no commit de antes |
| `test_alteracao_pendente_no_mesmo_arquivo_fica_intacta` | altera `README.md` sem commit; `push_from_clone(name="README.md")` | `HEAD` não muda; o conteúdo local do `README.md` é o alterado |
| `test_alteracao_pendente_em_outro_arquivo_e_preservada` | altera `README.md` sem commit; `push_from_clone` | `HEAD` é o hash enviado; `README.md` continua alterado |
| `test_main_com_commit_proprio_nao_muda` | commit local na `main`; `push_from_clone` | `HEAD` é o commit local |
| `test_sem_origin_nao_faz_nada` | projeto sem `add_origin` | só as três conferências comuns |
| `test_origin_inalcancavel_nao_fala` | `git remote set-url origin <pasta que não existe>` | `HEAD` não muda |
| `test_fora_de_repositorio_nao_faz_nada` | `cwd` numa pasta fora do projeto | só as comuns |
| `test_entrada_invalida_nao_quebra` | `stdin=""` e `stdin="isto não é json"` | só as comuns; com `cwd` do processo no projeto, a pasta ainda avança |
| `test_remoto_que_nao_responde_volta_no_limite` | `set-url origin ssh://exemplo.invalid/x`; `env` com `GIT_SSH_COMMAND="sleep 30"` e `NOCODE_SDD_START_TIMEOUT="1"` | volta em menos de 15 segundos |
| `test_sem_uv_nao_bloqueia_nem_fala` | `run_guard(p, "start", evento, env=SEM_UV)` com `SEM_UV = {"NOCODE_SDD_UV": "/nao/existe", "PATH": "/usr/bin:/bin"}` | só as comuns |
| `test_sem_o_script_nao_bloqueia_nem_fala` | apaga `scripts/checks/start` | só as comuns |

- [ ] **Passo 2: rodar e ver falhar**

Rode: `uv run --no-cache python -m unittest tests.test_kit_start -v`
Esperado: os testes falham (o `guard` responde que o conjunto está incompleto, com saída 2).

- [ ] **Passo 3: política do `start` no invólucro `guard`**

Em `falha()`, antes de tudo: se `$name` é `start`, sair com 0 sem escrever. Depois de rodar o script: se `$name` é `start`, sair com 0 qualquer que seja o código. Atualizar o comentário do cabeçalho com a política do `start`.

- [ ] **Passo 4: o script `start`**

`main() -> int`, sempre 0. Lê o evento de stdin, tolerando entrada vazia ou inválida; usa `event["cwd"]` e, na falta, a pasta atual. Acha a pasta principal pela primeira linha `worktree ` de `git worktree list --porcelain`. Só segue se `git symbolic-ref --short -q HEAD` nela for `main` e `git remote get-url origin` responder. Roda `git pull --ff-only --quiet origin main` nela com `GIT_TERMINAL_PROMPT=0`, stdin, stdout e stderr descartados, em grupo de processos próprio; passado o limite, mata o grupo (como o `stop` faz). Nada é impresso.

Revisto depois da revisão independente (ADR 0012, decisões 3 e 4): a busca (`git fetch`, com o limite) e o avanço (`git merge --ff-only --no-autostash`, nunca interrompido) passaram a ser dois passos. Testes acrescentados: `test_autostash_do_merge_nao_mistura_a_alteracao_pendente`, `test_autostash_do_rebase_nao_mistura_a_alteracao_pendente`, `test_gravacao_demorada_nao_e_interrompida_nem_deixa_trava` e `test_limite_invalido_volta_ao_padrao`.

- [ ] **Passo 5: rodar e ver passar**

Rode: `uv run --no-cache python -m unittest tests.test_kit_start tests.test_runtime -v`
Esperado: tudo passa (o `test_runtime` confere o cabeçalho do script novo).

### Task 2: ligação no projeto gerado, design e versão

**Arquivos:**
- Alterar: `plugins/nocode-sdd/kit/templates/settings.json`, `plugins/nocode-sdd/scripts/scaffold`, `plugins/nocode-sdd/.claude-plugin/plugin.json`, `tests/test_scaffold.py`, `docs/design/v1/02-guias-e-sensores.md`, `docs/design/v1/04-arvore-e-kit.md`

**Interfaces:**
- Consome: `scripts/checks/guard start`, da tarefa 1.

- [ ] **Passo 1: ajustar os testes do gerador, que falham**

Em `tests/test_scaffold.py`: `start` entra na lista de nomes de `COPIADOS`; o teste `test_settings_json_liga_os_dois_guards` passa a `test_settings_json_liga_os_tres_guards` e confere também `hooks["SessionStart"][0]["matcher"] == "startup|resume"`, `"guard start"` no comando e `timeout == 20`. Teste novo `test_inicio_de_sessao_do_projeto_gerado_avanca_a_main`: gera o projeto, `init_git`, cria a origem com um commit a mais, roda `start_hook` e confere saída 0, sem texto, e a `main` no commit enviado.

- [ ] **Passo 2: rodar e ver falhar**

Rode: `uv run --no-cache python -m unittest tests.test_scaffold -v`
Esperado: falham os testes do `settings.json`, o da lista de copiados e o novo.

- [ ] **Passo 3: modelo e gerador**

No `settings.json` do kit, a chave `SessionStart`:

```json
"SessionStart": [
  {
    "matcher": "startup|resume",
    "hooks": [{"type": "command", "command": "\"$CLAUDE_PROJECT_DIR\"/scripts/checks/guard start", "timeout": 20}]
  }
]
```

Em `KIT_FILES` do `scaffold`, depois de `checks/stop`: `("checks/start", "scripts/checks/start", 0o755)`. Atualizar o fixture do `settings.json`, se houver um em `tests/fixtures/scaffold/`.

- [ ] **Passo 4: design e versão**

- `04-arvore-e-kit.md`, tabela "Ligação dos guards": linha nova "Ao abrir ou retomar a sessão | Avança a `main` da pasta principal até a versão entregue | Não bloqueia nem fala", com uma frase abaixo da tabela apontando o ADR 0012.
- `02-guias-e-sensores.md`, seção "Quando um guard não consegue iniciar": terceira ressalva, a do guard de início de sessão, que não bloqueia nem avisa, e o motivo.
- `plugin.json`: `"version": "0.2.8"`.

- [ ] **Passo 5: suíte completa**

Rode: `scripts/check`
Esperado: todos os testes passam e os dois manifestos são validados.
