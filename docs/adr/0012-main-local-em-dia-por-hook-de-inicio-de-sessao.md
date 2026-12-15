# ADR 0012: a main da pasta principal acompanha a remota por um guard de início de sessão

Data: 2026-12-08. Estado: aceito. Design aprovado pelo autor na mesma data; entra na versão 0.2.8.

## Resumo de negócio

A pasta principal do projeto é onde a pessoa vê o resultado entregue. Hoje ela só é atualizada quando o agente chega ao último passo da entrega. Se a mescla acontece por outro caminho, a pasta fica para trás sem ninguém notar. A partir desta versão, todo projeto novo traz um guard que, ao abrir ou retomar uma sessão, traz a pasta principal para a versão entregue. Ele não bloqueia, não fala e não avança quando isso sobrescreveria uma alteração que a pessoa deixou pendente.

## Contexto

- As skills `change` e `profile` já rodam `git fetch origin` e `git pull --ff-only` na pasta principal depois do merge. É uma instrução em texto, no último passo da entrega.
- Esse passo não acontece quando a mescla é feita pelo botão do aplicativo ou pelo site do GitHub, quando a sessão é interrompida entre o merge e o passo, ou quando o trabalho foi feito em outro computador. No ADR 0011 (achado 3), o passo foi barrado pela área protegida e sobrou para a pessoa.
- No repositório do próprio plugin, a `main` local chegou a ficar 10 commits atrás da remota sem que nenhuma sessão percebesse, porque as sessões do aplicativo trabalham em cópias criadas a partir da versão remota.
- Pela documentação do Claude Code (páginas de worktrees, settings, sandboxing e hooks, consultadas em 2026-12-08): nas sessões do aplicativo em cópia isolada, a configuração e os hooks do projeto são lidos da pasta principal, e `CLAUDE_PROJECT_DIR` aponta para ela; hooks rodam fora da área protegida; o evento de início de sessão aceita filtrar por origem (`startup`, `resume`, `clear`, `compact`). Se a primeira parte vale como está escrita, os guards de um projeto gerado rodam a versão que está na `main` local, e uma `main` atrasada significa guards atrasados.

## Abordagens consideradas

| Abordagem | A favor | Contra |
|---|---|---|
| Guard de início de sessão no kit: `settings.json` chama `guard start`, que roda o script `start` (escolhida) | Executado pelo aplicativo, não pelo agente; cobre qualquer caminho de mescla na sessão seguinte; testável como os outros guards | Um acesso à rede a cada início de sessão; projetos já criados só recebem com a skill `update` (fase 4) |
| Comando shell direto no `settings.json` | Dispensa o `uv`; uma linha | Sem teste; foge do padrão de um script por guard, pelo invólucro |
| Reforçar o texto das skills (triagem do `change` e do `profile`) | Chega aos projetos existentes pela atualização do plugin | Depende de o agente obedecer, e não cobre sessão que não passa por uma skill |

## Decisão

1. O modelo `settings.json` do kit liga o evento de início de sessão, nas origens `startup` e `resume`, a `scripts/checks/guard start`, com limite de 20 segundos. O hook é síncrono: a pasta principal está em dia antes do primeiro comando da sessão.
2. O script `scripts/checks/start` acha a pasta principal (a primeira de `git worktree list`), e só age se ela estiver na branch `main` e o repositório tiver o remoto `origin`. Então busca a `main` de `origin` (`git fetch`), com limite próprio de 15 segundos (`NOCODE_SDD_START_TIMEOUT`, para os testes), e faz o avanço local (`git merge --ff-only --no-autostash`).
3. Só avanço direto. Quem decide se dá para avançar é o git: se a `main` local tem commits próprios, ou se uma alteração pendente seria sobrescrita, ele recusa e nada muda. Alteração pendente em arquivo que a atualização não toca é preservada, e a pasta avança. O avanço não guarda e reaplica alterações (`--no-autostash`), mesmo que a configuração de git da pessoa peça: reaplicar deixaria marcas de conflito na pasta, em silêncio.
4. Só a busca na rede é interrompida no limite. A gravação dos arquivos nunca é: interrompida no meio, deixaria a pasta travada ou pela metade. O guard espera por ela 3 segundos; se demora mais, ele sai e ela termina sozinha.
5. O guard nunca bloqueia e nunca fala: sai sempre com 0 e sem texto, também sem rede, sem `uv`, fora de um repositório ou com o script ausente. Motivo: é uma conveniência, não uma proteção; e a saída de um hook de início de sessão entra no contexto do agente. A falta do `uv` continua sendo dita pelo guard `pretool`, no primeiro comando.
6. O passo 7 das entregas do `change` e do `profile` fica como está: ele atualiza a pasta na mesma sessão da entrega, e o guard cobre o que escapar dele. As duas regras diferem num ponto: o passo 7 só age com a pasta sem alterações pendentes; o guard deixa o git decidir, e avança quando a alteração pendente não é tocada.
7. Sem `origin` (modo local), o guard não faz nada.

## Limites conhecidos

- Quando o guard não consegue avançar (a `main` local tem commits próprios, a credencial venceu, a rede não responde no limite), ninguém é avisado: é o custo de nunca falar. Mostrar a pasta principal atrasada cabe ao `status`, na fase 4.
- Um arquivo que existe só na pasta principal e é ignorado pelo git é substituído sem aviso se a entrega passar a rastrear um arquivo no mesmo caminho. É o comportamento do git, e vale também para o passo 7 das entregas.
- Se o aplicativo encerra o hook antes do fim, a busca em andamento pode seguir rodando sem limite.

## O que não muda

- Projetos já criados não recebem o guard: os arquivos do kit são copiados no `setup`. A entrega a projetos existentes é da skill `update`, na fase 4.
- A proteção da branch principal e o modo local com o comando `land` continuam na fase 5.

## Revisão independente

Uma revisão do conjunto, antes do commit, apontou dois defeitos, confirmados por execução e corrigidos com teste: o avanço misturava a alteração pendente quando a pessoa tem o autostash ligado no git, e o limite de tempo, ao matar o git durante a gravação, deixava a pasta travada. Daí as decisões 3 e 4.

## Não verificado

- O guard disparando numa sessão do aplicativo. Passou pela suíte do repositório, não por um roteiro.
- A leitura da configuração e dos hooks a partir da pasta principal nas sessões em cópia isolada, e o valor de `CLAUDE_PROJECT_DIR` nelas. É leitura de documentação. O script não depende disso: acha a pasta principal pelo git, a partir da pasta em que o hook roda.
- Quanto a pessoa percebe da espera no início da sessão, em rede lenta.
- Linux, e qualquer máquina além da do autor.

## O que a fase 4 fechou (2026-12-15)

Registrado no [ADR 0013](0013-kit-completo.md).

- **A pasta atrasada passou a ser mostrada.** O `scripts/status` diz quando a pasta principal está atrás do GitHub e por quê (por exemplo, a `main` local tem commits próprios), e o próximo passo manda resolver numa sessão na pasta principal. Visto no aplicativo, na sessão 6 do roteiro.
- **Projetos já criados recebem o guard.** O `/nocode-sdd:update` leva o kit atual, com o guard de início de sessão e a ligação dele no `.claude/settings.json`, a um projeto criado antes da 0.2.8. Feito de verdade no projeto de validação do autor, criado na 0.2.6.
- **O guard disparando numa sessão do aplicativo.** Visto na sessão 6: a `main` da pasta principal avançou até a do GitHub no mesmo segundo em que a sessão começou, e o `status` da sessão a deu em dia.
- **O guard ganhou uma segunda função.** Liga os git hooks da pasta principal quando a configuração local não tem valor (decisão D10 do plano da fase 4).

Continuam como estavam: a busca que pode seguir rodando se o aplicativo encerra o hook (agora no backlog do plano de trabalho); a leitura dos hooks do projeto a partir da pasta principal nas sessões em cópia isolada, que segue sendo leitura de documentação; quanto a pessoa percebe da espera no início da sessão em rede lenta, que segue não verificado; e Linux.
