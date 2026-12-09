# 04. Árvore do projeto gerado e kit de verificação

## Árvore mínima

É o que todo projeto recebe no setup, em qualquer stack.

```
README.md                  # o que é, como rodar, onde está, como desligar
AGENTS.md                  # canônico: comandos, regras de trabalho, protocolo do ciclo
CLAUDE.md                  # só "@AGENTS.md"
docs/product.md            # o que o produto é, para quem, o que nunca faz
docs/profile.toml          # perfil do projeto
components.toml            # registro de componentes de terceiros
scripts/
  check  test  accept  build  status     # superfície de comandos do projeto
  checks/                                # kit: guards, sensores e comandos, com carimbo de versão
.githooks/                 # hooks do git, chamando o kit
.claude/settings.json      # bloqueio de leitura de segredos e ligação dos guards
.github/workflows/pr.yml   # CI (só quando há GitHub)
.gitignore  .env.example
```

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
| `scripts/status` | Situação do projeto e das mudanças | Comando `status` |

### Quem preenche os comandos

O gerador do setup cria os quatro primeiros como esqueleto, com um marcador de "não configurado". Quem os preenche é o agente, na **mudança de fundação**: a primeira mudança do projeto, que define a stack, escreve os comandos, configura o relatório de testes e ajusta o que o CI instala (seção 05).

Motivo: a v1 é agnóstica de stack e não traz modelos por tipo de projeto. A alternativa, modelos prontos para uma ou duas stacks, daria resultado previsível onde houvesse modelo, mas anteciparia os padrões por tipo de projeto, que estão no backlog.

Esses quatro scripts são arquivos sensíveis: esvaziar o `accept` desligaria o aceite. Alterá-los pede a confirmação da pessoa.

### Comando não configurado

Enquanto o marcador estiver presente, o comando roda só os sensores do kit e avisa, de forma visível, que falta a verificação do projeto. Isso avisa no estágio rascunho e bloqueia a partir de piloto (regra K-09). Motivo: um `check` vazio que passa é um verde falso. Falhar desde o primeiro dia deixaria vermelho um projeto que ainda não tem código.

## O kit

O kit fica em `scripts/checks/`: os guards, os sensores, os comandos do ciclo e um arquivo `KIT.toml` com a versão do kit e o hash de cada arquivo.

| Comando do kit | Faz |
|---|---|
| `approve` | Grava o registro de um gate ou de uma reabertura |
| `freeze` | Lê o relatório de aceite, confere critério a critério e grava o congelamento |
| `archive` | Move a pasta da mudança para o arquivo |
| `land` | Modo local: roda as verificações e faz a entrega na branch principal |

- **Origem.** O plugin guarda a versão oficial. O setup copia; o comando `update` renova.
- **Integridade.** A regra K-05 confere os hashes. Arquivo do kit alterado à mão é apontado, e o `update` pergunta antes de sobrescrever.
- **Atualização.** O `update` mostra o que muda entre a versão instalada e a nova, e aplica com a confirmação da pessoa.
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
| Ao abrir ou retomar a sessão | Avança a `main` da pasta principal até a versão entregue | Não bloqueia nem fala |
| Quando as instruções carregam | Registra quais arquivos de instrução entraram na sessão | (só registra) |

Onde o modo de permissão da sessão não mostra avisos, "pede a confirmação" vira "nega". Nos testes do ADR 0006 nenhum modo deixou o pedido passar em silêncio; no aplicativo, o aviso foi visto em Manual, Aceitar edições e Automático, e falta o modo Sem permissões.

Sobre a linha do início de sessão: a pasta principal é onde a pessoa vê o resultado entregue, e uma mescla feita fora do último passo da entrega a deixaria para trás. O guard só faz avanço direto, e só quando a pasta está na `main` e o repositório tem o remoto `origin`; nos demais casos, nada muda (ADR 0012).

Sobre a última linha: o evento é assíncrono e não devolve resposta, então não dá para depender dele no primeiro guard da sessão. A regra K-01 é conferida no encerramento e pelo comando `status`: se o `AGENTS.md` não estiver na lista, a sessão é avisada de que está rodando sem as instruções do projeto. O evento não dispara quando o `AGENTS.md` é lido sem `CLAUDE.md`, o que reforça a decisão pelo `CLAUDE.md` que importa.

### Cópias isoladas

Com várias mudanças em paralelo, um arquivo pode estar na pasta principal ou numa cópia isolada. Cada guard:

- descobre a raiz da cópia a que o arquivo pertence e aplica as regras em relação a ela;
- trata a pasta onde as cópias ficam como exceção à regra de que `.claude/` é sensível;
- identifica a mudança ativa pela branch daquela cópia.

### Git hooks

Os mesmos scripts são chamados pelos hooks do git, em `.githooks/`:

- antes do commit: segredos e texto oculto;
- na atualização de qualquer referência: nega alteração direta da branch principal fora da entrega. É o hook de transação de referências; os hooks de commit não disparam em todos os caminhos que alteram uma branch.

A configuração que liga os hooks (`core.hooksPath`) não é versionada pelo git: cada cópia do repositório precisa ligá-la. O setup liga na criação, e a regra K-10 confere e orienta em toda sessão.

Outras ferramentas que leem `.claude/settings.json` reaproveitam os guards; isso não foi validado e não é prometido na v1.

## Arquivos sensíveis

Alteração pede a confirmação da pessoa: `AGENTS.md`, `CLAUDE.md`, `.claude/` (exceto a pasta das cópias isoladas), `.githooks/`, `scripts/` (comandos e kit), `.github/`, `docs/product.md`, `docs/profile.toml` e `components.toml`.

Alteração negada fora das janelas definidas na seção 03: `tests/acceptance/`, e o `design.md`, o `acceptance.md` e o `approvals.toml` de cada mudança.

## Registro de componentes

`components.toml` lista tudo o que vem de terceiros e toca o projeto: plugins, servidores MCP, ferramentas de linha de comando e bibliotecas críticas. Campos: nome, tipo, versão, origem, licença, o que pode acessar, data da revisão, risco e motivo da adoção.

Nasce com três entradas: o superpowers, o `uv` e o próprio NoCode SDD.

## Pendências desta seção

Nenhuma.
