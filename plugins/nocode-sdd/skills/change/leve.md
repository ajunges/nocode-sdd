# Trilha leve: ajustes e correções

Este arquivo substitui os passos 3 a 10 do comando `change` quando a triagem escolhe a trilha leve: siga-o inteiro, na ordem. As regras gerais do comando continuam valendo. Aqui não há pasta em `changes/`, critérios de aceite novos, plano, relatório de revisor nem gates. O que protege o projeto são os testes, o aceite já congelado, os guards e a verificação automática do GitHub, e nada disso é dispensado. Não invoque `superpowers:brainstorming`: o pedido já diz o que fazer, e uma dúvida que muda o resultado vira uma pergunta só, em linguagem de negócio.

## 1. Cópia isolada

A branch se chama `light/<AAAA-MM-DD>-<nome-curto>`, com a data de hoje, e parte de `origin/main`, depois de `git fetch origin`.

- Se a sessão está na cópia de outra mudança, ou numa cópia sem branch, que sobrou de uma entrega, saia dela e volte à pasta principal do projeto (a primeira linha de `git worktree list`) com `ExitWorktree`, mantendo a cópia, ou com `cd`.
- Se a sessão já está numa cópia criada pelo aplicativo (a branch começa com `claude/`), renomeie com `git branch -m light/<AAAA-MM-DD>-<nome-curto>` e traga-a para a versão principal com `git merge --ff-only origin/main`. Se ela tiver commits próprios, pare e pergunte à pessoa, em palavras simples, o que são.
- Senão, crie a cópia com `superpowers:using-git-worktrees`, sem pedir consentimento nem perguntar onde.

Para retomar um ajuste ou uma correção em andamento, entre na cópia da branch, como a triagem diz; se a branch não tem cópia isolada, crie uma para ela, sem criar outra branch (`git worktree add <pasta> <branch>`). Veja em que ponto parou com `git status`, `git log origin/main..HEAD` e `gh pr list --head <branch> --state all --json number,state`. Se o `state` é `MERGED`, falta só o fim do passo 4.

## 2. Fazer

Altere só o que foi pedido.

Na correção, nesta ordem:

1. Escreva um teste que reproduz o defeito, junto dos testes do projeto e nunca em `tests/acceptance/`, e veja-o falhar. Se o defeito não se reproduz, pergunte à pessoa o que ela fez e o que apareceu, em vez de corrigir por suposição.
2. Encontre a causa com `superpowers:systematic-debugging` e guarde-a em uma frase, para contar à pessoa.
3. Corrija e veja o teste passar.

## 3. Conferir e mostrar

Rode `scripts/check`, `scripts/test` e `scripts/accept`. Os três têm de passar.

Mostre o projeto funcionando, pelo comando ou endereço da seção "Como rodar" do `README.md`. Diga, em linguagem de negócio, o que mudou, qual era a causa (na correção) e o que não foi testado. Peça o ok em uma frase, por exemplo: "Está como você queria? Se sim, eu entrego."

Sem o ok da pessoa, nada é enviado. Se ela pedir um acerto, volte ao passo 2; se o acerto não couber nesta trilha, veja o fim deste arquivo.

## 4. Entregar

1. `git add -A` e um commit em pt-BR.
2. `git push -u origin light/<AAAA-MM-DD>-<nome-curto>`.
3. Leia o arquivo `entrega.md`, na mesma pasta deste, e siga dos itens 4 a 7. O parágrafo sobre a verificação de segredos também vale. Não há arquivamento a desfazer nem aprovação a reabrir: se a correção de algo vermelho exige mudar um teste de aceite ou um documento aprovado, siga o fim deste arquivo. A descrição do pull request é o registro desta trilha: o pedido, o que mudou, a causa e o teste (na correção), e que a pessoa viu funcionando e deu o ok.
4. Depois do merge, rode `git switch --detach origin/main` na cópia: ela deixa de aparecer como trabalho em andamento. Não apague a branch nem a cópia.

Termine dizendo à pessoa, em linguagem de negócio, o que foi entregue e como ver.

## Quando volta ao ciclo completo

Pare e volte assim que perceber uma destas, mesmo no meio do trabalho:

- o pedido cria ou muda um comportamento aprovado, em vez de fazer funcionar o que já foi aprovado;
- é preciso uma dependência nova;
- é preciso alterar um arquivo de regras e verificações (`AGENTS.md`, `CLAUDE.md`, `.claude/`, `.githooks/`, `scripts/`, `.github/`, `docs/product.md`, `components.toml`).

Diga à pessoa, em uma frase, por que o pedido precisa das duas aprovações. O que já existe serve só de consulta: grave num commit e, se há pull request aberto, feche-o com `gh pr close`. Renomeie a branch com `git branch -m reference/<AAAA-MM-DD>-<nome-curto>`, para ela não contar como trabalho em andamento, solte a cópia com `git switch --detach origin/main` e volte à triagem, como mudança nova no ciclo completo.

## Quando um teste de aceite teria de mudar

Pare. O teste de aceite de uma mudança já entregue é o que a pessoa aprovou, e nesta versão ele não pode ser alterado, nem pelo ciclo completo: não volte à triagem por isso e não procure outro jeito. Diga à pessoa, em linguagem de negócio, o que ela tinha aprovado, que o pedido contraria isso e que esta versão ainda não permite trocar. Pergunte se ela prefere um ajuste que respeite o aprovado ou deixar o pedido de fora. Se ficar de fora, guarde o que existe como no ciclo completo, acima: commit, pull request fechado, branch renomeada e cópia solta.
