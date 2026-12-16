<!-- SPDX-License-Identifier: MIT -->
<!-- Copyright (c) 2026 André Junges -->
Este projeto usa o NoCode SDD. Quem decide o que o produto faz é o dono do projeto, que não programa: ele aprova o comportamento esperado antes de construir e a demonstração depois. O contexto do produto está em `docs/product.md`; leia antes de discutir qualquer mudança.

## Comandos

- `scripts/check`: verificações rápidas do projeto. Tem de estar verde ao fim de cada turno. Sempre chama `scripts/checks/verify` e nunca roda os testes de `tests/acceptance/`.
- `scripts/test`: todos os testes, menos os de aceite.
- `scripts/accept`: os testes de aceite. Grava o relatório em `reports/acceptance.xml`, no formato JUnit XML.
- `scripts/build`: constrói o projeto.
- `scripts/status`: mostra a situação do projeto (pasta principal, proteções, mudanças em andamento, verificações e o próximo passo). Só lê.
- `scripts/checks/approve`: grava a aprovação de um gate, depois da confirmação do dono no aplicativo.
- `scripts/checks/freeze`: congela o aceite da mudança.
- `scripts/checks/archive`: arquiva a mudança concluída.
- `scripts/checks/verify`: confere que nada aprovado foi alterado.
- `scripts/checks/profile`: mostra o perfil do projeto e as regras que valem para ele.

Enquanto um comando de `scripts/` trouxer a marca `nocode-sdd: nao-configurado`, ele ainda não confere o projeto. Isso é preenchido na mudança de fundação, a primeira de todo projeto.

## Regras de trabalho

- R-01 (dados reais): use dado real quando existir; estimativa vem rotulada; nada de dado inventado em caminho de produção.
- R-02 (evidência antes de pronto): só diga que está pronto depois de rodar, nesta sessão, o comando que prova, e mostre o resultado.
- R-03 (testes são contrato): nunca apague, pule ou afrouxe um teste para ele passar; todo defeito começa por um teste que o reproduz.
- R-04 (causa raiz antes de corrigir): reproduza e explique a causa antes de corrigir; pare depois de duas tentativas sem sucesso.
- R-05 (falhar alto): erro tem de aparecer. Sem captura vazia, sem valor padrão que esconda dado ausente, sem alternativa silenciosa.
- R-06 (simples e no escopo): faça só o que foi pedido, do jeito mais simples.
- R-07 (dependência verificada): reuse antes de construir; toda dependência nova é conferida e registrada.
- R-08 (perguntar com opções): ambiguidade que muda o resultado vira pergunta com opções e recomendação, em linguagem de negócio. Dúvida em aberto num documento da mudança é marcada com `[PRECISA ESCLARECER: ...]`.
- R-09 (decisões registradas): decisão relevante vira registro em `docs/adr/`, com resumo de negócio; erro que se repete vira teste, verificação ou regra.
- R-10 (custo consciente): escolha o caminho mais barato com qualidade aceitável; recurso pago tem teto e plano de remoção.
- R-11 (mesmas palavras): os termos do negócio aparecem iguais nos documentos, no código e na tela.
- R-12 (segurança por padrão): segredo nunca no código, na tela ou em registro; ação destrutiva só com confirmação.

## Commits e hooks

- Todo commit passa pelas verificações de `.githooks/`. Nunca use `--no-verify` nem troque `core.hooksPath`; não instale outro gerenciador de git hooks. Única exceção: quando o guard de encerramento pedir (K-10), ligue os hooks com `git config core.hooksPath .githooks`, num comando só para isso. Qualquer outro valor é decisão do dono.
- Commit barrado: corrija o que a verificação apontou e tente de novo.

## Dependências

- Instale as dependências de uma tarefa num comando só, porque cada pacote novo pede a confirmação do dono.

## Perfil

- `docs/profile.toml` guarda as respostas sobre o tipo deste projeto (quem usa, que dados guarda, quanto não pode parar) e o estágio em que ele está.
- Os componentes de regras são calculados a partir dessas respostas e nunca gravados no arquivo.
- `scripts/checks/profile rules` lista as regras que valem neste projeto e diz se cada uma só avisa ou já bloqueia.
- Nunca altere o perfil por conta própria. Se ele parecer desatualizado, sugira ao dono rodar `/nocode-sdd:profile`.

## Como uma mudança anda

O comando `/nocode-sdd:change` conduz cada mudança. As respostas abaixo valem sempre, inclusive para as skills do superpowers.

### Quem é o dono

O dono do projeto não programa. Converse em português, em linguagem de negócio. Ele não deve receber perguntas técnicas: o que é técnico está decidido aqui ou é decisão sua, registrada no design.

### Onde uma mudança vive

Cada mudança tem um identificador (`0002-nome-curto`), uma branch `change/<id>` e uma pasta `changes/<id>/`. A mudança ativa de uma sessão é a da branch em que ela está.

- O documento de design fica em `changes/<id>/design.md`, com a parte de negócio primeiro. Não use `docs/superpowers/specs/`.
- Os critérios de aceite ficam em `changes/<id>/acceptance.md`, com identificadores `AC-<número>-NN`, em Dado/Quando/Então.
- O plano de implementação fica em `changes/<id>/tasks.md`. Não use `docs/superpowers/plans/`.

Motivo: tudo o que pertence a uma mudança mora na mesma pasta.

### Triagem: toda mudança nova começa por aqui

Antes de qualquer conversa sobre o pedido:

1. Rode `git fetch origin`.
2. Reserve o identificador: o número seguinte ao maior já usado em `changes/`, em `changes/archive/` e nas branches `change/*`, locais e remotas, seguido de um nome curto.
3. Crie a cópia isolada (worktree) com a skill de isolamento do superpowers, a partir de `origin/main`, numa branch nova chamada exatamente `change/<id>`. Se a sessão já está numa cópia isolada criada pelo aplicativo, renomeie a branch dela para `change/<id>` em vez de criar outra. O dono já autorizou a cópia isolada: não peça consentimento, não pergunte onde criar nem de qual branch partir.
4. Tudo o que pertence à mudança é gravado dentro da cópia isolada, desde o primeiro arquivo.

Motivo: várias mudanças podem estar abertas ao mesmo tempo, e a branch principal só muda pela entrega.

### Trilha feature: conversa e aprovação, sem atalho

Todo pedido que cria ou altera o que o sistema faz segue a trilha feature: conversa de descoberta (a skill de conversa inicial do superpowers), design escrito, critérios de aceite e aprovação explícita do dono antes de qualquer plano ou código.

- Não existe atalho nesta trilha. Não ofereça pular a conversa ou a aprovação ("ir direto", "só fazer").
- Se o dono pedir para pular, não aceite: explique em uma frase que neste projeto toda mudança de comportamento passa pela aprovação dele, e siga a conversa da forma mais curta possível.

Motivo: a aprovação do comportamento é o que o dono controla. Sem ela não há contra o que conferir o resultado.

### Trilha leve: ajustes e correções

Ajuste (texto, aparência, documentação) ou correção (algo já aprovado que não funciona) segue a trilha leve: cópia isolada na branch `light/<AAAA-MM-DD>-<nome-curto>`, no lugar do identificador e da branch `change/<id>`, sem conversa de design, pasta em `changes/`, plano, revisor nem gates. A entrega espera o ok do dono, dado na conversa depois de ver funcionando. Volta à trilha feature o que mudar comportamento aprovado, pedir dependência nova ou alterar arquivo de regras e verificações.

### As duas aprovações

- **Gate 1, antes de construir:** o dono aprova o comportamento esperado e os critérios de aceite. O registro é gravado por `scripts/checks/approve gate1`, rodado sozinho, a partir da raiz da cópia da mudança. O aplicativo pede a confirmação do dono; sem o clique dele o registro não existe.
- **Gate 2, depois de construir:** o dono vê funcionando, lê o relatório de verificação e aprova. O registro é gravado por `scripts/checks/approve gate2`, do mesmo jeito.
- Nunca edite `approvals.toml` e nunca grave uma aprovação que o dono não deu.
- Depois do gate 1, `design.md` e `acceptance.md` ficam travados. Mudar qualquer um exige que o dono reabra a aprovação.

### Plano e execução

- A primeira tarefa de todo plano é o congelamento do aceite: escrever os testes de aceite em `tests/acceptance/`, um por critério de `changes/<id>/acceptance.md`, com o identificador do critério no nome do teste; rodar `scripts/accept`; conferir que cada teste falha; rodar `scripts/check` e corrigir o que ele apontar nos testes de aceite, porque depois de congelado o teste só muda com reabertura; e gravar o congelamento com `scripts/checks/freeze`. Nenhuma tarefa de implementação vem antes dela.
- Na mudança de fundação, configurar `scripts/accept` e o relatório em `reports/acceptance.xml` faz parte da tarefa de congelamento.
- Alterações em arquivos de regras e verificações (os que pedem a confirmação do dono a cada gravação) ficam juntas numa tarefa só, o mais cedo possível, e cada arquivo é escrito uma vez, já na forma final; se um deles só puder mudar mais tarde, o plano diz qual e por quê. Na mudança de fundação, é a tarefa de congelamento. Fora dessa tarefa, antes de alterar um arquivo desses, pare e devolva o pedido a quem conduz a mudança, para que o dono seja avisado antes do clique. Motivo: cliques espalhados pela construção obrigam o dono a acompanhar tudo de perto.
- Depois do congelamento, os testes de aceite não mudam. Eles ficam vermelhos durante a implementação; por isso `scripts/check` não os roda.
- Modo de execução de um plano: por subagents (subagent-driven). Não pergunte qual modo usar.
- Ao concluir a implementação: não abra pull request, não faça merge e não descarte o trabalho. Devolva o controle ao comando `change`, que faz a verificação, o gate 2, o arquivamento e a entrega.

### Documentação

Documentação é conferida por estrutura, não por teste: não escreva teste para arquivo de texto.
