# ADR 0015: trilha leve para ajustes e correções

Data: 2026-12-16. Estado: aceito. Design aprovado pelo autor na mesma data; entra na versão 0.3.1. Adianta parte da fase 6 do [plano de trabalho](../design/plano-de-trabalho.md) e substitui, na [seção 03 do design](../design/v1/03-ciclo-por-mudanca.md), as trilhas trivial e bugfix.

## Resumo de negócio

Até a 0.3.0, trocar o texto de um botão custava o mesmo que criar uma funcionalidade: conversa de design, critérios, duas aprovações por clique e um verificador. A partir da 0.3.1, ajuste pequeno e correção seguem um caminho curto. O agente faz, mostra funcionando e entrega depois do ok da pessoa, dado na conversa. O que cria ou muda o que o sistema faz continua no ciclo completo.

## Contexto

- A fase 4 fechou com o ciclo completo validado, mas o autor ainda não usava o plugin num projeto seu. A cerimônia única para qualquer pedido era o maior obstáculo ao uso diário.
- O design previa duas trilhas para a fase 6: trivial (só o ok na entrega) e bugfix (gate 2, com o teste do defeito congelado como aceite). Estavam atrás da fase 5 e das specs vivas, das quais não dependem.
- O kit já aceitava entregas fora de `change/*`: o `verify --entrega` só exige o gate 2 da branch `change/<id>`, e em qualquer branch confere o aceite congelado e o relatório dos testes. É o caminho que as branches `profile/` e `kit/` usam.

## Abordagens consideradas

| Abordagem | A favor | Contra |
|---|---|---|
| Uma trilha leve só, para ajustes e correções, sem gates nem revisor (escolhida) | Uma regra simples de explicar; não exige mudança nos guards; cabe em instruções | A correção perde o revisor e o registro por clique |
| Duas trilhas, como no design: ajuste leve e correção com gate 2 | Correção com evidência conferida por quem não a construiu | Exige congelamento sem gate 1, `approvals.toml` e arquivamento próprios da correção; mantém quase toda a cerimônia para o pedido mais frequente depois de entregar |
| Trilha leve só para ajustes | Menor risco | Um defeito de uma linha continuaria no ciclo completo |

## Decisão

1. A triagem do `change` classifica o pedido. **Ajuste** é texto, aparência ou documentação; **correção** é algo já aprovado que não funciona. Os dois seguem a trilha leve. O agente diz qual trilha escolheu e por quê, e a pessoa pode trocar pelo ciclo completo. Na dúvida, vale o ciclo completo. O comando é o mesmo: a pessoa não precisa saber que há duas trilhas.
2. A branch é `light/<AAAA-MM-DD>-<nome-curto>`, sem identificador numerado nem pasta em `changes/`. Motivo: o número existe para ligar critérios, testes e aprovações, que aqui não há; a data evita nome repetido, como nas branches `profile/`.
3. A correção começa por um teste que reproduz o defeito e pela causa (R-03 e R-04). O teste fica com os testes do projeto, não em `tests/acceptance/`, que os guards reservam às mudanças com gate 1.
4. Antes do ok, `scripts/check`, `scripts/test` e `scripts/accept` passam, e a pessoa vê funcionando. A entrega é a mesma lista do ciclo completo, do pull request em diante, e só entra com a verificação do GitHub verde.
5. O ok é dado na conversa e não é gravado por clique. A descrição do pull request é o registro. Alternativa descartada: um estágio novo no `approve`, que exigiria um arquivo de aprovações e um guard para um pedido que, por definição, não muda o que foi aprovado.
6. O pedido volta ao ciclo completo quando cria ou muda comportamento aprovado, pede dependência nova ou altera arquivo de regras e verificações. O que já foi feito fica como consulta, fora da entrega: o pull request, se houver, é fechado, e a branch passa a se chamar `reference/...`, para não ser confundida com trabalho em andamento. Quando um teste de aceite teria de mudar, o agente para e diz que esta versão não permite, em vez de mandar a pessoa a um ciclo completo que também seria barrado (ver os limites).
7. Depois do merge, a cópia é solta da branch (`git switch --detach origin/main`). Motivo: o `status` lista cópias pela branch, e assim a entrega some da lista sem um detector próprio, como o que a atualização do kit precisou.
8. Projeto com kit anterior à 0.3.1 não tem a seção "Trilha leve" no protocolo. Nele, o `change` segue o ciclo completo e sugere a atualização. Motivo: o protocolo do projeto é a regra que o agente lê em toda sessão, e duas regras contrárias dariam comportamento imprevisível.

## Limites conhecidos

- A classificação é do agente, e nenhum guard a confere. Uma mudança de comportamento tratada como ajuste entra sem os dois gates. O que segura é a frase que anuncia a trilha, a demonstração antes do ok, os aceites já congelados e a regra de que a dúvida vai para o ciclo completo.
- Ninguém além de quem construiu confere a correção. Se isso se mostrar caro no uso, o revisor pode voltar só para correções.
- As regras dos componentes do perfil que dependem do revisor, e os sinais de perfil desatualizado, não são conferidos nesta trilha. Ficam para a próxima mudança do ciclo completo.
- O `status` lista o ajuste pela cópia isolada. Se a cópia some e a branch fica, ele não a mostra; a triagem a encontra, porque consulta as branches e os pull requests.
- O teste de aceite de uma mudança já entregue continua sem poder ser alterado, nem pelo ciclo completo (decisão D16 do [plano da fase 2](../design/v1/plano-fase-2.md)). A trilha leve não resolve isso, e um projeto em uso deve esbarrar nesse limite cedo.
- Os testes do repositório conferem o texto das instruções, o `verify` e o `status`. A trilha ainda não foi percorrida por um agente num projeto real nem no aplicativo.

## O que não muda

O ciclo completo, os dois gates, os guards, o revisor e a verificação do GitHub ficam como estavam. A fundação continua sendo a primeira mudança de todo projeto, seja qual for o pedido.
