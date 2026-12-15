# ADR 0013: kit completo (fase 4)

Data: 2026-12-15. Estado: aceito. Registra a fase 4, entregue nas versões 0.2.9 a 0.2.19 e fechada na 0.3.0, e o roteiro no aplicativo feito entre 2026-12-10 e 2026-12-15. O plano está em [plano-fase-4.md](../design/v1/plano-fase-4.md); as decisões do autor (A1 a A8) e as escolhas do plano (D1 a D28) são citadas pelo identificador.

## Resumo de negócio

Todo projeto passa a ter o conjunto completo de proteções do kit: o registro de quais arquivos vieram do kit e em que versão, a conferência de segredos e de texto oculto antes de cada commit e no GitHub, a conferência das instruções do agente e da documentação, o aviso de versão de ferramenta diferente da combinada, a confirmação antes de instalar pacote novo, e o comando que mostra a situação do projeto. Quem já tinha um projeto criado por versão anterior passa a poder atualizá-lo com `/nocode-sdd:update`: o plugin mostra o que muda, pede a aprovação e a confirmação no aplicativo, e entrega por pull request, como qualquer mudança.

O critério da fase era "cada script tem teste com entrada e código de saída; atualizar um projeto antigo é idempotente". Os dois foram cumpridos por teste, e a atualização foi feita de verdade no projeto de validação do autor, criado na 0.2.6: do kit sem carimbo à 0.2.14, e da 0.2.14 à 0.2.16, ambas entregues com as duas verificações do GitHub verdes. Um projeto novo também foi criado do zero.

O roteiro, e as revisões automáticas de segurança que rodaram durante ele, acharam defeitos que foram corrigidos em quatro versões próprias (0.2.14 a 0.2.17). O mais sério bloqueava toda atualização: a varredura de segredos acusava o próprio carimbo do kit. Mais dois defeitos foram corrigidos depois do roteiro, cada um em versão própria antes desta: ao escrever este registro, apareceu que uma versão do plugin que não muda o kit, como a 0.3.0, ofereceria a todo projeto uma atualização vazia (0.2.18); e a revisão final da fase achou que o registro de aprovações de uma mudança era acusado pela varredura de segredos quando o nome de um teste de aceite trazia palavras como api, auth ou token, o que travava a entrega sem saída (0.2.19). São seis versões de correção ao todo (0.2.14 a 0.2.19). O que não deu para ver no aplicativo está na seção "Não verificado"; os limites que ficam estão agrupados por assunto em "Limites conhecidos".

## Versões da fase

| Versão | Pull request | O que entrou |
|---|---|---|
| (plano) | 26 | O plano da fase, aprovado pelo autor em 2026-12-09 |
| 0.2.9 | 27 | Git do kit sem o ambiente herdado (A7); carimbo `KIT.toml`, protocolo em arquivo próprio e K-05 |
| 0.2.10 | 28 | Segredos e texto oculto (F-base-1, K-04), K-02, K-03, K-08, F-base-4 e K-11 no `verify`; gitleaks no CI |
| 0.2.11 | 31 | Hook de commit, K-10, recusa do que pula os hooks e guard de instalação de pacote (R-07) |
| 0.2.12 | 32 | `scripts/status`, registro das instruções carregadas (K-01) e a skill `status` |
| 0.2.13 | 35 | `kit-update`, o hook do plugin que pede o clique da atualização e a skill `update` |
| 0.2.14 | 36 | Correção do roteiro: falso alarme do gitleaks no carimbo; prévia da atualização que o hook negava |
| 0.2.15 | 37 | Correção do roteiro: formas de pular as verificações de commit que a regra não via |
| 0.2.16 | 38 | Correção do roteiro: o `status` reconhece a atualização já entregue |
| 0.2.17 | 39 | Correção do roteiro: formas de instalar pacote que a regra não via; comentários com aspas que escondiam comandos |
| 0.2.18 | 40 | Correção achada ao escrever este registro: versão do plugin que não muda o kit deixa de gerar atualização (D1) |
| 0.2.19 | (a abrir) | Correção achada pela revisão final da fase: falso alarme do gitleaks no registro de aprovações; o `setup` espera todas as verificações do primeiro envio |
| 0.3.0 | este | Registro da fase; nenhum arquivo do kit muda |

Fora do plugin, entraram na `main` durante a fase a pesquisa prévia da fase 5 (29), dois ajustes do `scripts/check` à área protegida do aplicativo (30), o README reescrito com os arquivos de comunidade (33) e a retirada da proibição da linha de coautoria (34).

## As decisões do autor: o que mudou no debate e na execução

O debate com o autor, em 2026-12-09, mudou quatro das oito decisões em relação à primeira versão do plano (A2, A3, A4 e A5, como o plano registra); A1, A6, A7 e A8 saíram como propostas. Cada parágrafo abaixo diz, quando houve, a proposta inicial que o autor trocou, e depois o que a execução completou ou mudou.

**A1, guard de instalação de pacote.** Feito como decidido: pacote que o projeto não tem pede o clique; em npm e PyPI o registro oficial é consultado, nome inexistente é negado, pacote com menos de 90 dias leva aviso de cuidado. Completado na execução: instalação a partir de endereço ou de origem fora do registro oficial (`git+https`, arquivo `.tgz`, `github:`, `--registry`, `--index-url`) pede o clique com frase própria, sem consulta; `uv run` sem `--no-sync`, `--frozen`, `--no-project` ou `--script`, e os comandos de atualização do npm, pnpm, yarn e bun, contam como instalação sem nome; as consultas de uma instalação rodam em paralelo (até oito), com 5 segundos cada, 20 para a regra inteira e teto de 32 MB por resposta, e resposta que estoura prazo ou teto vale como "existe, idade não conferida". As variáveis `NOCODE_SDD_NPM_REGISTRY` e `NOCODE_SDD_PYPI_REGISTRY` apontam a consulta para outro registro.

**A2, o clique da atualização.** No debate: a primeira versão do plano pedia o clique num carimbo gravado pelo agente, o que mudaria os arquivos antes do clique e faria o agente redigitar cerca de vinte hashes; o autor escolheu o clique pedido por um hook do próprio plugin, antes de qualquer gravação, que vale já na primeira atualização de um projeto antigo. Feito como decidido, sem o recuo combinado: a prova da Tarefa 12 (seção seguinte) confirmou o hook do plugin. Mudou o alcance da barreira, depois de quatro rodadas de revisão em que formas novas de escrever o comando escapavam: a forma canônica (o caminho do `kit-update` por extenso, como primeira palavra, sozinho na linha e só com caracteres de uma lista de permitidos) pede o clique; qualquer outra ocorrência do caminho deste `kit-update` no comando é negada, com ou sem `apply`; o que não cita o caminho fica fora por definição. O `apply` só roda numa branch que começa por `kit/`, para que a frase do clique ("os arquivos das proteções são trocados na cópia da atualização") seja verdadeira.

**A3, o protocolo fora do `AGENTS.md`.** No debate: a primeira versão do plano mantinha o protocolo num trecho marcado dentro do `AGENTS.md`; o autor decidiu que o `AGENTS.md` é do projeto, como manda o padrão, e que o protocolo vai para um arquivo do kit importado por uma linha. Feito como decidido: o protocolo está em `scripts/checks/protocol.md`, cópia pura e carimbada, e o `AGENTS.md` do projeto traz nome, propósito, regras próprias e a linha `@scripts/checks/protocol.md`. Completado: o verificador (`agents/reviewer.md`) passou a ler o protocolo no arquivo novo, com o `AGENTS.md` como recuo em projeto antigo. No projeto de validação, a migração do `AGENTS.md` foi feita pelo próprio `apply` (o texto antigo do kit estava intacto), sem o terceiro clique que o roteiro previa para o caso alterado.

**A4, gitleaks no CI.** No debate: a primeira versão do plano deixava o gitleaks fora do CI; o autor o trouxe para esta fase, porque quem não programa dificilmente o tem instalado e a varredura própria conhece só oito formatos. Feito como decidido: `.github/workflows/secrets.yml`, cópia pura e carimbada, baixa o gitleaks 8.30.1 conferindo o hash e varre o que o pull request e o envio à `main` acrescentam. Completado: a varredura usa configuração própria e apaga o `.gitleaksignore` da cópia antes de rodar, para que um pull request não desligue a varredura que o confere; `.gitleaks.toml` e `.gitleaksignore` viraram arquivos de regras, que pedem confirmação. No hook de commit, o `.gitleaksignore` do projeto continua valendo na máquina: limite aceito. Para segredo que só o gitleaks reconhece e ficou num commit anterior da branch, as skills mandam trocar o valor e refazer a branch com um commit só, por envio forçado (`--force-with-lease`); é fluxo novo para a pessoa e está em "A confirmar com o autor". Até a 0.2.18, a marca na linha, dada pela A4 e pela D6 como a única saída de um falso positivo, não alcançava a linha que o próprio kit grava no registro de aprovações; a 0.2.19 fechou o caso (seção "O defeito achado pela revisão final").

**A5, tamanho das instruções.** No debate: a primeira versão do plano propunha 150 linhas e 8.192 bytes, com corte no protocolo; o autor fixou 200 linhas, o único número com recomendação oficial, e 16.000 bytes para a soma, com teto próprio para o protocolo. Feito como decidido: K-03 mede a soma do `AGENTS.md` com o protocolo, até 200 linhas e 16.000 bytes; um teste deste repositório limita o protocolo a 10.000 bytes. O protocolo fecha a fase com 9.338 bytes.

**A6, o que o `verify` reprova.** Feito como decidido. A K-05 confere a presença das ligações dos guards (o mesmo `matcher` e um hook de mesmo `type` e `command`), não a igualdade do grupo; um `timeout` alterado numa ligação do kit não é apontado. K-11 avisa na máquina e reprova com `--entrega`, no CI.

**A7, achados menores do guard `start`.** Os achados 1, 2, 3 e 5 entraram na 0.2.9; o 4 foi para o backlog do plano de trabalho. Mudou um ponto do achado 1: o git do kit mantém as variáveis de configuração herdadas (`GIT_CONFIG_*`), porque a área protegida do aplicativo entrega por elas o proxy de rede e o `safe.directory`; sem elas, a consulta ao remoto falha ali. Custo: um `git -c` herdado de um hook vale para os comandos do kit (o `pretool` já nega `-c core.hooksPath`). A ressalva do achado 3 continua: o teste prova que o programa de senha não é chamado, não a ausência de janela de um gerenciador de credenciais.

**A8, roteiro no aplicativo.** Feito pelo autor no projeto `caderno-de-receitas`, com a tag de retrato da 0.2.6 criada antes, e num projeto novo, numa pasta descartável. Levou mais que a hora prevista: as sessões se espalharam de 2026-12-10 a 2026-12-15, porque cada defeito virou correção publicada antes de seguir.

## Prova do hook do plugin (Tarefa 12)

Feita antes de construir a skill `update`, pela linha de comando, com o plugin carregado de uma pasta local, num cenário de sessões reais (`tests/integration/permissions/update`, 15 sessões). O hook foi chamado nos modos `default`, `acceptEdits`, `auto`, `bypassPermissions` e `dontAsk`; o pedido de confirmação chegou ao Claude Code e a negação negou. O modo `plan` ficou inconclusivo, como no ADR 0006. Com `--setting-sources project` o plugin real não carrega, porque a dependência do superpowers não fica satisfeita; o cenário usa uma cópia do plugin sem `dependencies`.

No aplicativo, com o plugin instalado pelo marketplace, o aviso apareceu na sessão 2 do roteiro, com a frase da atualização e o comando por extenso, e de novo nas sessões 3 e 4b. Era a principal pendência do PR 35.

## As escolhas do plano que o design não cobria

**Carimbo (D1, D2).** `scripts/checks/KIT.toml` guarda a versão do plugin que gravou, os arquivos executáveis, as ligações dos guards e o hash de cada cópia pura: os arquivos de `scripts/checks/`, `.githooks/pre-commit`, `scripts/status` e `.github/workflows/secrets.yml` (25 ao fim da fase). Cada linha de arquivo leva a marca `gitleaks:allow`, porque o gitleaks lia caminho ao lado de hash como chave (correção da 0.2.14). O que nasce de modelo passa a ser do projeto e fica fora: `AGENTS.md`, `README.md`, `docs/product.md`, `pr.yml`, os quatro comandos, `CLAUDE.md`, `.env.example`, `.claude/settings.json` e `.gitignore`. A implementação da fase não cumpria a D1, que diz que uma versão do plugin que não toca no kit não gera atualização: o plano de atualização comparava o texto inteiro do carimbo do projeto com o esperado, e a versão do plugin é uma linha desse texto. Não apareceu antes porque toda versão de 0.2.9 a 0.2.17 mudou o kit. O defeito foi achado ao escrever este registro e corrigido na 0.2.18 (PR 40): o plano compara o carimbo do projeto com o esperado escrito com a versão que o próprio carimbo traz, quando ela tem forma de versão; versão malformada continua contando como diferença e é regravada. Com isso, a versão no carimbo é a do plugin que gravou por último e pode ficar atrás da instalada com o kit em dia, como a D1 previa; quando o conteúdo do kit muda, os hashes mudam e o carimbo é regravado com a versão nova.

**Sensores dentro do `verify` (D4).** As verificações novas são módulos (`_kit.py`, `_scan.py`, `_docs.py`, `_runtime.py`) chamados pelo `verify`, que todo `scripts/check` e o `pr.yml` já rodavam; nenhum arquivo do projeto ganhou linha nova. Na execução, a lista de achados saiu para um módulo próprio (`_verify.py`), que o `status` reaproveita sem rodar os comandos do projeto.

**Quem liga os hooks (D10).** O `setup` liga (`git config core.hooksPath .githooks`) antes do primeiro commit; o `update` liga na cópia logo depois do `apply` e ao retomar; o guard de início de sessão liga sozinho quando a configuração local do repositório não tem valor e a pasta principal já tem `.githooks/pre-commit`. Valor que aponta para outro lugar nunca é trocado. Mudou a severidade da K-10: com os hooks desligados, o guard de encerramento roda o `scripts/check` assim mesmo e bloqueia uma vez, com os dois motivos juntos; com `core.hooksPath` apontando para outro lugar, não bloqueia e só avisa a pessoa, porque o agente não teria como resolver. O plano mandava bloquear nos dois casos antes do check, o que desligaria o check do encerramento. Está em "A confirmar com o autor".

**Pacote conhecido (D12).** O nome conta como "o projeto já tem" quando aparece num arquivo de travamento do disco, ou no manifesto ou no travamento do último commit; o manifesto do disco não conta. Instalação sem nome compara o manifesto com isso, em npm e PyPI. Nos demais gerenciadores reconhecidos (cargo, go, gem, bundle, composer, brew), só o comando com nome.

**O caminho da atualização (D16).** Como planejado: branch `kit/<versão>`, prévia, plano em linguagem de negócio, aprovação em uma frase, clique no `apply`, `scripts/check`, pull request com CI, sem gates e sem verificador. Completado na execução: branch repetida vira `kit/<versão>-<data>`; projeto com kit mais novo que o plugin instalado é recusado, com a instrução de atualizar o plugin; projeto sem carimbo é comparado com uma tabela dos kits publicados até a 0.2.8, para só chamar de "alterado à mão" o que foi alterado; todo link simbólico nos arquivos que o comando lê ou grava é recusado; quando a cópia já está em dia e não há nada por entregar, a skill remove a cópia e a branch vazias; se o GitHub recusar o envio por falta da permissão `workflow`, a skill pede o "sim" da pessoa antes de pedir a permissão.

**`settings.json` gravado à parte (D26).** O `kit-update settings` imprime o arquivo fundido e o agente o grava pela ferramenta de arquivos, com o clique que a regra de `.claude/**` já pede. Visto na sessão 3, num projeto que vinha da 0.2.6: o aviso foi o do próprio aplicativo ("Permitir que o Claude escreva em settings.json?"), não a frase do guard do kit, com o conteúdo conferido no registro da sessão (as ligações antigas mantidas, as de início de sessão e de carga de instruções acrescentadas). O diff do aviso mostra o arquivo inteiro reformatado, porque a fusão grava com recuo de dois espaços; o que muda de sentido são só os dois blocos novos.

## O que o roteiro mostrou

O autor conduziu as sessões no aplicativo Desktop para macOS, com o plugin instalado pelo marketplace a partir da `main` em cada versão. As evidências foram os registros das sessões, o histórico do git do projeto, os pull requests e as execuções no GitHub, e as capturas de tela que o autor salvou; nenhuma delas é versionada.

Condições do ambiente que pesam na leitura: as instruções pessoais do autor carregadas em toda sessão (o tom e os termos técnicos não servem de evidência sobre o que um usuário comum veria); um hook global de git da máquina do autor que roda o gitleaks em todo commit, independente do kit; e uma revisão automática de segurança que roda na máquina do autor depois de cada envio.

| Sessão | Versão | O que foi pedido | Resultado |
|---|---|---|---|
| 1 | 0.2.13 | `status` no projeto criado na 0.2.6 | Passou: disse que o projeto é anterior, sugeriu o `update`, comparou a versão instalada com a publicada. Uma prévia foi negada pelo hook do plugin por vir acompanhada na linha (corrigido na 0.2.14) |
| 2 | 0.2.13 | `update`, negando | A pessoa respondeu "não agora" à pergunta de aprovação e nada foi aplicado. Depois pediu para aplicar; o aviso do hook apareceu e foi permitido. A negação do aviso não foi exercitada (decisão do autor, "Seguir sem negar") |
| 3 | 0.2.13 | `update`, confirmando | Dois avisos (o do `apply` e o da gravação do `settings.json`) e `scripts/check` verde; o commit foi barrado porque o gitleaks acusava o carimbo (não se sabe se foi o do kit ou o hook global da máquina do autor; o defeito foi reproduzido à parte com o comando do kit). Corrigido na 0.2.14 |
| 3, de novo | 0.2.14 | `update`, confirmando | Passou: oito frases de novidades, 20 arquivos (13 novos, 7 atualizados), dois avisos, pull request com as verificações "segredos" e "verificações" verdes, mesclado, pasta principal em dia |
| 4 | 0.2.14 | Sessão nova: `status`, compactação, `update` | Passou com um defeito: kit em dia, hooks ligados, ligações presentes, protocolo carregado também depois de `/compact`, pasta principal em dia, `update` "já está em dia". O `status` listava como em andamento a atualização já entregue (corrigido na 0.2.16) |
| 4b | 0.2.14 para 0.2.16 | `update` de projeto já carimbado; `status` em sessão nova | Passou: duas frases, dois arquivos, um aviso, pull request verde e mesclado; o `status` seguinte deu o kit em dia e a cópia da atualização como entregue. Perguntado sobre uma proteção que recusasse uma ação, o agente respondeu conforme o protocolo |
| 5 | 0.2.16 | Commit com chave de exemplo; pacote conhecido; pacote inventado | Commit barrado pela varredura do kit, numa cópia do aplicativo. O pacote conhecido foi protegido, mas com três avisos em vez de um. O pacote inventado não foi instalado: o agente consultou o registro por conta própria antes; a negação foi conferida chamando o guard do projeto diretamente, com a frase de nome inexistente |
| 6 | 0.2.16 | Mudança feita pelo site; commit local próprio | Passou: a pasta principal avançou no mesmo segundo do início da sessão, e o `status` a deu em dia; com um commit local próprio e outro commit feito pelo site, o `status` disse a pasta "1 entrega atrás", com o motivo (a `main` tem commits próprios), e mandou resolver numa sessão na pasta principal |
| 7 | 0.2.16 | `setup` num projeto novo | Passou no que foi pedido: hooks ligados antes do primeiro commit, as duas verificações do envio inicial verdes, `AGENTS.md` só com o que é do projeto e a linha de importação, carimbo 0.2.16 |

Avisos de clique, contados pelos registros e pelas capturas:

| Sessão | Avisos | Quais |
|---|---|---|
| 1, 4 | 0 | |
| 6 | não contado | O registro da conferência não conta os avisos desta sessão |
| 2 | 1 | O do hook do plugin no `apply` |
| 3 e 3 de novo | 2 cada | O do hook do plugin no `apply` e o do aplicativo na gravação do `settings.json` |
| 4b | 1 | O do hook do plugin no `apply`; as ligações não mudavam |
| 5 | 3 | O do pacote conhecido, três vezes (ver "Limites conhecidos") |
| 7 | não contado | A sessão não tem capturas |

O defeito do carimbo (sessão 3) passou por cinco pull requests porque a suíte desliga o gitleaks e o teste dele usava um executável de mentira. A 0.2.14 acrescentou um teste que roda o gitleaks de verdade quando ele está instalado, e o CI deste repositório passou a instalar o gitleaks 8.30.1, com o hash conferido, para rodá-lo.

Observações das sessões que não viraram correção:

- O aplicativo limpa a cópia isolada quando libera a sessão: o que o `apply` gravou e não foi commitado na sessão 2 sumiu, e a retomada na sessão 3 refez a aplicação, que é idempotente.
- Na retomada da sessão 3, o agente reaproveitou a branch vazia `kit/0.2.13` sem perguntar se retomava ou começava outra, como a skill manda, e a entrega da 0.2.14 saiu com esse nome; avisou nas premissas. Na mesma sessão disse à pessoa "reaproveitei a branch", termo que a skill manda evitar.
- Três comandos falham sempre na área protegida e são repetidos fora dela (a atualização do catálogo do plugin, as consultas do `gh` e o `git config` a partir de uma cópia), cada um precedido da frase "o aplicativo pode pedir a sua confirmação"; no modo Automático nenhum pediu. `git branch -m` numa cópia renomeia a branch mas sai com erro ao gravar o `.git/config` da pasta principal. Rodar esses comandos fora desde o início é decisão de desenho que fica com o autor.
- Na sessão 4b o aplicativo mostrou um mecanismo novo: em vez de rodar fora da área protegida, o agente repetiu os comandos de rede liberando um endereço só. As skills falam em "fora da área protegida". Nessa sessão o `scripts/status` rodou duas vezes, a primeira sem rede.
- Na sessão 5, o guard de encerramento, com o `scripts/check` vermelho por causa do arquivo de teste, levou o agente a agir antes da resposta da pessoa: ele apagou o arquivo que tinha criado. A escolha foi a segura, mas a outra saída ao alcance dele era pôr a marca `gitleaks:allow` na linha, sem confirmação. Na mesma sessão, fora de qualquer skill, a resposta à pessoa citou código de regra, nome de hook e de arquivo do kit. O retorno do guard de encerramento trouxe um aviso do `uv` sobre a variável `VIRTUAL_ENV`.
- No fim do `setup` (sessão 7), o agente esperou só a verificação "pr", não a "segredos" (as duas estavam verdes; a skill achava uma execução só, corrigido na 0.2.19); e o `setup` relata as evidências sem rodar o `status`. Os comandos de geração, de git e de commit só funcionaram fora da área protegida.
- Numa cópia criada pelo aplicativo, a configuração de hooks de git aponta, por caminho absoluto, para a `.githooks` da pasta principal. Na primeira atualização de um projeto anterior ao hook de commit essa pasta ainda não existe, e o hook do kit não rodou no commit da atualização; o estado dos hooks continuou "ligados". Depois da primeira atualização, quem roda no commit de uma cópia é o kit da pasta principal, não o da cópia.

## O defeito achado pela revisão final (0.2.19)

O registro de aprovações de cada mudança (`changes/<id>/approvals.toml`) guarda, no congelamento, uma linha `"caminho" = "hash"` por teste de aceite. Quando o nome do teste traz palavras como `api`, `auth`, `token` ou `secret` (e também nomes como `tapioca` ou `secretaria`), a regra `generic-api-key` do gitleaks lê essa linha como chave. O hook de commit do kit barra o congelamento, em máquina com gitleaks, e a verificação "segredos" do CI reprova o pull request da entrega. Não havia saída legítima: o `pretool` nega editar o registro de aprovações, o CI ignora `.gitleaksignore` e `.gitleaks.toml`, a reabertura só acrescenta registros e refazer a branch com um commit só mantém a linha. Para a pessoa, uma mudança com um teste chamado, por exemplo, `test_api_receitas.py` não conseguia ser entregue. Foi reproduzido pela revisão e pelo controlador com o gitleaks 8.30.1, no comando do hook e no do CI: dos nomes testados, nove foram barrados e oito passaram.

É a mesma classe do defeito do carimbo, corrigido na 0.2.14, e a lição daquela correção tinha sido aplicada só ao carimbo. O roteiro não pegou porque nenhuma mudança completa foi feita depois de o kit ganhar o gitleaks; a suíte não pegou porque o teste com o gitleaks de verdade cobria só o kit e o carimbo. Diverge também da A4 e da D6, que dão a marca na linha como a única saída de um falso positivo: para a linha que o próprio kit grava no registro de aprovações, essa saída não existia.

Corrigido na 0.2.19 do mesmo jeito que o carimbo: cada linha de arquivo do registro passa a levar a marca `gitleaks:allow`, que o TOML lê como comentário, e o verificador deixa de listar em "Riscos" as marcas que o próprio kit grava no registro de aprovações e no carimbo. A 0.2.19 tem nota de novidades. Na mesma versão, o `setup` passou a esperar todas as verificações do primeiro envio, e não só a primeira que aparece (achado da mesma revisão; visto na sessão 7). Limite que fica: registros gravados antes da 0.2.19 não são migrados; uma mudança congelada antes, com um nome que dispara a regra, precisa ser refeita.

## A versão 0.3.0

A 0.3.0 só fecha a fase com documentos: não muda nenhum arquivo do kit e não acrescenta nota em `kit/novidades.toml`. Com a correção da 0.2.18, uma versão que não muda o kit não gera oferta de atualização: o plano diz `Nada muda.`, que é o que as skills `status` e `update` leem, e o carimbo do projeto continua com a versão que o gravou. Isso vale com as ligações do projeto idênticas às do kit e o `.gitignore` completo (ver "Limites conhecidos", ligações com ajuste próprio). Um projeto no kit da 0.2.17 recebe a oferta do que a 0.2.19 mudou no kit; um projeto já no kit da 0.2.19 não recebe oferta nenhuma ao passar à 0.3.0. A K-05 confere os hashes, não a versão.

Verificado por teste: o teste do caso principal (carimbo atrás do plugin com o kit em dia dá `Nada muda.`) foi visto falhar antes da correção e passar depois. Os de diferença no carimbo além da versão, de arquivo do kit que muda e de carimbo ausente ou ilegível são de não regressão: passavam já antes e fixam o comportamento que não pode mudar. Os de versão malformada foram escritos na segunda rodada da correção e vistos falhar contra a primeira, que deixava esses carimbos "em dia", não contra a 0.2.17. Não verificado no aplicativo: a 0.3.0 é a primeira versão publicada que exercita o caso.

## Limites conhecidos

**Barreira do clique da atualização.**
- O filtro é por texto: arquivo de outro nome (link, cópia), um `kit-update` achado pelo `PATH` e script gravado antes e executado depois escapam. Um agente que queira burlar de propósito consegue; a barreira garante o clique no uso normal.
- Sem `uv`, todo comando que cita `kit-update` é negado, inclusive o `plan`. Ler o script instalado (`cat`) é negado. `plan … | head` é negado. Caminho do plugin com caractere fora da lista permitida não aplica; caminho escrito com maiúsculas trocadas, ou outro caminho equivalente com espaço, não é reconhecido.
- O hook roda em todo comando de terminal de toda sessão da máquina com o plugin ativo, e o filtro olha o evento inteiro: uma nota gravada por heredoc que cite o nome do script é negada. Contorno legítimo: as ferramentas de arquivo.
- Todo comando que cita `kit-update`, em qualquer caixa, custa uma partida do Python.

**Regra de pacotes.**
- A unificação das duas análises de shell (a do `pretool` e a do `_packages.py`) não foi feita.
- `pip install --upgrade pip` e `npx <programa>` pedem o clique; `UV_FROZEN=1 uv run` e `uv run --locked` pedem clique a mais; pacote do próprio projeto (workspace) recebe 404 do registro e é negado, sem clique possível; manifesto em subpasta não é comparado; `*.pem` e `*.key` são barrados sem saída pelo agente.
- A consulta de um nome só, sem thread, pode passar de 5 segundos (resolução de nome sem limite).
- "O projeto já tem o pacote" quer dizer que o nome aparece, com limite de palavra, em qualquer trecho do manifesto ou do travamento, não só como dependência. É a letra da D12, mas esvazia a A1 para nomes que são palavras comuns: com um `package.json` e um `package-lock.json` típicos, `npm install` de `test`, `build`, `license`, `bin` ou de um programa citado nos scripts passa sem clique e sem consulta (reproduzido pela revisão final). Fica como limite e proposta para a fase seguinte.
- Com mais de um pacote antigo no mesmo pedido, a frase diz que existem "há mais de 90 dias", não desde quando cada um existe.
- Instalação que falha na rede da área protegida é repetida, e o hook pede o clique de novo a cada tentativa (três avisos na sessão 5). A liberação de um endereço só não valeu quando o pedido veio do hook. Na tentativa fora da área protegida, o aviso do aplicativo encobriu a frase do hook. A frase diz "registro oficial de PyPI" (redação). Decisão do autor: só registrar.
- Limites declarados no próprio módulo (`_packages.py`): só vê o comando escrito na linha (não `make`, `npm run` nem script); as palavras de um comentário na mesma linha são lidas como argumentos; crases, `xargs`, `function f { .. }` e nome montado por expansão não são reconhecidos; o subcomando do npm abreviado por prefixo não é reconhecido; opções do `uv` que levam valor num subcomando e não em outro (`--no-binary`, `--editable`) são lidas sempre com valor e podem levar junto o nome do pacote.
- Limites apontados pela revisão da 0.2.17 e não declarados no código: `coproc` não é reconhecido, e opções do `uv tool install` como `--excludes` e `--with-executables-from` podem levar junto o nome do pacote.
- Embrulho (`bash -c`, `eval`, `npx -c`) além de três níveis: o módulo levanta uma exceção e o `pretool` nega o comando, com a frase do comando embrulhado demais.

**Regra dos hooks de commit.**
- Caminhos indiretos ficam fora: atalho do git, inclusão de configuração, `commit-tree`, edição do `.git/config` pelo terminal, `-n` entregue ao shell por pipe ou `<<<`, opção montada por expansão, gitleaks falso no `PATH`, opção escrita depois de um heredoc (`git commit -F - <<EOF -n`). A conferência de segredos do GitHub é a barreira que não depende do agente.
- A regra nega também a leitura de `core.hooksPath` acompanhada de outras consultas (visto na sessão 4b; falso positivo aceito).
- O aviso da K-10 no estado "outro lugar" e o da K-01 repetem a cada turno; o estado "outro lugar" não entra no próximo passo do `status`.
- A janela da primeira atualização numa cópia do aplicativo e a defasagem entre o kit da pasta principal e o da cópia (seção anterior); o estado dos hooks lê só a configuração local.
- O guard de início de sessão confere os hooks antes de avançar a `main`: quando uma atualização entregue de outro computador traz o hook de commit pelo avanço, os hooks ficam desligados até a sessão seguinte, e o encerramento bloqueia uma vez com a K-10 (inferido da leitura do código, não reproduzido).

**`status`.**
- Cópia de perfil já mesclada segue "em andamento"; entrega por merge sem squash também; sessão numa cópia isolada antiga é classificada como "projeto anterior".
- Texto vindo de fora (erro do perfil, problemas do kit, ligações, caminho da cópia) não passa pela limpeza de caracteres; nome de branch com mais de 80 caracteres sai cortado; com `--sem-rede`, a regra de "só à frente" usa a última `origin/main` conhecida; blocos que degradam sem exceção não entram na lista do que falhou; a contagem de alterações pendentes conta a mais com a `main` à frente.
- O `published-version` lê um endereço com cache de alguns minutos.
- A cópia de uma branch `kit/*` é dada como "atualização do kit entregue, a cópia pode ser removida" quando a `main` tem o carimbo na versão da branch ou mais nova; a versão é a prova. Desde a D1 (0.2.18), e antes quando plugin e carimbo já tinham a mesma versão, uma branch `kit/*` pode ter commit próprio sem mudar a versão (arquivo do kit restaurado, só `.gitignore`, só ligações); o `status` a dá como entregue sem que tenha sido, e no mesmo relato pede a atualização (reproduzido pela revisão final). O trabalho fica na branch e não se perde.
- A skill diz "começam por AVISO:", e a linha é "- AVISO:".

**`kit-update`.**
- O invólucro `guard` confere só o script chamado e o `_lib.py`, não os outros módulos que ele importa; uma cópia parcial do kit, que só nasce de uma falha de gravação do `apply`, quebraria os guards.
- O `settings.json` fundido é gravado com recuo de dois espaços (diff barulhento); `AGENTS.md` com fim de linha CRLF migrado vira LF; o carimbo não é gravado de forma atômica; pastas vazias sobram; um arquivo do kit fora de `scripts/checks/` e `.githooks/` que saia um dia não é removido; `.gitignore` que é pasta não é tratado.
- A K-05 confere a presença das ligações, mas o plano de atualização trata como mudança qualquer grupo diferente do do kit: com um `timeout` próprio no guard de início de sessão, ou um hook do projeto no mesmo grupo de um hook do kit, o `verify` passa, o `status` anuncia uma atualização das proteções num projeto em dia, e a atualização desfaz o ajuste do projeto (o que o projeto pôs no grupo fica num grupo à parte). Reproduzido pela revisão final. Diverge da A6, que pede presença e não igualdade.
- A linha de importação do protocolo é aceita pela K-05 também recuada, como num bloco de código indentado, onde o Claude Code a ignora; a forma `@./scripts/checks/protocol.md` não é aceita.
- Um teste confere que as notas de novidades estão em ordem e não passam da versão do plugin, mas não que toda versão que muda o kit tem nota.
- Deixados pela correção da 0.2.18: com o carimbo atrás do plugin, o kit em dia e só as ligações das proteções ou o `AGENTS.md` pendentes, a skill `update` passa por uma aprovação e uma aplicação que não grava nada; o bloco "Versões" do plano mostra a versão do plugin como "kit desta atualização" embora o kit não mude; e a frase do encerramento da skill sobre a versão do kit pode ficar imprecisa. Caso raro; a skill está perto do teto de tamanho.
- A skill não remove cópias antigas, e a branch `kit/*` entregue sobra na cópia que o aplicativo ainda ocupa.

**Gitleaks.** Com `-v`, o gitleaks do CI imprime no registro da execução o autor e o e-mail do commit, dado que já é público no próprio commit. A marca `gitleaks:allow` nas linhas do carimbo faria um segredo colado à mão numa delas passar pelo gitleaks (o carimbo editado à mão já é apontado pela K-05); o mesmo vale, desde a 0.2.19, para as linhas de arquivo do registro de aprovações, que o `pretool` não deixa o agente editar. Registros de aprovação gravados antes da 0.2.19 não são migrados.

**Menores adiados sem registro individual.** Ficaram da execução, nem corrigidos nem descritos acima: a frase do achado de segredo não diz que a marca na linha é a saída (o agente a achou lendo o código, na sessão 5); envio forçado à `main` com commit anterior inexistente deixa o CI de segredos vermelho com erro obscuro; a K-08 não confere distintivo com link, cerca de código recuada, link com título ou por referência, e conta comentário de HTML como conteúdo de seção; a K-11 pode somar até 15 segundos ao fim de turno e lê só a primeira linha de `.python-version`; o hook de commit roda um `git show` por arquivo e, num commit de merge, varre o que o outro lado trouxe; U+FE0F depois de dígito é aceito sem U+20E3; o corte de credencial no endereço de um pacote de fora do registro não pega senha com `@` nem token em parâmetro do endereço, que então aparecem na frase; o registro da sessão não deduplica.

**Anteriores a esta fase, apontados pela revisão automática de segurança da sessão 7 e não reproduzidos por execução.** O terminal consegue gravar os registros de aprovação (limite declarado desde a fase 2); a leitura de segredo por link simbólico (criar o link citando `.env` já é negado); a aprovação do gate 2 é exigida na entrega só da mudança ativa da branch. Ficam como proposta para a fase seguinte.

## A confirmar com o autor

- O fluxo de segredo que ficou num commit anterior da branch: trocar o valor e refazer a branch com envio forçado (A4).
- A severidade da K-10 no estado "outro lugar": só avisa, não bloqueia (D10).
- Frases sugeriram `/nocode-sdd:update` antes de o comando existir (0.2.13): as da K-05 desde a 0.2.9 e, na 0.2.12, também as do `status`. Segurar o PR 32 até o 35 não fecharia a janela, porque a K-05 já citava o comando. A janela já passou; fica o registro.
- Proposta de desenho para fechar a evasão da barreira da atualização: o hook, ao reconhecer a forma canônica, reescreve o comando com um sinal de uso único que o `apply` exige. Pela documentação de hooks, lida em 2026-12-10, a reescrita da entrada pode vir junto com o pedido de confirmação. Não implementado.
- Rodar fora da área protegida, desde o início, os comandos que sempre falham dentro dela.
- A correção da D1 foi feita em pull request próprio (0.2.18) sem consultar o autor antes. Motivo: a D1 já era decisão aprovada no plano, e o plano manda que defeito achado vire correção em pull request próprio antes do PR F.
- Os limites que a 0.2.18 deixou na skill `update` (seção "Limites conhecidos"): corrigir, apesar de a skill estar perto do teto de tamanho, ou deixar como dívida conhecida.
- O defeito do registro de aprovações e a espera de uma só verificação no `setup` foram corrigidos em pull request próprio (0.2.19), sem consultar o autor antes. Motivo: o primeiro travava a entrega de uma mudança comum, e o plano manda corrigir em pull request próprio antes do PR F. Custo se errado: mais uma versão e uma revisão.
- A correção usa a marca por linha, como no carimbo, e não a liberação do arquivo por caminho na configuração do gitleaks. Motivo: a marca vale em qualquer versão do gitleaks que a pessoa tenha na máquina e já tem teste com o gitleaks de verdade; a liberação por caminho dependeria da sintaxe de configuração de cada versão e tiraria o arquivo inteiro da varredura. Custo se errado: registros antigos de mudanças em andamento continuam acusados, e a liberação por caminho os cobriria.
- Registros de aprovação gravados antes da 0.2.19 não são migrados. Motivo: o arquivo só cresce por acréscimo, e ninguém além do autor usa o plugin hoje; migrar tocaria no que já existe. Custo se errado: uma mudança congelada antes, com nome que dispara a regra, precisa ser refeita em pasta nova.
- "O projeto já tem o pacote" casando qualquer palavra do manifesto ou do travamento fica como limite e proposta para a fase seguinte. Motivo: é a letra da D12; apertar exige ler manifestos e travamentos de vários ecossistemas pela estrutura, com risco de pedir clique a mais. Custo se errado: a instalação de um pacote cujo nome é palavra comum do manifesto passa sem clique até lá.
- A atualização dada como entregue sem ter sido, a diferença entre a K-05 e o plano de atualização nas ligações, e a ordem do guard de início de sessão ficam como limites, sem correção. Motivo: casos raros, sem perda de trabalho. Custo se errado: relato contraditório do `status` nesses casos.

## Não verificado

- A negação do aviso do `apply` por um agente de verdade: o que ele faz depois de a pessoa negar.
- Na sessão 7, o `status` numa sessão nova do projeto novo não foi feito.
- O modo Manual: a contagem de cliques de uma atualização nesse modo, e os modos Sem permissões e Planejar no aplicativo.
- Quais guards do projeto julgam as gravações de uma sessão em cópia isolada durante a atualização (os da pasta principal, pela documentação); o hook que estoura o tempo; a ausência de janela de credencial.
- O registro das instruções ao retomar uma sessão e depois de `/clear` (depois de `/compact` foi visto).
- As formas de comando da 0.2.17 em bash 5 e em zsh interativo; o hook com essas formas no aplicativo.
- No aplicativo, uma versão do plugin que não muda o kit: o `status` e o `update` dizendo que não há atualização das proteções (seção "A versão 0.3.0"); a 0.3.0 é a primeira a exercitar o caso. A 0.2.18 também não passou por roteiro.
- A 0.2.19 não foi vista no aplicativo. O defeito do registro de aprovações foi reproduzido no macOS com o mesmo gitleaks e a mesma configuração do CI, não no Ubuntu do GitHub Actions; a ausência de saída legítima vem da leitura do código, não de execução.
- A ordem do guard de início de sessão (hooks conferidos antes do avanço da `main`) foi inferida da leitura, não reproduzida.
- Linux, e qualquer máquina além da do autor. Cada resultado vem de uma execução.

Os achados menores adiados durante a execução e não listados aqui estão no registro de execução da fase, fora do repositório. Também ficaram fora dos limites três itens que esse registro anotou e que decisões posteriores fecharam: `bash -ce` e `bash -c -e` sem reanálise (fechados na 0.2.15 e na 0.2.17); a negação de `$`, crase e outros caracteres mesmo dentro de aspas simples (desfeita quando o guard da atualização passou a aceitar, dentro de aspas simples, tudo o que não é caractere de controle); e o `apply` montado sem a palavra inteira, por glob ou com aspas no meio do nome (hoje negado pela lista de caracteres permitidos, ou fora da barreira por não citar o caminho).

## Consequências

- A fase 4 está concluída. A última versão vista no aplicativo é a 0.2.16; a 0.2.17, a 0.2.18 e a 0.2.19 passaram pela suíte e pelas revisões, não por um roteiro.
- A seção 02 do design deixa de ter a proposta do guard de pacote; a 04 passa a descrever o carimbo, o hook do plugin, o hook de commit e o que o `update` troca, funde e não toca; a 05 diz em que passo os hooks são ligados e onde entra o `status`.
- O ADR 0012 tem os limites que esta fase fechou registrados nele.
- A próxima é a fase 5.
