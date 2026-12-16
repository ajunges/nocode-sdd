---
name: change
description: Conduz uma mudança do projeto, do pedido à entrega, com a aprovação da pessoa. Use quando a pessoa pedir algo novo, uma alteração no que o sistema faz, uma correção ou um ajuste de texto ou aparência.
argument-hint: "[o que você quer mudar]"
---

# Conduzir uma mudança

Este comando leva uma mudança do pedido à entrega: conversa, comportamento esperado aprovado pela pessoa (gate 1), construção, verificação, demonstração aprovada pela pessoa (gate 2) e entrega no GitHub. O protocolo do projeto já fixa as respostas de sempre (onde a mudança vive, triagem, os dois gates, plano e execução); aqui você só conduz os passos, sem repetir essas regras.

Regras que valem do início ao fim:

- Os passos 2, 3 (na fundação) e 10 têm parte das instruções em arquivos ao lado deste (`triagem.md`, `fundacao.md`, `entrega.md`): leia o arquivo toda vez que chegar ao passo, também quando a conversa foi resumida e você não tem mais o texto dele.
- Ajuste e correção seguem a trilha leve, escolhida na triagem. Se a branch da sessão começa com `light/` e o pedido é continuar aquele ajuste ou correção, leia `${CLAUDE_PLUGIN_ROOT}/skills/change/leve.md` (o `leve.md`) e siga-o: os passos 3 a 10 não valem e não há `<id>`. Pedido novo passa pela triagem.
- A pessoa não programa. Fale em linguagem de negócio, faça uma pergunta de cada vez e nunca faça pergunta técnica: o que é técnico é decisão sua, explicada em uma frase. Termo de ferramenta (commit, branch, merge, pull request, nome de comando ou de biblioteca) não vai para a pessoa sozinho: diga o que aquilo faz por ela.
- Nunca grave uma aprovação que a pessoa não deu e nunca edite `approvals.toml`.
- Para mudar algo já aprovado, o caminho é a reabertura: `scripts/checks/approve reabertura <gate1|congelamento|gate2> --motivo "<o motivo, em uma frase>"`, que a pessoa confirma com um clique. Ela anula o estágio citado e os seguintes. O motivo não leva os caracteres `; | & < > $`, crase nem quebra de linha: com eles o comando é recusado.
- Antes de qualquer passo em que o aplicativo vai pedir a confirmação da pessoa, diga qual será o pedido, por quê, e o que acontece se ela negar: nada é gravado e você fica aguardando a próxima mensagem dela.
- Se a pessoa negar a confirmação, nada foi gravado, e o aplicativo encerra a sua vez de falar: você só volta a agir na próxima mensagem dela. Quando ela escrever, não repita o comando; pergunte o que ela quer mudar e volte ao passo que trata disso.
- Quando uma proteção recusar uma ação, diga à pessoa, sem jargão, o que foi recusado e o que resolve. Nunca procure outro jeito de fazer a ação recusada. A exceção é a recusa do `approve` pela forma ou pelo lugar: rode de novo o mesmo comando, sozinho, da raiz da cópia da mudança, exatamente como está escrito aqui (na reabertura, com o motivo sem os caracteres proibidos). Se a mensagem disser que o modo de permissão não mostra o aviso, peça que ela troque para Manual, Aceitar edições ou Automático e repita.
- A área protegida em que o aplicativo roda os comandos não é uma proteção do projeto. Os comandos de `scripts/checks/` rodam dentro dela: mande-os sempre para dentro dela primeiro, porque só assim o pedido de confirmação mostra à pessoa a frase do projeto. Quando ela bloquear um comando, seja uma leitura ou escrita (a mensagem costuma dizer que a operação não é permitida, sem nenhuma das frases dos guards), seja o acesso à rede (a mensagem costuma dizer que o endereço não pôde ser alcançado), avise a pessoa, em uma frase, de que o aplicativo pode pedir a confirmação dela, e rode o mesmo comando de novo fora da área protegida. Costuma acontecer com o `gh`, com o `git fetch`, com o `git push`, com o `git pull` na pasta principal do projeto e com os comandos do projeto (`scripts/check`, `scripts/test`, `scripts/accept`, `scripts/build`), conforme a tecnologia escolhida. Nunca peça à pessoa que rode um comando no lugar disso.
- Se um passo falhar, pare e diga o que falhou. Não avance sobre ele.

## 1. Conferir as pré-condições

Confirme que o protocolo do projeto está no seu contexto, com a seção "Como uma mudança anda", e que `scripts/checks/verify` existe (use a busca de arquivos, não o terminal).

Se faltar qualquer um: diga que o projeto não foi preparado com `/nocode-sdd:setup`, ou que esta sessão começou antes da preparação e a pessoa deve abrir uma sessão nova na pasta do projeto. Pare.

## 2. Triagem

Leia o arquivo `${CLAUDE_PLUGIN_ROOT}/skills/change/triagem.md` com a ferramenta de leitura de arquivos e siga-o inteiro antes de seguir para o passo que ele indicar. Quando terminar, a sessão tem de estar dentro da cópia isolada da mudança, o identificador dela (`<id>`) tem de ser conhecido e você tem de saber em que passo começar ou retomar.

## 3. Descoberta

Antes da conversa, rode `scripts/checks/profile rules` e leve as regras para o design. Se `scripts/checks/profile` não existir (projeto preparado antes das regras do perfil), siga sem as regras. Se o pedido contradiz uma resposta do perfil (por exemplo, um cadastro público num projeto cuja audiência é só a própria pessoa), diga isso à pessoa, em linguagem de negócio, e sugira `/nocode-sdd:profile` antes de seguir; quando a mudança de perfil entrar na versão principal, traga-a para esta cópia com `git fetch origin` e `git merge --no-edit origin/main`, e rode `scripts/checks/profile rules` de novo antes de seguir.

Se a mudança é a fundação (`0001-fundacao`), leia o arquivo `${CLAUDE_PLUGIN_ROOT}/skills/change/fundacao.md` com a ferramenta de leitura de arquivos e siga-o inteiro: os pontos dele entram na conversa.

Depois invoque `superpowers:brainstorming` com o pedido da pessoa (o argumento do comando, se houver).

O design vai para `changes/<id>/design.md`: primeiro a parte de negócio (o que muda para quem usa, o que fica de fora, os riscos), depois a parte técnica, marcada como decisão sua.

## 4. Critérios de aceite

Escreva `changes/<id>/acceptance.md` antes de pedir a aprovação. Cada critério tem um identificador `AC-<número>-NN` (o número é o prefixo de quatro dígitos do id) e vem em Dado/Quando/Então, nas palavras da pessoa.

Dúvida em aberto leva a marca `[PRECISA ESCLARECER: ...]` e tem de ser resolvida com a pessoa antes do gate 1: o comando recusa o gate enquanto a marca existir.

## 5. Gate 1: o comportamento esperado

<!-- texto provisório: o que a pessoa precisa ver neste gate -->
Mostre, em linguagem de negócio: o que muda para quem usa, o que fica de fora, os riscos e cada critério. Peça a aprovação em uma frase, por exemplo: "É isso que você quer que seja construído? Se sim, eu registro a sua aprovação."

Com o "sim" da pessoa, avise que o aplicativo vai pedir uma confirmação, que o clique dela é o registro da aprovação e que, se ela negar, nada é gravado e você aguarda a próxima mensagem dela. Depois rode, sozinho, da raiz da cópia da mudança e dentro da área protegida:

`scripts/checks/approve gate1`

Se a pessoa negar a confirmação, nada foi gravado: quando ela voltar a escrever, não repita o comando; pergunte o que ela quer mudar e volte ao passo 3 ou 4. Se o comando recusar, diga o motivo em palavras simples e volte ao passo que o resolve (em geral o 4). Com o gate gravado, faça o commit dos arquivos da mudança (`git add changes/<id>` e um commit em pt-BR). A partir daqui `design.md` e `acceptance.md` estão travados.

## 6. Plano

Invoque `superpowers:writing-plans`. O plano vai para `changes/<id>/tasks.md`, e a primeira tarefa é o congelamento do aceite, com o cabeçalho `### Task 1: Congelamento do aceite`. Os demais cabeçalhos também usam `Task`, com o resto em português: a ferramenta do superpowers que separa as instruções de cada tarefa só reconhece a palavra `Task`. O `freeze` recusa o plano se o cabeçalho da Tarefa 1 não tiver a palavra "congelamento". A Tarefa 1 roda `scripts/check` antes de `scripts/checks/freeze` e corrige o que ele apontar nos testes de aceite: depois de congelado, o teste só muda com reabertura. Se a mudança muda a forma de rodar o projeto, uma tarefa atualiza a seção "Como rodar" do `README.md`. Depois de uma reabertura do gate 1, o plano é refeito: `tasks.md` é substituído por um plano para o que foi aprovado de novo.

Se a mudança altera arquivos de regras e verificações (`AGENTS.md`, `CLAUDE.md`, `.claude/`, `.githooks/`, `scripts/`, `.github/`, `docs/product.md`, `components.toml`), o plano junta todas essas alterações numa tarefa só, o mais cedo possível, e cada arquivo é escrito uma vez, já na forma final. Motivo: cada gravação pede um clique da pessoa, e cliques espalhados pela construção a obrigam a acompanhar tudo de perto. Na fundação, essa tarefa é a Tarefa 1, que já configura `scripts/accept`. Se um desses arquivos só puder ser alterado mais tarde, o plano diz qual e por quê. O perfil só muda pelo `/nocode-sdd:profile`: nenhuma tarefa altera `docs/profile.toml`.

Faça o commit do plano (`git add changes/<id>/tasks.md` e um commit em pt-BR): a retomada decide pela data desse commit se o plano ainda vale.

## 7. Implementação

Antes de invocar a construção, se o plano altera arquivos de regras e verificações, diga à pessoa, em uma frase, quantos são e em qual tarefa estão juntos: cada arquivo pede um clique dela e, se outro pedido de arquivo aparecer depois, você avisa antes. Se durante a construção for preciso alterar um arquivo de regras fora dessa tarefa, avise do mesmo jeito antes de alterar.

Invoque `superpowers:subagent-driven-development`. A primeira tarefa termina com `scripts/checks/freeze`; na fundação, ela inclui configurar `scripts/accept`, o relatório e os demais arquivos de regras do plano. Se o `freeze` recusar, leia a mensagem do comando: ela diz o que falta (critério sem teste que falha, relatório mais antigo que os testes, nenhum teste novo, arquivo do gate 1 alterado). Corrija na própria tarefa e rode o `freeze` de novo.

Ao voltar a este passo (retomada, impedimento do passo 8, ajuste do gate 2), retome da primeira tarefa não concluída do `tasks.md` (veja as caixas marcadas e o `git log` da branch). Ao concluir cada tarefa, marque as caixas dela no `tasks.md`, no mesmo commit. Tarefa concluída não é refeita, e congelamento válido não é refeito. Correção vinda do passo 8, de ajuste do gate 2 ou de reabertura do congelamento (feita no passo 8 ou no 10) vira tarefa nova, acrescentada ao fim do `tasks.md`; execute só as tarefas novas. Depois de uma reabertura do congelamento, a tarefa nova corrige o teste e termina com `scripts/checks/freeze`. Depois de uma reabertura do gate 1 nada disso vale: o plano é refeito no passo 6, com o congelamento de novo na Tarefa 1. Se o mesmo impedimento aparecer no relatório pela terceira vez (duas voltas pelo passo 7 sem resolvê-lo), pare e diga à pessoa, em linguagem de negócio, o que não fecha.

A pasta `.superpowers/`, que o superpowers cria durante a construção, fica onde está: o git a ignora, e ela não é apagada.

Ao fim das tarefas não se abre pull request: o controle volta a este comando. Rode `scripts/check` e mostre que passou antes de seguir.

## 8. Verificação

Despache o agent `nocode-sdd:reviewer` e espere o fim (se o aplicativo o despachar em segundo plano, não siga antes de a resposta chegar), com uma mensagem que traga o identificador da mudança e o caminho absoluto da raiz da cópia. Ele não grava arquivo: devolve o relatório como resposta. Grave essa resposta em `changes/<id>/report.md` exatamente como veio, do primeiro título até o fim da linha ou da lista de impedimentos, sem acrescentar, cortar nem reescrever nada: o relatório vale porque as palavras são de quem não construiu. Se a resposta não trouxer o relatório nesse formato, despache o agent de novo, uma vez, dizendo o que faltou; se faltar de novo, pare e diga à pessoa o que aconteceu. Nunca escreva nem corrija o relatório você: relatório novo só vem de um novo despacho do agent.

Se a última linha não for `Impedimentos: nenhum`, diga à pessoa em uma frase o que ainda falta e volte ao passo 7. Regra do perfil não cumprida volta ao passo 7 como qualquer impedimento; se a pessoa preferir adiá-la, o caminho é `/nocode-sdd:profile`, e você nunca altera `docs/profile.toml`; quando a mudança de perfil entrar na versão principal, traga-a para esta cópia com `git fetch origin` e `git merge --no-edit origin/main`, despache o agent de novo e siga (se a volta é só por isso, não há o que refazer no passo 7). Se o impedimento for algo construído fora do que foi aprovado, ou qualquer coisa que exija mudar o que o gate 1 aprovou, explique à pessoa e, se ela quiser a mudança, faça a reabertura do gate 1 e volte ao passo 3. Se o impedimento vem do próprio teste de aceite estar errado (não da implementação), é preciso mudar um teste congelado: explique à pessoa e, com a concordância dela, rode `scripts/checks/approve reabertura congelamento --motivo "<o motivo>"`, corrija o teste e rode `scripts/checks/freeze` de novo (passo 7).

## 9. Gate 2: a demonstração

<!-- texto provisório: o que a pessoa precisa ver neste gate -->
Mostre o projeto funcionando, pelo comando ou endereço da seção "Como rodar" do `README.md`. Resuma o relatório em linguagem de negócio: o que mudou para quem usa, quantos critérios foram atendidos, os riscos e o que não foi testado. Peça a aprovação em uma frase, por exemplo: "Está como você esperava? Se sim, eu registro a sua aprovação."

Com o "sim" da pessoa, avise que o aplicativo vai pedir a confirmação e que, se ela negar, nada é gravado e você aguarda a próxima mensagem dela. Depois rode, sozinho, da raiz da cópia e dentro da área protegida:

`scripts/checks/approve gate2`

Se a pessoa pedir ajuste, volte ao passo 7 (ou reabra o gate 1, se o ajuste muda o que foi aprovado). Se a pessoa negar a confirmação, nada foi gravado: quando ela voltar a escrever, não repita o comando; pergunte o que ela quer mudar e trate como pedido de ajuste. Se o comando recusar, diga o motivo em palavras simples e volte ao passo que o resolve. Com o gate gravado, faça o commit da pasta da mudança (`git add changes/<id>` e um commit em pt-BR).

## 10. Arquivar e entregar

Leia o arquivo `${CLAUDE_PLUGIN_ROOT}/skills/change/entrega.md` com a ferramenta de leitura de arquivos e siga-o inteiro: é a entrega, do arquivamento até o merge.
