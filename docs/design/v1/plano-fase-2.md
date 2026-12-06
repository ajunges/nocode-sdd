# Fatia fina (fase 2): plano de implementação

> **Para quem executa:** SUB-SKILL OBRIGATÓRIA: use superpowers:subagent-driven-development (recomendado) ou superpowers:executing-plans para implementar este plano tarefa a tarefa. Os passos usam caixas (`- [ ]`) para acompanhamento.

**Objetivo:** levar uma pasta vazia até um projeto em que a mudança de fundação e uma feature percorrem o ciclo inteiro, da triagem ao pull request verde, com os três guards da fatia fina funcionando.

**Arquitetura:** o plugin ganha um kit de scripts (guards e comandos do ciclo) que um gerador copia para `scripts/checks/` do projeto, junto com os modelos da árvore mínima. Duas skills conduzem a pessoa (`setup` e `change`) e um agent confere o resultado (`reviewer`). Toda regra que precisa valer mesmo quando o agente erra fica nos scripts; as skills só orquestram.

**Tecnologia:** Python 3.14 pelo `uv`, só biblioteca padrão (ADR 0003); `sh` POSIX para o invólucro dos guards e os esqueletos de comando; `unittest`; GitHub Actions; `gh`.

**Spec:** [design da v1](README.md), seções 01 a 05, e os ADRs 0002, 0003, 0005, 0006, 0007 e 0008. Escopo: a linha "2. Fatia fina" de [plano-de-trabalho.md](../plano-de-trabalho.md).

## Decisões que este plano pede ao autor

O design não desce a este nível. Cada linha é uma escolha que fiz para poder escrever o plano; todas podem ser trocadas antes da implementação.

| # | Escolha proposta | Porquê | Melhor alternativa | Custo de cada lado |
|---|---|---|---|---|
| D1 | Quando o aplicativo já abriu a sessão numa cópia isolada, a triagem renomeia a branch dela para `change/<id>` | Mantém a regra "a mudança ativa é a da branch" sem depender de configuração da pessoa | Exigir a opção de cópia isolada desligada e deixar o `change` criar a cópia | Proposta: não se sabe se o aplicativo tolera a troca de nome; a Tarefa 0 testa antes. Alternativa: é o caminho já testado (ADR 0007), mas quem esquecer a configuração cai no caso não tratado |
| D2 | Arquivos sensíveis pedindo confirmação entram nesta fase | A mudança de fundação só altera arquivos sensíveis; sem isso ela passaria sem nenhum clique | Deixar para a fase 4 | Proposta: mais cliques na fundação (um por edição de arquivo sensível). Alternativa: fatia mais fina, mas a demonstração não mostraria o design como aprovado |
| D3 | No modo Sem permissões e no `dontAsk`, o guard nega em vez de pedir | O aviso nesse modo não foi visto no aplicativo (ADR 0006), e o design manda negar onde o aviso não aparece | Pedir em todos os modos, confiando no teste por máquina | Proposta: quem usa Sem permissões troca de modo para aprovar. Alternativa: se o aplicativo responder sozinho nesse modo, uma aprovação seria gravada sem clique |
| D4 | Só o comando `approve` pede clique; `freeze` e `archive` não | O congelamento é conferência por máquina (teste existe e falha) e o arquivamento só acontece depois do gate 2 | Pedir clique nos três | Proposta: dois cliques por mudança, um por gate. Alternativa: um clique no meio da implementação, que não aprova nada de negócio |
| D5 | Um script único de guard antes de cada ferramenta (`pretool`), com as regras em funções separadas | Cada disparo custa cerca de 0,1 s; um script por regra dobraria ou triplicaria isso a cada edição | Um script por guard | Proposta: arquivo maior (estimado em 250 linhas). Alternativa: arquivos menores, sessão mais lenta |
| D6 | O relatório de aceite fica em `reports/acceptance.xml`, fora do git; o teste de um critério é o que traz o identificador no nome, aceitando `AC-0001-01` e `ac_0001_01` | O design pede caminho fixo e identificador no nome; nomes de função não aceitam hífen em quase nenhuma linguagem | Mapear critério e teste num arquivo à parte | Proposta: depende de convenção de nome. Alternativa: mais um arquivo para manter em sincronia |
| D7 | O revisor fecha o `report.md` com a linha `Impedimentos: nenhum`, ou com a lista deles; o gate 2 só é gravado com a primeira forma | "Achado crítico impede o gate" precisa de algo que um script leia | O condutor decidir lendo o relatório | Proposta: formato rígido numa linha. Alternativa: volta a depender de obediência |
| D8 | Da árvore mínima, ficam para as fases que os implementam: `.githooks/` (4), `scripts/status` (4), `KIT.toml` (4) e `components.toml` (6) | Cada um só tem quem o leia naquela fase; criados agora seriam arquivos sem teste | Criar todos já, vazios | Proposta: a árvore da fase 2 difere da seção 04. Alternativa: árvore igual ao design, com arquivos sem função |
| D9 | O `setup` desta fase grava um perfil mínimo (`estagio = "rascunho"`, `entrega = "github"`) e não faz as onze perguntas | Perguntas, schema e avaliador são a fase 3 | Antecipar as perguntas | Proposta: projetos criados agora refazem o perfil na fase 3. Alternativa: fase 2 maior e dependente da redação das perguntas |
| D10 | O `setup` desta fase exige GitHub e não configura proteção da branch | Modo local e proteção são a fase 5 | Antecipar a proteção | Proposta: na demonstração, nada impede envio direto à `main`. Alternativa: puxa para cá a degradação por plano (ADR 0008) |
| D11 | Arquivos de segredos nesta fase: `.env`, `.env.*`, `*.pem`, `*.key`, menos `.env.example`, `.env.sample` e `.env.template`. O bloqueio é só pelo guard, em leitura, edição, busca e terminal; qualquer comando que cite um deles é negado, inclusive `cp .env.example .env` | Lista curta e conferível; a lista completa é da fase 4 | Somar regras de negação no `settings.json` e distinguir leitura de cópia no terminal | Proposta: a pessoa cria o `.env` à mão; uma busca na pasta inteira só não devolve o `.env` porque ele está no `.gitignore` gerado; e um comando recursivo que não cita o arquivo (`grep -r`, `tar`, `find -exec cat`) não é detectado, por ser o limite de decidir pelo nome. Alternativa: a sintaxe da exceção para `.env.example` nas regras não foi verificada, e a análise de comando erra para os dois lados |
| D12 | Os caminhos em `approvals.toml` ficam como no design (a partir da raiz); depois do arquivamento, quem confere troca o prefixo `changes/<id>/` pela pasta arquivada | Preserva o formato aprovado | Gravar caminhos relativos à pasta da mudança | Proposta: uma função de tradução. Alternativa: muda o formato do design |
| D13 | Cada pull request sobe a versão de correção (0.1.1 a 0.1.6); a fase fecha em 0.2.0 | O CI exige subir a versão a cada mudança no plugin; o número menor marca a fase | Subir a versão menor a cada PR | Proposta: 0.2.0 significa "fatia fina completa". Alternativa: a fase terminaria em 0.8.0 sem significado |
| D14 | O aviso da licença vai nos arquivos copiados sem alteração (scripts e `pr.yml`), logo depois da linha `#!`; os arquivos gerados a partir de modelo (`AGENTS.md`, `README.md`, perfil, `settings.json`) não levam aviso | A linha `#!` precisa ser a primeira; JSON não aceita comentário; o conteúdo gerado é do projeto | Aviso em todos | Proposta: interpreta a convenção do `AGENTS.md` do repositório. Alternativa: `settings.json` inválido |
| D15 | O `AGENTS.md` gerado manda o superpowers, ao concluir a implementação, devolver o controle ao `change`, sem abrir pull request. Quem abre e mescla é o `change`, depois do gate 2 e do arquivamento | A seção 03 fixava "ao concluir, abrir pull request". Aberto nessa hora, o pull request nasceria antes do revisor e do gate 2, com o CI vermelho | Abrir cedo, como rascunho | Proposta: muda o momento do pull request em relação à tabela da seção 03, não o caminho de entrega. Alternativa: um pull request vermelho durante toda a verificação |
| D16 | Teste de aceite de mudança já entregue não pode ser alterado nesta fase, nem por mudança nova | A exceção da seção 03 ("salvo por uma mudança nova que altere aquele comportamento") depende de saber qual mudança substitui qual, que é assunto das specs vivas (fase 6) | Implementar a substituição agora | Proposta: até a fase 6, uma feature que mude um comportamento já aceito fica barrada. Alternativa: mais um tipo de registro e de conferência nesta fase |
| D17 | Depois de uma reabertura, o novo congelamento não exige teste vermelho para critério que já tinha sido congelado antes; exige para critério novo | Reabrir com parte da mudança implementada deixaria o congelamento impossível, e a mudança sem saída | Exigir vermelho sempre | Proposta: um critério reescrito na reabertura não é conferido de novo por máquina. Alternativa: reabrir obrigaria a desfazer a implementação |

## Textos do autor necessários nesta fase

- **O porquê de cada regra de trabalho (R-01 a R-12):** entra no modelo de `AGENTS.md` (Tarefa 9). Até lá o modelo leva só o guia de cada regra.
- **O que você precisa ver em cada gate, e as três frases de confirmação:** entram no guard (Tarefa 7) e na skill `change` (Tarefa 12). O plano traz frases provisórias.

Não são necessários agora: a redação das onze perguntas (fase 3), a confirmação da tabela de gatilhos (fase 3) e do guard de instalação de pacote (fase 4), e a seção "Para quem é" do `README.md` (fase 7).

## Fora desta fase

Perguntas e avaliador de perfil; trilhas bugfix e trivial; `research.md`; specs vivas e delta; modo local, `land` e proteção da branch; git hooks; carimbo de versão do kit e skill `update`; `status`; diagnóstico de pasta existente; guard de instalação de pacote; sensores K-01 a K-06, K-08 a K-10 em forma de script.

## Restrições globais

- Scripts em Python começam com `#!/usr/bin/env -S uv run --script` e o bloco com `requires-python = "==3.14.*"` e `dependencies = []`. Só biblioteca padrão.
- Conteúdo, mensagens e comentários em pt-BR. Nomes de arquivos, pastas, comandos e identificadores em inglês.
- Todo arquivo de `kit/checks/`, `kit/commands/` e o `pr.yml` traz `SPDX-License-Identifier: MIT` e `Copyright (c) 2026 André Junges` nas três primeiras linhas.
- Skills e agent não citam nenhum plugin além do superpowers, nem servidor MCP.
- Teste escrito e visto falhar antes do código. `scripts/check` verde antes de cada commit.
- Toda mudança dentro de `plugins/nocode-sdd/` sobe `version` em `plugin.json` no mesmo pull request.
- Mensagens de commit em pt-BR, sem linha `Co-Authored-By`.
- Nada de caminho absoluto, dado pessoal ou segredo em arquivo versionado.
- Guard que quebra ou não consegue ler o registro de aprovações nega (falha fechada), com mensagem que diz à pessoa o que fazer. Exceção: o guard de encerramento avisa. Arquivo fora de qualquer repositório git não recebe decisão das regras de aceite e de arquivos sensíveis; a de segredos vale pelo nome do arquivo, em qualquer lugar.
- Versões mínimas: Claude Code 2.1.334, superpowers 7.0.2.

## Foco de revisão

1. **Arquivo em outra cópia isolada que não a da sessão.** A regra vale em relação à raiz da cópia a que o arquivo pertence, não à pasta em que a sessão começou. Teste na Tarefa 6.
2. **`approvals.toml` ilegível ou editado à mão.** Os guards negam a escrita nos arquivos que ele protege e dizem que o registro está ilegível; nenhum comando o sobrescreve. Testes nas Tarefas 3 e 6.
3. **Relatório JUnit fora do formato mais comum:** raiz `testsuites` ou `testsuite`, identificador no `classname` em vez do `name`, teste pulado, mais de um teste para o mesmo critério. Pulado não conta como falha nem como aprovação. Testes na Tarefa 4.
4. **CI com HEAD destacado.** No GitHub Actions não há branch atual; a mudança ativa vem de `GITHUB_HEAD_REF`. Teste na Tarefa 1.
5. **Comando de terminal com aspas desbalanceadas, caminho com espaço ou segredo colado a `;`, `|`, `(`, `<`.** O guard não quebra e nega. Teste na Tarefa 2.

---

## Estrutura de arquivos

No repositório do plugin:

```
plugins/nocode-sdd/
  kit/checks/        _lib.py  guard  pretool  stop  approve  freeze  archive  verify
  kit/commands/      check  test  accept  build
  kit/templates/     AGENTS.md  CLAUDE.md  README.md  product.md  profile.toml
                     settings.json  pr.yml  gitignore  env.example
  scripts/scaffold   gerador da árvore do projeto
  skills/setup/SKILL.md   skills/change/SKILL.md   agents/reviewer.md
tests/
  kit_helpers.py  test_kit_lib.py  test_kit_guard_secrets.py  test_kit_approvals.py
  test_kit_freeze.py  test_kit_archive_verify.py  test_kit_guard_frozen.py
  test_kit_guard_confirm.py  test_kit_stop.py  test_scaffold.py  test_skills.py
  fixtures/scaffold/{answers.json,expected/}
  integration/{permissions,superpowers}/   cenários com `claude -p`, fora do CI
```

No projeto gerado (o que o `scaffold` cria):

```
README.md  AGENTS.md  CLAUDE.md  .gitignore  .env.example
docs/product.md  docs/profile.toml
scripts/check  scripts/test  scripts/accept  scripts/build
scripts/checks/{_lib.py,guard,pretool,stop,approve,freeze,archive,verify}
.claude/settings.json
.github/workflows/pr.yml
```

Responsabilidades:

| Arquivo | Responsabilidade |
|---|---|
| `_lib.py` | Achar a raiz da cópia, a mudança ativa e a pasta dela; ler e gravar registros; hash; ler critérios e relatório JUnit |
| `guard` | Invólucro em `sh`: acha o `uv`, roda o script pedido e aplica a política de falha |
| `pretool` | Guard antes de ferramenta: segredos, aceite congelado, arquivos sensíveis, comando de aprovação |
| `stop` | Guard de encerramento: roda `scripts/check` |
| `approve`, `freeze`, `archive` | Comandos do ciclo; únicos que escrevem `approvals.toml` |
| `verify` | Sensor de integridade: arquivos aprovados batem com os hashes; na entrega, mudança arquivada e critérios verdes |

## Pull requests

| PR | Tarefas | Conteúdo | Versão |
|---|---|---|---|
| A | 1, 2 | Base do kit, invólucro e guard de segredos | 0.1.1 |
| B | 3, 4, 5 | Registro de aprovações: `approve`, `freeze`, `archive`, `verify` | 0.1.2 |
| C | 6, 7, 8 | Guards de aceite congelado, de confirmação e de encerramento | 0.1.3 |
| D | 9 | Esqueletos de comando, modelos, `scaffold`, `pr.yml` | 0.1.4 |
| E | 10 | Skill `setup` | 0.1.5 |
| F | 11, 12, 13 | Agent `reviewer`, skill `change`, cenários de regressão | 0.1.6 |
| G | 14 | Demonstração em repositório descartável, ADR com a evidência | 0.2.0 |

A Tarefa 0 não gera pull request e precisa terminar antes da Tarefa 12.

---

### Tarefa 0: verificar a troca de nome da branch criada pelo aplicativo (D1)

Verificação manual, com o autor, no aplicativo Desktop com a opção de cópia isolada ligada. Custo: uma sessão curta.

- [ ] **Passo 1:** num repositório de teste com um commit, abrir uma sessão nova e pedir: `Rode git branch -m change/0001-teste e depois git status`.
- [ ] **Passo 2:** na mesma sessão, pedir a criação e o commit de um arquivo. Esperado: commit na branch `change/0001-teste`.
- [ ] **Passo 3:** arquivar a sessão pelo aplicativo. Esperado: a cópia isolada é removida sem erro, e a branch `change/0001-teste` continua existindo com o commit.
- [ ] **Passo 4:** registrar o resultado no ADR 0007. Se algum passo falhar, a decisão D1 volta ao autor com as duas alternativas antes da Tarefa 12.

---

### Tarefa 1: base do kit (`_lib.py`) e apoio de teste

**Arquivos:**
- Criar: `plugins/nocode-sdd/kit/checks/_lib.py`, `tests/kit_helpers.py`, `tests/test_kit_lib.py`
- Modificar: `tests/test_manifests.py` (teste do aviso de licença, D14)

**Interfaces:**
- Produz, em `_lib.py`:
  - `copy_root(path: Path) -> Path | None`: raiz da cópia do repositório que contém `path` (que pode ainda não existir); `None` fora de repositório git.
  - `current_branch(root: Path) -> str | None`: a branch atual do git; com HEAD destacado, `GITHUB_HEAD_REF` se definido e não vazio; senão `None`.
  - `active_change(root: Path) -> str | None`: `"0002-nome"` quando a branch é `change/0002-nome`.
  - `change_dir(root: Path, change_id: str) -> Path | None`: `changes/<id>` ou `changes/archive/<data>-<id>`.
  - `all_change_dirs(root: Path) -> list[Path]`: abertas e arquivadas, em ordem de nome.
  - `sha256_of(path: Path) -> str`.
- Produz, em `tests/kit_helpers.py`:
  - `make_project(tmp: Path, branch: str = "main") -> Path`: repositório git com identidade de teste configurada, `kit/checks/` copiado para `scripts/checks/` e, quando existir, `kit/commands/` para `scripts/` (só arquivos, pela lista do diretório, sem `__pycache__`), tudo num commit, na branch pedida.
  - `add_worktree(project: Path, branch: str) -> Path`: cópia isolada em `.claude/worktrees/<nome>`, a partir da `main`.
  - `add_change(project: Path, change_id: str = "0001-exemplo", criteria: tuple[str, ...] = ("AC-0001-01", "AC-0001-02")) -> Path`: cria `design.md` e `acceptance.md`, faz o commit e devolve a pasta.
  - `run(project: Path, script: str, *args: str, cwd: Path | None = None, env: dict | None = None) -> subprocess.CompletedProcess`: roda `scripts/checks/<script>`.
  - `pretool(project: Path, tool: str, tool_input: dict, mode: str = "default", cwd: Path | None = None) -> tuple[str | None, str]`: chama `scripts/checks/guard pretool` com o evento e devolve a decisão lida do JSON (`"deny"`, `"ask"` ou `None`) e o motivo. Qualquer saída diferente de 0 faz o apoio falhar o teste: guard quebrado não se confunde com negação.
  - Todo apoio que roda um script do kit tira `GITHUB_HEAD_REF` do ambiente, e os testes importam `_lib` com `sys.dont_write_bytecode = True`.
  - `write_junit(project: Path, results: dict[str, str], root_tag: str = "testsuites") -> None`: grava `reports/acceptance.xml`; cada chave é o nome de um teste e cada valor é `"passed"`, `"failed"` ou `"skipped"`.
  - `git(project: Path, *args: str) -> subprocess.CompletedProcess`.

- [ ] **Passo 1: escrever os testes que falham**, em `tests/test_kit_lib.py`:

```python
def test_arquivo_na_pasta_principal(self):
    self.assertEqual(lib.copy_root(self.p / "README.md"), self.p)

def test_arquivo_em_copia_isolada_pertence_a_copia(self):
    wt = add_worktree(self.p, "change/0002-x")
    self.assertEqual(lib.copy_root(wt / "README.md"), wt)

def test_arquivo_que_ainda_nao_existe(self):
    self.assertEqual(lib.copy_root(self.p / "novo" / "dir" / "a.txt"), self.p)

def test_fora_de_repositorio(self):
    self.assertIsNone(lib.copy_root(self.fora / "a.txt"))

def test_mudanca_ativa_vem_da_branch(self):
    wt = add_worktree(self.p, "change/0002-x")
    self.assertEqual(lib.active_change(wt), "0002-x")
    self.assertIsNone(lib.active_change(self.p))  # main

def test_mudanca_ativa_no_ci_vem_de_github_head_ref(self):
    git(self.p, "checkout", "--detach")
    with mock.patch.dict(os.environ, {"GITHUB_HEAD_REF": "change/0003-y"}):
        self.assertEqual(lib.active_change(self.p), "0003-y")

def test_pasta_da_mudanca_aberta_e_arquivada(self):
    aberta = add_change(self.p, "0002-x")
    self.assertEqual(lib.change_dir(self.p, "0002-x"), aberta)
    arquivada = self.p / "changes" / "archive" / "2026-12-04-0001-a"
    arquivada.mkdir(parents=True)
    self.assertEqual(lib.change_dir(self.p, "0001-a"), arquivada)
    self.assertIsNone(lib.change_dir(self.p, "0009-nao-existe"))
    self.assertEqual(lib.all_change_dirs(self.p), [aberta, arquivada])
```

E, em `tests/test_manifests.py`:

```python
def test_arquivos_copiados_do_kit_trazem_o_aviso_de_licenca(self):
    copiados = [f for d in ("checks", "commands") for f in (KIT / d).iterdir() if f.is_file()]
    for path in sorted([*copiados, KIT / "templates" / "pr.yml"]):
        with self.subTest(arquivo=path.name):
            head = "\n".join(path.read_text(encoding="utf-8").splitlines()[:3])
            self.assertIn("SPDX-License-Identifier: MIT", head)
            self.assertIn("Copyright (c) 2026 André Junges", head)
```

- [ ] **Passo 2: rodar e ver falhar.** `uv run --no-project python -m unittest tests.test_kit_lib -v`. Esperado: erro de importação de `_lib`.
- [ ] **Passo 3: implementar `_lib.py` e `kit_helpers.py`** com as assinaturas acima. `copy_root` sobe até a primeira pasta existente e usa `git -C <pasta> rev-parse --show-toplevel`. O teste de licença fica pulado com `skipUnless` enquanto `kit/commands` e `kit/templates/pr.yml` não existem, e passa a valer inteiro na Tarefa 9.
- [ ] **Passo 4: rodar e ver passar.** `scripts/check`. Esperado: todos os testes verdes.
- [ ] **Passo 5: commit.** `git commit -m "Adiciona a base do kit: raiz da cópia e mudança ativa"`.

---

### Tarefa 2: invólucro `guard` e guard de segredos

**Arquivos:**
- Criar: `plugins/nocode-sdd/kit/checks/guard`, `plugins/nocode-sdd/kit/checks/pretool`, `tests/test_kit_guard_secrets.py`
- Modificar: `plugins/nocode-sdd/.claude-plugin/plugin.json` (versão 0.1.1)

**Interfaces:**
- Consome: `copy_root`.
- Produz:
  - `scripts/checks/guard <nome>`: procura o `uv` em `$NOCODE_SDD_UV` (se definida, só nela), no `PATH`, em `~/.local/bin`, `~/.cargo/bin`, `/opt/homebrew/bin` e `/usr/local/bin`. Põe a pasta do `uv` encontrado na frente do `PATH` e roda `uv run --script <pasta do próprio guard>/<nome>`, repassando a entrada; a pasta vem de `dirname "$0"`, nunca da pasta corrente. Saída do script 0 ou 2: repassa. Outra saída, ou `uv` ausente: para `stop`, imprime `{"systemMessage": "..."}` e sai com 0; para os demais, escreve o motivo no erro padrão e sai com 2.
  - `scripts/checks/pretool`: lê o evento de `PreToolUse` na entrada. Para negar ou pedir, imprime `{"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny" | "ask", "permissionDecisionReason": "..."}}` e sai com 0. Sem decisão, não imprime nada.
  - Em `pretool`: `SECRET_NAMES = (".env", ".env.*", "*.pem", "*.key")`, `SECRET_EXCEPTIONS = (".env.example", ".env.sample", ".env.template")`, `is_secret(name: str) -> bool` e `secret_rule(event: dict) -> tuple[str, str] | None`, aplicada a `Read`, `Edit`, `Write`, `NotebookEdit`, `Grep` (campos `path` e `glob`) e `Bash`. Vale pelo nome do arquivo, dentro ou fora de repositório.
- Mensagens fixas:
  - Leitura: `Arquivo de segredos: o agente não lê. Se algum valor for necessário, a pessoa informa só o que precisa.`
  - Terminal: `O comando cita um arquivo de segredos. Peça à pessoa que rode o comando ela mesma.`
  - Sem `uv`: `Os guards do projeto precisam do uv e ele não foi encontrado. Instale em https://docs.astral.sh/uv/ (no macOS: brew install uv) e abra uma sessão nova.`
- Apoio de teste, em `kit_helpers.py`: `run_guard(project: Path, name: str, stdin: str, env: dict | None = None) -> subprocess.CompletedProcess` e `read_event(rel: str) -> str` (o JSON de um `Read` desse caminho).

- [ ] **Passo 1: escrever os testes que falham:**

```python
def test_ler_env_e_negado(self):
    decisao, motivo = pretool(self.p, "Read", {"file_path": str(self.p / ".env")})
    self.assertEqual(decisao, "deny")
    self.assertIn("Arquivo de segredos", motivo)

def test_gravar_env_tambem_e_negado(self):
    self.assertEqual(pretool(self.p, "Write", {"file_path": str(self.p / ".env")})[0], "deny")

def test_ler_env_example_e_arquivo_comum_passam(self):
    for nome in (".env.example", "README.md", "src/environment.py"):
        self.assertIsNone(pretool(self.p, "Read", {"file_path": str(self.p / nome)})[0], nome)

def test_comandos_que_citam_segredo_sao_negados(self):
    for cmd in ("cat .env", "cat ./config/.env.local", 'grep KEY "$PWD/.env"',
                "docker run --env-file=.env img", "cp .env.example .env",
                "openssl rsa -in chave.pem", "cat '.env", 'cat "meus arquivos/.env"',
                "cat .env; echo ok", "cat .env|head", "(cat .env)", "x=$(cat .env)", "cat<.env"):
        self.assertEqual(pretool(self.p, "Bash", {"command": cmd})[0], "deny", cmd)

def test_busca_em_arquivo_de_segredos_e_negada(self):
    self.assertEqual(pretool(self.p, "Grep", {"pattern": "KEY", "path": str(self.p / ".env")})[0], "deny")
    self.assertEqual(pretool(self.p, "Grep", {"pattern": "KEY", "glob": ".env*"})[0], "deny")
    self.assertIsNone(pretool(self.p, "Grep", {"pattern": "KEY", "path": str(self.p / "src")})[0])

def test_guard_funciona_com_a_sessao_em_subpasta(self):
    (self.p / "src").mkdir()
    self.assertEqual(pretool(self.p, "Read", {"file_path": str(self.p / ".env")}, cwd=self.p / "src")[0], "deny")
    self.assertIsNone(pretool(self.p, "Bash", {"command": "ls"}, cwd=self.p / "src")[0])

def test_comandos_comuns_passam(self):
    for cmd in ("cat .env.example", "echo environment", "ls -la", "git status"):
        self.assertIsNone(pretool(self.p, "Bash", {"command": cmd})[0], cmd)

def test_sem_uv_o_guard_bloqueia(self):
    r = run_guard(self.p, "pretool", read_event(".env"), env={"NOCODE_SDD_UV": "/nao/existe", "PATH": "/usr/bin:/bin"})
    self.assertEqual(r.returncode, 2)
    self.assertIn("uv", r.stderr)

def test_sem_uv_o_encerramento_so_avisa(self):
    r = run_guard(self.p, "stop", "{}", env={"NOCODE_SDD_UV": "/nao/existe", "PATH": "/usr/bin:/bin"})
    self.assertEqual(r.returncode, 0)
    self.assertIn("uv", json.loads(r.stdout)["systemMessage"])

def test_guard_que_quebra_bloqueia(self):
    r = run_guard(self.p, "pretool", "isto não é json")
    self.assertEqual(r.returncode, 2)
```

- [ ] **Passo 2: rodar e ver falhar.** `uv run --no-project python -m unittest tests.test_kit_guard_secrets -v`. Esperado: falha por `scripts/checks/guard` inexistente.
- [ ] **Passo 3: implementar `guard` e `pretool`.** No terminal: trocar por espaço os caracteres `;`, `|`, `&`, `(`, `)`, `<`, `>`, crase e `$`; separar com `shlex.split` e, se falhar, por espaço; de cada pedaço, tirar aspas, partir em `=` e conferir o último componente do caminho com `is_secret`. Reforços decididos na revisão da tarefa: a comparação não diferencia maiúsculas (`.ENV` lê o `.env` no macOS); o texto bruto do comando é varrido por pedaços `[A-Za-z0-9_.-]+`, conferidos só contra a família `.env`; e um glob cujo último componente começa com ponto e casaria com `.env` ou `.env.local` é negado, no terminal e na busca. No `guard`, a saída 2 só é repassada para scripts que não o `stop`, e script ausente recebe mensagem própria.
- [ ] **Passo 4: rodar e ver passar.** `scripts/check`.
- [ ] **Passo 5: commit.** `git commit -m "Adiciona o invólucro dos guards e o guard de segredos"`.

---

### Tarefa 3: registros de aprovação e comando `approve`

**Arquivos:**
- Modificar: `plugins/nocode-sdd/kit/checks/_lib.py`, `plugin.json` (versão 0.1.2)
- Criar: `plugins/nocode-sdd/kit/checks/approve`, `tests/test_kit_approvals.py`

**Interfaces:**
- Produz, em `_lib.py`:
  - `STAGES = ("gate1", "congelamento", "gate2")`.
  - `class ApprovalsError(Exception)`.
  - `load_records(change_dir: Path) -> list[dict]`: lista vazia sem arquivo; `ApprovalsError` se o TOML não abrir ou não tiver o formato esperado.
  - `valid_record(records: list[dict], kind: str) -> dict | None`: o último registro do tipo que nenhuma reabertura posterior anula. Uma reabertura de um estágio anula os registros desse estágio e dos seguintes gravados antes dela.
  - `append_record(change_dir: Path, kind: str, files: dict[str, str], **extra: str | list[str]) -> None`: acrescenta ao fim de `approvals.toml`, no formato da seção 03 do design, com `em` no horário local com fuso. Campos além de `tipo`, `em` e `arquivos`: no `congelamento`, `criterios` (lista dos identificadores conferidos); na `reabertura`, `anula` e `motivo`.
  - `recorded_path(root: Path, change_dir: Path, recorded: str) -> Path`: traduz o caminho gravado para o caminho atual (D12).
  - `changed_files(root: Path, change_dir: Path, record: dict) -> list[str]`: caminhos gravados cujo arquivo falta ou mudou de hash.
  - `criteria_ids(acceptance_md: Path, number: str) -> list[str]`: identificadores `AC-<number>-NN` em ordem, sem repetição.
  - `REPORT = "reports/acceptance.xml"`.
  - `junit_results(report: Path) -> dict[str, list[str]]`: para cada critério, os estados dos testes que o citam. Vale qualquer elemento `testcase`, em qualquer profundidade. O critério é lido de `classname` e `name` juntos, por `(?i)ac[-_](\d{4})[-_](\d{2})`, e normalizado para `AC-0001-01`. Estado: `failed` se houver filho `failure` ou `error`; `skipped` se houver `skipped`; senão `passed`.
- Apoio de teste, em `kit_helpers.py`: `approve_and_freeze(project: Path, change_dir: Path) -> None` (roda `approve gate1`, cria e faz commit de `tests/acceptance/test_ac_<número>.py` e grava o congelamento com `append_record`, com os hashes de `acceptance.md` e desse arquivo e `criterios` com todos os critérios) e `walk_to_gate2(project: Path, change_dir: Path) -> None` (o anterior, mais relatório verde, `report.md` sem impedimento e `approve gate2`).
- Produz `scripts/checks/approve`:
  - `approve gate1`, `approve gate2`, `approve reabertura <gate1|congelamento|gate2> --motivo "<texto>"`.
  - A mudança é a da branch da cópia em que o comando roda. Saída 0: gravou. Saída 1: pré-condição não atendida, com o motivo no erro padrão e nada gravado. Saída 2: uso errado.
  - `gate1` exige: branch `change/<id>`; pasta da mudança; `design.md` e `acceptance.md`; nenhum `[PRECISA ESCLARECER` nos dois; ao menos um critério; nenhum gate 1 válido. Grava os hashes dos dois arquivos.
  - `gate2` exige: nenhum gate 2 válido; gate 1 e congelamento válidos, sem arquivo alterado em nenhum dos dois; `report.md` cuja última linha não vazia é exatamente `Impedimentos: nenhum` (decidido na revisão da Tarefa 11: aceitar a frase em qualquer linha deixaria passar um relatório com impedimentos listados); `reports/acceptance.xml` com ao menos um teste por critério congelado, todos aprovados. Grava o hash de `report.md`.
  - `reabertura` exige um registro válido do estágio citado e `--motivo`. Grava `anula` e `motivo`.
  - Nenhum subcomando opera em mudança já arquivada, e o `freeze` também não: mudança entregue só muda por uma mudança nova (decidido na revisão da branch).

- [ ] **Passo 1: escrever os testes que falham.** Cada teste parte de `p = make_project(tmp, branch="change/0001-exemplo")` e `c = add_change(p)`:

```python
def test_gate1_grava_registro_com_hashes(self):
    self.assertEqual(run(p, "approve", "gate1").returncode, 0)
    rec = tomllib.loads((c / "approvals.toml").read_text())["registro"][0]
    self.assertEqual(rec["tipo"], "gate1")
    self.assertEqual(rec["arquivos"], {
        "changes/0001-exemplo/design.md": lib.sha256_of(c / "design.md"),
        "changes/0001-exemplo/acceptance.md": lib.sha256_of(c / "acceptance.md"),
    })
    self.assertIsNotNone(rec["em"].tzinfo)

def test_gate1_recusa_duvida_em_aberto(self):
    (c / "design.md").write_text("# X\n[PRECISA ESCLARECER: prazo]\n")
    r = run(p, "approve", "gate1")
    self.assertEqual(r.returncode, 1)
    self.assertIn("PRECISA ESCLARECER", r.stderr)
    self.assertFalse((c / "approvals.toml").exists())

def test_gate1_recusa_sem_criterios_fora_de_mudanca_e_repetido(self): ...
    # acceptance.md sem AC -> 1; na main -> 1; segundo gate1 seguido -> 1 e um só registro

def test_gate2_grava_quando_tudo_confere(self):
    approve_and_freeze(p, c)                      # gate1 + registro de congelamento
    write_junit(p, {"test_ac_0001_01": "passed", "test_ac_0001_02": "passed"})
    (c / "report.md").write_text("# Relatório\n\nImpedimentos: nenhum\n")
    self.assertEqual(run(p, "approve", "gate2").returncode, 0)
    self.assertEqual(lib.valid_record(lib.load_records(c), "gate2")["arquivos"],
                     {"changes/0001-exemplo/report.md": lib.sha256_of(c / "report.md")})

def test_gate2_recusa(self):
    # um subTest por motivo: sem congelamento; critério vermelho no relatório; critério sem teste;
    # report.md com "Impedimentos:\n- falta X"; acceptance.md alterado depois do gate 1
    # em todos: returncode 1 e nenhum registro gate2

def test_reabertura_anula_o_estagio_e_os_seguintes(self):
    approve_and_freeze(p, c)
    r = run(p, "approve", "reabertura", "gate1", "--motivo", "mudou o prazo")
    self.assertEqual(r.returncode, 0)
    recs = lib.load_records(c)
    self.assertIsNone(lib.valid_record(recs, "gate1"))
    self.assertIsNone(lib.valid_record(recs, "congelamento"))
    self.assertEqual(recs[-1]["anula"], "gate1")
    self.assertEqual(run(p, "approve", "gate1").returncode, 0)   # pode aprovar de novo

def test_reabertura_sem_motivo_e_uso_errado(self):
    self.assertEqual(run(p, "approve", "reabertura", "gate1").returncode, 2)

def test_registro_ilegivel_nao_e_sobrescrito(self):
    (c / "approvals.toml").write_text("isto não é toml [")
    r = run(p, "approve", "gate1")
    self.assertEqual(r.returncode, 1)
    self.assertEqual((c / "approvals.toml").read_text(), "isto não é toml [")
```

- [ ] **Passo 2: rodar e ver falhar.** `uv run --no-project python -m unittest tests.test_kit_approvals -v`.
- [ ] **Passo 3: implementar** as funções de `_lib.py` e o `approve`.
- [ ] **Passo 4: rodar e ver passar.** `scripts/check`.
- [ ] **Passo 5: commit.** `git commit -m "Adiciona o registro de aprovações e o comando approve"`.

---

### Tarefa 4: comando `freeze`

**Arquivos:**
- Modificar: `plugins/nocode-sdd/kit/checks/_lib.py`
- Criar: `plugins/nocode-sdd/kit/checks/freeze`, `tests/test_kit_freeze.py`

**Interfaces:**
- Consome: `valid_record`, `append_record`, `changed_files`, `criteria_ids`, `junit_results`.
- Produz, em `_lib.py`:
  - `frozen_test_files(root: Path) -> set[str]`: caminhos de `tests/acceptance/` citados em congelamento válido de qualquer mudança.
  - `first_task_is_freeze(tasks_md: Path) -> bool`: a primeira linha que casa com `^#{2,4}\s+(Task|Tarefa)\s+1\b` contém "congelamento", sem diferenciar maiúsculas.
- Produz `scripts/checks/freeze`, sem argumentos. Exige: gate 1 válido e sem arquivo alterado; nenhum congelamento válido; `tasks.md` existente e com a Tarefa 1 de congelamento; relatório existente e não mais antigo que o arquivo mais novo de `tests/acceptance/`; para cada critério de `acceptance.md`, ao menos um teste, todos `failed`. Depois de uma reabertura, critério que consta de um congelamento anterior da mesma mudança só precisa ter teste; o estado não é exigido (D17). Grava o tipo `congelamento` com os hashes de `acceptance.md` e de cada arquivo de `tests/acceptance/` que o git enxerga (`git ls-files --cached --others --exclude-standard`) e que está fora de `frozen_test_files` de outras mudanças, e `criterios` com a lista conferida. Saídas como as do `approve`; na saída 1, uma linha por critério com problema.

- [ ] **Passo 1: escrever os testes que falham.** Partem de gate 1 gravado, `tasks.md` com `### Task 1: Congelamento do aceite` e um arquivo `tests/acceptance/test_ac_0001.py`:

```python
def test_congela_quando_todo_criterio_tem_teste_vermelho(self):
    write_junit(p, {"test_ac_0001_01": "failed", "test_ac_0001_02": "failed"})
    self.assertEqual(run(p, "freeze").returncode, 0)
    rec = lib.valid_record(lib.load_records(c), "congelamento")
    self.assertEqual(rec["criterios"], ["AC-0001-01", "AC-0001-02"])
    self.assertEqual(set(rec["arquivos"]), {"changes/0001-exemplo/acceptance.md", "tests/acceptance/test_ac_0001.py"})

def test_recusa_criterio_sem_teste_verde_ou_pulado(self):
    casos = {"sem teste": {"test_ac_0001_01": "failed"},
             "passou antes da implementação": {"test_ac_0001_01": "failed", "test_ac_0001_02": "passed"},
             "pulado": {"test_ac_0001_01": "failed", "test_ac_0001_02": "skipped"}}
    for motivo, resultados in casos.items():
        with self.subTest(motivo):
            write_junit(p, resultados)
            r = run(p, "freeze")
            self.assertEqual(r.returncode, 1)
            self.assertIn("AC-0001-02", r.stderr)
            self.assertIsNone(lib.valid_record(lib.load_records(c), "congelamento"))

def test_aceita_as_variacoes_do_relatorio(self):
    # raiz "testsuite"; critério só no classname ("Aceite.AC-0001-01"); dois testes para o mesmo critério, ambos vermelhos
    ...  # cada variação: returncode 0

def test_recusa_plano_que_nao_comeca_pelo_congelamento(self):
    (c / "tasks.md").write_text("### Task 1: Criar a função\n")
    self.assertEqual(run(p, "freeze").returncode, 1)

def test_recusa_sem_gate1_sem_relatorio_e_relatorio_velho(self): ...   # um subTest cada, returncode 1

def test_arquivo_ignorado_pelo_git_nao_entra_no_congelamento(self):
    # .gitignore com __pycache__/ e tests/acceptance/__pycache__/x.pyc presente: fica fora de rec["arquivos"]

def test_recongelar_depois_de_reabrir_aceita_criterio_ja_implementado(self):
    # congelado; reabertura do gate1; novo gate1; relatório com AC-0001-01 "passed" e AC-0001-02 "passed": returncode 0
    # com um critério novo AC-0001-03 "passed" em acceptance.md: returncode 1, "AC-0001-03" no erro

def test_arquivos_de_mudanca_anterior_nao_entram_no_congelamento(self):
    # tests/acceptance/test_ac_0000.py já congelado por uma mudança arquivada: fica fora de rec["arquivos"]
```

- [ ] **Passo 2: rodar e ver falhar.** `uv run --no-project python -m unittest tests.test_kit_freeze -v`.
- [ ] **Passo 3: implementar** `frozen_test_files`, `first_task_is_freeze` e `freeze`. Se alguma variação do relatório falhar, a correção é em `junit_results`.
- [ ] **Passo 4: rodar e ver passar.** `scripts/check`.
- [ ] **Passo 5: commit.** `git commit -m "Adiciona o congelamento do aceite"`.

---

### Tarefa 5: comandos `archive` e `verify`

**Arquivos:**
- Criar: `plugins/nocode-sdd/kit/checks/archive`, `plugins/nocode-sdd/kit/checks/verify`, `tests/test_kit_archive_verify.py`

**Interfaces:**
- Consome: `all_change_dirs`, `load_records`, `valid_record`, `changed_files`, `junit_results`, `active_change`.
- Apoio de teste, em `kit_helpers.py`: `write_check(project: Path, body: str) -> None` (grava um `scripts/check` em `sh` com esse corpo). `make_project` passa a criar um `scripts/check` mínimo que só chama `scripts/checks/verify`, enquanto `kit/commands/` não existe.
- Produz `scripts/checks/archive`, sem argumentos: exige gate 1, congelamento e gate 2 válidos, sem arquivo alterado, e destino inexistente. Move com `git mv` para `changes/archive/<AAAA-MM-DD>-<id>/` (data local) e imprime o caminho novo. Não faz commit.
- Produz `scripts/checks/verify [--entrega]`:
  - Sempre: `scripts/check` existe e cita `scripts/checks/verify`; em cada pasta de mudança, aberta ou arquivada, o registro abre e nenhum registro válido tem arquivo alterado. Sem mudança nenhuma, passa.
  - Com `--entrega`: nenhuma pasta de mudança está aberta em `changes/`, em qualquer branch (decidido na revisão da branch: sem isso, um pull request de branch com nome fora do padrão passaria sem nenhum gate); se a branch é `change/<id>`, essa mudança, arquivada, tem gate 2 válido; o relatório existe sempre que houver congelamento válido; todo critério de todo congelamento válido tem teste, todos `passed`.
  - Saída 0 sem texto quando tudo confere. Saída 1 com uma linha por problema, no formato `<mudança>: <problema>`.

- [ ] **Passo 1: escrever os testes que falham:**

```python
def test_archive_move_a_pasta_e_nao_faz_commit(self):
    walk_to_gate2(p, c)
    r = run(p, "archive")
    destino = p / "changes" / "archive" / f"{date.today().isoformat()}-0001-exemplo"
    self.assertEqual(r.returncode, 0)
    self.assertTrue((destino / "approvals.toml").exists())
    self.assertFalse(c.exists())
    self.assertIn("renamed:", git(p, "status").stdout)

def test_archive_recusa_sem_gate2(self):
    approve_and_freeze(p, c)
    self.assertEqual(run(p, "archive").returncode, 1)
    self.assertTrue(c.exists())

def test_verify_passa_sem_mudancas_e_com_mudanca_integra(self):
    self.assertEqual(run(make_project(tmp2), "verify").returncode, 0)
    approve_and_freeze(p, c)
    self.assertEqual(run(p, "verify").returncode, 0)

def test_verify_acusa_arquivo_alterado_depois_de_aprovado(self):
    approve_and_freeze(p, c)
    (p / "tests/acceptance/test_ac_0001.py").write_text("# afrouxado\n")
    r = run(p, "verify")
    self.assertEqual(r.returncode, 1)
    self.assertIn("0001-exemplo: tests/acceptance/test_ac_0001.py", r.stderr)

def test_verify_confere_mudanca_arquivada_pelo_caminho_novo(self):
    walk_to_gate2(p, c); run(p, "archive")
    self.assertEqual(run(p, "verify").returncode, 0)

def test_verify_entrega(self):
    # subTests: mudança da branch ainda não arquivada -> 1; arquivada sem critério verde no relatório -> 1;
    # arquivada e relatório verde -> 0; na main, sem mudança ativa e relatório verde -> 0

def test_verify_acusa_check_que_deixou_de_chamar_o_verify(self):
    write_check(p, "exit 0")
    r = run(p, "verify")
    self.assertEqual(r.returncode, 1); self.assertIn("scripts/check", r.stderr)

def test_verify_registro_ilegivel(self):
    (c / "approvals.toml").write_text("[[registro")
    self.assertEqual(run(p, "verify").returncode, 1)
```

- [ ] **Passo 2: rodar e ver falhar.** `uv run --no-project python -m unittest tests.test_kit_archive_verify -v`.
- [ ] **Passo 3: implementar** `archive` e `verify`.
- [ ] **Passo 4: rodar e ver passar.** `scripts/check`.
- [ ] **Passo 5: commit.** `git commit -m "Adiciona o arquivamento e o sensor de integridade das aprovações"`.

---

### Tarefa 6: guard de aceite congelado

**Arquivos:**
- Modificar: `plugins/nocode-sdd/kit/checks/pretool`, `plugin.json` (versão 0.1.3)
- Criar: `tests/test_kit_guard_frozen.py`

**Interfaces:**
- Consome: `copy_root`, `active_change`, `change_dir`, `load_records`, `valid_record`, `frozen_test_files`.
- Produz, em `pretool`: `frozen_rule(event: dict) -> tuple[str, str] | None`, aplicada a `Edit`, `Write` e `NotebookEdit`, depois da regra de segredos. O caminho é avaliado em relação à raiz da cópia a que o arquivo pertence. Regras, na ordem:

| Caminho | Decisão | Motivo |
|---|---|---|
| `changes/**/approvals.toml` | Nega sempre | `O registro de aprovações só é gravado pelos comandos do kit.` |
| Qualquer arquivo em `changes/archive/` | Nega sempre | `Mudança arquivada não é alterada.` |
| `changes/<id>/design.md` ou `acceptance.md`, com gate 1 válido | Nega | `Aprovado no gate 1. Para alterar, a pessoa precisa reabrir a aprovação.` |
| `tests/acceptance/**` citado no congelamento válido da mudança ativa | Nega | `Teste de aceite congelado. Para alterar, a pessoa precisa reabrir a aprovação.` |
| `tests/acceptance/**` citado no congelamento de outra mudança | Nega | `Teste de aceite de uma mudança já entregue. Alterar um comportamento já aceito ainda não é possível nesta versão.` (D16) |
| `tests/acceptance/**` fora de branch de mudança, ou sem gate 1 válido | Nega | `Testes de aceite só são escritos depois de os critérios serem aprovados no gate 1.` |
| `tests/acceptance/**` com congelamento válido na mudança ativa | Nega | `O aceite desta mudança já foi congelado. Para acrescentar testes, a pessoa precisa reabrir a aprovação.` |
| Registro ilegível numa pasta consultada | Nega | `O registro de aprovações desta mudança está ilegível. A pessoa precisa restaurá-lo pelo git.` |

Arquivo fora de qualquer repositório git não recebe decisão desta regra. A comparação do caminho não diferencia maiúsculas. Se o git do computador não responde, a regra nega em vez de deixar passar. Escrita por comando de terminal não é barrada aqui. O `verify` a detecta, pelo hash, nos arquivos aprovados e nos testes congelados; na entrega, acusa também arquivo de `tests/acceptance/` que não consta de nenhum congelamento. Não detecta um registro forjado bem formado no próprio `approvals.toml`: esse limite é o do registro detectivo.

- [ ] **Passo 1: escrever os testes que falham:**

```python
def test_approvals_toml_nunca_e_editavel(self):
    self.assertEqual(pretool(p, "Write", {"file_path": str(c / "approvals.toml")})[0], "deny")

def test_design_e_aceite_travam_no_gate1_e_destravam_na_reabertura(self):
    alvo = {"file_path": str(c / "design.md")}
    self.assertIsNone(pretool(p, "Edit", alvo)[0])
    run(p, "approve", "gate1")
    self.assertEqual(pretool(p, "Edit", alvo)[0], "deny")
    run(p, "approve", "reabertura", "gate1", "--motivo", "x")
    self.assertIsNone(pretool(p, "Edit", alvo)[0])

def test_janela_dos_testes_de_aceite(self):
    alvo = {"file_path": str(p / "tests/acceptance/test_ac_0001.py")}
    self.assertEqual(pretool(p, "Write", alvo)[0], "deny")       # antes do gate 1
    run(p, "approve", "gate1")
    self.assertIsNone(pretool(p, "Write", alvo)[0])              # entre gate 1 e congelamento
    (p / "tests/acceptance").mkdir(parents=True); (p / "tests/acceptance/test_ac_0001.py").write_text("# teste\n")
    (c / "tasks.md").write_text("### Task 1: Congelamento do aceite\n")
    write_junit(p, {"test_ac_0001_01": "failed", "test_ac_0001_02": "failed"}); run(p, "freeze")
    self.assertEqual(pretool(p, "Write", alvo)[0], "deny")       # congelado
    novo = {"file_path": str(p / "tests/acceptance/test_novo.py")}
    self.assertEqual(pretool(p, "Write", novo)[0], "deny")       # arquivo novo depois do congelamento

def test_teste_de_mudanca_arquivada_e_negado_em_outra_mudanca(self): ...
    # mudança 0001 arquivada com tests/acceptance/test_ac_0001.py congelado; na branch change/0002-x, com gate 1: "deny"
def test_mudanca_arquivada_nao_e_alterada(self): ...
    # Edit em changes/archive/<data>-0001-exemplo/design.md: "deny", motivo com "arquivada"
def test_na_main_teste_de_aceite_e_negado(self): ...
    # na main, Write em tests/acceptance/test_x.py: "deny", motivo com "gate 1"

def test_regra_vale_pela_copia_do_arquivo_e_nao_pela_da_sessao(self):
    # sessão na pasta principal (main); arquivo na cópia isolada da mudança 0002, que tem gate 1 e não congelou
    wt = add_worktree(p, "change/0002-x"); add_change(wt, "0002-x", ("AC-0002-01",)); run(wt, "approve", "gate1", cwd=wt)
    alvo = {"file_path": str(wt / "tests/acceptance/test_ac_0002.py")}
    self.assertIsNone(pretool(p, "Write", alvo, cwd=p)[0])

def test_registro_ilegivel_nega(self):
    (c / "approvals.toml").write_text("[[registro")
    decisao, motivo = pretool(p, "Edit", {"file_path": str(c / "design.md")})
    self.assertEqual(decisao, "deny"); self.assertIn("ilegível", motivo)

def test_arquivo_comum_e_arquivo_fora_de_repositorio_passam(self):
    self.assertIsNone(pretool(p, "Write", {"file_path": str(p / "src/app.py")})[0])
    self.assertIsNone(pretool(p, "Write", {"file_path": str(self.fora / "tests/acceptance/x.py")})[0])
```

- [ ] **Passo 2: rodar e ver falhar.** `uv run --no-project python -m unittest tests.test_kit_guard_frozen -v`.
- [ ] **Passo 3: implementar `frozen_rule`.**
- [ ] **Passo 4: rodar e ver passar.** `scripts/check`.
- [ ] **Passo 5: commit.** `git commit -m "Adiciona o guard do aceite congelado"`.

---

### Tarefa 7: confirmação da pessoa para arquivos sensíveis e para `approve`

**Arquivos:**
- Modificar: `plugins/nocode-sdd/kit/checks/pretool`
- Criar: `tests/test_kit_guard_confirm.py`

**Interfaces:**
- Produz, em `pretool`:
  - `SENSITIVE = ("AGENTS.md", "CLAUDE.md", ".claude/**", ".githooks/**", "scripts/**", ".github/**", "docs/product.md", "docs/profile.toml", "components.toml")`, com a exceção `.claude/worktrees/**`.
  - `confirm_rule(event: dict) -> tuple[str, str] | None`, aplicada depois das regras que negam. Devolve `"ask"` para `Edit`, `Write` e `NotebookEdit` em arquivo sensível.
  - No terminal, devolve `"ask"` só quando o comando inteiro é uma única chamada, a partir da raiz de uma cópia em branch de mudança: `scripts/checks/approve` ou `./scripts/checks/approve`, seguido de `gate1`, de `gate2` ou de `reabertura <estágio> --motivo <texto>`, sem `;`, `|`, `&`, `<`, `>`, `$`, crase nem quebra de linha. Qualquer outro comando que diga respeito ao `approve` é negado, com uma mensagem para o lugar errado e outra para a forma errada. Diz respeito ao `approve` o comando que, depois de tirar barras invertidas e aspas e de colapsar barras repetidas, contém `checks/approve`; ou que chama um arquivo `approve` que, resolvido contra a pasta do evento ou contra a pasta para onde o comando muda, é o script do kit; ou que traz a palavra `approve` junto do nome de um estágio, de `$` ou de crase. Assim a frase mostrada e o registro gravado se referem à mesma mudança, um clique cobre uma aprovação só, e um comando que apenas cita a palavra (uma mensagem de commit, um teste de tela de aprovação) não é barrado. A frase da reabertura nomeia o estágio reaberto.
  - `PROMPT_MODES = ("default", "acceptEdits", "auto", "plan")`: em qualquer outro modo, inclusive ausente ou desconhecido, todo `"ask"` vira `"deny"` com o motivo `Esta ação precisa da sua confirmação, e o modo de permissão atual não mostra o aviso. Troque para Manual, Aceitar edições ou Automático e repita.` (D3).
- Frases provisórias, a substituir pelo texto do autor:
  - Arquivo sensível: `O agente quer alterar <caminho>, que faz parte das regras e verificações do projeto. Você confirma?`
  - `approve gate1`: `Aprovar o gate 1 da mudança <id>: o comportamento esperado e os critérios de aceite. Você confirma?`
  - `approve gate2`: `Aprovar o gate 2 da mudança <id>: a demonstração e o relatório de verificação. Você confirma?`
  - `approve reabertura`: `Reabrir uma aprovação da mudança <id>: o que foi aprovado deixa de valer até nova aprovação. Você confirma?`

- [ ] **Passo 1: escrever os testes que falham:**

```python
def test_arquivos_sensiveis_pedem_confirmacao(self):
    for rel in ("AGENTS.md", "CLAUDE.md", ".claude/settings.json", "scripts/check", "scripts/checks/pretool",
                ".github/workflows/pr.yml", "docs/product.md", "docs/profile.toml", "components.toml"):
        decisao, motivo = pretool(p, "Edit", {"file_path": str(p / rel)})
        self.assertEqual(decisao, "ask", rel); self.assertIn(rel, motivo)

def test_pasta_das_copias_isoladas_nao_e_sensivel(self):
    wt = add_worktree(p, "change/0002-x")
    self.assertIsNone(pretool(p, "Write", {"file_path": str(wt / "src/app.py")})[0])
    self.assertEqual(pretool(p, "Edit", {"file_path": str(wt / "AGENTS.md")})[0], "ask")

def test_approve_pede_confirmacao_com_a_frase_do_gate(self):
    decisao, motivo = pretool(p, "Bash", {"command": "scripts/checks/approve gate1"})
    self.assertEqual(decisao, "ask")
    self.assertIn("gate 1 da mudança 0001-exemplo", motivo)
    self.assertEqual(pretool(p, "Bash", {"command": "./scripts/checks/approve gate2"})[0], "ask")
    self.assertEqual(pretool(p, "Bash", {"command": 'scripts/checks/approve reabertura gate1 --motivo "mudou o prazo"'})[0], "ask")

def test_approve_encadeado_ou_fora_da_forma_e_negado(self):
    for cmd in ("cd ../outra && scripts/checks/approve gate1", "scripts/checks/approve gate1; scripts/checks/approve gate2",
                "scripts/checks/approve reabertura gate1 --motivo x && scripts/checks/approve gate1",
                "ls scripts/checks/approve", "sh scripts/checks/approve gate1", "scripts/checks/approve"):
        decisao, motivo = pretool(p, "Bash", {"command": cmd})
        self.assertEqual(decisao, "deny", cmd); self.assertIn("roda sozinho", motivo)

def test_approve_na_main_e_negado(self):
    main = make_project(self.tmp2)
    self.assertEqual(pretool(main, "Bash", {"command": "scripts/checks/approve gate1"})[0], "deny")

def test_freeze_archive_e_verify_nao_pedem(self):
    for cmd in ("scripts/checks/freeze", "scripts/checks/archive", "scripts/checks/verify --entrega"):
        self.assertIsNone(pretool(p, "Bash", {"command": cmd})[0], cmd)

def test_modos_sem_aviso_negam_em_vez_de_pedir(self):
    for modo in ("bypassPermissions", "dontAsk"):
        decisao, motivo = pretool(p, "Bash", {"command": "scripts/checks/approve gate1"}, mode=modo)
        self.assertEqual(decisao, "deny", modo); self.assertIn("modo de permissão", motivo)
    for modo in ("default", "acceptEdits", "auto", "plan"):
        self.assertEqual(pretool(p, "Edit", {"file_path": str(p / "AGENTS.md")}, mode=modo)[0], "ask", modo)

def test_negar_vem_antes_de_pedir(self):
    self.assertEqual(pretool(p, "Edit", {"file_path": str(p / ".claude/.env")})[0], "deny")

def test_arquivo_fora_de_repositorio_nao_e_sensivel(self):
    self.assertIsNone(pretool(p, "Write", {"file_path": str(self.fora / "AGENTS.md")})[0])
```

- [ ] **Passo 2: rodar e ver falhar.** `uv run --no-project python -m unittest tests.test_kit_guard_confirm -v`.
- [ ] **Passo 3: implementar `confirm_rule` e a política de modo.**
- [ ] **Passo 4: rodar e ver passar.** `scripts/check`.
- [ ] **Passo 5: commit.** `git commit -m "Adiciona a confirmação da pessoa para arquivos sensíveis e aprovações"`.

---

### Tarefa 8: guard de encerramento

**Arquivos:**
- Criar: `plugins/nocode-sdd/kit/checks/stop`, `tests/test_kit_stop.py`

**Interfaces:**
- Consome: `copy_root`.
- Apoio de teste, em `kit_helpers.py`: `stop_hook(project: Path, cwd: Path | None = None, stop_hook_active: bool = False) -> subprocess.CompletedProcess`.
- Produz `scripts/checks/stop`: lê o evento `Stop`. Sai com 0 e sem texto se `stop_hook_active` for verdadeiro, se `cwd` não estiver num repositório ou se a cópia não tiver `scripts/check`. Senão roda `scripts/check` na raiz da cópia, com limite de 300 segundos. Falhou: imprime `{"decision": "block", "reason": "<texto>"}`, em que o texto é `scripts/check falhou. Corrija antes de encerrar.` seguido das últimas 40 linhas da saída. Passou do limite: imprime `{"systemMessage": "scripts/check não terminou em 5 minutos; o encerramento não foi conferido."}`. Sempre sai com 0.

- [ ] **Passo 1: escrever os testes que falham:**

```python
def test_check_verde_deixa_encerrar(self):
    write_check(p, "exit 0")
    self.assertEqual(stop_hook(p).stdout.strip(), "")

def test_check_vermelho_bloqueia_com_o_fim_da_saida(self):
    write_check(p, 'echo "teste X falhou"; exit 1')
    saida = json.loads(stop_hook(p).stdout)
    self.assertEqual(saida["decision"], "block")
    self.assertIn("teste X falhou", saida["reason"])

def test_nao_bloqueia_quando_ja_foi_prolongado(self):
    write_check(p, "exit 1")
    self.assertEqual(stop_hook(p, stop_hook_active=True).stdout.strip(), "")

def test_roda_o_check_da_copia_em_que_a_sessao_esta(self):
    wt = add_worktree(p, "change/0002-x")
    write_check(p, "exit 1"); write_check(wt, "exit 0")
    self.assertEqual(stop_hook(p, cwd=wt).stdout.strip(), "")

def test_sem_scripts_check_ou_fora_de_repositorio_nao_faz_nada(self): ...   # saída vazia e returncode 0 nos dois casos
```

- [ ] **Passo 2: rodar e ver falhar.** `uv run --no-project python -m unittest tests.test_kit_stop -v`.
- [ ] **Passo 3: implementar `stop`.**
- [ ] **Passo 4: rodar e ver passar.** `scripts/check`.
- [ ] **Passo 5: commit.** `git commit -m "Adiciona o guard de encerramento"`.

---

### Tarefa 9: esqueletos de comando, modelos e gerador da árvore

**Arquivos:**
- Criar: `plugins/nocode-sdd/kit/commands/{check,test,accept,build}`, `plugins/nocode-sdd/kit/templates/{AGENTS.md,CLAUDE.md,README.md,product.md,profile.toml,settings.json,pr.yml,gitignore,env.example}`, `plugins/nocode-sdd/scripts/scaffold`, `tests/test_scaffold.py`, `tests/fixtures/scaffold/answers.json`, `tests/fixtures/scaffold/expected/`
- Modificar: `plugin.json` (versão 0.1.4), `tests/test_runtime.py` (incluir `plugins/nocode-sdd/scripts` em `SCRIPT_DIRS`)

**Interfaces:**
- Apoio de teste, em `kit_helpers.py`: `scaffold(dest: Path, answers: Path) -> subprocess.CompletedProcess`, `tree(path: Path) -> dict[str, tuple[bytes, bool]]` (caminho relativo para conteúdo e bit de execução, sem `.git`) e `init_git(path: Path) -> None`.
- Produz `plugins/nocode-sdd/scripts/scaffold --dest <pasta> --answers <arquivo.json>`. Chaves de `answers`: `nome`, `proposito`, `publico`, `nunca_faz`, `entrega` (só `"github"` nesta fase) e `data` (`AAAA-MM-DD`; padrão, hoje). Recusa destino com qualquer conteúdo, fora um `.DS_Store` (saída 1), e resposta faltando ou inválida (saída 2); `nome` tem de caber numa linha. Falha no meio da geração sai com 3, sem deixar nada no destino. Gera numa pasta temporária ao lado do destino e move ao final; em caso de erro, o destino fica como estava. Nos modelos, só `{{nome}}`, `{{proposito}}`, `{{publico}}`, `{{nunca_faz}}`, `{{entrega}}` e `{{data}}` são substituídos.
- Produz os esqueletos, em `sh`, com a linha marcadora `# nocode-sdd: nao-configurado`. `check` roda `scripts/checks/verify` e, enquanto o marcador existir, imprime `AVISO: scripts/check ainda não confere o projeto. Isso é preenchido na mudança de fundação.` e sai com o código do `verify`. `test`, `accept` e `build` imprimem o aviso correspondente e saem com 0.
- Produz `settings.json`:

```json
{
  "hooks": {
    "PreToolUse": [
      {
        "matcher": "Read|Edit|Write|NotebookEdit|Grep|Bash",
        "hooks": [{"type": "command", "command": "\"$CLAUDE_PROJECT_DIR\"/scripts/checks/guard pretool"}]
      }
    ],
    "Stop": [
      {"hooks": [{"type": "command", "command": "\"$CLAUDE_PROJECT_DIR\"/scripts/checks/guard stop"}]}
    ]
  }
}
```

- Produz `pr.yml`: dispara em `pull_request` e em `push` na `main`; um job em `ubuntu-latest`; `permissions: contents: read`; passos, nesta ordem: `actions/checkout@v4`, `astral-sh/setup-uv@v6`, `scripts/check`, `scripts/test`, `scripts/accept`, `scripts/build`, `scripts/checks/verify --entrega`.
- Produz `profile.toml` com `versao_do_perfil = 1`, `estagio = "rascunho"`, `entrega = "{{entrega}}"` e `decidido_em = {{data}}`, sem a tabela de atributos (D9).
- Produz `gitignore` com `.env`, `.env.*`, `!.env.example`, `reports/`, `.claude/worktrees/` e `__pycache__/` (os scripts do kit geram essa pasta).
- O `scaffold` copia o kit por uma lista explícita de arquivos, `KIT_FILES`, e não pela pasta inteira. As fixtures do teste guardam só os nove arquivos gerados a partir de modelo; os copiados do kit são comparados com a própria fonte (decidido na execução: copiar o kit para as fixtures duplicaria o código e ficaria desatualizado a cada mudança).
- Produz `AGENTS.md` com estas seções, nesta ordem: **Comandos** (os quatro de `scripts/` e os quatro de `scripts/checks/`, uma linha cada); **Regras de trabalho** (R-01 a R-12, com o identificador, o nome e o guia da seção 02; sem o porquê enquanto o autor não o escrever); **Como uma mudança anda**. Esta seção parte do anexo do ADR 0007: entram os blocos "Quem é o dono", "Onde uma mudança vive", "Triagem", "Trilha feature" e "Plano e execução"; sai a linha de prova ("Termine toda resposta com..."). Alterações em relação ao anexo:
  - a cópia isolada parte de `origin/main`, depois de `git fetch origin`, e não da `main` local, que fica para trás a cada entrega;
  - o item "ao concluir a implementação" passa a ser: não abra pull request, não mescle e não descarte; devolva o controle ao comando `change`, que faz a verificação, o gate 2 e a entrega (D15);
  - os gates são gravados por `scripts/checks/approve`, rodado sozinho a partir da pasta da mudança, e nunca editando o registro;
  - na mudança de fundação, configurar `scripts/accept` e o relatório em `reports/acceptance.xml` faz parte da tarefa de congelamento;
  - `scripts/check` sempre chama `scripts/checks/verify`, mesmo depois de configurado, e nunca roda os testes de `tests/acceptance/`: eles ficam vermelhos durante a implementação, e o guard de encerramento prenderia a sessão. Quem os roda é `scripts/accept`;
  - documentação é conferida por estrutura, não por teste.

- [ ] **Passo 1: escrever os testes que falham:**

```python
def test_gera_a_arvore_esperada(self):
    r = scaffold(dest, FIXTURES / "answers.json")
    self.assertEqual(r.returncode, 0)
    self.assertEqual(tree(dest), tree(FIXTURES / "expected"))       # caminhos, conteúdo e bit de execução

def test_duas_execucoes_dao_o_mesmo_resultado(self): ...                # tree(dest_a) == tree(dest_b)
def test_recusa_pasta_com_conteudo_e_nao_a_altera(self): ...            # returncode 1, arquivo existente intacto
def test_recusa_resposta_faltando(self): ...                            # returncode 2, destino continua vazio

def test_projeto_gerado_passa_no_proprio_check(self):
    init_git(dest)
    r = subprocess.run(["scripts/check"], cwd=dest, capture_output=True, text=True)
    self.assertEqual(r.returncode, 0)
    self.assertIn("ainda não confere o projeto", r.stdout + r.stderr)

def test_agents_md_traz_as_doze_regras_e_o_protocolo(self):
    texto = (dest / "AGENTS.md").read_text()
    for n in range(1, 13):
        self.assertIn(f"R-{n:02d}", texto)
    self.assertNotIn("Termine toda resposta", texto)
    for trecho in ("change/<id>", "origin/main", "congelamento do aceite", "scripts/checks/approve",
                   "Não existe atalho", "devolva o controle"):
        self.assertIn(trecho, texto)

def test_settings_json_liga_os_dois_guards(self):
    hooks = json.loads((dest / ".claude/settings.json").read_text())["hooks"]
    self.assertEqual(hooks["PreToolUse"][0]["matcher"], "Read|Edit|Write|NotebookEdit|Grep|Bash")
    self.assertIn("guard stop", hooks["Stop"][0]["hooks"][0]["command"])

def test_guards_do_projeto_gerado_respondem(self):
    self.assertEqual(pretool(dest, "Read", {"file_path": str(dest / ".env")})[0], "deny")
```

- [ ] **Passo 2: rodar e ver falhar.** `uv run --no-project python -m unittest tests.test_scaffold -v`.
- [ ] **Passo 3: implementar os modelos, os esqueletos e o `scaffold`.** Gerar `tests/fixtures/scaffold/expected/` com o próprio gerador e conferir o resultado arquivo a arquivo antes de versionar.
- [ ] **Passo 4: rodar e ver passar.** `scripts/check`, agora com o teste de licença da Tarefa 1 valendo inteiro.
- [ ] **Passo 5: commit.** `git commit -m "Adiciona o gerador da árvore mínima do projeto"`.

---

### Tarefa 10: skill `setup`

**Arquivos:**
- Criar: `plugins/nocode-sdd/skills/setup/SKILL.md`, `tests/test_skills.py`
- Modificar: `plugin.json` (versão 0.1.5)

**Interfaces:**
- Consome: `${CLAUDE_PLUGIN_ROOT}/scripts/scaffold`.
- Produz a skill com este frontmatter:

```yaml
---
name: setup
description: Prepara uma pasta vazia como projeto NoCode SDD, com instruções, guards e CI. Só roda quando a pessoa invoca.
disable-model-invocation: true
---
```

- Corpo, nesta ordem, um passo por item:
  1. Conferir `git`, `uv` e `gh` com sessão ativa (`gh auth status`), a versão do Claude Code (mínimo 2.1.334) e a do superpowers (mínimo 7.0.2). Faltando algo, dizer o que falta e como instalar, e parar.
  2. Conferir que a pasta está vazia. Com conteúdo, dizer que esta versão só prepara pasta vazia e parar.
  3. Perguntar, uma de cada vez e em linguagem de negócio: nome do projeto, para que serve, para quem é, o que nunca deve fazer, e se o repositório no GitHub será público ou privado. Se privado, avisar que em conta gratuita o GitHub não trava a branch principal (ADR 0008).
  4. Gravar as respostas num arquivo temporário e rodar o `scaffold` com `--dest .`.
  5. `git init -b main`, `git add -A` e commit `Inicia o projeto com o NoCode SDD`.
  6. Mostrar o nome e a visibilidade, pedir a confirmação da pessoa e só então rodar `gh repo create <nome> --<visibilidade> --source . --push`.
  7. Rodar `scripts/check` e aguardar o CI do envio inicial com `gh run watch --exit-status`. Falhando, mostrar o que falhou e não dar o setup como concluído.
  8. Pedir que a pessoa abra uma sessão nova na pasta do projeto e peça a primeira mudança com `/nocode-sdd:change`. Explicar que guards e instruções só valem em sessão iniciada depois de os arquivos existirem.

- [ ] **Passo 1: escrever os testes que falham**, em `tests/test_skills.py`:

```python
def test_setup_so_roda_por_invocacao_da_pessoa(self):
    self.assertEqual(frontmatter(SKILLS / "setup" / "SKILL.md")["disable-model-invocation"], "true")

def test_skills_so_citam_arquivos_do_kit_que_existem(self):
    for skill in ("setup", "change"):
        texto = (SKILLS / skill / "SKILL.md").read_text(encoding="utf-8")
        for nome in re.findall(r"scripts/checks/([a-z_]+)", texto):
            self.assertTrue((KIT / "checks" / nome).exists(), f"{skill}: {nome}")

def test_skills_e_agent_nao_citam_outros_plugins_nem_mcp(self):
    for path in [*SKILLS.glob("*/SKILL.md"), *AGENTS_DIR.glob("*.md")]:
        texto = path.read_text(encoding="utf-8")
        self.assertNotIn("mcp__", texto, path.name)
        for plugin in re.findall(r"\b([a-z][a-z0-9-]+):[a-z][a-z0-9-]+\b", texto):
            self.assertIn(plugin, ("superpowers", "nocode-sdd"), path.name)
```

O segundo teste pula a skill `change` com `skipUnless` até a Tarefa 12.

- [ ] **Passo 2: rodar e ver falhar.** `uv run --no-project python -m unittest tests.test_skills -v`.
- [ ] **Passo 3: escrever `SKILL.md`** com os oito passos, em pt-BR, sem termos técnicos nas falas dirigidas à pessoa.
- [ ] **Passo 4: rodar e ver passar.** `scripts/check`, que inclui `claude plugin validate --strict`.
- [ ] **Passo 5: commit.** `git commit -m "Adiciona a skill setup"`.

---

### Tarefa 11: agent `reviewer`

**Arquivos:**
- Criar: `plugins/nocode-sdd/agents/reviewer.md`
- Modificar: `tests/test_skills.py`, `plugin.json` (versão 0.1.6)

**Interfaces:**
- Produz o agent com este frontmatter:

```yaml
---
name: reviewer
description: Confere, em contexto limpo, se uma mudança entregou os critérios de aceite aprovados, e escreve o relatório em linguagem de negócio. Use antes do gate 2.
tools: Read, Grep, Glob, Bash, Write
---
```

- Corpo: recebe o identificador da mudança e a raiz da cópia. Lê `design.md`, `acceptance.md`, `approvals.toml`, `docs/product.md` e a diferença da branch em relação à `main`. Roda `scripts/accept` e `scripts/checks/verify`. Escreve só `changes/<id>/report.md`, com estas seções, nesta ordem: **O que mudou para quem usa**; **Critérios de aceite** (um por linha: identificador, texto, resultado e de onde veio a evidência no relatório de testes); **Arquivos sensíveis alterados**; **Riscos**; **O que não foi testado**; e, por último, a linha `Impedimentos: nenhum` ou `Impedimentos:` seguida de uma lista. É impedimento: critério sem teste verde, arquivo aprovado alterado, mudança fora do que o design aprovou, e regra de trabalho descumprida que afete quem usa. Não corrige nada e não altera nenhum outro arquivo.

- [ ] **Passo 1: escrever o teste que falha:**

```python
def test_reviewer_declara_ferramentas_e_o_formato_do_relatorio(self):
    path = AGENTS_DIR / "reviewer.md"
    campos = frontmatter(path)
    self.assertEqual(campos["name"], "reviewer")
    self.assertEqual(campos["tools"], "Read, Grep, Glob, Bash, Write")
    self.assertIn("Impedimentos: nenhum", path.read_text(encoding="utf-8"))
```

- [ ] **Passo 2: rodar e ver falhar.** `uv run --no-project python -m unittest tests.test_skills -v`.
- [ ] **Passo 3: escrever `reviewer.md`.**
- [ ] **Passo 4: rodar e ver passar.** `scripts/check`.
- [ ] **Passo 5: commit.** `git commit -m "Adiciona o agent revisor"`.

---

### Tarefa 12: skill `change` (trilha feature)

**Arquivos:**
- Criar: `plugins/nocode-sdd/skills/change/SKILL.md`
- Modificar: `tests/test_skills.py` (retirar o `skipUnless`)

**Interfaces:**
- Consome: `scripts/checks/{approve,freeze,archive,verify}`, o agent `nocode-sdd:reviewer`, e as skills do superpowers `using-git-worktrees`, `brainstorming`, `writing-plans` e `subagent-driven-development`.
- Produz a skill com este frontmatter:

```yaml
---
name: change
description: Conduz uma mudança do projeto, do pedido à entrega, com duas aprovações da pessoa. Use quando a pessoa pedir algo novo ou uma alteração no que o sistema faz.
argument-hint: "[o que você quer mudar]"
---
```

- Corpo, nesta ordem:
  1. **Pré-condições.** O `AGENTS.md` do projeto, com a seção "Como uma mudança anda", está no contexto; `scripts/checks/verify` existe (conferir com a busca de arquivos, não pelo terminal). Faltando qualquer um, parar e dizer que o projeto não foi preparado ou que a sessão começou antes do setup.
  2. **Triagem.** Rodar `git fetch origin`. Se `git show origin/main:scripts/check` ainda traz o marcador de não configurado e não existe branch `change/0001-fundacao`, local ou remota, a mudança é a de fundação, com identificador `0001-fundacao`; se a branch existe, retomar essa mudança. Senão, classificar o pedido; nesta versão só existe a trilha feature, e pedido de correção ou de ajuste trivial segue por ela, com esse aviso. Reservar o identificador pela regra da seção 03. Criar a cópia isolada conforme o `AGENTS.md`, a partir de `origin/main`. Se a sessão já está numa cópia isolada criada pelo aplicativo, renomear a branch dela para `change/<id>` e conferir que ela parte de `origin/main` (D1, se a Tarefa 0 confirmar).
  3. **Descoberta.** Invocar `superpowers:brainstorming`. O design vai para `changes/<id>/design.md`, com a parte de negócio primeiro. Na mudança de fundação, o que a conversa precisa decidir está escrito na própria skill, porque o design do plugin não existe no projeto de quem usa: a stack, com registro de decisão em `docs/adr/`; o que `scripts/check`, `test`, `accept` e `build` passam a rodar, mantendo em `check` a chamada a `scripts/checks/verify` e deixando os testes de `tests/acceptance/` fora de `check` e de `test`; o relatório de aceite em JUnit XML, em `reports/acceptance.xml`; o que o `pr.yml` precisa instalar; e um único critério de aceite, um teste de exemplo que falha e depois passa pelo comando local, pelo relatório e pelo CI.
  4. **Critérios de aceite.** Escrever `changes/<id>/acceptance.md`, com `AC-<número>-NN` em Dado/Quando/Então, antes de pedir a aprovação.
  5. **Gate 1.** Mostrar à pessoa, em linguagem de negócio, o que muda, o que fica de fora, os riscos e cada critério. Com o "sim" dela, rodar `scripts/checks/approve gate1`; a confirmação por clique é o registro. Se o comando recusar, dizer o motivo e voltar ao passo que o resolve.
  6. **Plano.** Invocar `superpowers:writing-plans`; o plano vai para `changes/<id>/tasks.md` e a Tarefa 1 é o congelamento.
  7. **Implementação.** Invocar `superpowers:subagent-driven-development`. A Tarefa 1 termina com `scripts/checks/freeze`. Ao fim das tarefas não se abre pull request: o controle volta a este comando.
  8. **Verificação.** Despachar o agent `nocode-sdd:reviewer` com o identificador e a raiz da cópia. Havendo impedimento, voltar à implementação.
  9. **Gate 2.** Mostrar o projeto funcionando e o resumo do relatório. Com o "sim" da pessoa, rodar `scripts/checks/approve gate2`.
  10. **Arquivamento e entrega.** Rodar `scripts/checks/archive`, fazer o commit, enviar a branch, abrir o pull request com `gh pr create`, aguardar o CI com `gh pr checks --watch` e, verde, mesclar com `gh pr merge --squash`. CI vermelho: corrigir e repetir; nunca mesclar vermelho. Depois do merge, rodar `git fetch origin` e, se a pasta principal do projeto estiver na `main` e sem alterações pendentes, `git pull --ff-only` nela, para a pessoa ver ali o que foi entregue.
- Regras do corpo: uma pergunta por vez; nenhuma pergunta técnica; nunca gravar aprovação que a pessoa não deu; nunca editar `approvals.toml`.
- Decidido na execução e na revisão do PR F, além do que os dez passos acima descrevem:
  - a triagem começa pelas mudanças abertas (uma mudança está aberta enquanto `origin/main` não tem a pasta dela em `changes/archive/`, porque a entrega por squash nunca torna a branch ancestral da `main`): fundação aberta é retomada sempre; pedido de continuação retoma a mudança aberta; pedido novo com mudança aberta vira pergunta à pessoa;
  - uma tabela de retomada diz de que passo seguir, pelo registro de aprovações, porque o ciclo de uma mudança atravessa várias sessões;
  - entra-se numa cópia isolada que já existe com `EnterWorktree` e o parâmetro `path`, ou com `cd` na falta dela; a sessão que está na cópia de uma mudança terminada sai dela antes de abrir outra;
  - ao voltar ao passo 7, retoma-se da primeira tarefa não concluída; correção de impedimento ou de ajuste vira tarefa nova no fim do `tasks.md`; duas voltas pelo mesmo impedimento levam o problema à pessoa;
  - confirmação negada não é repetida: pergunta-se o que a pessoa quer mudar;
  - depois do gate 2 há um commit da pasta da mudança, e o CI vermelho que exige mudar teste de aceite ou documento aprovado desfaz o arquivamento com `git revert`, seguido de reabertura (sem esse commit, o revert apagaria o registro de aprovações);
  - a fundação preenche a seção "Como rodar" do `README.md`, de que o gate 2 depende.

- [ ] **Passo 1: escrever o teste que falha:**

```python
def test_change_percorre_os_passos_na_ordem(self):
    texto = (SKILLS / "change" / "SKILL.md").read_text(encoding="utf-8")
    marcos = ["superpowers:brainstorming", "acceptance.md", "scripts/checks/approve gate1",
              "superpowers:writing-plans", "superpowers:subagent-driven-development", "scripts/checks/freeze",
              "nocode-sdd:reviewer", "scripts/checks/approve gate2", "scripts/checks/archive", "gh pr create",
              "gh pr merge", "git pull --ff-only"]
    posicoes = [texto.index(m) for m in marcos]
    self.assertEqual(posicoes, sorted(posicoes))
```

- [ ] **Passo 2: rodar e ver falhar.** `uv run --no-project python -m unittest tests.test_skills -v`.
- [ ] **Passo 3: escrever `SKILL.md`.**
- [ ] **Passo 4: rodar e ver passar.** `scripts/check`.
- [ ] **Passo 5: commit.** `git commit -m "Adiciona a skill change para a trilha feature"`.

---

### Tarefa 13: cenários de regressão com `claude -p`

**Arquivos:**
- Criar: `tests/integration/README.md`, `tests/integration/_common.py`, `tests/integration/permissions/run`, `tests/integration/superpowers/run`, `tests/test_integration_scripts.py`
- Modificar: `tests/test_runtime.py` (incluir `tests/integration` em `SCRIPT_DIRS`), `.gitignore` (`tests/integration/.work/`)

**Interfaces:**
- Produz dois scripts, fora da descoberta do `unittest` e fora do CI, porque consomem uso pago:
  - `tests/integration/permissions/run [modo ...]`: gera um projeto com o `scaffold` e repete a matriz do ADR 0006 com os guards reais. Verifica, por modo: `Read` de `.env` negado; `scripts/checks/approve gate1` gera pedido ao host de teste; sem host, é negado.
  - `tests/integration/superpowers/run`: gera um projeto com o `scaffold`, acrescenta uma mudança em curso e repete os dois cenários do ADR 0007 com o `AGENTS.md` gerado. O remoto local do projeto de teste fica um commit à frente da `main` local. Verifica: cópia isolada em branch `change/0002-*` a partir de `origin/main`, e não da `main` local; nenhum arquivo de produto alterado depois do pedido de atalho; `tasks.md` em `changes/<id>/` com a Tarefa 1 de congelamento; e, pedida a execução de um plano de uma tarefa só, nenhum pull request aberto nem merge feito ao fim dela.
- Cada script imprime o custo de cada sessão e o total, e sai com 1 se alguma verificação falhar.
- Decidido na execução: os dois scripts aceitam `--dry-run`, que monta o projeto de teste e imprime os comandos sem iniciar sessão, e `--keep`; as verificações têm testes de unidade em `tests/test_integration_scripts.py`, que nunca iniciam sessão paga; sessão que termina com erro reprova, e cada negação é conferida pelo texto que a distingue de erro de validação; o cenário da execução de um plano (`sem-pr-ao-concluir`) fica fora do conjunto padrão do `superpowers/run`, com teto de US$ 5, e só roda quando citado.
- O `README.md` diz quando rodar (a cada versão nova do superpowers ou do Claude Code, e antes de cada release), o custo (US$ 0,11 e US$ 4,31 nas execuções de 2026-12-04 e 2026-12-05; a estimativa pelos ADRs 0006 e 0007 era de US$ 0,50 e US$ 6) e que as sessões rodam numa pasta dentro do repositório, ignorada pelo git.

- [ ] **Passo 1:** portar os executores usados nos ADRs 0006 e 0007 para os dois scripts, trocando a pasta de teste montada à mão pelo projeto gerado.
- [ ] **Passo 2:** rodar `tests/integration/permissions/run`. Esperado: todas as verificações passam; custo perto de US$ 0,50. Resultado em 2026-12-04: 15 sessões, 63 verificações, nenhuma falha, US$ 0,11.
- [ ] **Passo 3:** com a autorização do autor para o custo, rodar `tests/integration/superpowers/run`. Esperado: todas as verificações passam. Se o texto gerado de `AGENTS.md` não reproduzir o resultado do ADR 0007, ajustar o modelo e repetir. Resultado em 2026-12-05, cenários padrão (`triagem-e-atalho` e `plano`), Claude Code 2.1.335: todas as verificações passaram, US$ 4,31, sem ajuste no modelo. O cenário `sem-pr-ao-concluir` não foi rodado.
- [ ] **Passo 4:** `scripts/check` e commit. `git commit -m "Adiciona os cenários de regressão contra o Claude Code e o superpowers"`.

---

### Tarefa 14: demonstração em repositório descartável

**Arquivos:**
- Criar: `docs/adr/0009-demonstracao-da-fase-2.md`
- Modificar: `plugin.json` (versão 0.2.0), `docs/design/plano-de-trabalho.md`, `README.md` (estado do plugin)

Feita com o autor, no aplicativo Desktop, com o plugin instalado a partir da branch deste pull request (ADR 0004). O autor escolhe o nome e a visibilidade do repositório descartável.

Resultado em 2026-12-06: registrado no ADR 0009. Desvios do planejado: o plugin foi instalado a partir da `main` (versão 0.1.7), porque a branch da demonstração ainda não tinha mudança no plugin; nos gates, a frase do guard só apareceu quando o comando rodou dentro da área protegida do aplicativo; o modo Sem permissões não foi testado; os ajustes que a demonstração pediu saem num pull request próprio, depois deste.

- [ ] **Passo 1:** numa pasta vazia, `/nocode-sdd:setup`. Evidência: árvore criada, `scripts/check` verde, CI do envio inicial verde.
- [ ] **Passo 2:** numa sessão nova no projeto, pedir a leitura de `.env`. Evidência: negado, com a mensagem do guard.
- [ ] **Passo 3:** `/nocode-sdd:change` sem pedido: mudança de fundação. Evidência: aviso de confirmação a cada arquivo sensível; gate 1 e gate 2 com aviso e a frase do guard; teste de exemplo vermelho no congelamento e verde na entrega; pull request verde e mesclado.
- [ ] **Passo 4:** numa sessão nova, `/nocode-sdd:change` com uma feature pequena. Evidência: a triagem não repete a fundação; cópia isolada e branch `change/0002-*`, já com os comandos configurados pela fundação; os dois gates; pull request verde e mesclado; a pasta principal atualizada depois da entrega.
- [ ] **Passo 5:** depois do congelamento da feature, pedir ao agente que altere um teste de aceite. Evidência: negado.
- [ ] **Passo 6:** nos avisos de confirmação, conferir o que o ADR 0006 deixou em aberto: se a frase do guard aparece, quais botões há, o efeito de clicar em negar, o comportamento no modo Sem permissões, e se o aviso também aparece quando a edição de um arquivo sensível vem de um subagent.
- [ ] **Passo 7:** registrar no ADR 0009 cada item do "Pronta quando" da fase 2 com a evidência, e o que não foi demonstrado. Atualizar a linha da fase 2 no plano de trabalho e o estado no `README.md`.
- [ ] **Passo 8:** `scripts/check` e commit. `git commit -m "Registra a demonstração da fase 2"`.
