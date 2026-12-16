# Triagem da mudança

Este arquivo é o corpo do passo 2 do comando `change`: siga-o inteiro antes de seguir para o passo que ele indicar.

**Mudanças abertas.** Antes de reservar qualquer coisa, rode `git fetch origin` e veja as branches `change/*`, locais e remotas (`git branch -a --list "*change/*"`), e as cópias isoladas (`git worktree list`). Uma mudança `change/<id>` está aberta enquanto `git ls-tree --name-only origin/main changes/archive/` não lista uma pasta terminada em `-<id>`. Mudança terminada (já mesclada) não está em andamento. Branches `profile/*` são mudanças de perfil, do `/nocode-sdd:profile`: não entram nesta triagem nem na conversa com a pessoa, e uma delas sem nada gravado é uma sobra vazia, deixada de propósito. Procure também as branches `light/*`, locais e remotas (`git branch -a --list "*light/*"`): cada uma é um ajuste ou uma correção, em andamento enquanto `gh pr list --head <branch> --state all --json number,state` não mostra um pull request mesclado (`MERGED`) ou fechado (`CLOSED`). Em andamento, conta como mudança aberta nas regras abaixo, com ou sem cópia isolada, e se retoma pelo `leve.md`, na mesma pasta deste arquivo, não pela tabela.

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
- Ajuste (texto, aparência, documentação) ou correção (algo já aprovado que não funciona): trilha leve, sem as duas aprovações. Diga em uma frase que vai por ela e por quê; a pessoa pode trocar pelo ciclo completo. Leia o arquivo `leve.md`, na mesma pasta deste, e siga-o inteiro: ele substitui o resto deste arquivo e os passos 3 a 10. Se o protocolo do projeto não tem a seção "Trilha leve", as proteções do projeto são anteriores a ela: siga o ciclo completo e sugira `/nocode-sdd:update` em uma frase.
- Qualquer outra: ciclo completo (a trilha feature do protocolo), com as duas aprovações. Na dúvida entre as duas trilhas, é esta. Siga abaixo.

Se a sessão está na cópia de outra mudança, terminada ou ainda aberta, ou numa cópia sem branch, saia dela e volte à pasta principal do projeto (a primeira linha de `git worktree list`) com `ExitWorktree`, mantendo a cópia, ou com `cd`, sem remover a cópia antiga. Reserve o identificador pela regra do protocolo do projeto. Se a sessão já está numa cópia isolada criada pelo aplicativo (a branch começa com `claude/`): renomeie com `git branch -m change/<id>`. Depois confira que ela parte de `origin/main`: se estiver atrás, `git merge --ff-only origin/main`; se tiver commits próprios, pare e pergunte à pessoa, em palavras simples, o que são.

Senão, crie a cópia isolada como o protocolo do projeto manda (invoque `superpowers:using-git-worktrees`), a partir de `origin/main`, na branch `change/<id>`. Daqui em diante, trabalhe e rode todos os comandos dentro dessa cópia.
