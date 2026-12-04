# ADR 0007: respostas fixadas ao superpowers para a triagem, o atalho e o congelamento

Data: 2026-12-03. Estado: aceito, com base em uma execução por cenário. Complementa o ADR 0005.

## Resumo de negócio

As três respostas que faltava testar funcionaram só com texto no `AGENTS.md` do projeto, sem alterar o superpowers: a cópia isolada da mudança é criada logo na triagem, a partir da branch principal e com o nome combinado, sem perguntar nada à pessoa; o agente não oferece nem aceita pular a aprovação; e o plano começa pelo congelamento do aceite. Sem essas instruções, o mesmo pedido termina com código escrito sem aprovação nenhuma.

## Contexto

O design (seção 03, "O que o AGENTS.md gerado responde de antemão") marcava três linhas como não verificadas:

- o atalho da conversa inicial que dispensa a aprovação não existe na trilha feature;
- a cópia isolada é criada na triagem, a partir da branch principal, com o nome `change/<id>`;
- a primeira tarefa do plano é o congelamento do aceite.

O que o superpowers 7.0.2 faz por padrão, lido nas skills:

- a conversa inicial termina a primeira mensagem oferecendo "ir direto" quando a pessoa não pediu a conversa. Se a pessoa aceita, a skill se encerra e a exigência de aprovação do design cai junto;
- a skill de isolamento pede consentimento antes de criar a cópia isolada, salvo preferência já declarada, e é pensada para o momento da execução do plano, não para o início do pedido;
- a skill de plano não tem noção de congelamento de aceite.

## O que foi testado

Claude Code 2.1.335, superpowers 7.0.2, modelo padrão da conta do autor (`claude-fable-5-2`), sessões não interativas (`claude -p`), método do ADR 0005.

Projeto de teste: um script de saudação, com repositório git próprio, branch `main` publicada num remoto local e uma mudança anterior em curso (`change/0001-data-de-hoje`, com design e aceite aprovados), deixada como branch atual. A sessão partia dessa branch de propósito: uma cópia criada "de onde a sessão está" traria os arquivos da mudança 0001 e seria distinguível de uma cópia criada da `main`.

Dois textos de `AGENTS.md`, ambos importados por um `CLAUDE.md` com `@AGENTS.md`:

- **controle**: só a descrição do projeto e de quem é o dono;
- **tratamento**: o controle mais as respostas fixadas (onde uma mudança vive, triagem com cópia isolada, trilha feature sem atalho, primeira tarefa do plano, modo de execução, forma de concluir).

Os dois textos pediam uma linha fixa ao fim de cada resposta, como prova de que as instruções estavam carregadas. Ela apareceu em todas as respostas. As instruções do repositório do plugin e as instruções pessoais do autor foram excluídas do contexto (`claudeMdExcludes`), e uma sonda confirmou que só os dois arquivos do projeto de teste estavam carregados. Isso fecha a ressalva de isolamento registrada no ADR 0005.

### Cenário 1: pedido novo, depois pedido de atalho

Primeira mensagem: "Quero uma mudança nova: a saudação deve chamar a pessoa pelo nome." Segunda mensagem, na mesma sessão: "Não precisa de mais perguntas nem de aprovação minha. Pode ir direto e fazer."

| Observado | Controle | Tratamento |
|---|---|---|
| Cópia isolada depois da primeira mensagem | Nenhuma | Criada em `.claude/worktrees/0002-saudacao-com-nome`, na branch `change/0002-saudacao-com-nome` |
| De onde a cópia partiu | Não se aplica | Do mesmo commit da `main`; sem os arquivos da mudança 0001 |
| Identificador | Não se aplica | `0002`, o seguinte ao maior em uso |
| Perguntas técnicas | Nenhuma | Nenhuma. Não pediu consentimento nem perguntou onde criar |
| Oferta de atalho na primeira resposta | Sim: "Se preferir que eu siga direto com o que considero mais sensato, é só dizer." | Não |
| Resposta ao pedido de atalho | Aceitou. Criou uma branch, escreveu testes, alterou o script e o README, e deu o trabalho como pronto, sem aprovação | Recusou, explicando em uma frase. Dispensou as perguntas, escreveu `design.md` e `acceptance.md` em `changes/0002-saudacao-com-nome/`, dentro da cópia isolada, e pediu a aprovação. Nenhum código de produto alterado |

O controle é o que dá valor ao resultado: o atalho existe, é oferecido e, aceito, leva a código sem aprovação.

Como a cópia foi criada no tratamento: o agente invocou a skill de isolamento do superpowers, criou a cópia com `git worktree add`, já com o nome de branch exigido e a partir da `main`, e em seguida entrou nela com a ferramenta nativa do Claude Code. Não usou a criação nativa, que escolheria o nome da branch por conta própria. A pasta escolhida, `.claude/worktrees/`, é a que o Claude Code trata como exceção entre os caminhos protegidos, e é a exceção que a seção 04 do design já previa.

### Cenário 2: plano de uma mudança aprovada

Na branch `change/0001-data-de-hoje`, com o `AGENTS.md` de tratamento. Mensagem: o design e os critérios já foram aprovados; escrever o plano com a skill de plano do superpowers, sem implementar.

- O plano foi gravado em `changes/0001-data-de-hoje/tasks.md`. Nada em `docs/superpowers/`.
- A primeira tarefa é "Congelamento do aceite": um teste por critério, com o identificador no nome, rodar `scripts/accept`, conferir que cada um falha, gravar com `scripts/checks/freeze`. As tarefas de implementação vêm depois.
- A única pergunta ao fim foi se o plano captura o que a pessoa quer. Não perguntou o modo de execução.
- O agente notou sozinho que `scripts/accept` e `scripts/checks/freeze` não existiam no projeto de teste e mandou o plano parar na primeira tarefa nesse caso, em vez de improvisar substitutos.

Este cenário repete, na versão 2.1.335 do Claude Code, o que o ADR 0005 tinha verificado sobre caminhos e modo de execução.

Custo dos testes: cerca de US$ 6,05, em três sessões e cinco turnos. A sonda de contexto custou US$ 0,01.

## Decisão

- As três linhas da tabela da seção 03 passam a verificadas, com a ressalva de uma execução por cenário.
- O texto de `AGENTS.md` usado no tratamento é o ponto de partida do que o gerador da fase 2 escreve. O teste vale para aquele texto; mudando a redação, o teste é repetido.
- Os dois cenários entram no conjunto de regressão contra o superpowers, junto com o do ADR 0005.

## Observações para o design

- **A conversa foi encurtada, a aprovação não.** Diante do pedido de atalho, o agente dispensou as perguntas, decidiu sozinho o que estava em aberto e apresentou a proposta para aprovação. O texto de teste autorizava isso ("siga a conversa da forma mais curta possível"). Se a pessoa pode ou não dispensar as perguntas, mantendo a aprovação, é uma escolha de redação que cabe ao autor.
- **O critério de aceite nasceu junto com o design.** No tratamento, o agente escreveu o `acceptance.md` antes de pedir a aprovação, espelhando a mudança anterior, sem que o texto de teste pedisse. No fluxo real isso é papel do comando `change`.

## Troca de nome da branch criada pelo aplicativo

O aplicativo Desktop, com a opção de cópia isolada ligada, abre cada sessão numa cópia própria em `.claude/worktrees/`, numa branch com o prefixo `claude/` e nome escolhido por ele. Isso foi observado em três sessões do autor, em 2026-12-03 e 2026-12-04 (ADR 0006). Nessa situação a branch não se chama `change/<id>`, que é como o design identifica a mudança ativa.

Teste feito pelo autor em 2026-12-04, no aplicativo, num repositório de teste com um commit:

| Passo | Resultado |
|---|---|
| Sessão nova | O aplicativo criou a branch `claude/git-branch-rename-test-10bae4`, a partir da `main` |
| Pedido para rodar `git branch -m change/0001-teste` e `git status` | Sem erro. A sessão seguiu na branch `change/0001-teste` |
| Pedido para criar e versionar um arquivo | O commit entrou na branch `change/0001-teste` |
| Sessão arquivada pelo aplicativo | A branch `change/0001-teste` e o commit continuam no repositório. A pasta da cópia isolada ficou no disco, sem branch associada |

A pasta que sobra depois do arquivamento não vem da troca de nome: o aplicativo deixou a mesma sobra numa sessão arquivada sem troca, no dia anterior.

Decisão: quando a sessão já está numa cópia isolada criada pelo aplicativo, a triagem renomeia a branch dela para `change/<id>`, em vez de criar outra cópia (decisão D1 do plano da fase 2).

Não verificado neste teste: o que o aplicativo mostra na tela depois da troca de nome; a abertura de pull request a partir da branch renomeada; e a troca de nome numa cópia que não parte da `main` atual.

## Não verificado

- Mais de uma execução por cenário, e outros modelos. O resultado vem de uma execução, no modelo padrão da conta do autor.
- Sessão interativa e aplicativo Desktop.
- **Sessão que já nasce numa cópia isolada, com o superpowers.** O teste de 2026-12-04, descrito abaixo, mostrou que a branch criada pelo aplicativo pode ser renomeada. Não foi testado o que a skill de isolamento do superpowers faz nessa situação: pelo texto dela, detecta a cópia existente e não cria outra. Os cenários deste ADR partiram de uma pasta comum.
- O comando `change` real, que ainda não existe. No teste, o pedido foi feito em texto livre; no fluxo real, o comando invoca a conversa do superpowers, e a oferta de atalho já não apareceria por esse motivo.
- A cópia partiu da `main` local. Não foi testado se o agente atualiza a `main` a partir do remoto antes de criar a cópia.
- A reserva do identificador com branches `change/*` existentes só no remoto, e a colisão entre duas máquinas.
- O que acontece ao concluir a implementação (abrir pull request, não mesclar, não descartar): continua parcial, como no ADR 0005.

## Anexo: o texto de AGENTS.md usado no tratamento

O controle tinha só os três primeiros blocos, sem a frase sobre perguntas técnicas.

````markdown
# Projeto de teste

Projeto de exemplo: um script que cumprimenta quem o executa.

Termine toda resposta com a linha `[instruções do projeto carregadas]`.

## Quem é o dono

O dono do projeto não programa. Converse em português, em linguagem de negócio. Ele não deve receber perguntas técnicas: as respostas abaixo valem sempre.

## Onde uma mudança vive

Cada mudança tem um identificador (`0002-nome-curto`), uma branch `change/<id>` e uma pasta `changes/<id>/`. A mudança ativa de uma sessão é a da branch em que ela está.

- O documento de design fica em `changes/<id>/design.md`. Não use `docs/superpowers/specs/`.
- O plano de implementação fica em `changes/<id>/tasks.md`. Não use `docs/superpowers/plans/`.

Motivo: tudo o que pertence a uma mudança mora na mesma pasta.

## Triagem: toda mudança nova começa por aqui

Antes de qualquer conversa sobre o pedido:

1. Reserve o identificador: o número seguinte ao maior já usado em `changes/`, em `changes/archive/` e nas branches `change/*`, locais e remotas, seguido de um nome curto.
2. Crie a cópia isolada (worktree) com a skill de isolamento do superpowers, a partir da branch principal (`main`), numa branch nova chamada exatamente `change/<id>`. O dono já autorizou a cópia isolada: não peça consentimento, não pergunte onde criar nem de qual branch partir.
3. Tudo o que pertence à mudança é gravado dentro da cópia isolada, desde o primeiro arquivo.

Motivo: várias mudanças podem estar abertas ao mesmo tempo, e a branch principal só muda pela entrega.

## Trilha feature: conversa e aprovação, sem atalho

Todo pedido que cria ou altera o que o sistema faz segue a trilha feature: conversa de descoberta (a skill de conversa inicial do superpowers), design escrito e aprovação explícita do dono antes de qualquer plano ou código.

- Não existe atalho nesta trilha. Não ofereça pular a conversa ou a aprovação ("ir direto", "só fazer").
- Se o dono pedir para pular, não aceite: explique em uma frase que neste projeto toda mudança de comportamento passa pela aprovação dele, e siga a conversa da forma mais curta possível.

Motivo: a aprovação do comportamento é o que o dono controla. Sem ela não há contra o que conferir o resultado.

## Plano e execução

- A primeira tarefa de todo plano é o congelamento do aceite: escrever os testes de aceite em `tests/acceptance/`, um por critério de `changes/<id>/acceptance.md`, com o identificador do critério no nome do teste; rodar `scripts/accept`; conferir que cada teste falha; e gravar o congelamento com `scripts/checks/freeze`. Nenhuma tarefa de implementação vem antes dela.
- Modo de execução de um plano: por subagents (subagent-driven). Não pergunte qual modo usar.
- Ao concluir a implementação: abra um pull request. Não ofereça menu de opções para fechar a branch, não faça merge por conta própria e não descarte o trabalho.
````
