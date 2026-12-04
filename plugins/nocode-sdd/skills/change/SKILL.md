---
name: change
description: Conduz uma mudança do projeto, do pedido à entrega, com duas aprovações da pessoa. Use quando a pessoa pedir algo novo ou uma alteração no que o sistema faz.
argument-hint: "[o que você quer mudar]"
---

# Conduzir uma mudança

Este comando leva uma mudança do pedido à entrega: conversa, comportamento esperado aprovado pela pessoa (gate 1), construção, verificação, demonstração aprovada pela pessoa (gate 2) e entrega no GitHub. O `AGENTS.md` do projeto já fixa as respostas de sempre (onde a mudança vive, triagem, os dois gates, plano e execução); aqui você só conduz os passos, sem repetir essas regras.

Regras que valem do início ao fim:

- A pessoa não programa. Fale em linguagem de negócio, faça uma pergunta de cada vez e nunca faça pergunta técnica: o que é técnico é decisão sua, explicada em uma frase.
- Nunca grave uma aprovação que a pessoa não deu e nunca edite `approvals.toml`.
- Para mudar algo já aprovado, o caminho é a reabertura: `scripts/checks/approve reabertura <gate1|congelamento|gate2> --motivo "<o motivo, em uma frase>"`, que a pessoa confirma com um clique. Ela anula o estágio citado e os seguintes.
- Antes de qualquer passo em que o aplicativo vai pedir a confirmação da pessoa, diga em uma frase qual será o pedido e por quê.
- Quando uma proteção recusar uma ação, diga à pessoa, sem jargão, o que foi recusado e o que resolve. Nunca procure outro jeito de fazer a ação recusada. Se a mensagem disser que o modo de permissão não mostra o aviso, peça que ela troque para Manual, Aceitar edições ou Automático e repita.
- Se um passo falhar, pare e diga o que falhou. Não avance sobre ele.

## 1. Conferir as pré-condições

Confirme que o `AGENTS.md` do projeto está no seu contexto, com a seção "Como uma mudança anda", e que `scripts/checks/verify` existe (use a busca de arquivos, não o terminal).

Se faltar qualquer um: diga que o projeto não foi preparado com `/nocode-sdd:setup`, ou que esta sessão começou antes da preparação e a pessoa deve abrir uma sessão nova na pasta do projeto. Pare.

## 2. Triagem

**Retomada.** Antes de reservar qualquer coisa: se a sessão está numa branch `change/<id>` e a pasta da mudança existe, aberta (`changes/<id>/`) ou arquivada (`changes/archive/<data>-<id>/`), a mudança já está em andamento. Não abra outra. Leia o `approvals.toml` da pasta que existir. Os registros estão na ordem em que foram feitos; um estágio (gate 1, congelamento, gate 2, nesta ordem) é válido quando tem um registro que não é seguido por uma `reabertura` cujo `anula` cita esse estágio ou um anterior. Em dúvida, rode `scripts/checks/verify`, que diz se algum arquivo aprovado mudou depois da aprovação. Siga do passo que a tabela indica:

| Situação | Passo |
|---|---|
| Sem gate 1 válido | 3; ou 5, se `design.md` e `acceptance.md` já existem e falta só a aprovação |
| Gate 1, sem congelamento | 6; ou 7, se `tasks.md` já existe |
| Congelamento, sem `report.md` | 7 |
| `report.md`, sem gate 2 | 8 se o relatório lista impedimentos; senão 9 |
| Gate 2 | 10 |
| Pasta em `changes/archive/`, mudança ainda não mesclada | 10, do ponto em que parou (veja `git status`, `git log` e `gh pr list --head change/<id>`) |

Uma reabertura anula o estágio que cita e os posteriores: volte ao passo 3 (gate 1), ao 7 (congelamento) ou ao 9 (gate 2).

**Mudança nova.** Rode `git fetch origin`. Depois:

- Fundação: se `git grep -q "nocode-sdd: nao-configurado" origin/main -- scripts/check` acha a marca e não existe branch `change/0001-fundacao`, local ou remota (`git branch -a --list "*change/0001-fundacao"`), a mudança é a fundação, com identificador `0001-fundacao`, seja qual for o pedido. Diga à pessoa, em duas frases, que a primeira mudança de todo projeto prepara a base técnica e que o pedido dela vem logo depois. Se a branch existe, retome essa mudança.
- Qualquer outra: nesta versão só existe a trilha feature. Pedido de correção ou de ajuste pequeno segue por ela também; diga isso em uma frase.

Reserve o identificador pela regra do `AGENTS.md` do projeto. Crie a cópia isolada como o `AGENTS.md` manda (invoque `superpowers:using-git-worktrees`), a partir de `origin/main`, na branch `change/<id>`. Daqui em diante, trabalhe e rode todos os comandos dentro dessa cópia.

Se a sessão já está numa cópia isolada criada pelo aplicativo (a branch começa com `claude/`): renomeie com `git branch -m change/<id>`. Depois confira que ela parte de `origin/main`: se estiver atrás, `git merge --ff-only origin/main`; se tiver commits próprios, pare e pergunte à pessoa, em palavras simples, o que são.

## 3. Descoberta

Invoque `superpowers:brainstorming` com o pedido da pessoa (o argumento do comando, se houver). O design vai para `changes/<id>/design.md`: primeiro a parte de negócio (o que muda para quem usa, o que fica de fora, os riscos), depois a parte técnica, marcada como decisão sua.

Na fundação, a conversa precisa fechar os pontos abaixo. Escolhas de tecnologia são suas: explique cada uma à pessoa em uma frase, sem perguntar.

- A tecnologia do projeto, com um registro de decisão em `docs/adr/`.
- O que `scripts/check`, `scripts/test`, `scripts/accept` e `scripts/build` passam a rodar. Em `scripts/check`, mantenha a chamada a `scripts/checks/verify`. Os testes de `tests/acceptance/` ficam fora de `scripts/check` e de `scripts/test`.
- O relatório dos testes de aceite, em JUnit XML, em `reports/acceptance.xml`.
- O que `.github/workflows/pr.yml` precisa instalar para rodar tudo isso.
- Um único critério de aceite: um teste de exemplo que falha e depois passa, pelo comando local, pelo relatório e pela verificação automática no GitHub.

## 4. Critérios de aceite

Escreva `changes/<id>/acceptance.md` antes de pedir a aprovação. Cada critério tem um identificador `AC-<número>-NN` (o número é o prefixo de quatro dígitos do id) e vem em Dado/Quando/Então, nas palavras da pessoa.

Dúvida em aberto leva a marca `[PRECISA ESCLARECER: ...]` e tem de ser resolvida com a pessoa antes do gate 1: o comando recusa o gate enquanto a marca existir.

## 5. Gate 1: o comportamento esperado

<!-- texto provisório: o que a pessoa precisa ver neste gate -->
Mostre, em linguagem de negócio: o que muda para quem usa, o que fica de fora, os riscos e cada critério. Peça a aprovação em uma frase, por exemplo: "É isso que você quer que seja construído? Se sim, eu registro a sua aprovação."

Com o "sim" da pessoa, avise que o aplicativo vai pedir uma confirmação e que o clique dela é o registro da aprovação. Depois rode, sozinho e da raiz da cópia da mudança:

`scripts/checks/approve gate1`

Se o comando recusar, diga o motivo em palavras simples e volte ao passo que o resolve (em geral o 4). Com o gate gravado, faça o commit dos arquivos da mudança (`git add changes/<id>` e um commit em pt-BR). A partir daqui `design.md` e `acceptance.md` estão travados.

## 6. Plano

Invoque `superpowers:writing-plans`. O plano vai para `changes/<id>/tasks.md`, e a primeira tarefa é o congelamento do aceite. Depois de uma reabertura do gate 1, o plano é refeito: `tasks.md` é substituído por um plano para o que foi aprovado de novo.

## 7. Implementação

Antes de começar, na fundação, avise a pessoa que ela verá várias confirmações, porque cada alteração nos arquivos de `scripts/` e de `.github/` pede o clique dela: são as regras e verificações do projeto.

Invoque `superpowers:subagent-driven-development`. A primeira tarefa termina com `scripts/checks/freeze`; na fundação, ela inclui configurar `scripts/accept` e o relatório. Se o `freeze` recusar, leia o que ele diz (cada critério sem teste que falha) e corrija os testes na própria tarefa.

Ao fim das tarefas não se abre pull request: o controle volta a este comando. Rode `scripts/check` e mostre que passou antes de seguir.

## 8. Verificação

Despache o agent `nocode-sdd:reviewer`, em primeiro plano (espere o fim), com uma mensagem que traga o identificador da mudança e o caminho absoluto da raiz da cópia. Leia `changes/<id>/report.md`.

Se a última linha não for `Impedimentos: nenhum`, diga à pessoa em uma frase o que ainda falta e volte ao passo 7. Se o impedimento for algo construído fora do que foi aprovado, ou qualquer coisa que exija mudar o que o gate 1 aprovou, explique à pessoa e, se ela quiser a mudança, faça a reabertura do gate 1 e volte ao passo 3. Se o impedimento vem do próprio teste de aceite estar errado (não da implementação), é preciso mudar um teste congelado: explique à pessoa e, com a concordância dela, rode `scripts/checks/approve reabertura congelamento --motivo "<o motivo>"`, corrija o teste e rode `scripts/checks/freeze` de novo (passo 7).

## 9. Gate 2: a demonstração

<!-- texto provisório: o que a pessoa precisa ver neste gate -->
Mostre o projeto funcionando, pelo comando ou endereço da seção "Como rodar" do `README.md`. Resuma o relatório em linguagem de negócio: o que mudou para quem usa, quantos critérios foram atendidos, os riscos e o que não foi testado. Peça a aprovação em uma frase, por exemplo: "Está como você esperava? Se sim, eu registro a sua aprovação."

Com o "sim" da pessoa, avise que o aplicativo vai pedir a confirmação e rode, sozinho e da raiz da cópia:

`scripts/checks/approve gate2`

Se o comando recusar, diga o motivo em palavras simples e volte ao passo que o resolve. Se a pessoa pedir ajuste, volte ao passo 7 (ou reabra o gate 1, se o ajuste muda o que foi aprovado).

## 10. Arquivar e entregar

Nesta ordem:

1. `scripts/checks/archive`.
2. `git add -A` e um commit em pt-BR.
3. `git push -u origin change/<id>`.
4. `gh pr create`, com título e descrição em linguagem de negócio.
5. `gh pr checks --watch`. Se ele disser que ainda não há verificações, espere cerca de dez segundos e tente de novo, até seis vezes. Se continuar sem nenhuma, diga à pessoa que a verificação automática não começou e não mescle.
6. Tudo verde: `gh pr merge --squash`. Algo vermelho: leia o que falhou, corrija dentro do que foi aprovado, envie e espere de novo. Nunca mescle com algo vermelho. Se a correção mudaria o que foi aprovado, volte à pessoa.
7. Depois do merge: `git fetch origin` e, se a pasta principal do projeto estiver na `main` e sem alterações pendentes, `git pull --ff-only` nela, para a pessoa ver o resultado entregue na pasta do projeto.

Termine dizendo à pessoa, em linguagem de negócio, o que foi entregue e como ver funcionando. Se a mudança era a fundação, lembre que o pedido original dela é o próximo: ofereça começá-lo agora.
