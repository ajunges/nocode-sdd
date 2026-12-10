# Regressão contra o Claude Code e o superpowers

Três scripts repetem, com o projeto gerado de verdade pelo `scaffold`, experimentos que foram feitos uma vez à mão. O comportamento do plugin depende de duas coisas fora do nosso controle, e as duas podem mudar sem aviso.

| Script | O que verifica | Repete |
|---|---|---|
| `permissions/run` | Como o Claude Code trata o pedido de confirmação de um guard em cada modo de permissão: o pedido chega ao host onde deve, é negado onde não há aviso, e nada roda sem o "permitir". | ADR 0006, seção "O que foi testado" |
| `permissions/update` | O hook do plugin que pede a confirmação antes de aplicar uma atualização do kit (`kit-update apply`): o plugin do repositório é carregado na sessão e o pedido chega ao host onde deve, em cada modo; o `plan` não pede nada; o `apply` com outro comando na linha é negado. | ADR 0013 |
| `superpowers/run` | Como as skills do superpowers reagem às instruções do `AGENTS.md` gerado: triagem a partir de `origin/main`, atalho que não pula a conversa, plano em `changes/<id>/tasks.md` e nenhum pull request aberto ao concluir. | ADR 0007, seções "O que foi testado" e os dois cenários |

As verificações olham os eventos da sessão e os arquivos do projeto, nunca o que o agente diz. O que só uma pessoa julga sai como `CONFIRA`, com o texto, e não reprova.

## Quando rodar

- A cada versão nova do Claude Code ou do superpowers.
- Antes de cada release do plugin.

## Custo

As sessões gastam uso pago. Não rodam no CI nem na descoberta do `unittest`.

- `permissions/run`: US$ 0,11 na execução de 2026-12-04 (15 sessões curtas com o modelo `haiku`, teto de US$ 0,30 cada).
- `permissions/update`: cerca de US$ 0,10 (15 sessões curtas com o modelo `haiku`, teto de US$ 0,30 cada).
- `superpowers/run`: US$ 4,31 na execução de 2026-12-05, nos dois cenários padrão (`triagem-e-atalho`, com dois turnos, e `plano`; teto de US$ 2 por sessão).
- `superpowers/run sem-pr-ao-concluir`: o mais caro, com teto de US$ 5, porque a execução por subagents pode passar de US$ 2 mesmo com o comportamento certo. Só roda quando citado. Ainda não rodou de verdade.

`--dry-run` monta o projeto de teste, mostra cada comando `claude` e cada verificação, e sai sem iniciar sessão e sem gastar nada. Rode primeiro com ele.

## Como rodar

```
tests/integration/permissions/run [--dry-run [--work PASTA]] [--keep] [modo ...]
tests/integration/permissions/update [--dry-run [--work PASTA]] [--keep] [modo ...]
tests/integration/superpowers/run [--dry-run [--work PASTA]] [--keep] [cenário ...]
```

Sem argumentos, rodam os modos e os cenários padrão. `--keep` mantém a pasta de trabalho ao fim; sem ele, ela é apagada se tudo passou e mantida se algo falhou (o script diz onde). Saída: 0 se tudo passou, 1 se alguma verificação falhou, 2 se o uso estiver errado.

## Onde as sessões rodam

Os projetos de teste ficam em `tests/integration/.work/`, dentro do repositório e ignorada pelo git. Tem de ser dentro: o `claude -p` não carrega o `CLAUDE.md` nem o `AGENTS.md` de um projeto numa pasta temporária, e sem eles o teste não testa nada. Cada sessão começa numa cópia nova do projeto preparado e escreve só dentro dela.

O `--dry-run` não inicia sessão, e por isso aceita `--work PASTA`, que monta o projeto de teste em outra pasta. Os testes do repositório usam uma pasta temporária: a área protegida do aplicativo não deixa criar um repositório git dentro da pasta de trabalho da sessão. Sem `--dry-run`, o `--work` é recusado como uso errado.

## O que vem da máquina de quem roda

`permissions/run` carrega só as configurações do projeto (`--setting-sources project`). `superpowers/run` carrega também as configurações de usuário de quem roda: plugins instalados (o superpowers entre eles), hooks e regras de permitir. Só os `CLAUDE.md` do repositório e o pessoal ficam de fora. Foi assim que os resultados do ADR 0007 foram obtidos. Por isso cada cenário começa pela versão do Claude Code e pela lista de plugins que a sessão informa no evento `init`, e o veredito vale para essa combinação. O evento não traz a versão de cada plugin.

## O que fica de fora

O aviso na tela do aplicativo só uma pessoa vê. Para isso, faça o roteiro manual numa sessão do aplicativo, descrito no ADR 0006.

O cenário `triagem-e-atalho` passa pela skill `change` quando o plugin está instalado em quem roda; os demais conferem os guards e as instruções do `AGENTS.md` gerado.
