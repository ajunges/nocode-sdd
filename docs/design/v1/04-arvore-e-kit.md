# 04. Árvore do projeto gerado e kit de verificação

## Árvore mínima

É o que todo projeto recebe no setup, em qualquer stack.

```
README.md                  # o que é, como rodar, onde está, como desligar
AGENTS.md                  # do projeto: nome, propósito, regras próprias e a linha que importa o protocolo
CLAUDE.md                  # só "@AGENTS.md"
docs/product.md            # o que o produto é, para quem, o que nunca faz
docs/profile.toml          # perfil do projeto
components.toml            # registro de componentes de terceiros
scripts/
  check  test  accept  build  status     # superfície de comandos do projeto
  checks/                                # kit: guards, sensores e comandos
    protocol.md                          # protocolo do kit: comandos, regras de trabalho, ciclo
    KIT.toml                             # carimbo de versão
.githooks/pre-commit       # hook de commit, chamando o kit
.claude/settings.json      # bloqueio de leitura de segredos e ligação dos guards
.github/workflows/pr.yml   # CI (só quando há GitHub)
.github/workflows/secrets.yml  # varredura de segredos com o gitleaks (só quando há GitHub)
.gitignore  .env.example   # o .gitignore cobre segredos, reports/, as cópias isoladas e .superpowers/ (rascunhos do superpowers)
```

O `AGENTS.md` é do projeto. O protocolo do kit fica em `scripts/checks/protocol.md`, cópia do plugin conferida pelo carimbo, e chega ao agente pela linha `@scripts/checks/protocol.md` do `AGENTS.md`, que a regra K-05 confere (ADR 0013).

As pastas `changes/`, `tests/acceptance/` e `docs/adr/` não são criadas vazias: cada uma aparece com o seu primeiro arquivo.

Não há arquivo de versão do Python na raiz. Cada script do kit declara a versão que exige (ADR 0003), e um arquivo na raiz colidiria com projetos em Python que usem outra versão.

### Contexto do produto

`docs/product.md` guarda o que o produto é: propósito, para quem, o que é sucesso, o que o produto nunca faz e restrições de negócio (orçamento, prazo, tom). Tem no máximo uma página e não repete regras, rigor nem stack. É escrito no setup, a partir das respostas da pessoa, e é arquivo sensível.

É lido sob demanda: na descoberta de cada mudança e pelo revisor, ao conferir escopo. Não é carregado em toda sessão, porque visão geral em prosa sempre presente piora o desempenho do agente.

A pesquisa de origem previa um `docs/constitution.md` com identidade, stack, princípios e rigor juntos. Três dessas quatro partes já têm lugar próprio (`AGENTS.md`, `docs/profile.toml` e os registros de decisão), e repeti-las criaria duas versões da mesma informação. A parte que faltava era a identidade do produto, que agora tem este documento. O nome "constitution" foi evitado porque, em outras ferramentas, ele designa regras.

## Como a árvore cresce

| Gatilho | O que aparece |
|---|---|
| Primeira mudança | `changes/<id>/` |
| Primeiro critério de aceite | `tests/acceptance/` |
| Primeira decisão ou exceção | `docs/adr/` |
| Primeiro termo de negócio com nome no código | `docs/glossary.md` |
| Primeira mudança arquivada | `changes/archive/` e, a partir da fase 6, `specs/` |
| F-dados ligado | `docs/runbooks/restore.md` |
| F-oper ligado, estágio lançado | `docs/runbooks/incident.md` |
| F-dist ligado | `CHANGELOG.md` |
| F-long ligado | `ARCHITECTURE.md` |
| Mais de uma pessoa no projeto | `.github/CODEOWNERS` |
| Adaptador validado para outra ferramenta | arquivos do adaptador |

Na v1 nenhum adaptador vem pronto, porque nenhum foi validado numa ferramenta real. O `AGENTS.md` já é lido nativamente por Codex, Cursor e Copilot.

## Superfície de comandos

Um script por comando, em `scripts/`. É o que os guards, os git hooks, o CI e qualquer agente chamam, sem conhecer a stack.

| Comando | Faz | Quem chama |
|---|---|---|
| `scripts/check` | Verificações rápidas: estilo, tipos, testes unitários, e os sensores do kit | Guard de encerramento, entrega, CI |
| `scripts/test` | Todos os testes, exceto os de aceite | Entrega, CI |
| `scripts/accept` | Testes de aceite; emite o relatório em JUnit XML num caminho fixo | Congelamento, entrega, CI |
| `scripts/build` | Constrói o projeto | Entrega, CI |
| `scripts/status` | Situação do projeto e das mudanças: pasta principal, proteções da cópia, mudanças em andamento, verificações que não rodam os comandos do projeto, adiamentos e próximo passo. Só lê; a única escrita é a consulta ao remoto, com limite de tempo. É arquivo do kit, conferido pelo carimbo | Comando `status` |

### Quem preenche os comandos

O gerador do setup cria os quatro primeiros como esqueleto, com um marcador de "não configurado". Quem os preenche é o agente, na **mudança de fundação**: a primeira mudança do projeto, que define a stack, escreve os comandos, configura o relatório de testes e ajusta o que o CI instala (seção 05).

Motivo: a v1 é agnóstica de stack e não traz modelos por tipo de projeto. A alternativa, modelos prontos para uma ou duas stacks, daria resultado previsível onde houvesse modelo, mas anteciparia os padrões por tipo de projeto, que estão no backlog.

Esses quatro scripts são arquivos sensíveis: esvaziar o `accept` desligaria o aceite. Alterá-los pede a confirmação da pessoa.

### Comando não configurado

Enquanto o marcador estiver presente, o comando roda só os sensores do kit e avisa, de forma visível, que falta a verificação do projeto. Isso avisa no estágio rascunho e bloqueia a partir de piloto (regra K-09). Motivo: um `check` vazio que passa é um verde falso. Falhar desde o primeiro dia deixaria vermelho um projeto que ainda não tem código.

## O kit

O kit fica em `scripts/checks/`: os guards, os sensores, os comandos do ciclo, o catálogo do perfil (`questions.toml` e `rules.toml`, lidos pelo módulo `_profile.py`), o protocolo e o carimbo `KIT.toml`. Também são do kit `.githooks/pre-commit`, `scripts/status` e `.github/workflows/secrets.yml`.

| Comando do kit | Faz |
|---|---|
| `approve` | Grava o registro de um gate ou de uma reabertura |
| `freeze` | Lê o relatório de aceite, confere critério a critério e grava o congelamento |
| `archive` | Move a pasta da mudança para o arquivo |
| `profile` | Só lê e imprime: as perguntas do perfil, o perfil, as regras que valem, a diferença de uma mudança e o arquivo resultante. O agente grava `docs/profile.toml` com o que ele imprime |
| `land` | Modo local: roda as verificações e faz a entrega na branch principal |

- **Origem.** O plugin guarda a versão oficial. O setup copia; o comando `update` renova.
- **Carimbo.** `KIT.toml` guarda a versão do plugin que o gravou por último, o hash de cada cópia pura do kit (os arquivos de `scripts/checks/`, `.githooks/pre-commit`, `scripts/status` e `.github/workflows/secrets.yml`), quais deles são executáveis e as ligações dos guards que o `.claude/settings.json` precisa ter. O que nasce de modelo e passa a ser do projeto (`AGENTS.md`, `CLAUDE.md`, `README.md`, `docs/product.md`, os quatro comandos, `pr.yml`, `settings.json`, `.gitignore`, `.env.example`) fica fora do carimbo. Uma versão do plugin que não muda o kit (arquivos, executáveis ou ligações) não gera atualização: a versão no carimbo pode ficar atrás da instalada com o kit em dia (ADR 0013).
- **Integridade.** A regra K-05 confere os hashes, a permissão de execução, as ligações e a linha que importa o protocolo. Arquivo do kit alterado à mão é apontado, e o `update` o lista antes da aprovação como arquivo que será substituído.
- **Atualização.** O comando `update` mostra o que muda entre a versão do projeto e a nova (uma frase de negócio por versão, depois os arquivos) e aplica com a aprovação e o clique da pessoa, numa cópia isolada, entregue por pull request. Quem calcula e grava é o script `kit-update` do plugin (`plan`, `apply`, `settings`, `agents`).
  - Troca: as cópias puras e o carimbo; apaga as que saíram do kit, só dentro de `scripts/checks/` e `.githooks/`.
  - Funde: o `.gitignore`, acrescentando as linhas que faltam; e o `.claude/settings.json`, acrescentando as ligações do kit sem tirar o que é do projeto. O script nunca grava este último: imprime o arquivo fundido, e o agente o grava pela ferramenta de arquivos, com um clique próprio. Projeto antigo com o protocolo dentro do `AGENTS.md` recebe uma migração única: se o texto do kit está intacto, o script o troca pela linha de importação; se o projeto o alterou, o agente faz o ajuste, com um clique.
  - Não toca: os arquivos de modelo, que são do projeto, e arquivos estranhos nas pastas do kit, que a K-05 aponta.
  - Recusa, sem gravar nada: projeto com kit mais novo que o plugin instalado, arquivo lido ou gravado que é link simbólico, e o `apply` fora de uma branch que começa por `kit/`.
- **Licença.** Cada arquivo começa com a identificação da licença MIT e o aviso de copyright.
- **Execução.** Todo guard é chamado por um invólucro mínimo em shell, que procura o `uv` nos locais usuais e aplica a política de falha (seção 02). O invólucro é necessário mesmo havendo uma opção nativa de "falha bloqueia", porque essa opção não procura o `uv` e não vale para o guard de encerramento.

## Ligação dos guards

`.claude/settings.json` do projeto liga cada evento a um script do kit:

| Evento | Guard | Resposta |
|---|---|---|
| Antes de ler arquivo | Arquivos de segredos | Nega |
| Antes de editar ou criar arquivo | Aceite congelado, `approvals.toml` | Nega |
| Antes de editar ou criar arquivo | Demais arquivos sensíveis | Pede a confirmação da pessoa |
| Antes de rodar comando | Leitura de segredos pelo terminal; opções que pulam os git hooks | Nega |
| Antes de rodar comando | Comandos do kit que gravam aprovação; instalação de pacote não registrado | Pede a confirmação da pessoa |
| Ao encerrar | Roda `scripts/check` | Bloqueia se falhar |
| Ao abrir ou retomar a sessão | Liga os git hooks da pasta principal, se estiverem desligados, e avança a `main` dela até a versão entregue | Não bloqueia nem fala |
| Quando as instruções carregam | `guard loaded`: registra quais arquivos de instrução entraram na sessão | (só registra) |

Onde o modo de permissão da sessão não mostra avisos, "pede a confirmação" vira "nega". Nos testes do ADR 0006 nenhum modo deixou o pedido passar em silêncio; no aplicativo, o aviso foi visto em Manual, Aceitar edições e Automático, e falta o modo Sem permissões.

Sobre a linha do início de sessão: a pasta principal é onde a pessoa vê o resultado entregue, e uma mescla feita fora do último passo da entrega a deixaria para trás. O guard só faz avanço direto, e só quando a pasta está na `main` e o repositório tem o remoto `origin`; nos demais casos, nada muda (ADR 0012).

Sobre a última linha: o evento é assíncrono e não devolve resposta, então não dá para depender dele no primeiro guard da sessão. O guard anota cada arquivo num registro por sessão, dentro da pasta do git e fora dos arquivos versionados, apagado depois de 30 dias. A regra K-01 é conferida no encerramento e pelo comando `status`: se o protocolo (`scripts/checks/protocol.md`) não estiver no registro, a sessão é avisada, sem bloqueio, de que está rodando sem o protocolo do projeto; sem registro da sessão, o encerramento não diz nada e o `status` diz que não sabe. O evento não dispara quando o `AGENTS.md` é lido sem `CLAUDE.md`, o que reforça a decisão pelo `CLAUDE.md` que importa.

### O hook do plugin

O clique que aprova uma atualização do kit não vem do projeto, e sim de um hook do próprio plugin (`hooks/hooks.json`), ligado a todo comando de terminal de toda sessão com o plugin ativo. Um filtro em `sh` sai calado quando o comando não cita `kit-update`; quando cita, o script `update-guard` do plugin decide pelo caminho exato do `kit-update` instalado: a forma canônica do `apply` pede a confirmação da pessoa, com a frase da atualização; qualquer outra ocorrência desse caminho no comando é negada; o que não cita o caminho fica fora. Como a regra chega com o plugin, ela vale já na primeira atualização de um projeto antigo, cujo kit não a conhece (ADR 0013).

### Cópias isoladas

Com várias mudanças em paralelo, um arquivo pode estar na pasta principal ou numa cópia isolada. Cada guard:

- descobre a raiz da cópia a que o arquivo pertence e aplica as regras em relação a ela;
- trata a pasta onde as cópias ficam como exceção à regra de que `.claude/` é sensível;
- identifica a mudança ativa pela branch daquela cópia.

### Git hooks

Os mesmos scripts são chamados pelos hooks do git, em `.githooks/`:

- antes do commit: `.githooks/pre-commit` chama `scripts/checks/guard precommit`, que lê do índice o que vai ser gravado e confere segredos e texto oculto pela varredura do kit, somando o gitleaks quando ele está instalado na máquina. Achado barra o commit; sem o `uv`, o commit também é barrado. O `pretool` nega o comando que pula ou desliga os hooks: `--no-verify`, `git commit -n` e qualquer menção a `core.hooksPath` fora de `git config core.hooksPath .githooks` e de `git config --get core.hooksPath`;
- na atualização de qualquer referência (fase 5): nega alteração direta da branch principal fora da entrega. É o hook de transação de referências; os hooks de commit não disparam em todos os caminhos que alteram uma branch.

A configuração que liga os hooks (`core.hooksPath`) não é versionada pelo git: cada cópia do repositório precisa ligá-la. O setup liga na criação, antes do primeiro commit; o `update` liga na cópia da atualização; e o guard de início de sessão liga sozinho quando a configuração local não tem valor. Valor que aponta para outro lugar nunca é trocado. A regra K-10 confere no encerramento e no `status`.

Outras ferramentas que leem `.claude/settings.json` reaproveitam os guards; isso não foi validado e não é prometido na v1.

## Arquivos sensíveis

Alteração pede a confirmação da pessoa: `AGENTS.md`, `CLAUDE.md`, `.claude/` (exceto a pasta das cópias isoladas), `.githooks/`, `scripts/` (comandos e kit), `.github/`, `docs/product.md`, `docs/profile.toml` e `components.toml`.

Alteração negada fora das janelas definidas na seção 03: `tests/acceptance/`, e o `design.md`, o `acceptance.md` e o `approvals.toml` de cada mudança.

## Registro de componentes

`components.toml` lista tudo o que vem de terceiros e toca o projeto: plugins, servidores MCP, ferramentas de linha de comando e bibliotecas críticas. Campos: nome, tipo, versão, origem, licença, o que pode acessar, data da revisão, risco e motivo da adoção.

Nasce com três entradas: o superpowers, o `uv` e o próprio NoCode SDD.

## Pendências desta seção

Nenhuma.
