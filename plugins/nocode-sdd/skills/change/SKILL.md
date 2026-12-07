---
name: change
description: Conduz uma mudança do projeto, do pedido à entrega, com duas aprovações da pessoa. Use quando a pessoa pedir algo novo ou uma alteração no que o sistema faz.
argument-hint: "[o que você quer mudar]"
---

# Conduzir uma mudança

Este comando leva uma mudança do pedido à entrega: conversa, comportamento esperado aprovado pela pessoa (gate 1), construção, verificação, demonstração aprovada pela pessoa (gate 2) e entrega no GitHub. O `AGENTS.md` do projeto já fixa as respostas de sempre (onde a mudança vive, triagem, os dois gates, plano e execução); aqui você só conduz os passos, sem repetir essas regras.

Regras que valem do início ao fim:

- A pessoa não programa. Fale em linguagem de negócio, faça uma pergunta de cada vez e nunca faça pergunta técnica: o que é técnico é decisão sua, explicada em uma frase. Termo de ferramenta (commit, branch, merge, pull request, nome de comando ou de biblioteca) não vai para a pessoa sozinho: diga o que aquilo faz por ela.
- Nunca grave uma aprovação que a pessoa não deu e nunca edite `approvals.toml`.
- Para mudar algo já aprovado, o caminho é a reabertura: `scripts/checks/approve reabertura <gate1|congelamento|gate2> --motivo "<o motivo, em uma frase>"`, que a pessoa confirma com um clique. Ela anula o estágio citado e os seguintes. O motivo não leva os caracteres `; | & < > $`, crase nem quebra de linha: com eles o comando é recusado.
- Antes de qualquer passo em que o aplicativo vai pedir a confirmação da pessoa, diga qual será o pedido, por quê, e o que acontece se ela negar: nada é gravado e você fica aguardando a próxima mensagem dela.
- Se a pessoa negar a confirmação, nada foi gravado, e o aplicativo encerra a sua vez de falar: você só volta a agir na próxima mensagem dela. Quando ela escrever, não repita o comando; pergunte o que ela quer mudar e volte ao passo que trata disso.
- Quando uma proteção recusar uma ação, diga à pessoa, sem jargão, o que foi recusado e o que resolve. Nunca procure outro jeito de fazer a ação recusada. A exceção é a recusa do `approve` pela forma ou pelo lugar: rode de novo o mesmo comando, sozinho, da raiz da cópia da mudança, exatamente como está escrito aqui (na reabertura, com o motivo sem os caracteres proibidos). Se a mensagem disser que o modo de permissão não mostra o aviso, peça que ela troque para Manual, Aceitar edições ou Automático e repita.
- A área protegida em que o aplicativo roda os comandos não é uma proteção do projeto. Os comandos de `scripts/checks/` rodam dentro dela: mande-os sempre para dentro dela primeiro, porque só assim o pedido de confirmação mostra à pessoa a frase do projeto. Quando ela bloquear um comando, seja uma leitura ou escrita (a mensagem diz que a operação não é permitida, sem as frases dos guards), seja o acesso à rede (a mensagem costuma dizer que o endereço não pôde ser alcançado), avise a pessoa, em uma frase, de que o aplicativo pode pedir a confirmação dela, e rode o mesmo comando de novo fora da área protegida. Costuma acontecer com o `gh`, com o `git fetch`, com o `git push` e com os comandos do projeto (`scripts/check`, `scripts/test`, `scripts/accept`, `scripts/build`), conforme a tecnologia escolhida.
- Se um passo falhar, pare e diga o que falhou. Não avance sobre ele.

## 1. Conferir as pré-condições

Confirme que o `AGENTS.md` do projeto está no seu contexto, com a seção "Como uma mudança anda", e que `scripts/checks/verify` existe (use a busca de arquivos, não o terminal).

Se faltar qualquer um: diga que o projeto não foi preparado com `/nocode-sdd:setup`, ou que esta sessão começou antes da preparação e a pessoa deve abrir uma sessão nova na pasta do projeto. Pare.

## 2. Triagem

**Mudanças abertas.** Antes de reservar qualquer coisa, rode `git fetch origin` e veja as branches `change/*`, locais e remotas (`git branch -a --list "*change/*"`), e as cópias isoladas (`git worktree list`). Uma mudança `change/<id>` está aberta enquanto `git ls-tree --name-only origin/main changes/archive/` não lista uma pasta terminada em `-<id>`.

- Fundação aberta (`change/0001-fundacao`): retome-a, sem perguntar. Nada mais anda antes dela; se o pedido é outro, diga em uma frase que ele vem logo depois.
- Pedido de continuação ("continua", "onde paramos"): retome a mudança aberta da branch em que a sessão está; senão, a única aberta. Com mais de uma, pergunte qual, pelo nome curto, em linguagem de negócio.
- Pedido novo com mudança aberta: várias podem andar ao mesmo tempo. Diga em uma frase que a mudança <nome curto> está em andamento e pergunte se a pessoa quer continuar aquela ou começar esta.
- Nenhuma mudança aberta, ou a pessoa quer começar a nova: siga em "Mudança nova".

Para retomar: se a branch não tem cópia isolada (não aparece em `git worktree list`), crie a cópia para a branch existente, sem criar branch nova, com `git worktree add <pasta> change/<id>`, na pasta onde `superpowers:using-git-worktrees` cria as cópias. Entre na cópia com a ferramenta `EnterWorktree`, passando a pasta no parâmetro `path`; se a ferramenta não estiver disponível ou recusar, use `cd <pasta>`. Daqui em diante, trabalhe e rode todos os comandos dentro dessa cópia.

**Retomada.** Leia o `approvals.toml` da pasta da mudança, aberta (`changes/<id>/`) ou arquivada (`changes/archive/<data>-<id>/`). Os registros estão na ordem em que foram feitos; um estágio (gate 1, congelamento, gate 2, nesta ordem) é válido quando tem um registro que não é seguido por uma `reabertura` cujo `anula` cita esse estágio ou um anterior. Em dúvida, rode `scripts/checks/verify`, que diz se algum arquivo aprovado mudou depois da aprovação. Siga do passo que a tabela indica:

| Situação | Passo |
|---|---|
| Sem gate 1 válido | 3; ou 5, se `design.md` e `acceptance.md` já existem e falta só a aprovação |
| Gate 1, sem congelamento | 7, se `tasks.md` existe e o último commit dele (`git log -1 --format=%cI -- changes/<id>/tasks.md`) é posterior ao `em` do registro de gate 1 válido; senão 6, refazendo o plano |
| Congelamento, sem `report.md` | 7 |
| `report.md`, sem gate 2 | 8 se o relatório lista impedimentos; senão 9 |
| Gate 2 | 10 |
| Pasta em `changes/archive/`, pull request não mesclado | 10, do ponto em que parou (veja `git status`, `git log` e `gh pr list --head change/<id> --state all --json number,state`) |
| Pasta em `changes/archive/`, pull request mesclado (`state` é `MERGED`) | A mudança terminou: siga em "Mudança nova" (cópia nova a partir de `origin/main`) |

Uma reabertura anula o estágio que cita e os posteriores: volte ao passo 3 (gate 1), ao 7 (congelamento) ou ao 9 (gate 2).

**Mudança nova.**

- Fundação: se `git grep -q "nocode-sdd: nao-configurado" origin/main -- scripts/check` acha a marca e não existe branch `change/0001-fundacao`, local ou remota (`git branch -a --list "*change/0001-fundacao"`), a mudança é a fundação, com identificador `0001-fundacao`, seja qual for o pedido. Diga à pessoa, em duas frases, que a primeira mudança de todo projeto prepara a base técnica e que o pedido dela vem logo depois.
- Qualquer outra: nesta versão só existe a trilha feature. Pedido de correção ou de ajuste pequeno segue por ela também; diga isso em uma frase.

Se a sessão está na cópia de outra mudança, terminada ou ainda aberta, saia dela e volte à pasta principal do projeto (a primeira linha de `git worktree list`) com `ExitWorktree`, mantendo a cópia, ou com `cd`, sem remover a cópia. Reserve o identificador pela regra do `AGENTS.md` do projeto. Se a sessão já está numa cópia isolada criada pelo aplicativo (a branch começa com `claude/`): renomeie com `git branch -m change/<id>`. Depois confira que ela parte de `origin/main`: se estiver atrás, `git merge --ff-only origin/main`; se tiver commits próprios, pare e pergunte à pessoa, em palavras simples, o que são.

Senão, crie a cópia isolada como o `AGENTS.md` manda (invoque `superpowers:using-git-worktrees`), a partir de `origin/main`, na branch `change/<id>`. Daqui em diante, trabalhe e rode todos os comandos dentro dessa cópia.

## 3. Descoberta

Antes da conversa, rode `scripts/checks/profile rules` e leve as regras para o design. Se `scripts/checks/profile` não existir (projeto preparado antes das regras do perfil), siga sem as regras. Se o pedido contradiz uma resposta do perfil, diga isso à pessoa, em linguagem de negócio, e sugira `/nocode-sdd:profile` antes de seguir; quando a mudança de perfil entrar na versão principal, traga-a para esta cópia com `git fetch origin` e `git merge --no-edit origin/main`, e rode `scripts/checks/profile rules` de novo antes de seguir.

Depois invoque `superpowers:brainstorming` com o pedido da pessoa (o argumento do comando, se houver).

O design vai para `changes/<id>/design.md`: primeiro a parte de negócio (o que muda para quem usa, o que fica de fora, os riscos), depois a parte técnica, marcada como decisão sua.

Na fundação, a conversa precisa fechar os pontos abaixo. Escolhas de tecnologia são suas: explique cada uma à pessoa em uma frase, sem perguntar.

- A tecnologia do projeto, com um registro de decisão em `docs/adr/`.
- O que `scripts/check`, `scripts/test`, `scripts/accept` e `scripts/build` passam a rodar. Em `scripts/check`, mantenha a chamada a `scripts/checks/verify`. Os testes de `tests/acceptance/` ficam fora de `scripts/check` e de `scripts/test`.
- O relatório dos testes de aceite, em JUnit XML, em `reports/acceptance.xml`.
- A seção "Como rodar" do `README.md`: o comando ou endereço para ver o projeto funcionando.
- O que `.github/workflows/pr.yml` precisa instalar para rodar tudo isso.
- Um único critério de aceite: um teste de exemplo que falha e depois passa, pelo comando local, pelo relatório e pela verificação automática no GitHub.

## 4. Critérios de aceite

Escreva `changes/<id>/acceptance.md` antes de pedir a aprovação. Cada critério tem um identificador `AC-<número>-NN` (o número é o prefixo do id) e vem em Dado/Quando/Então, nas palavras da pessoa.

Dúvida em aberto leva a marca `[PRECISA ESCLARECER: ...]` e tem de ser resolvida com a pessoa antes do gate 1: o comando recusa o gate enquanto a marca existir.

## 5. Gate 1: o comportamento esperado

<!-- texto provisório: o que a pessoa precisa ver neste gate -->
Mostre, em linguagem de negócio: o que muda para quem usa, o que fica de fora, os riscos e cada critério. Peça a aprovação em uma frase, por exemplo: "É isso que você quer que seja construído? Se sim, eu registro a sua aprovação."

Com o "sim" da pessoa, avise que o aplicativo vai pedir uma confirmação, que o clique dela é o registro da aprovação e que, se ela negar, nada é gravado e você aguarda a próxima mensagem dela. Depois rode, sozinho, da raiz da cópia da mudança e dentro da área protegida:

`scripts/checks/approve gate1`

Se a pessoa negar a confirmação, não repita o comando; pergunte o que ela quer mudar e volte ao passo 3 ou 4. Se o comando recusar, diga o motivo em palavras simples e volte ao passo que o resolve. Com o gate gravado, faça o commit dos arquivos da mudança (`git add changes/<id>` e um commit em pt-BR). A partir daqui `design.md` e `acceptance.md` estão travados.

## 6. Plano

Invoque `superpowers:writing-plans`. O plano vai para `changes/<id>/tasks.md`, e a primeira tarefa é o congelamento do aceite, com o cabeçalho `### Task 1: Congelamento do aceite`. Os demais cabeçalhos também usam `Task`, com o resto em português: a ferramenta do superpowers que separa as instruções de cada tarefa só reconhece a palavra `Task`. O `freeze` recusa o plano se o cabeçalho da primeira tarefa não tiver a palavra "congelamento". Se a mudança muda a forma de rodar o projeto, uma tarefa atualiza a seção "Como rodar" do `README.md`. Depois de uma reabertura do gate 1, o plano é refeito em `tasks.md`.

Se a mudança altera arquivos de regras e verificações (`AGENTS.md`, `CLAUDE.md`, `.claude/`, `.githooks/`, `scripts/`, `.github/`, `docs/product.md`, `components.toml`), o plano junta todas essas alterações numa tarefa só, o mais cedo possível, e cada arquivo é escrito uma vez, já na forma final. Motivo: cada gravação pede um clique, e cliques espalhados obrigam a pessoa a acompanhar tudo. Na fundação, essa tarefa é a Tarefa 1, que já configura `scripts/accept`. Se um desses arquivos só puder ser alterado mais tarde, o plano diz qual e por quê. O perfil só muda pelo `/nocode-sdd:profile`: nenhuma tarefa altera `docs/profile.toml`.

Faça o commit do plano (`git add changes/<id>/tasks.md` e um commit em pt-BR): a retomada decide pela data desse commit se o plano ainda vale.

## 7. Implementação

Antes de invocar a construção, se o plano altera arquivos de regras e verificações, faça o anúncio à pessoa, mesmo que a pessoa já saiba que haverá cliques: a menção feita na apresentação do gate 1 (quantos arquivos e quando) não vale como este anúncio. Use este modelo, uma linha por arquivo:

`- <arquivo>: <papel dele em palavras simples>. Hoje: <como funciona>. Depois da mudança: <como vai funcionar>.`

Diga em qual tarefa essas alterações estão juntas e que há um clique por arquivo. Não há parada nova: depois do anúncio a construção segue. Se durante a construção for preciso alterar um arquivo de regras fora dessa tarefa (um que não estava no anúncio, ou um já anunciado que precise de nova alteração), pare e anuncie do mesmo jeito antes de alterar.

Invoque `superpowers:subagent-driven-development`. Na primeira tarefa, antes de `scripts/checks/freeze`, rode `scripts/check` e corrija o que ele apontar nos testes de aceite: depois de congelado, o teste só muda com reabertura. A primeira tarefa termina com `scripts/checks/freeze`; na fundação, ela inclui configurar `scripts/accept`, o relatório e os demais arquivos de regras do plano. Se o `freeze` recusar, leia a mensagem do comando: ela diz o que falta. Corrija na própria tarefa e rode o `freeze` de novo.

Ao voltar a este passo (retomada, impedimento do passo 8, ajuste do gate 2), retome da primeira tarefa não concluída do `tasks.md` (veja as caixas marcadas e o `git log` da branch). Ao concluir cada tarefa, marque as caixas dela no `tasks.md`, no mesmo commit. Tarefa concluída não é refeita, e congelamento válido não é refeito. Correção vinda do passo 8, de ajuste do gate 2 ou de reabertura do congelamento (feita no passo 8 ou no 10) vira tarefa nova, acrescentada ao fim do `tasks.md`; execute só as tarefas novas. Depois de uma reabertura do congelamento, a tarefa nova corrige o teste e termina com `scripts/checks/freeze`. Depois de uma reabertura do gate 1 nada disso vale: o plano é refeito no passo 6, com o congelamento de novo na Tarefa 1. Se o mesmo impedimento aparecer no relatório pela terceira vez (duas voltas pelo passo 7 sem resolvê-lo), pare e diga à pessoa, em linguagem de negócio, o que não fecha.

A pasta `.superpowers/`, que o superpowers cria durante a construção, fica onde está: o git a ignora, e ela não é apagada.

Ao fim das tarefas não se abre pull request: o controle volta a este comando. Rode `scripts/check` e mostre que passou antes de seguir.

## 8. Verificação

Despache o agent `nocode-sdd:reviewer`, em primeiro plano (espere o fim), com uma mensagem que traga o identificador da mudança e o caminho absoluto da raiz da cópia. Ele não grava arquivo: devolve o relatório como resposta. Grave essa resposta em `changes/<id>/report.md` exatamente como veio, do primeiro título até o fim da linha ou da lista de impedimentos, sem acrescentar, cortar nem reescrever nada: o relatório vale porque as palavras são de quem não construiu. Se a resposta não trouxer o relatório nesse formato, despache o agent de novo, uma vez, dizendo o que faltou; se faltar de novo, pare e diga à pessoa o que aconteceu. Relatório novo só vem de um novo despacho do agent.

Se a última linha não for `Impedimentos: nenhum`, diga à pessoa em uma frase o que ainda falta e volte ao passo 7. Regra do perfil não cumprida volta ao passo 7 como qualquer impedimento; se a pessoa preferir adiá-la, o caminho é `/nocode-sdd:profile`, e você nunca altera `docs/profile.toml`; quando a mudança de perfil entrar na versão principal, traga-a para esta cópia com `git fetch origin` e `git merge --no-edit origin/main`, e despache o agent de novo e siga (se a volta é só por isso, não há o que refazer no passo 7). Se o impedimento é algo fora do que o gate 1 aprovou, explique à pessoa e, se ela quiser a mudança, reabra o gate 1 e volte ao passo 3. Se o impedimento vem do próprio teste de aceite estar errado (não da implementação), é preciso mudar um teste congelado: explique à pessoa e, com a concordância dela, rode `scripts/checks/approve reabertura congelamento --motivo "<o motivo>"`, corrija o teste e rode `scripts/checks/freeze` de novo (passo 7).

## 9. Gate 2: a demonstração

<!-- texto provisório: o que a pessoa precisa ver neste gate -->
Mostre o projeto funcionando, pelo comando ou endereço da seção "Como rodar" do `README.md`. Resuma o relatório em linguagem de negócio: o que mudou para quem usa, quantos critérios foram atendidos, os riscos e o que não foi testado. Peça a aprovação em uma frase, por exemplo: "Está como você esperava? Se sim, eu registro a sua aprovação."

Com o "sim" da pessoa, avise que o aplicativo vai pedir a confirmação e que, se ela negar, nada é gravado e você aguarda a próxima mensagem dela. Depois rode, sozinho, da raiz da cópia e dentro da área protegida:

`scripts/checks/approve gate2`

Se a pessoa pedir ajuste, volte ao passo 7 (ou reabra o gate 1, se o ajuste muda o que foi aprovado). Se a pessoa negar a confirmação, não repita o comando; pergunte o que ela quer mudar e trate como pedido de ajuste. Se o comando recusar, diga o motivo em palavras simples e volte ao passo que o resolve. Com o gate gravado, faça o commit da pasta da mudança (`git add changes/<id>` e um commit em pt-BR).

## 10. Arquivar e entregar

Nesta ordem:

1. `scripts/checks/archive`.
2. `git add -A` e um commit em pt-BR.
3. `git push -u origin change/<id>`.
4. `gh pr create`, com título e descrição em linguagem de negócio.
5. `gh pr checks --watch`. Se ele disser que ainda não há verificações, espere cerca de dez segundos e tente de novo, até seis vezes. Se continuar sem nenhuma, diga à pessoa que a verificação automática não começou e não mescle.
6. Tudo verde: `gh pr merge --squash`. Algo vermelho: leia o que falhou, corrija dentro do que foi aprovado, envie e espere de novo. Nunca mescle com algo vermelho. Se a correção exige mudar um teste de aceite ou um documento aprovado, desfaça o arquivamento com `git revert --no-edit <commit do item 2>` (nunca edite nada em `changes/archive/`), explique à pessoa e, com a concordância dela, faça a reabertura: `scripts/checks/approve reabertura congelamento --motivo "<o motivo>"` para um teste de aceite, ou `scripts/checks/approve reabertura gate1 --motivo "<o motivo>"` para o design ou os critérios. Depois volte ao passo 7 (ou ao 3); ao voltar aqui, recomece do item 1 e pule o item 4: o pull request aberto recebe os commits novos.
7. Depois do merge: `git fetch origin` e, se a pasta principal do projeto estiver na `main` e sem alterações pendentes, `git pull --ff-only` nela, para a pessoa ver o resultado entregue na pasta do projeto.

Termine dizendo à pessoa, em linguagem de negócio, o que foi entregue e como ver funcionando. Se a mudança era a fundação, lembre que o pedido original dela é o próximo: ofereça começá-lo agora, como mudança nova (passo 2), por uma pergunta na conversa: o pedido é o que a pessoa escreveu, não um texto redigido por você.
