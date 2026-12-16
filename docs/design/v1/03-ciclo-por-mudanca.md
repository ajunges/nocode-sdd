# 03. Ciclo por mudança

## Princípio

A pessoa aprova intenção e evidência; máquinas aprovam correção técnica. Há dois pontos de aprovação humana, ambos em linguagem de negócio:

- **Gate 1, antes de construir:** o comportamento esperado e os critérios de aceite.
- **Gate 2, depois de construir:** a demonstração de que os critérios foram atendidos.

## Onde uma mudança vive

- Cada mudança tem um identificador sequencial e um nome curto: `0012-exportar-relatorio`.
- Tem uma branch própria, `change/<id>`, criada na triagem. Tudo o que pertence à mudança é gravado nessa branch, desde o primeiro arquivo. A branch principal só muda pela entrega.
- Tem uma pasta própria, `changes/<id>/`.
- A **mudança ativa** de uma sessão é a da branch em que ela está. Nenhum arquivo guarda essa informação.

O número é o seguinte ao maior já usado, considerando as mudanças arquivadas e todas as branches `change/*`, locais e remotas. Dois números iguais criados ao mesmo tempo em máquinas diferentes são detectados na entrega, e a mudança mais nova é renumerada.

## Várias mudanças em paralelo

O projeto pode ter várias mudanças abertas. Cada uma roda numa cópia isolada do repositório (worktree), criada na triagem pela skill de isolamento do superpowers. É o que permite tocar uma correção enquanto outra mudança está em curso.

Consequências para os guards (seção 04): cada guard descobre a qual cópia um arquivo pertence e aplica as regras em relação à raiz dessa cópia; a pasta onde as cópias ficam é exceção à regra de arquivos sensíveis.

Custo desta decisão: mais casos a construir e testar na v1 do que com uma mudança por vez.

## Trilhas

A triagem classifica o pedido. O agente propõe a trilha e a pessoa pode trocar.

| Trilha | Quando | Gates |
|---|---|---|
| Feature | Comportamento novo ou alterado | 1 e 2 |
| Leve | Ajuste que não altera o que o sistema faz (texto, aparência, documentação) ou correção de algo já aprovado que não funciona | Nenhum. Só o ok da pessoa, na conversa, antes da entrega |

## Passos da trilha feature

| Passo | O que acontece | Artefato em `changes/<id>/` |
|---|---|---|
| 1. Triagem | Classifica o pedido, reserva o identificador, cria a branch e a cópia isolada | (pasta) |
| 2. Descoberta | Conversa do superpowers para entender o quê e o porquê, lendo `docs/product.md` | `design.md` |
| 3. Pesquisa | Só quando há dependência nova, serviço externo ou dúvida de mercado | `research.md` |
| 4. Critérios de aceite | Cenários em Dado/Quando/Então, com identificador | `acceptance.md` |
| **Gate 1** | A pessoa aprova comportamento, critérios e riscos | registro em `approvals.toml` |
| 5. Plano | Plano de implementação, pelo superpowers. A primeira tarefa é sempre o congelamento | `tasks.md` |
| 6. Congelamento | Testes de aceite escritos, rodados e vistos falhar, critério a critério | testes em `tests/acceptance/`; registro em `approvals.toml` |
| 7. Implementação | Por subagents, com o ciclo de teste do superpowers | código e testes |
| 8. Verificação | Revisor em contexto limpo | `report.md` |
| **Gate 2** | A pessoa vê funcionando e aprova | registro em `approvals.toml` |
| 9. Arquivamento | No último commit da própria branch, a pasta vai para `changes/archive/AAAA-MM-DD-<id>/` | (pasta movida) |
| 10. Entrega | Com GitHub: merge do pull request, com CI verde. Modo local: ver seção 05 | (merge) |

O arquivamento acontece antes da entrega, dentro da branch da mudança. Motivo: a branch principal só aceita mudança pela entrega, então não há como mover a pasta depois.

## Quem conduz cada passo

O comando `/nocode-sdd:change` é o condutor.

| Passo | Quem faz |
|---|---|
| Triagem, identificador, branch | Comando `change`, com a skill de isolamento do superpowers |
| Descoberta | Skill de conversa do superpowers, invocada pelo `change` |
| Critérios de aceite | Comando `change`, antes de a conversa pedir a aprovação |
| Gate 1 | A pessoa; o registro é gravado por um comando do kit |
| Plano e implementação | Skills de plano e de execução do superpowers |
| Congelamento | Primeira tarefa do plano; o registro é gravado por um comando do kit |
| Verificação | Agent revisor do plugin, invocado pelo `change` |
| Gate 2, arquivamento, entrega | Comando `change`; registros e arquivamento por comandos do kit |

## A descoberta e o gate 1

A skill de conversa inicial do superpowers conduz a descoberta. O documento que ela escreve é o `design.md` da mudança, com a parte de negócio primeiro (o que muda para quem usa, o que fica de fora, riscos) e a parte técnica depois, marcada como decisão do agente. O comando `change` acrescenta o `acceptance.md` antes de a conversa pedir a aprovação. O gate 1 é a aprovação que o próprio superpowers exige, estendida aos critérios de aceite: uma conversa e uma aprovação.

Motivo: a conversa de descoberta é a parte mais difícil de acertar em prosa e é onde o superpowers é mais forte. O que o NoCode SDD acrescenta de próprio são os critérios de aceite congelados, o revisor e os guards.

Alternativa descartada: o comando `change` conduzir a conversa e dispensar a do superpowers por instrução. Exigiria reescrever a conversa e contrariar a instrução mais enfática da dependência.

Depois do gate 1, o `design.md` e o `acceptance.md` ficam travados. A parte técnica evolui no plano (`tasks.md`), não no design. Mudar qualquer um dos dois reabre o gate 1.

Risco aceito: se o superpowers mudar o formato do documento de design, o que é aprovado no gate 1 muda junto. O teste de regressão do ADR 0005 cobre isso.

## Aprovação registrada

### O mecanismo

A aprovação de cada gate é gravada por um comando do kit, que o agente executa. Antes de o comando rodar, o guard faz o aplicativo pedir a confirmação da pessoa, com uma frase que diz o que está sendo aprovado. O registro só existe se a pessoa clicar em permitir. O agente não consegue dar esse clique.

O mesmo vale para arquivos sensíveis fora dos gates: a tentativa de editar o perfil, o `AGENTS.md` ou o kit faz o aplicativo pedir confirmação.

Base: a documentação de hooks do Claude Code (consultada em 2026-12-03) descreve um guard que, em vez de permitir ou negar, pede confirmação à pessoa. Testado em 2026-12-03 (ADR 0006):

- em todos os modos de permissão, o Claude Code repassa o pedido a quem pode responder e não executa o comando sem a resposta. No aplicativo, o aviso foi visto nos modos Manual, Aceitar edições e Automático; falta o Sem permissões. Se em algum modo nenhum aviso aparecer, o guard nega em vez de pedir;
- em execução sem pessoa presente, o comando é negado, que é o comportamento desejado.

Limite conhecido: a proteção vale nas ferramentas que têm esse tipo de confirmação. Em outra ferramenta, o registro continua sendo gravado, mas sem o clique.

### O registro

`changes/<id>/approvals.toml` guarda uma entrada por evento:

```toml
[[registro]]
tipo = "gate1"                 # gate1 | congelamento | gate2 | reabertura
em = 2026-12-03T14:20:00-03:00
[registro.arquivos]            # caminho = sha256 do conteúdo aprovado
"changes/0012-exportar-relatorio/design.md" = "9f2c..."
"changes/0012-exportar-relatorio/acceptance.md" = "41aa..."
```

- **gate1** cobre `design.md` e `acceptance.md`.
- **congelamento** cobre `acceptance.md`, os arquivos de `tests/acceptance/` da mudança e a lista de critérios vistos falhar.
- **gate2** cobre `report.md`.
- **reabertura** anula um gate anterior e diz o motivo.

O arquivo `approvals.toml` só é escrito pelos comandos do kit. Edição direta é negada pelo guard.

### Quando cada arquivo aceita escrita

| Arquivo | Aceita escrita |
|---|---|
| `design.md`, `acceptance.md` | Até o gate 1. Depois, só com reabertura |
| `tests/acceptance/` da mudança | Entre o gate 1 e o congelamento. Depois, só com reabertura |
| `tests/acceptance/` de mudanças arquivadas | Nunca, salvo por uma mudança nova que altere aquele comportamento, com gate 1 próprio |
| `approvals.toml` | Só pelos comandos do kit |

## Congelamento do aceite

É a primeira tarefa de todo plano. O `AGENTS.md` gerado exige isso, e o plano que não começa por ela é recusado pelo sensor K-07. Os cabeçalhos de tarefa do `tasks.md` usam a palavra `Task` (`### Task 1: Congelamento do aceite`), com o resto em português, porque a ferramenta do superpowers que separa as instruções de cada tarefa só reconhece essa palavra; o comando de congelamento aceita as duas formas.

1. Os testes de aceite são escritos, cada um com o identificador do critério no nome.
2. São rodados pelo `scripts/accept`, que emite o relatório no formato JUnit XML.
   Vistos falhar, e antes do congelamento, roda-se o `scripts/check` e corrige-se o que ele apontar nos testes: depois de congelado, o teste só muda com reabertura (ADR 0010).
3. O comando de congelamento lê o relatório e confere, critério a critério, que existe um teste e que ele falhou. Critério sem teste, ou com teste que passa antes de haver implementação, impede o congelamento.
4. O registro é gravado, com os hashes.

Motivo do relatório em formato padrão: quase toda ferramenta de teste o emite, e isso permite conferir cada critério sem conhecer a stack. O custo é configurar o relatório em cada projeto, na mudança de fundação (seção 05).

## Aceite pendente e o guard de encerramento

Durante a implementação, os testes de aceite da mudança ficam vermelhos por definição.

- O guard de encerramento roda `scripts/check` (verificações rápidas), que tem de estar verde sempre.
- Na entrega, `scripts/accept` roda inteiro e todos os critérios têm de estar verdes, os da mudança e os antigos.

Como o relatório identifica cada critério, o guard de encerramento pode também rodar os aceites antigos e ignorar os da mudança ativa. Isso fica como melhoria; na v1 a regressão de um critério antigo é detectada na entrega.

## O que o AGENTS.md gerado responde de antemão

Para a pessoa não receber perguntas técnicas, e para o superpowers não desviar do ciclo:

| Situação no superpowers | Resposta fixada no projeto | Verificado? |
|---|---|---|
| Onde gravar design e plano | `changes/<id>/design.md` e `tasks.md` | Sim (ADR 0005) |
| Qual modo de execução | Por subagents | Sim (ADR 0005) |
| Atalho para pular a conversa e a aprovação | Não existe para a trilha feature | Sim (ADR 0007) |
| Onde criar a cópia isolada e de qual branch partir | Na triagem, a partir da branch principal, com o nome `change/<id>` | Sim (ADR 0007) |
| Primeira tarefa do plano | O congelamento do aceite | Sim (ADR 0007) |
| O que fazer ao concluir | Com GitHub, abrir pull request. Em modo local, usar o comando de entrega do kit. Nunca mesclar por conta própria nem descartar | Parcial (ADR 0005) |

Cada linha verificada vem de uma execução. Os cenários dos ADRs 0005 e 0007 formam o teste de regressão contra o superpowers, repetido a cada versão nova dele.

## Gate 2

O revisor devolve o relatório em linguagem de negócio, e a sessão principal o grava em `report.md` sem alterar (na demonstração, o aplicativo recusou a gravação do `report.md` pelo subagent; ADR 0009, achado 4, decisão do autor de 2026-12-06): o que mudou para quem usa, cada critério de aceite com a evidência tirada do relatório de testes, os arquivos sensíveis alterados, riscos, e o que não foi testado. Achado crítico do revisor impede o gate.

Com o perfil (fase 3), o revisor confere também o projeto inteiro contra as regras dos componentes ligados e contra os sinais de perfil desatualizado (seção 01). A lista de impedimentos é fechada, com seis itens: critério sem teste ou com teste que não passou; arquivo aprovado alterado depois da aprovação; algo construído fora do que o design aprovou; regra de trabalho violada que afeta quem usa o produto; regra do perfil que já bloqueia neste estágio e não está cumprida; e perfil alterado dentro da mudança. Regra que só avisa, regra adiada e sinal de perfil desatualizado vão em "Riscos"; regra que ainda não se aplica vai em "O que não foi testado". Até a fase 5, a F-base-2 é conferida só no que o plugin já configura (seção 02).

A mudança de perfil não passa por este ciclo: tem caminho próprio de entrega, sem gates nem revisor (seção 01). Quando uma mudança de perfil entra na versão principal no meio de outra mudança, o `change` traz a versão principal para a cópia da mudança por merge.

A demonstração depende do projeto: um endereço de pré-visualização quando a hospedagem oferece, ou o projeto rodando localmente por um comando único. O que a pessoa precisa ver para aprovar é texto do autor do projeto (**Pendente**).

Depois da aprovação, o agente arquiva a pasta e faz a entrega. A pessoa não precisa abrir o GitHub.

## Trilha leve

Vale para ajuste e para correção, desde a 0.3.1 ([ADR 0015](../../adr/0015-trilha-leve.md)). Substitui as trilhas trivial e bugfix do desenho original.

1. Cópia isolada numa branch `light/<AAAA-MM-DD>-<nome-curto>`, sem identificador numerado nem pasta em `changes/`.
2. Na correção, primeiro um teste que reproduz o defeito, junto dos testes do projeto, e a causa (R-04). Depois a alteração.
3. Verificações, testes e aceites passam, e a pessoa vê funcionando.
4. Com o ok da pessoa, dado na conversa, a entrega segue por pull request, com CI verde. A descrição do pull request é o registro.

Não tem conversa de design, critérios novos, congelamento, plano, revisor nem gates. O comportamento esperado já tinha sido aprovado quando a funcionalidade foi construída.

Se durante o trabalho aparecer mudança em comportamento aprovado, dependência nova ou alteração em arquivo de regras e verificações, o pedido volta à triagem como feature. Se um teste de aceite teria de mudar, o agente para: até a fase 6, nem a trilha feature altera o aceite de uma mudança já entregue.

## Arquivos de uma mudança

| Arquivo | Conteúdo | Quem escreve | Trilhas |
|---|---|---|---|
| `design.md` | O quê, o porquê, o que fica de fora, abordagens | superpowers | Feature |
| `acceptance.md` | Critérios `AC-<id>-NN` em Dado/Quando/Então | Agente | Feature |
| `research.md` | Fontes com versão e data, alternativas descartadas | Agente | Quando há pesquisa |
| `tasks.md` | Plano de implementação | superpowers | Feature |
| `approvals.toml` | Registros dos gates e do congelamento | Comandos do kit | Feature |
| `report.md` | Relatório do revisor | Revisor redige; a sessão principal grava sem alterar | Feature |
| `notes.md` | Notas de passagem entre sessões | Agente | Quando há |

Dúvida em aberto num documento é marcada com `[PRECISA ESCLARECER: ...]`. Um marcador presente impede o gate 1.

As specs vivas e o delta de cada mudança entram na fase 6 do plano e serão descritos num complemento desta seção.

## Pendências desta seção

1. O que a pessoa precisa ver em cada gate, pelo autor do projeto.
