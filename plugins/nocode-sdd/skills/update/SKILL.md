---
name: update
description: Atualiza o plugin NoCode SDD e leva as proteções novas a um projeto já criado, numa entrega revisada pela pessoa. Só roda quando a pessoa invoca.
disable-model-invocation: true
---

# Atualizar o plugin e as proteções do projeto

Projetos criados por uma versão anterior do plugin não ganham as proteções novas sozinhos: elas moram em cópias que o `setup` fez dentro do projeto. Este comando atualiza o plugin e leva a versão atual das proteções ao projeto, como uma entrega comum: cópia isolada, aprovação da pessoa antes de gravar, verificação automática do GitHub antes de juntar. O `kit-update`, script do plugin, calcula e grava; você o roda, traduz o que ele conta e conduz a entrega.

Regras que valem do início ao fim:

- A pessoa não programa. Fale em linguagem de negócio, uma pergunta por vez, nunca técnica: o que é técnico é decisão sua, explicada em uma frase. Termo de ferramenta (commit, branch, merge, pull request, nome de comando ou de biblioteca) não vai à pessoa sozinho: diga o que faz por ela.
- Antes de qualquer passo em que o aplicativo vai pedir a confirmação da pessoa, diga qual será o pedido, por quê, e o que acontece se ela negar: nada é gravado e você aguarda a mensagem seguinte. Se negar, não repita o pedido: pergunte o que ela quer mudar.
- Quando uma proteção recusar uma ação, diga à pessoa, sem jargão, o que foi recusado e o que resolve; nunca procure outro jeito de fazer a ação.
- A área protegida em que o aplicativo roda os comandos não é uma proteção do projeto. Rode os comandos primeiro dentro dela. Quando ela bloquear um comando (leitura ou escrita: a mensagem costuma dizer que a operação não é permitida; rede: que o endereço não pôde ser alcançado), avise a pessoa, em uma frase, de que o aplicativo pode pedir a confirmação dela, e rode o mesmo comando fora dela. Costuma acontecer com `claude plugin`, `gh`, `git fetch`, `git push`, a troca de branch, o `git pull` na pasta principal, o `git config`, a remoção da cópia e a verificação do passo 9. Nunca peça à pessoa que rode um comando por você.
- Se um passo falhar, pare e diga o que falhou.
- **Conferência de lugar.** Antes de qualquer comando que grava, apaga ou desfaz (o `apply`, `git restore .`, `git clean -fd`, e o `git add -A` com o commit do passo 10), rode `git rev-parse --show-toplevel` e `git branch --show-current`: a pasta tem de ser a da cópia da atualização (a que você entrou no passo 4) e a branch tem de começar por `kit/`. Se não bater, não rode o comando: volte à cópia, como no passo 4, e confira de novo; se ainda não bater (a pasta do shell pode ter voltado à principal), pare e diga à pessoa, em palavras simples, que a atualização não foi aplicada nem entregue.
- O `kit-update` sai com 0 quando deu certo. Na saída 1, a pasta não é um projeto NoCode SDD, o arquivo de configuração das proteções está inválido, um arquivo não pôde ser lido ou é link simbólico, o projeto está num kit mais novo que o plugin instalado, ou o `apply` foi chamado fora de uma branch `kit/`: repasse a frase que o comando imprimiu, em linguagem de negócio, e pare. Na saída 2 o comando foi chamado errado: confira o que digitou.

## 1. Conferir as pré-condições

Confirme, com a busca de arquivos, que existem `docs/profile.toml` e `AGENTS.md` na pasta da sessão, e leia no perfil a forma de entrega: o projeto precisa entregar pelo GitHub (`entrega = "github"` e um remoto `origin`: `git remote get-url origin`).

Sem `docs/profile.toml`: diga que a pasta não é um projeto preparado com `/nocode-sdd:setup` e pare. Entrega só neste computador, ou sem remoto no GitHub: diga que esta atualização passa pelo GitHub, que o projeto precisa estar lá antes, e pare.

## 2. Deixar o plugin em dia

Anote a versão instalada (`claude plugin list --json`). Rode, em ordem, `claude plugin marketplace update nocode-sdd` e depois `claude plugin update nocode-sdd@nocode-sdd`: sem atualizar o catálogo antes, o plugin responde que já está na última versão.

Depois, leia de novo a versão instalada (`claude plugin list --json`) e a que esta sessão carregou, em `"${CLAUDE_PLUGIN_ROOT}/.claude-plugin/plugin.json"` (campo `version`), com a ferramenta de ler arquivos. Se o plugin foi atualizado agora (a versão instalada mudou ou o comando disse que atualizou) ou a versão carregada é mais velha que a instalada (outra sessão já atualizou o plugin, e esta ainda roda o `kit-update` antigo): diga à pessoa que o aplicativo só carrega o plugin novo numa sessão nova: que abra uma e digite `/nocode-sdd:update` de novo, e pare. Se a carregada é igual à instalada, ou mais nova (plugin carregado de uma pasta de desenvolvimento), e nada foi atualizado, siga.

## 3. Prévia

Rode `git fetch origin` e `"${CLAUDE_PLUGIN_ROOT}/scripts/kit-update" plan --dest <pasta principal do projeto>`, na forma do passo 7. A pasta é a primeira linha de `git worktree list`, escrita por extenso no lugar do marcador, sem `~` nem variável e, se for o caso, entre aspas simples (passo 7); o `plan` só lê.

Se a saída começa por `Nada muda.` e a pasta principal está na `main`, sem alteração pendente (`git status --porcelain` nela não imprime nada) e igual a `origin/main` (`git rev-list --count HEAD...origin/main` nela dá `0`): diga à pessoa que o projeto já está em dia e termine, sem criar nada. Blocos depois do `Nada muda.` ("Arquivos que não são do kit", "Entradas do carimbo ignoradas"): conte-os em uma frase.

Em qualquer outro caso (mudanças na lista, ou pasta principal em outra branch, com alterações ou fora de compasso com o GitHub), siga para o passo 4: a prévia lê a pasta principal, e quem decide é o `plan` da cópia (passo 5).

## 4. Preparar a cópia isolada

A branch da atualização é `kit/<versão nova>`, a partir de `origin/main`; a versão nova é a que a prévia mostra em "Kit desta atualização" (se a prévia disse `Nada muda.`, a versão do plugin, lida como no passo 2).

**Sair de uma mudança.** Se a sessão está na cópia de uma mudança (a branch começa com `change/` ou `light/`, ou a cópia está sem branch), saia antes de tudo: volte à pasta principal com `ExitWorktree`, mantendo a cópia, ou com `cd`.

**Procurar.** Antes de criar algo, procure uma atualização em andamento: as branches `kit/*`, locais e remotas (`git branch -a --list "*kit/*"`), e as cópias isoladas (`git worktree list`). Só contam as cujo nome, sem o `remotes/origin/`, começa com `kit/`. Para cada branch achada, rode `gh pr list --head <branch> --state all --json number,state`: com pull request mesclado (`MERGED`), a atualização terminou e não conta. Sessão já na cópia de uma branch `kit/`: é dela que se trata. Havendo uma em andamento, diga à pessoa em uma frase o que é (a versão, e se já foi enviada para revisão) e pergunte se quer retomá-la ou começar outra. Se já existe uma branch `kit/<versão nova>` que não é para retomar (pull request mesclado, ou a pessoa quis começar outra), a criação falharia; use `kit/<versão nova>-<AAAA-MM-DD>` (data de hoje; `-2`, `-3` se esse também existir), como o `profile`. `kit/<versão nova>` é, daqui em diante, o nome escolhido.

**Retomar.** Se a branch não tem cópia isolada e a sessão está numa cópia do aplicativo (a branch começa com `claude/`), troque para ela nessa mesma pasta (`git switch <branch>`), atualize-a com `git merge --ff-only origin/main` e deixe a branch `claude/` sem uso. Nos outros casos, entre na cópia da branch (se não existir, crie-a, sem criar outra branch: `git worktree add <pasta> <branch>`) com a ferramenta `EnterWorktree`, passando a pasta no parâmetro `path`, ou com `cd <pasta>` se a ferramenta não estiver disponível ou recusar. Depois do `switch` ou de entrar, rode `git config core.hooksPath .githooks`: a configuração é do repositório inteiro, rodar de novo não faz mal, e sem ela o guard de encerramento reprovaria o fim da sessão. Rode o passo 5 dentro da cópia: ele mostra o que falta nas proteções e o que há por entregar; a retomada segue dali. Branch achada sem nada gravado: reuse-a em vez de criar outra.

**Criar.** Sem atualização a retomar:

- Sessão numa cópia do aplicativo (`claude/`): renomeie com `git branch -m kit/<versão nova>` e confira que ela parte de `origin/main`: se estiver atrás, `git merge --ff-only origin/main`; se tiver commits próprios, pare e pergunte à pessoa, em palavras simples, o que são.
- Nos demais casos, crie a cópia isolada com `superpowers:using-git-worktrees`, a partir de `origin/main`, na branch `kit/<versão nova>`.

Daqui em diante, trabalhe e rode tudo nessa cópia. Se a conversa terminar sem aplicar nada (sem aprovação, ou com a confirmação do passo 7 negada), diga que nada foi aplicado nem será entregue e que a cópia fica onde está, para a próxima vez. Não remova branches nem cópias: só o passo 5 as remove, com tudo em dia.

## 5. Mostrar o plano

Rode, sozinho na linha, `"${CLAUDE_PLUGIN_ROOT}/scripts/kit-update" plan --dest .` dentro da cópia, que parte da versão principal do GitHub.

Se a saída começa por `Nada muda.`, as proteções da cópia estão em dia, mas só encerre se também não há nada por entregar. Confira na cópia: `git status --porcelain` (alteração pendente), `git log origin/main..HEAD --oneline` (commit à frente de `origin/main`) e `gh pr list --head <branch> --state all --json number,state` (pull request).

- Sem alteração pendente, sem commit à frente e sem pull request aberto, ou com o pull request já mesclado (`MERGED`): a cópia e a branch ficaram vazias. Remova só a cópia que você criou ou reaproveitou, nunca a pasta em que a sessão começou (nem a cópia do aplicativo): saia dela para a pasta principal (`ExitWorktree`, mantendo a cópia, ou `cd`), rode `git worktree remove <pasta da cópia>` e depois `git branch -d <branch>`, só se a branch começa por `kit/`. O `-d` só apaga branch já mesclada; se recusar, não insista e diga à pessoa que a branch ficou como estava. Então diga que já está em dia e termine.
- Com algo por entregar (atualização já aplicada), não diga que está em dia. Com alteração pendente, ou com commit e sem pull request, siga para o passo 9 e depois o 10. Com o pull request aberto, vá direto à espera do passo 10.

Se a saída não começa por `Nada muda.`, mas no bloco "Versões" o kit do projeto é igual ao da atualização (o `apply` já gravou o carimbo) e o que falta são só as "Ligações das proteções" ou o "AGENTS.md" em ajuste: vá direto ao passo 8, sem nova aprovação nem novo `apply`. Os blocos "Arquivos que não são do kit" e "Entradas do carimbo ignoradas" não entram nessa conta.

Se traz mais que isso, repasse em linguagem de negócio, nesta ordem:

1. O bloco "O que esta atualização traz", como está, sem reescrever.
2. Em uma frase, quantos arquivos das proteções mudam (some os blocos de novos, que mudam e que saem).
3. O bloco "Alterados à mão", se houver: quais arquivos são e que serão substituídos pelos do kit, perdendo o que alguém mudou neles. Linha "(será removido)": o arquivo deixa de existir.
4. "Ligações das proteções" e "AGENTS.md", uma frase cada: as ligações dizem ao aplicativo quando rodar as proteções, e o arquivo de instruções do agente passa a importar o protocolo, mantendo o que é do projeto.

Conte em uma frase os dois blocos laterais, se vierem: o comando os deixou como estão e a verificação aponta o que for preciso.

## 6. Aprovação

Pergunte em uma frase, por exemplo: "É isso que quer atualizar nas proteções? Se sim, eu aplico e entrego para revisão." Sem o "sim" da pessoa, nada é aplicado: termine aqui, como diz o passo 4.

## 7. Aplicar

Com o "sim", avise a pessoa de que o aplicativo vai pedir uma confirmação para aplicar a atualização, que o clique dela é o registro da aprovação e que, se ela negar, nada muda.

Faça a conferência de lugar (regras acima). Depois rode, sozinho e dentro da área protegida:

```
"${CLAUDE_PLUGIN_ROOT}/scripts/kit-update" apply --dest .
```

A forma vale para os quatro comandos do `kit-update` (`plan`, `apply`, `settings`, `agents`): o comando vai com o caminho do plugin por extenso (o que este texto mostra no lugar da variável), entre aspas duplas, como primeira palavra, sem variável (`$`), sem `sh`, `uv run`, `cd`, `&&`, `;`, pipe nem redirecionamento, e sem mais nada na linha. Dentro da cópia, o destino é `--dest .`; um caminho por extenso (sem `~` nem variável) vai entre aspas simples quando tiver algo além de letras, dígitos e `/ . _ -`. Qualquer outra forma é negada pelo aplicativo: é essa forma que permite ao plugin reconhecer o `apply` e pedir a confirmação.

Se o aplicativo negar o comando sem ter perguntado à pessoa (a mensagem diz que o comando roda sozinho, que o modo de permissão atual não mostra o aviso, ou que falta o `uv`), não é decisão da pessoa: repasse a instrução da mensagem em palavras simples (por exemplo, trocar o modo de permissão) e pare, sem tentar outra forma do comando. Quando falta o `uv`, a instrução é instalar o `uv` no painel Terminal do aplicativo, com o comando que a mensagem traz; essa é a exceção à regra de nunca pedir à pessoa que rode um comando. Siga quando ela disser que instalou.

Confirmação negada: nada foi gravado. Diga isso e termine, como diz o passo 4.

Na saída 3 (falha ao gravar), siga a frase de como desfazer que o comando imprimiu (`git restore .` e, para os arquivos novos que ficaram, `git clean -fd`), só dentro da cópia da atualização e depois da conferência de lugar; diga à pessoa que nada foi entregue e pare.

Deu certo: ligue as verificações de commit desta cópia com `git config core.hooksPath .githooks`: o guard de encerramento reprovaria o fim da sessão sem elas. Em seguida leia a saída do `apply`: se ela trouxe o bloco `Falta`, siga para o passo 8; senão, para o 9.

## 8. Completar

Só se a saída do passo 7 trouxe o bloco `Falta`, ou se o passo 5 mandou para cá (retomada: os itens são os do plano). Faça o que o bloco pede, um item por vez; ao gravar, use o caminho completo da cópia (a saída de `git rev-parse --show-toplevel` seguida do nome do arquivo), nunca o da pasta principal.

**Ligações das proteções.** Antes, avise a pessoa de que o aplicativo pode pedir mais uma confirmação, desta vez para alterar a configuração das proteções do projeto, e que, se ela negar, nada é gravado. Leia o arquivo de configuração das proteções do projeto com a ferramenta de ler arquivos e rode, na forma do passo 7:

```
"${CLAUDE_PLUGIN_ROOT}/scripts/kit-update" settings --dest .
```

Grave a saída, inteira e sem alterar, em `.claude/settings.json` da cópia, numa gravação só, pela ferramenta de escrever arquivos. Nunca grave por redirecionamento: o clique só aparece na ferramenta.

**Instruções do agente (`AGENTS.md`).** Antes, avise a pessoa de que o aplicativo pode pedir mais uma confirmação, desta vez para alterar o arquivo de instruções do agente, e que, se ela negar, nada é gravado. Diga também, em palavras simples, o que sai (o texto antigo do protocolo de trabalho, que passa a morar num arquivo próprio) e o que fica (o título, o propósito e o que é do projeto). Rode, na forma do passo 7:

```
"${CLAUDE_PLUGIN_ROOT}/scripts/kit-update" agents --dest .
```

Reescreva o arquivo pela ferramenta de escrever arquivos: mantenha o título, o propósito e o que for do projeto, e troque o texto antigo do protocolo pelo que o comando imprimiu, sem alterar.

Confirmação negada em qualquer um dos dois: faça a conferência de lugar, desfaça com `git restore .` e `git clean -fd`, só dentro da cópia da atualização, e diga à pessoa que nada mudou.

## 9. Conferir

Rode `scripts/check` dentro da cópia. Se passar, siga.

Se uma verificação que a atualização trouxe reprovar algo que já estava no projeto, conte à pessoa o que é, em palavras simples, e ofereça duas saídas. Ajuste de documento (seção que falta, link quebrado) é corrigido aqui, no mesmo pull request. Mudança de comportamento do sistema não: desfaça a atualização (faça a conferência de lugar e então `git restore .` e `git clean -fd`, só dentro da cópia) e diga que o conserto vai por `/nocode-sdd:change`, antes de tentar atualizar de novo.

## 10. Entregar

Nesta ordem:

1. Faça a conferência de lugar; depois `git add -A` e um commit em pt-BR.
2. `git push -u origin kit/<versão nova>`.
3. `gh pr create`, com título e descrição em linguagem de negócio.
4. Espere a verificação automática terminar no commit que você enviou. Acompanhe pelo que o aplicativo oferecer; sem isso, `gh pr checks --watch`. Antes de mesclar, confira uma vez com `gh pr checks` que o resultado é desse commit. Sem verificações ainda, espere cerca de dez segundos e confira de novo, até seis vezes. Se continuar sem nenhuma, diga à pessoa que a verificação automática não começou, não mescle e pare: `/nocode-sdd:update` de novo retoma a espera.
5. Tudo verde: `gh pr merge --squash`. Algo vermelho: siga o que está depois da lista e não mescle.
6. Depois do merge: `git fetch origin` e, se a pasta principal do projeto estiver na `main` e sem alterações pendentes, `git pull --ff-only` nela, para a pessoa ver o resultado.

Ao retomar, pule o feito: sem alteração pendente, sem commit; branch já enviada, sem novo envio; pull request já aberto (`gh pr list --head kit/<versão nova> --state open`), sem `gh pr create`.

Se o `git push` for recusado porque a conta do GitHub neste computador não tem a permissão `workflow` (a atualização traz o arquivo das verificações automáticas, e o GitHub a exige para enviá-lo): explique à pessoa, em palavras simples, que falta uma autorização para enviar esse arquivo, peça o "sim" dela e só então rode `gh auth refresh -s workflow` (abre o navegador para ela confirmar; o comando imprime um código: mostre-o à pessoa, que o digita no navegador); depois tente o envio de novo.

Se `scripts/check` falhar ou as verificações voltarem vermelhas: diga à pessoa o que bloqueou e ofereça duas saídas. Corrigir e enviar de novo, se a causa é um ajuste de documento (passo 9). Ou desistir: com o "sim" dela, cancele a entrega (`gh pr close`, se houver pull request); a versão principal fica como estava e a cópia fica onde está: da próxima vez o passo 4 a encontra e pergunta se quer retomá-la. Nunca mescle com verificação vermelha.

Antes do `git reset --soft` e do envio forçado do parágrafo seguinte, faça a conferência de lugar.

Se a verificação de segredos reprovar por um valor que já foi tirado dos arquivos (ele ficou num commit anterior da branch): diga ao dono do projeto que o valor precisa ser trocado no serviço de onde veio, porque já foi enviado ao GitHub. Depois refaça a branch a partir de `origin/main` com um commit só, com o conteúdo atual (`git fetch origin`, `git reset --soft "$(git merge-base origin/main HEAD)"` e um novo commit), e envie-a de novo com `git push --force-with-lease`. Depois do envio forçado, volte à espera da verificação automática da lista acima, agora sobre o commit novo, e diga à pessoa, em uma frase, que a branch da entrega foi refeita com um commit só. Nunca crie `.gitleaks.toml` nem `.gitleaksignore` para a verificação passar.

## 11. Encerrar

Diga à pessoa, em linguagem de negócio, o que passou a valer no projeto (use o bloco "O que esta atualização traz" do passo 5; na retomada com `Nada muda.` ele não existe: conte pela descrição do pull request ou, faltando, pela versão do kit, a do plugin instalado). Peça que abra uma sessão nova na pasta do projeto: as proteções ligadas pela configuração só valem a partir de uma sessão nova, e `/nocode-sdd:status` mostra se tudo ficou ligado.
