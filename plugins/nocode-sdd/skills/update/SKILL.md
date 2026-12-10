---
name: update
description: Atualiza o plugin NoCode SDD e leva as proteções novas a um projeto já criado, numa entrega revisada pela pessoa. Só roda quando a pessoa invoca.
disable-model-invocation: true
---

# Atualizar o plugin e as proteções do projeto

Projetos criados por uma versão anterior do plugin não ganham as proteções novas sozinhos: elas moram em cópias que o `setup` fez dentro do projeto. Este comando atualiza o plugin e leva a versão atual das proteções ao projeto, como uma entrega comum: numa cópia isolada, com a aprovação da pessoa antes de gravar e a verificação automática do GitHub antes de juntar. Quem calcula e grava as proteções é o `kit-update`, script do plugin; você o roda, traduz o que ele conta e conduz a entrega.

Regras que valem do início ao fim:

- A pessoa não programa. Fale em linguagem de negócio, faça uma pergunta de cada vez e nunca faça pergunta técnica: o que é técnico é decisão sua, explicada em uma frase. Termo de ferramenta (commit, branch, merge, pull request, nome de comando ou de biblioteca) não vai para a pessoa sozinho: diga o que aquilo faz por ela.
- Antes de qualquer passo em que o aplicativo vai pedir a confirmação da pessoa, diga qual será o pedido, por quê, e o que acontece se ela negar: nada é gravado e você fica aguardando a próxima mensagem dela. Se ela negar, não repita o pedido; pergunte o que ela quer mudar.
- Quando uma proteção recusar uma ação, diga à pessoa, sem jargão, o que foi recusado e o que resolve. Nunca procure outro jeito de fazer a ação recusada.
- A área protegida em que o aplicativo roda os comandos não é uma proteção do projeto. Mande os comandos sempre para dentro dela primeiro. Quando ela bloquear um comando, seja uma leitura ou escrita (a mensagem costuma dizer que a operação não é permitida), seja o acesso à rede (a mensagem costuma dizer que o endereço não pôde ser alcançado), avise a pessoa, em uma frase, de que o aplicativo pode pedir a confirmação dela, e rode o mesmo comando de novo fora da área protegida. Costuma acontecer com o `claude plugin`, com o `gh`, com o `git fetch`, com o `git push`, com a troca de branch, com o `git pull` na pasta principal do projeto, com o `git config` e com a verificação do passo 9. Nunca peça à pessoa que rode um comando no lugar disso.
- Se um passo falhar, pare e diga o que falhou. Não avance sobre ele.
- O `kit-update` sai com 0 quando deu certo. Na saída 1, a pasta não é um projeto NoCode SDD, o arquivo de configuração das proteções está inválido, um arquivo não pôde ser lido, ou o projeto está num kit mais novo que o plugin instalado: repasse a frase que o comando imprimiu, em linguagem de negócio, e pare. Na saída 2 o comando foi chamado errado: confira o que você digitou.

## 1. Conferir as pré-condições

Confirme, com a busca de arquivos, que existem `docs/profile.toml` e `AGENTS.md` na pasta da sessão, e leia no perfil a forma de entrega. O projeto precisa entregar pelo GitHub (`entrega = "github"` e um remoto `origin`: `git remote get-url origin`).

Sem `docs/profile.toml`: diga que a pasta não é um projeto preparado com `/nocode-sdd:setup` e pare. Projeto que entrega só neste computador, ou sem o remoto no GitHub: diga que esta atualização passa pelo GitHub e que o projeto precisa estar lá antes; pare.

## 2. Deixar o plugin em dia

Anote a versão instalada (`claude plugin list --json`). Rode, nesta ordem, `claude plugin marketplace update nocode-sdd` e depois `claude plugin update nocode-sdd@nocode-sdd`. A ordem importa: sem atualizar o catálogo antes, o plugin responde que já está na última versão.

Depois dos dois comandos, leia de novo a versão instalada (`claude plugin list --json`) e a versão que esta sessão carregou, em `"${CLAUDE_PLUGIN_ROOT}/.claude-plugin/plugin.json"` (campo `version`), com a ferramenta de ler arquivos. Se o plugin foi atualizado agora (a versão instalada mudou, ou o comando disse que atualizou) ou se a versão instalada é diferente da carregada (outra sessão já atualizou o plugin, e esta ainda roda o `kit-update` antigo): diga à pessoa que o aplicativo só carrega o plugin novo numa sessão nova, que ela abra uma e digite `/nocode-sdd:update` de novo, e pare. Se as duas são iguais e nada foi atualizado, siga.

## 3. Prévia

Rode `git fetch origin` e depois `"${CLAUDE_PLUGIN_ROOT}/scripts/kit-update" plan --dest <pasta principal do projeto>`, na forma do passo 7. A pasta é a primeira linha de `git worktree list`, escrita por extenso no lugar do marcador, sem `~` nem variável; o `plan` só lê, não grava nada.

Se a saída começa por `Nada muda.` e a pasta principal está na `main`, sem alteração pendente (`git status --porcelain` nela não imprime nada) e igual a `origin/main` (`git rev-list --count HEAD...origin/main` nela dá `0`): diga à pessoa que o projeto já está em dia e termine, sem criar nada. Se vierem blocos depois do `Nada muda.` ("Arquivos que não são do kit" ou "Entradas do carimbo ignoradas"), conte-os em uma frase.

Em qualquer outro caso (a prévia lista mudanças, ou a pasta principal está em outra branch, com alterações ou fora de compasso com o GitHub), siga para o passo 4: a prévia lê a pasta principal, que pode não ser a versão principal do GitHub, e quem decide é o `plan` da cópia, no passo 5.

## 4. Preparar a cópia isolada

A branch da atualização é `kit/<versão nova>`, a partir de `origin/main`; a versão nova é a que a prévia mostra em "Kit desta atualização" (se a prévia disse `Nada muda.`, a versão do plugin, lida como no passo 2).

**Procurar.** Antes de criar qualquer coisa, procure uma atualização em andamento: veja as branches `kit/*`, locais e remotas (`git branch -a --list "*kit/*"`), e as cópias isoladas (`git worktree list`). Só contam branches cujo nome, sem o `remotes/origin/` das remotas, começa com `kit/`. Para cada branch achada, rode `gh pr list --head <branch> --state all --json number,state`: com pull request mesclado (`MERGED`), a atualização terminou e não conta. Se a sessão já está na cópia de uma branch `kit/`, é dela que se trata. Havendo uma em andamento, diga à pessoa, em uma frase, o que ela é (a versão, e se já foi enviada para revisão) e pergunte se quer retomá-la ou começar outra.

**Retomar.** Se a sessão está na cópia de uma mudança (`change/`), saia dela antes de entrar na cópia, como no caso da sessão na cópia de uma mudança, abaixo. Se a branch não tem cópia isolada, crie a cópia para essa branch, sem criar outra (`git worktree add <pasta> <branch>`). Entre nela com a ferramenta `EnterWorktree`, passando a pasta no parâmetro `path`, ou com `cd <pasta>` se a ferramenta não estiver disponível ou recusar. Se a cópia já tem a pasta `.githooks` (a atualização já foi aplicada), rode nela `git config core.hooksPath .githooks`: essa configuração não vem junto com a cópia, e o guard de encerramento reprovaria o fim da sessão sem ela. Rode o passo 5 dentro dela: o `plan` mostra o que ainda falta nas proteções e, se nada falta, o passo 5 confere o que ainda há por entregar; a retomada segue dali (se só falta a gravação das ligações ou do arquivo de instruções, o passo 8; se tudo está gravado e sem pull request, o passo 9 ou 10; com o pull request aberto, a espera do passo 10). Se a branch achada não tem nada gravado, reuse-a em vez de criar outra. Quando a sessão está numa cópia criada pelo aplicativo (a branch começa com `claude/`) e a branch achada não tem cópia isolada, troque para ela nessa mesma pasta (`git switch <branch>`), atualize-a com `git merge --ff-only origin/main` e deixe a branch `claude/` sem uso.

- Sessão numa cópia criada pelo aplicativo (a branch começa com `claude/`): renomeie com `git branch -m kit/<versão nova>` e confira que ela parte de `origin/main`: se estiver atrás, `git merge --ff-only origin/main`; se tiver commits próprios, pare e pergunte à pessoa, em palavras simples, o que são.
- Sessão na cópia de uma mudança (a branch começa com `change/`): saia dela e volte à pasta principal do projeto com `ExitWorktree`, mantendo a cópia, ou com `cd`, sem remover a cópia, e crie a cópia da atualização como no caso seguinte.
- Nos demais casos, crie a cópia isolada com `superpowers:using-git-worktrees`, a partir de `origin/main`, na branch `kit/<versão nova>`.

Daqui em diante, trabalhe e rode todos os comandos dentro dessa cópia.

Se a conversa terminar daqui em diante sem aplicar nada (a pessoa não aprova, ou a confirmação do passo 7 é negada), diga que nada foi aplicado nem será entregue, e que a cópia fica onde está, vazia, e será reaproveitada na próxima vez. Não remova branches nem cópias.

## 5. Mostrar o plano

Rode `"${CLAUDE_PLUGIN_ROOT}/scripts/kit-update" plan --dest .` dentro da cópia, que parte da versão principal do GitHub.

Se a saída começa por `Nada muda.`, as proteções da cópia estão em dia, mas isso só encerra a conversa quando também não há nada por entregar. Confira, na cópia: `git status --porcelain` (alteração pendente), `git log origin/main..HEAD --oneline` (commit à frente de `origin/main`) e `gh pr list --head <branch> --state all --json number,state` (pull request da branch).

- Sem alteração pendente, sem commit à frente e sem pull request aberto, ou com o pull request já mesclado (`MERGED`): diga que já está em dia e termine, como diz o passo 4. Se vierem blocos depois do `Nada muda.` ("Arquivos que não são do kit" ou "Entradas do carimbo ignoradas"), conte-os em uma frase.
- Com algo por entregar, não diga que está em dia: é uma atualização já aplicada que falta entregar. Com alteração pendente, ou com commit e sem pull request, siga para o passo 9 (conferir) e depois o 10. Com o pull request aberto, vá direto à espera do passo 10.

Se a saída não começa por `Nada muda.`, repasse em linguagem de negócio, nesta ordem:

1. O bloco "O que esta atualização traz", como está, sem reescrever.
2. Em uma frase, quantos arquivos das proteções mudam (some os blocos de arquivos novos, que mudam e que saem).
3. Se houver o bloco "Alterados à mão", diga quais arquivos são e que eles serão substituídos pelos do kit, perdendo o que alguém mudou neles. Linha marcada "(será removido)": o arquivo deixa de existir no projeto.
4. Os blocos "Ligações das proteções" e "AGENTS.md", em uma frase cada: as ligações dizem ao aplicativo quando rodar as proteções, e o arquivo de instruções do agente passa a importar o protocolo do projeto, mantendo o que é do projeto.

Se vier "Entradas do carimbo ignoradas" ou "Arquivos que não são do kit", conte em uma frase que o comando deixou esses itens como estão e que a verificação vai apontar o que for preciso.

## 6. Aprovação

Pergunte em uma frase, por exemplo: "É isso que você quer atualizar nas proteções? Se sim, eu aplico e entrego para revisão." Sem o "sim" da pessoa, nada é aplicado: termine aqui, como diz o passo 4.

## 7. Aplicar

Com o "sim", avise a pessoa de que o aplicativo vai pedir uma confirmação para aplicar a atualização, que o clique dela é o registro da aprovação e que, se ela negar, nada muda.

Antes de qualquer comando que grava ou apaga, confira onde está: rode `git rev-parse --show-toplevel` e `git branch --show-current`. A pasta tem de ser a da cópia da atualização (a que você entrou no passo 4) e a branch tem de começar por `kit/`. Se não bater, não rode o comando: volte para a cópia, como no passo 4, e confira de novo; se ainda não bater, pare e diga à pessoa, em palavras simples, que a atualização não foi aplicada. Esta conferência vale também antes de cada desfazer (`git restore .` e `git clean -fd`), aqui e nos passos 8 e 9. Motivo: esses comandos agem na pasta atual, e a pasta do shell pode ter voltado à principal.

Depois rode, sozinho e dentro da área protegida:

```
"${CLAUDE_PLUGIN_ROOT}/scripts/kit-update" apply --dest .
```

A forma vale para os quatro comandos do `kit-update` (`plan`, `apply`, `settings` e `agents`): o comando vai com o caminho do plugin já escrito por extenso (o que este texto mostra no lugar da variável do plugin), entre aspas, como primeira palavra, sem variável (`$`), sem `sh`, `uv run`, `cd`, `&&`, pipe nem redirecionamento, e sem mais nada na linha; a pasta de `--dest` também vai por extenso, sem `~` nem variável. Qualquer outra forma é negada pelo aplicativo, e é essa forma que permite ao plugin reconhecer o `apply` e pedir a confirmação.

Se o aplicativo negar o comando sem ter perguntado à pessoa (a mensagem diz que o comando roda sozinho, que o modo de permissão atual não mostra o aviso, ou que falta o `uv`), não é decisão da pessoa: repasse a instrução da mensagem em palavras simples (por exemplo, trocar o modo de permissão) e pare, sem tentar outra forma do comando. Quando falta o `uv`, a instrução é instalar o `uv`; essa é a exceção à regra de nunca pedir à pessoa que rode um comando. Siga quando ela disser que instalou.

Confirmação negada (a pessoa clicou em negar): nada foi gravado. Diga isso, como diz o passo 4, e termine.

Na saída 3 (falha ao gravar), siga a frase de como desfazer que o comando imprimiu (`git restore .` e, para os arquivos novos que ficaram, `git clean -fd`), só dentro da cópia da atualização e depois de conferir onde está; diga à pessoa que nada foi entregue e pare.

Deu certo: ligue as verificações de commit desta cópia com `git config core.hooksPath .githooks`. Elas passam a valer assim que a cópia ganha o `.githooks` do kit, e o guard de encerramento reprovaria o fim da sessão sem elas. Em seguida leia a saída do `apply`: se ela trouxe o bloco `Falta`, siga para o passo 8; senão, para o 9.

## 8. Completar

Só se a saída do passo 7 trouxe o bloco `Falta`. Faça o que o bloco pede, um item de cada vez.

**Ligações das proteções.** Antes, avise a pessoa de que o aplicativo pode pedir mais uma confirmação, desta vez para alterar a configuração das proteções do projeto, e que, se ela negar, nada é gravado. Leia o arquivo de configuração das proteções do projeto com a ferramenta de ler arquivos e rode, na forma do passo 7, sozinho na linha:

```
"${CLAUDE_PLUGIN_ROOT}/scripts/kit-update" settings --dest .
```

Grave a saída, inteira e sem alterar, em `.claude/settings.json` da cópia, numa gravação só, pela ferramenta de escrever arquivos. Nunca grave por redirecionamento: o clique só aparece na ferramenta.

**Instruções do agente (`AGENTS.md`).** Antes, avise a pessoa de que o aplicativo pode pedir mais uma confirmação, desta vez para alterar o arquivo de instruções do agente, e que, se ela negar, nada é gravado. Diga também, em palavras simples, o que sai (o texto antigo do protocolo de trabalho, que passa a morar num arquivo próprio do projeto) e o que fica (o título, o propósito e o que é do projeto). Rode, na forma do passo 7, sozinho na linha:

```
"${CLAUDE_PLUGIN_ROOT}/scripts/kit-update" agents --dest .
```

Reescreva o arquivo pela ferramenta de escrever arquivos, mantendo o título, o propósito e o que for do projeto, tirando o texto antigo do protocolo e pondo no lugar o que o comando imprimiu, sem alterar.

Confirmação negada em qualquer um dos dois: confira onde está (`git rev-parse --show-toplevel` e `git branch --show-current`, como no passo 7), desfaça com `git restore .` e `git clean -fd`, só dentro da cópia da atualização, e diga à pessoa que nada mudou.

## 9. Conferir

Rode `scripts/check` dentro da cópia. Se passar, siga.

Se uma verificação que a atualização trouxe reprovar algo que já estava no projeto: conte à pessoa o que é, em palavras simples, e ofereça duas saídas. Ajuste de documento (uma seção que falta, um link quebrado) é corrigido aqui, no mesmo pull request da atualização. O que for mudança de comportamento do sistema não é: desfaça a atualização (confira onde está, com `git rev-parse --show-toplevel` e `git branch --show-current`, como no passo 7, e então `git restore .` e `git clean -fd`, só dentro da cópia) e diga que o conserto vai por `/nocode-sdd:change`, antes de tentar atualizar de novo.

## 10. Entregar

Nesta ordem:

1. `git add -A` e um commit em pt-BR.
2. `git push -u origin kit/<versão nova>`.
3. `gh pr create`, com título e descrição em linguagem de negócio.
4. Espere a verificação automática terminar no commit que você enviou. Acompanhe pelo que o aplicativo oferecer para o pull request; sem isso, `gh pr checks --watch`. Antes de mesclar, confira uma vez com `gh pr checks` que o resultado é desse commit. Se ainda não houver verificações, espere cerca de dez segundos e confira de novo, até seis vezes. Se continuar sem nenhuma, diga à pessoa que a verificação automática não começou, não mescle e pare: `/nocode-sdd:update` de novo retoma a espera.
5. Tudo verde: `gh pr merge --squash`. Algo vermelho: siga o que está depois da lista e não mescle.
6. Depois do merge: `git fetch origin` e, se a pasta principal do projeto estiver na `main` e sem alterações pendentes, `git pull --ff-only` nela, para a pessoa ver o resultado.

Ao retomar, pule o que já foi feito: sem alteração pendente, não há o que gravar; com a branch já enviada, pule o envio; com o pull request já aberto (`gh pr list --head kit/<versão nova> --state open`), pule o `gh pr create`.

Se o `git push` for recusado porque a conta do GitHub neste computador não tem a permissão `workflow` (a atualização traz o arquivo que roda as verificações automáticas, e o GitHub exige essa permissão para enviá-lo): explique à pessoa, em palavras simples, que falta uma autorização a mais para enviar esse arquivo, peça o "sim" dela e só então rode `gh auth refresh -s workflow` (abre o navegador para ela confirmar); depois tente o envio de novo.

Se `scripts/check` falhar ou se as verificações voltarem vermelhas: diga à pessoa, em linguagem de negócio, o que bloqueou, e ofereça duas saídas. Corrigir e enviar de novo, se a causa é um ajuste de documento (passo 9). Ou desistir: com o "sim" dela, cancele a entrega (`gh pr close`, se já houver pull request), e a versão principal fica como estava; a cópia fica onde está, e da próxima vez que a pessoa invocar `/nocode-sdd:update` o passo 4 a encontra e pergunta se quer retomá-la. Nunca mescle com verificação vermelha.

Se a verificação de segredos reprovar por um valor que já foi tirado dos arquivos (ele ficou num commit anterior da branch): diga ao dono do projeto que o valor precisa ser trocado no serviço de onde veio, porque já foi enviado ao GitHub. Depois refaça a branch a partir de `origin/main` com um commit só, com o conteúdo atual (`git fetch origin`, `git reset --soft "$(git merge-base origin/main HEAD)"` e um novo commit), e envie-a de novo com `git push --force-with-lease`. Depois do envio forçado, volte à espera da verificação automática da lista acima, agora sobre o commit novo, e diga à pessoa, em uma frase, que a branch da entrega foi refeita com um commit só. Nunca crie `.gitleaks.toml` nem `.gitleaksignore` para a verificação passar.

## 11. Encerrar

Diga à pessoa, em linguagem de negócio, o que passou a valer no projeto (use o bloco "O que esta atualização traz" do passo 5). Peça que abra uma sessão nova na pasta do projeto: as proteções ligadas pela configuração só valem a partir de uma sessão nova, e `/nocode-sdd:status` mostra se tudo ficou ligado.
