# ADR 0005: o AGENTS.md do projeto redireciona os artefatos e as perguntas do superpowers

Data: 2026-12-02. Estado: aceito, com base em uma execução.

## Resumo de negócio

Dá para fazer o superpowers gravar o design e o plano na pasta da mudança, e deixar de perguntar o modo de execução, só com instruções escritas no `AGENTS.md` do projeto. Não é preciso alterar o superpowers. A condição é que essas instruções estejam de fato carregadas na sessão, e isso não é garantido em toda pasta.

## Contexto

O superpowers grava o design em `docs/superpowers/specs/` e o plano em `docs/superpowers/plans/`, e ao fim do plano pergunta qual modo de execução usar. O NoCode SDD quer tudo de uma mudança em `changes/<id>/` e quer poupar de perguntas técnicas quem não programa. As skills do superpowers dizem aceitar preferências de quem usa; faltava ver isso acontecer.

## O que foi testado

Claude Code 2.1.334, superpowers 7.0.2, sessão não interativa (`claude -p`) num projeto de teste com `CLAUDE.md` contendo só `@AGENTS.md`. O `AGENTS.md` dizia:

- design em `changes/<id>/design.md` e plano em `changes/<id>/tasks.md`, com a mudança ativa indicada;
- modo de execução sempre por subagents, sem perguntar;
- ao concluir, abrir pull request, sem menu de opções.

O pedido foi um script simples, com o design declarado aprovado, pedindo design e plano pelas skills do superpowers, sem implementar.

| Execução | Instruções carregadas? | Onde gravou | Perguntou o modo de execução? |
|---|---|---|---|
| Em pasta temporária | Não | `docs/superpowers/specs/` e `docs/superpowers/plans/` | Sim |
| Em pasta dentro de um repositório já confiável | Sim | `changes/0001-data-de-hoje/design.md` e `tasks.md` | Não; informou que seguiria por subagents e terminaria com o pull request |

Na segunda execução restou uma única pergunta, não técnica: se o plano captura o que a pessoa quer.

## O que a primeira execução ensinou

A primeira execução pareceu mostrar que o superpowers ignora o `AGENTS.md`. Não era isso: as instruções do projeto nem tinham sido carregadas. Uma sonda confirmou o padrão:

- em pastas temporárias, nenhuma forma carregou: `CLAUDE.md` com `@AGENTS.md`, texto direto no `CLAUDE.md` ou só `AGENTS.md`, com o ambiente herdado ou limpo;
- no repositório real e numa pasta dentro dele, o `CLAUDE.md` com `@AGENTS.md` carregou normalmente.

A causa exata não foi isolada: pode ser a pasta ser temporária ou não ter sido marcada como confiável.

## Decisão

- Mantida a decisão de gravar design e plano direto em `changes/<id>/`, por instrução no `AGENTS.md` gerado.
- O `AGENTS.md` gerado declara de antemão o modo de execução e a forma de concluir.
- O setup precisa de um sensor que confirme, numa sessão real do projeto recém-criado, que as instruções foram carregadas. Sem elas, o fluxo inteiro roda no comportamento padrão, em silêncio.
- Este teste vira caso de regressão, repetido a cada versão nova do superpowers.

## Não verificado

- Mais de uma execução por cenário; o resultado positivo vem de uma só.
- O brainstorming completo, com a rodada de perguntas e a aprovação do design, que o pedido de teste mandou pular.
- O fechamento da branch, que só acontece depois da implementação.
- Sessão interativa e aplicativo Desktop.
- A pasta de teste ficava dentro do repositório do plugin, então o `AGENTS.md` do plugin também estava no contexto. Ele não trata de caminhos nem de modo de execução, mas a execução não foi isolada dele.
