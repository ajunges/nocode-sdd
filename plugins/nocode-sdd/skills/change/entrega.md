# Arquivar e entregar

Este arquivo é o corpo do passo 10 do comando `change`: siga-o inteiro, na ordem.

Nesta ordem:

1. `scripts/checks/archive`.
2. `git add -A` e um commit em pt-BR.
3. `git push -u origin change/<id>`.
4. `gh pr create`, com título e descrição em linguagem de negócio.
5. Espere a verificação automática terminar no commit que você enviou. Acompanhe pelo que o aplicativo oferecer para o pull request; sem isso, `gh pr checks --watch`. Antes de mesclar, confira uma vez com `gh pr checks` que o resultado é desse commit. Se ainda não houver verificações, espere cerca de dez segundos e confira de novo, até seis vezes. Se continuar sem nenhuma, diga à pessoa que a verificação automática não começou e não mescle.
6. Tudo verde: `gh pr merge --squash`. Algo vermelho: leia o que falhou, corrija dentro do que foi aprovado, envie e espere de novo. Nunca mescle com algo vermelho. Se a correção exige mudar um teste de aceite ou um documento aprovado, desfaça o arquivamento com `git revert --no-edit <commit do item 2>` (nunca edite nada em `changes/archive/`), explique à pessoa e, com a concordância dela, faça a reabertura: `scripts/checks/approve reabertura congelamento --motivo "<o motivo>"` para um teste de aceite, ou `scripts/checks/approve reabertura gate1 --motivo "<o motivo>"` para o design ou os critérios. Depois volte ao passo 7 (ou ao 3); ao voltar aqui, recomece do item 1 e pule o item 4: o pull request aberto recebe os commits novos.
7. Depois do merge: `git fetch origin` e, se a pasta principal do projeto estiver na `main` e sem alterações pendentes, `git pull --ff-only` nela, para a pessoa ver o resultado entregue na pasta do projeto.

Se a verificação de segredos reprovar por um valor que já foi tirado dos arquivos (ele ficou num commit anterior da branch): diga ao dono do projeto que o valor precisa ser trocado no serviço de onde veio, porque já foi enviado ao GitHub. Depois refaça a branch a partir de `origin/main` com um commit só, com o conteúdo atual (`git fetch origin`, `git reset --soft "$(git merge-base origin/main HEAD)"` e um novo commit), e envie-a de novo com `git push --force-with-lease`. Depois do envio forçado, volte à espera da verificação automática da lista acima, agora sobre o commit novo, e diga à pessoa, em uma frase, que a branch da entrega foi refeita com um commit só. Nunca crie `.gitleaks.toml` nem `.gitleaksignore` para a verificação passar.

Termine dizendo à pessoa, em linguagem de negócio, o que foi entregue e como ver funcionando. Se a mudança era a fundação, lembre que o pedido original dela é o próximo: ofereça começá-lo agora, como mudança nova (passo 2), por uma pergunta na conversa: o pedido é o que a pessoa escreveu, não um texto redigido por você.
