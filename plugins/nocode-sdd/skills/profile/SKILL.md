---
name: profile
description: Mostra e altera o perfil do projeto: as respostas sobre o negócio, o estágio, o dado real e os adiamentos de regras. Só roda quando a pessoa invoca.
argument-hint: "[o que você quer ver ou mudar]"
disable-model-invocation: true
---

# Ver e mudar o perfil do projeto

O perfil diz que tipo de projeto é este (quem usa, que dados guarda, quanto tempo deve durar) e em que estágio ele está. É dele que vem o rigor de cada regra: o que só avisa e o que bloqueia a entrega. Este comando mostra o perfil e, quando a pessoa pede, muda uma coisa de cada vez, com a aprovação dela e um registro do motivo. O comando `scripts/checks/profile` só lê e imprime: quem grava `docs/profile.toml` é você, depois do "sim" da pessoa.

Regras que valem do início ao fim:

- A pessoa não programa. Fale em linguagem de negócio, faça uma pergunta de cada vez e nunca faça pergunta técnica: o que é técnico é decisão sua, explicada em uma frase. Termo de ferramenta (commit, branch, merge, pull request, nome de comando ou de biblioteca) não vai para a pessoa sozinho: diga o que aquilo faz por ela.
- Nunca edite `docs/profile.toml` à mão nem por redirecionamento de saída; só use as opções que este comando cita.
- Antes de qualquer passo em que o aplicativo vai pedir a confirmação da pessoa, diga qual será o pedido, por quê, e o que acontece se ela negar: nada é gravado e você fica aguardando a próxima mensagem dela. Se ela negar, não repita o pedido; pergunte o que ela quer mudar.
- Quando uma proteção recusar uma ação, diga à pessoa, sem jargão, o que foi recusado e o que resolve. Nunca procure outro jeito de fazer a ação recusada.
- A área protegida em que o aplicativo roda os comandos não é uma proteção do projeto. Os comandos de `scripts/checks/` rodam dentro dela: mande-os sempre para dentro dela primeiro. Quando ela bloquear um comando, seja uma leitura ou escrita (a mensagem costuma dizer que a operação não é permitida), seja o acesso à rede (a mensagem costuma dizer que o endereço não pôde ser alcançado), avise a pessoa, em uma frase, de que o aplicativo pode pedir a confirmação dela, e rode o mesmo comando de novo fora da área protegida. Costuma acontecer com o `gh`, com o `git fetch`, com o `git push`, com a troca de branch, com o `git pull` na pasta principal do projeto e com `scripts/check`. Nunca peça à pessoa que rode um comando no lugar disso.
- Se um passo falhar, pare e diga o que falhou. Não avance sobre ele.
- Se o perfil foi danificado à mão e o comando não consegue consertar (chave desconhecida, forma de entrega inválida, adiamento sem a regra), a saída é voltar à última versão salva do perfil na versão principal (`git fetch origin` e `git restore --source origin/main -- docs/profile.toml`), não editar o arquivo. Antes, diga à pessoa, em uma frase e com o problema que o comando apontou, que o que foi mudado à mão no perfil será descartado, e só restaure com o "sim" dela.

## 1. Conferir as pré-condições

Confirme, com a busca de arquivos, que existem `docs/profile.toml` e `scripts/checks/profile`.

Sem `docs/profile.toml`, ou sem o perfil em condições de leitura: diga que o projeto não foi preparado com `/nocode-sdd:setup` e pare. Sem `scripts/checks/profile`: diga que o projeto foi preparado por uma versão anterior do plugin e precisa da atualização do kit: diga que `/nocode-sdd:update` leva o projeto à versão atual; pare.

## 2. Mostrar o perfil

Rode `scripts/checks/profile show` e repasse o resultado em linguagem de negócio: o estágio, se já existe dado real, as respostas, os componentes ligados e os adiamentos. Inclua o que o comando disser de problema, como um adiamento vencido. Para listar todos os problemas de uma vez, rode também `scripts/checks/profile check`.

Se o comando disser que faltam as respostas (perfil de uma versão anterior), diga isso: a mudança será responder às onze perguntas.

Se a pessoa só queria ver, termine aqui.

## 3. O que mudar

Pergunte o que ela quer mudar, a menos que o argumento do comando já diga. As opções são:

- uma resposta;
- o estágio do projeto;
- a existência de dado real;
- adiar uma regra, ou retirar o adiamento dela;
- nada: termina aqui, sem criar nada.

Se o perfil não tem as respostas, a única mudança possível é responder às perguntas.

## 4. Preparar a cópia isolada

Só quando há o que mudar. Rode `git fetch origin`. A branch da mudança é `profile/<AAAA-MM-DD>-<nome-curto>`, a partir de `origin/main`.

**Procurar.** Antes de criar qualquer coisa, procure uma mudança de perfil em andamento: veja as branches `profile/*`, locais e remotas (`git branch -a --list "*profile/*"`), e as cópias isoladas (`git worktree list`). Só contam branches cujo nome, sem o `remotes/origin/` das remotas, começa com `profile/`. Para cada branch achada, rode `gh pr list --head <branch> --state all --json number,state`: com pull request mesclado (`MERGED`), a mudança terminou e não conta. Se a sessão já está na cópia de uma branch `profile/`, é dela que se trata. Havendo uma em andamento, diga à pessoa, em uma frase, o que ela é (o nome curto, e se já foi enviada para revisão) e pergunte se quer retomá-la ou começar outra.

**Retomar.** Se a sessão está na cópia de uma mudança (`change/` ou `light/`) ou sem branch, saia dela antes de criar ou de entrar na cópia, como no caso da sessão na cópia de uma mudança, abaixo. Se a branch não tem cópia isolada, crie a cópia para essa branch, sem criar outra (`git worktree add <pasta> <branch>`). Entre nela como o `change` faz: com a ferramenta `EnterWorktree`, passando a pasta no parâmetro `path`, ou com `cd <pasta>` se a ferramenta não estiver disponível ou recusar. Siga do ponto em que parou: gravada e sem pull request, passo 9 ou 10 (9, se o registro de decisão ainda não existe); pull request aberto, a espera do passo 10. Se a branch achada não tem nada gravado, reuse-a em vez de criar outra. Quando a sessão está numa cópia criada pelo aplicativo (a branch começa com `claude/`) e a branch vazia não tem cópia isolada, vale esta regra, não a de renomear, abaixo: troque para a branch vazia nessa mesma pasta (`git switch <branch>`), atualize-a com `git merge --ff-only origin/main` e deixe a branch `claude/` sem uso.

- Sessão numa cópia criada pelo aplicativo (a branch começa com `claude/`): renomeie com `git branch -m profile/<AAAA-MM-DD>-<nome-curto>` e confira que ela parte de `origin/main`: se estiver atrás, `git merge --ff-only origin/main`; se tiver commits próprios, pare e pergunte à pessoa, em palavras simples, o que são.
- Sessão na cópia de uma mudança (a branch começa com `change/` ou `light/`, ou a cópia está sem branch): saia dela e volte à pasta principal do projeto (a primeira linha de `git worktree list`) com `ExitWorktree`, mantendo a cópia, ou com `cd`, sem remover a cópia, e crie a cópia do perfil como no caso seguinte.
- Nos demais casos, crie a cópia isolada com `superpowers:using-git-worktrees`, a partir de `origin/main`, na branch do perfil.

Daqui em diante, trabalhe e rode todos os comandos dentro dessa cópia: assim a diferença é calculada sobre o perfil da versão principal.

Se a conversa terminar daqui em diante sem gravar nada (nada muda, a mudança bloquearia ou a pessoa não aprova), diga que nada foi gravado nem será entregue, e que a cópia fica onde está, vazia, e será reaproveitada na próxima vez. Não remova branches nem cópias.

## 5. Perguntar

Uma pergunta de cada vez. O que a pessoa decide vira as opções que você passa ao comando nos passos seguintes (a "mudança").

- **Resposta.** Rode `scripts/checks/profile questions` e repita à pessoa o texto da pergunta e os rótulos das opções como estão, sem reescrever. O valor a registrar é o que vem entre colchetes, e a chave é a que vem entre parênteses: `--set <chave>=<valor>`. Uma pergunta que traz a linha "Só se pergunta quando ..." só entra na conversa quando a condição vale; quando não vale, o kit preenche a resposta sozinho. Quando uma resposta muda e a condição de uma pergunta condicional passa a valer, pergunte essa também e passe a resposta no mesmo comando: sem isso o kit mantém a resposta que ele mesmo preencheu. Se a resposta da pessoa não couber em nenhuma opção, diga qual opção você entendeu e por quê, e só registre com a confirmação dela. Pergunte só o que a pessoa pediu para mudar: se o pedido sugere que outra resposta ficou desatualizada, não a pergunte de novo; depois de mostrar a diferença (passo 6), diga em uma frase qual resposta pode ter mudado e por quê, e deixe a pessoa decidir se quer mudá-la também. Se quiser, faça a pergunta dela como está no kit, uma de cada vez, e mostre a diferença de novo. Para completar um perfil sem respostas, pergunte as onze, uma a uma, e junte todas num único comando; se a pessoa completa as respostas de um projeto antigo que já está em piloto ou além e guarda dados de pessoas, pergunte também se já existe dado real (o `dados_reais` ficaria `false` sem aviso).
- **Estágio.** Mostre as quatro descrições e pergunte em qual o projeto está: Rascunho (ninguém usa além de quem está construindo), Piloto (poucas pessoas conhecidas usam, sabendo que é teste), Lançado (aberto ao público a que se destina), Operado (alguém depende disto no dia a dia e há compromisso de continuidade). O valor é `--set estagio=<rascunho|piloto|lancado|operado>`. Quem avança o estágio é a pessoa: você pode sugerir, mas nunca avance por conta própria. Ao avançar para piloto ou além num projeto que guarda dados de pessoas, pergunte também se já existe dado real; o valor é `--set dados_reais=true` ou `--set dados_reais=false`.
- **Dado real.** Pergunte se já existe dado real de pessoas no sistema; o valor é `--set dados_reais=true` ou `--set dados_reais=false`. Regra de dados de pessoas ou de exigência legal (componentes F-priv e F-reg) só pode ser adiada enquanto não há dado real. Quando a pessoa declara dado real (sozinho ou junto com o avanço de estágio) e o `show` lista um adiamento desses, a mudança leva também `--retirar <regra>` para ele, e você diz à pessoa que esse adiamento termina com a mudança, porque já existe dado real.
- **Adiar uma regra.** Rode `scripts/checks/profile rules`, deixe a pessoa escolher a regra pelo nome (só regra de componente pode ser adiada: nunca as de base (`F-base-n`) nem as do kit (`K-nn`)), e pergunte o motivo e até quando vale o adiamento (AAAA-MM-DD). Reserve já o caminho do registro de decisão, `docs/adr/<próximo número>-perfil-<nome-curto>.md` (o número tem quatro dígitos: `0001` quando `docs/adr/` não existe ou está vazia, senão o seguinte ao maior que existe; a pasta é criada junto com o registro): ele vai na opção `--motivo`. A mudança é `--adiar <regra> --motivo <caminho> --vence <AAAA-MM-DD>`.
- **Retirar um adiamento.** A mudança é `--retirar <regra>`, com o identificador que o `show` mostra.

## 6. Mostrar a diferença

Rode `scripts/checks/profile diff <mudança>`, com as opções do passo 5. Se a saída for "Nada muda", diga isso à pessoa e termine aqui, sem gravar, como diz o passo 4.

Mostre, em linguagem de negócio: o que liga e desliga, o que cada componente passa a exigir, o que passa a bloquear e o que deixa de bloquear. Chame cada regra pelo nome, sem o código: o código não diz nada à pessoa. Diga que as regras sem script são conferidas pelo verificador na próxima mudança, e que uma regra que já bloqueia e não está cumprida impede a entrega até ser cumprida ou adiada.

Se a saída tiver o bloco "Conferido por script, bloquearia agora": explique à pessoa o que precisa ser feito antes e pare aqui, sem gravar, como diz o passo 4; a mudança não teria como ser entregue. Ofereça as saídas que o próprio bloco diz (por exemplo, fazer primeiro a mudança de fundação com `/nocode-sdd:change`, ou não avançar o estágio agora) e a de escolher outra mudança. Só ofereça adiar a regra citada se ela for de componente; nunca uma de base (`F-base-n`) nem do kit (`K-nn`), que o comando recusa.

Se o comando recusar a mudança (sai com código 1 ou 2 e uma frase sobre a mudança), diga a frase em linguagem de negócio, ajuste a mudança com a pessoa, volte ao passo 5 e rode de novo: nada foi danificado. O perfil só está danificado se o `show` ou o `check` do passo 2 já tinham apontado o problema, antes de qualquer mudança; nesse caso, siga a regra da última versão salva.

## 7. Aprovação

Pergunte em uma frase, por exemplo: "É isso que você quer mudar no perfil? Se sim, eu registro a mudança." Sem o "sim" da pessoa, nada é gravado: se ela quiser outra coisa, volte ao passo 3; se não quiser mudar nada, termine aqui, como diz o passo 4.

## 8. Gravar

Com o "sim", avise a pessoa de que o aplicativo vai pedir uma confirmação para alterar o perfil do projeto, que o clique dela é o registro da aprovação e que, se ela negar, nada é gravado. Depois leia `docs/profile.toml` com a ferramenta de ler arquivos, para que a de escrever não recuse sobrescrever um arquivo que você não leu, e rode `scripts/checks/profile render <mudança>`, com as mesmas opções do passo 6, e grave o conteúdo impresso, inteiro, em `docs/profile.toml`, numa gravação só, pela ferramenta de escrever arquivos. Nunca grave por redirecionamento de saída: o clique só aparece na ferramenta.

Em seguida rode `scripts/checks/profile show` e confira que o gravado é o aprovado. Se não for, pare e diga à pessoa o que aconteceu.

## 9. Registro de decisão

Escreva `docs/adr/<próximo número>-perfil-<nome-curto>.md` (o mesmo caminho reservado no passo 5, no caso de um adiamento), em pt-BR, com: um resumo de negócio, o que mudou, a diferença mostrada no passo 6 e o motivo, nas palavras da pessoa.

## 10. Entregar

Nesta ordem:

1. `scripts/check`. Se falhar, siga o que está depois da lista; não avance.
2. `git add docs/profile.toml docs/adr` e um commit em pt-BR.
3. `git push -u origin profile/<AAAA-MM-DD>-<nome-curto>`.
4. `gh pr create`, com título e descrição em linguagem de negócio.
5. Espere a verificação automática terminar no commit que você enviou. Acompanhe pelo que o aplicativo oferecer para o pull request; sem isso, `gh pr checks --watch`. Antes de mesclar, confira uma vez com `gh pr checks` que o resultado é desse commit. Se ainda não houver verificações, espere cerca de dez segundos e confira de novo, até seis vezes. Se continuar sem nenhuma, diga à pessoa que a verificação automática não começou, não mescle e pare: `/nocode-sdd:profile` de novo retoma a espera.
6. Tudo verde: `gh pr merge --squash`. Algo vermelho: siga o que está depois da lista e não mescle.
7. Depois do merge: `git fetch origin` e, se a pasta principal do projeto estiver na `main` e sem alterações pendentes, `git pull --ff-only` nela, para a pessoa ver o resultado.

Se `scripts/check` falhar ou se as verificações voltarem vermelhas: diga à pessoa, em linguagem de negócio, o que bloqueou, e ofereça duas saídas. Corrigir e enviar de novo: se a causa está no projeto e não no perfil, é uma mudança para `/nocode-sdd:change`, e a mudança do perfil espera. Ou desistir: com o "sim" dela, cancele a entrega (`gh pr close`, se já houver pull request), e a versão principal fica como estava. Nunca mescle com verificação vermelha.

Se a verificação de segredos reprovar por um valor que já foi tirado dos arquivos (ele ficou num commit anterior da branch): diga ao dono do projeto que o valor precisa ser trocado no serviço de onde veio, porque já foi enviado ao GitHub. Depois refaça a branch a partir de `origin/main` com um commit só, com o conteúdo atual (`git fetch origin`, `git reset --soft "$(git merge-base origin/main HEAD)"` e um novo commit), e envie-a de novo com `git push --force-with-lease`. Depois do envio forçado, volte à espera da verificação automática da lista acima, agora sobre o commit novo, e diga à pessoa, em uma frase, que a branch da entrega foi refeita com um commit só. Nunca crie `.gitleaks.toml` nem `.gitleaksignore` para a verificação passar.

Termine dizendo à pessoa, em linguagem de negócio, o que mudou no perfil e o que passa a valer na próxima mudança.
