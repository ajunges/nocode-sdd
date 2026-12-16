# Perfil e estágio (fase 3): plano de implementação

> **Para quem executa:** SUB-SKILL OBRIGATÓRIA: use superpowers:subagent-driven-development (recomendado) ou superpowers:executing-plans para implementar este plano tarefa a tarefa. Os passos usam caixas (`- [ ]`) para acompanhamento.

**Objetivo:** as respostas de onze perguntas de negócio passam a definir quais regras valem num projeto, e o estágio do projeto passa a definir se cada regra avisa ou bloqueia, com efeito real no guard de encerramento, no CI e no verificador.

**Arquitetura:** o kit ganha um catálogo em dados (perguntas, gatilhos, componentes e regras), um módulo que valida o perfil, calcula os componentes e decide entre aviso e bloqueio, e um comando `profile` que só lê e imprime. O `verify`, que o `scripts/check` de todo projeto já chama, passa a conferir o perfil e a regra K-09 conforme o estágio. O gerador, o `setup`, a skill nova `profile`, o verificador e o `change` consomem o mesmo catálogo; nenhum repete as perguntas nem a tabela de gatilhos.

**Tecnologia:** Python 3.14 pelo `uv`, só biblioteca padrão (`tomllib` para ler TOML); `unittest`; skills e agent em Markdown.

**Spec:** [design da v1](README.md), seções [01](01-perfil.md), [02](02-guias-e-sensores.md), [04](04-arvore-e-kit.md) e [05](05-setup.md); o anexo [02a](02a-regras-por-componente.md), proposto junto com este plano; o [ADR 0009](../../adr/0009-demonstracao-da-fase-2.md). Escopo: a linha "3. Perfil e estágio" de [plano-de-trabalho.md](../plano-de-trabalho.md).

## O que já existe e o que falta

| Assunto | O que a fase 2 deixou | O que falta |
|---|---|---|
| Arquivo do perfil | `kit/templates/profile.toml` com quatro chaves (`versao_do_perfil`, `estagio = "rascunho"`, `entrega`, `decidido_em`), sem `[atributos]` | Schema completo, validação, exceções e limitações |
| Perguntas | Só na seção 01, como redação inicial | Fonte única no kit, lida pelo `setup` e pelo `profile` |
| Componentes | Só na seção 01 | Cálculo a partir das respostas; regras de cada componente (o anexo que a seção 02 promete) |
| Aviso ou bloqueio | Nada. O esqueleto de `scripts/check` avisa sempre e nunca bloqueia; K-09 não olha o estágio | Avaliador, e K-09 e F-base-5 conferidos de verdade |
| Gerador (`scaffold`) | Recebe nome, propósito, público, "nunca faz" e entrega; grava o perfil mínimo | Receber as respostas, validar e gravar o perfil completo |
| Skill `setup` | Cinco perguntas sobre o produto e o repositório | As perguntas do perfil e a confirmação do resultado |
| Skill `profile` | Não existe | Ver o perfil, mudar resposta ou estágio, mostrar a diferença, adiar regra |
| Guards | `docs/profile.toml` já é arquivo de regras: editar pede o clique da pessoa (`pretool`) | Nada no `pretool`, salvo a frase do aviso numa mudança de perfil |
| Verificador e `change` | Não leem o perfil | Receber as regras dos componentes ligados e os sinais de perfil desatualizado |

Nada do que existe é refeito. O modelo `profile.toml` é o único arquivo que sai: o perfil passa a ser escrito por uma função só, usada pelo gerador e pelo comando `profile`.

## Decisões que pedem resposta do autor

São as que o design reserva ao autor, deixa em aberto ou teria de mudar. As tarefas abaixo estão escritas com a recomendação de cada uma; se a resposta for outra, o que muda está na última coluna.

| # | Assunto | Recomendação | Porquê | Melhor alternativa | Custo de cada lado | Se a resposta for a alternativa |
|---|---|---|---|---|---|---|
| A1a | Gatilho de interface (seção 01, **Proposta**) | Confirmar: pergunta 2 "por uma tela" liga F-ux | Sem os presets, F-ux ficou sem nada que o ligasse; tela usada por gente é o fato que cria o risco | Ligar só quando há tela **e** a audiência é de fora | Recomendação: uma ferramenta só sua, com tela, carrega duas regras de interface, que só bloqueiam no estágio lançado. Alternativa: um painel interno usado pela equipe no celular nunca é conferido | Uma linha em `rules.toml` e um caso de teste |
| A1b | Gatilho de vida longa (**Proposta**) | Confirmar: pergunta 10 "meses" ou "anos" liga F-long | A pesquisa mostra custo baixo quando os testes crescem com o projeto e alto quando chegam no fim | Ligar só com "anos" | Recomendação: quase todo projeto que não é descartável carrega F-long; só "semanas" escapa. Alternativa: projeto de meses fica sem teste nas fronteiras e paga o retrabalho se durar mais | Idem |
| A1c | Gatilho de desempenho (**Proposta**) | Confirmar: audiência de fora **e** fora do ar com perda liga F-perf | Tempo de resposta medido só se paga onde lentidão custa cliente | Ligar com audiência de fora, qualquer que seja a resposta da pergunta 7 | Recomendação: um site público em que ficar fora do ar é só incômodo fica sem limite geral de uso, que também é proteção contra abuso. Alternativa: todo projeto com público carrega duas regras a mais, bloqueando a partir de lançado | Idem |
| A2 | Redação das onze perguntas | Você redige em [perguntas-do-perfil.md](perguntas-do-perfil.md); o que ficar em branco segue com o texto provisório, marcado no kit | O plano de trabalho reserva essa redação a você | Seguir só com o provisório e redigir na fase 7 | Recomendação: algum tempo seu agora. Alternativa: a validação no aplicativo (D16) é feita com texto que vai mudar | Nada muda no código: os testes não fixam o texto |
| A3 | De onde vem "o primeiro dado pessoal real" (seção 01: os sensores de F-priv bloqueiam a partir dele, em qualquer estágio; e regra de F-priv ou F-reg só pode ser adiada antes dele) | Um campo novo no perfil, `dados_reais = false`, que fala de hoje, como o estágio. A pessoa muda pelo `profile`. **Muda o schema aprovado** | Sem uma fonte, o avaliador não tem como decidir F-priv nem recusar um adiamento indevido; o estágio não serve, porque um rascunho pode ler dado real de cliente | Não ter o campo: o verificador julga, a cada mudança, se já há dado real | Recomendação: um campo a mais, uma conversa a mais no `profile`, e o risco de o campo ficar desatualizado (o verificador avisa quando vê sinal de dado real). Alternativa: nada muda no schema, mas a decisão que a lei torna mais séria fica com o sensor menos confiável, e o adiamento indevido de regra de F-priv não é recusado por máquina | Tarefas 2 e 3 perdem o campo; o avaliador devolve "depende do dado real" para F-priv; a Tarefa 8 manda o verificador decidir |
| A4 | Anexo de regras por componente (a seção 02 o promete "antes da implementação da fase 3") | Aprovar [02a](02a-regras-por-componente.md): 31 regras em 12 componentes, cada uma com o estágio em que bloqueia e o porquê | É o conteúdo que o verificador recebe e que a diferença de perfil mostra ("o que cada componente passa a exigir") | Um estágio único por componente, como no exemplo da pesquisa | Recomendação: tabela maior; cada estágio é contestável. Alternativa: tabela curta, mas o componente inteiro bloqueia cedo demais ou tarde demais | Só os dados de `rules.toml` mudam |
| A5 | O que o verificador confere contra as regras dos componentes ligados | O projeto inteiro: regra que já bloqueia e não está cumprida impede a entrega de qualquer mudança, até ser cumprida ou adiada | É o que dá efeito ao estágio para as regras sem script. Conferindo só o que a mudança introduz, avançar para lançado sem cópia de segurança nunca seria apontado | Conferir só o que a mudança introduz | Recomendação: verificação mais longa a cada mudança, e uma correção urgente pode ficar barrada por uma lacuna antiga (a saída é o adiamento com validade). Alternativa: verificação mais curta; lacuna antiga nunca bloqueia | Um parágrafo do agent `reviewer` (Tarefa 8) |
| A6 | Como uma mudança de perfil chega à versão principal (a seção 01 lista os passos, mas não diz por onde ela é entregue) | Caminho próprio, conduzido pela skill `profile`: branch `profile/<data>-<nome>`, a diferença mostrada, um clique na gravação do arquivo, registro de decisão em `docs/adr/` e pull request com CI. Sem gate 1, sem gate 2 e sem verificador | O ciclo de mudança existe para comportamento; aqui não há critério de aceite nem teste a congelar. O que a seção 01 pede (diferença, aprovação, registro) cabe nesse caminho | Passar pela trilha feature do `change` | Recomendação: um segundo caminho de entrega para manter; a aprovação é um clique só, com a frase do aviso de arquivo. Alternativa: duas aprovações e um verificador para trocar uma linha, e um "critério de aceite" artificial | A skill `profile` (Tarefa 7) passaria a entregar a mudança ao `change`; mais uma trilha a desenhar |

Observação sobre a tabela de gatilhos, sem pedir decisão: a pesquisa de origem tinha a dependência "IA que executa ações exige F-auth". A seção 01 não a trouxe, e o atributo `ia` não distingue "lê de fora" de "executa ações". O plano segue a seção 01.

## Escolhas deste plano

O design não desce a este nível. Cada linha é uma escolha minha para poder escrever o plano; todas podem ser trocadas antes da implementação.

| # | Escolha | Porquê | Melhor alternativa | Custo de cada lado |
|---|---|---|---|---|
| D1 | Perguntas, gatilhos, componentes e regras ficam em dois arquivos de dados do kit: `questions.toml` (o texto que é seu) e `rules.toml` (o resto) | Você edita texto sem tocar em código; o verificador lê as regras direto; trocar um estágio é trocar uma palavra | Tabelas dentro do código Python | Dados: dois arquivos a mais no kit e testes de coerência do catálogo. Código: menos arquivos, mas texto seu no meio de código e nada legível para o verificador |
| D2 | As perguntas moram no kit copiado para o projeto. O `setup` lê as do plugin (o projeto ainda não existe); o `profile` lê as da cópia do projeto | Perguntas, schema e avaliador de um projeto ficam sempre na mesma versão | O `profile` ler sempre as do plugin | Kit: uma redação nova só chega a projeto existente com o `update` (fase 4). Plugin: redação sempre atual, mas pode perguntar algo que o kit daquele projeto não entende |
| D3 | O comando `profile` do kit só lê e imprime. Quem grava `docs/profile.toml` é o agente, com o conteúdo que `profile render` imprime, pela ferramenta de escrever arquivos | A seção 01 diz "os scripts do kit só leem o arquivo; quem escreve é o agente", e a gravação pela ferramenta é o que dispara o clique da pessoa | O script gravar, com um clique próprio, como o `approve` | Proposta: o agente pode gravar algo diferente do que foi impresso; o `verify` pega arquivo inválido, não valor trocado, e a skill manda mostrar o resultado gravado. Alternativa: garante o conteúdo, mas contraria o design e exige uma segunda regra de comando no guard, que é a parte mais frágil do `pretool` |
| D4 | Uma pergunta preenche um atributo, com duas ou três opções. A pergunta 3 ganha a parte 3b (atributo `alto_risco`, só para quem disse sim). A pergunta 6 vira uma pergunta com três opções | Cada resposta vira um valor sem interpretação do agente; as duas subperguntas da 6 preenchem o mesmo atributo | Manter a 6 com duas subperguntas e o agente combinar as respostas | Proposta: a opção 3 da pergunta 6 fica comprida. Alternativa: a combinação vira prosa na skill, que é onde a regra deixa de ser testável |
| D5 | Valores que o design não nomeou: `audiencia` = `eu`, `equipe`, `externa`; `ia` = `nao`, `interna`, `exposta`; `disponibilidade` = `nada`, `incomodo`, `critica`; `horizonte` = `semanas`, `meses`, `anos` | O design fixa `externa`, `exposta`, `incomodo`, `critica`, `meses` e `anos`; os demais precisam de nome | Booleanos onde só um valor liga componente | Proposta: três valores onde hoje dois bastariam. Alternativa: perde a resposta dada, e a tela do perfil não consegue mostrá-la |
| D6 | `alto_risco = true` com `dados_pessoais = false` liga F-priv, sem recusar o perfil | "Gatilhos só somam" (princípio 3); a tabela da seção 01 liga F-priv pelas duas linhas | Recusar o perfil como contraditório | Proposta: um arquivo contraditório passa, do lado seguro. Alternativa: mais uma regra de validação. Pelo comando o caso não acontece: quando a resposta da pergunta 3 passa a "não", a 3b volta sozinha para "não" (Tarefa 3) |
| D7 | K-09 e F-base-5 são conferidas pelo `verify`, e não pelo esqueleto de `scripts/check` | O `verify` é chamado por todo `scripts/check` e pelo CI, antes e depois de a fundação reescrever o `check`; no esqueleto, a regra sumiria na fundação | Um script novo só para os sensores que dependem do perfil | Proposta: o `verify` deixa de ser só "integridade das aprovações" e passa a imprimir avisos com saída 0. Alternativa: mais um script, mais uma linha obrigatória em todo `scripts/check` e mais uma conferência de que ela existe |
| D8 | O `setup` não pergunta o estágio: todo projeto nasce em rascunho | Numa pasta vazia, ninguém usa nada ainda, que é a definição de rascunho | Perguntar | Proposta: nenhum. Alternativa: uma pergunta a mais, com uma única resposta certa |
| D9 | O `setup` mostra os componentes que as respostas ligam e pede a confirmação da pessoa antes de gerar os arquivos | A seção 01 diz que a pessoa aprova o perfil; depois de gerado, mudar exige o caminho da A6 | Gerar direto e mostrar depois | Proposta: mais uma troca de mensagens no `setup`. Alternativa: resposta errada só é corrigida por pull request |
| D10 | A skill `profile` só roda quando a pessoa a invoca (`disable-model-invocation: true`) | "Quem avança o estágio é a pessoa, pelo comando `profile`. O agente pode sugerir, nunca avançar sozinho" | Deixar o agente invocá-la | Proposta: a pessoa precisa digitar o comando; o agente só sugere. Alternativa: o agente pode começar uma mudança de perfil sozinho, e a única barreira vira o clique |
| D11 | A skill `profile` também adia e retira o adiamento de uma regra. Não há prazo máximo | O schema já traz `[[excecoes]]`; sem um jeito de criá-las elas seriam dado morto, e a A5 depende delas como saída | Só validar e respeitar as exceções; criar fica para depois | Proposta: mais um caminho na skill. Alternativa: adiamento escrito à mão pelo agente. Sobre o prazo: a pesquisa sugere 90 dias "por julgamento"; sem teto, um adiamento pode ser de anos, e fica visível no perfil |
| D12 | Só se adia regra `F-<componente>-n` de componente fora da baseline. Regra de F-priv e de F-reg só enquanto `dados_reais = false` | Seção 01 e pesquisa: baseline e integridade valem sempre | Permitir adiar K-09 | Proposta: quem quer piloto sem fundação pronta não tem saída além de fazer a fundação. Alternativa: um verde falso com data marcada |
| D13 | Verificador e `change` passam a usar as regras nesta fase. O relatório mantém os cinco títulos: regra que bloqueia entra na lista de impedimentos; regra que avisa e sinal de perfil desatualizado entram em "Riscos" | Sem isso, as onze respostas só mudariam a K-09. O plano de trabalho já atribui ao verificador "as regras dos componentes ligados e sinais de perfil desatualizado" | Deixar para a fase 4 ou 6; ou criar um sexto título no relatório | Proposta: fase maior, e a lista fechada de impedimentos ganha dois itens (regra do perfil não cumprida; perfil alterado dentro de uma mudança comum). Adiar: perfil sem efeito por uma ou duas fases. Sexto título: muda o que a seção 03 diz que o relatório contém |
| D14 | Projeto criado antes desta fase não é migrado. O kit novo acusa "o perfil não tem as respostas" e manda rodar `/nocode-sdd:profile`, que faz as onze perguntas | A D9 da fase 2 já previa refazer o perfil; só existe o projeto de demonstração | Escrever uma migração | Proposta: nenhum para projeto novo; o projeto de demonstração só recebe o kit novo com o `update` (fase 4). Alternativa: código para um único projeto descartável |
| D15 | Cada pull request sobe a versão de correção (0.2.2 a 0.2.5); a fase fecha em 0.3.0 | Mesma regra da D13 da fase 2 | Subir a versão menor a cada pull request | Proposta: 0.3.0 significa "perfil e estágio completos". Alternativa: a fase terminaria em 0.7.0 sem significado |
| D16 | Antes do pull request final, um roteiro curto no aplicativo, feito por você: `setup` numa pasta nova e `profile` mudando uma resposta e tentando avançar o estágio | As skills só têm teste estático; a demonstração da fase 2 achou dez problemas que os testes não mostravam | Fechar a fase só com os testes | Proposta: cerca de meia hora sua e os tokens de três sessões. Alternativa: "visto no aplicativo" fica vazio no relato final |
| D17 | `profile render` reescreve o arquivo inteiro, sempre na mesma forma, com o número da pergunta em cada linha | Duas gravações do mesmo perfil dão o mesmo arquivo, e há teste comparando | Editar só a linha que mudou | Proposta: comentário escrito à mão no perfil não sobrevive. Alternativa: formato que depende de como o agente editou |
| D18 | O estágio pode voltar (de piloto para rascunho) pelo mesmo comando | Um piloto pode ser encerrado; a regra é só que quem muda é a pessoa | Só avançar | Proposta: voltar o estágio desliga bloqueios, com o mesmo clique e o mesmo registro. Alternativa: projeto preso num estágio que deixou de ser verdade |
| D19 | No aviso de gravação de `docs/profile.toml`, a frase do guard diz "numa mudança de perfil" quando a branch é `profile/...`. Para os outros arquivos de regras a frase não muda | É a frase do único clique que aprova a mudança de perfil; hoje ela diria "fora de uma mudança em andamento" | Não mexer no `pretool` | Proposta: três linhas e um teste no guard. Alternativa: a frase do clique contradiz o que a pessoa está fazendo |
| D20 | O apoio de teste `make_project` passa a criar um perfil válido e comandos já configurados | Os testes da fase 2 esperam o `verify` em silêncio; com esqueletos, o `verify` novo imprime o aviso da K-09 | Reescrever as asserções de cada teste antigo | Proposta: o projeto de teste padrão deixa de ser igual ao recém-gerado (os testes do gerador cobrem esse). Alternativa: dezenas de asserções trocadas sem ganho |
| D21 | Execução por subagents, com revisão por tarefa, como na fase 2 | O kit é a parte que precisa valer mesmo quando o agente erra | Execução direta nesta sessão, com uma revisão no fim | Proposta: mais tokens. Alternativa: defeito de uma tarefa só aparece na revisão final |
| D22 | Não entra nesta fase uma conferência, no CI, de que `docs/profile.toml` só muda em branch `profile/...`. O que entra: o verificador trata como impedimento o perfil alterado dentro de uma mudança comum (Tarefa 8) | O guard só pede o clique em gravação pela ferramenta de arquivos; uma gravação pelo terminal passa sem clique, e o estágio é justamente o que desliga bloqueios. A conferência no CI exige o histórico da branch principal, que o `pr.yml` gerado não baixa | Fazer a conferência no CI agora, mudando o `pr.yml` | Proposta: a barreira contra perfil alterado por fora é o verificador, que não roda no caminho da mudança de perfil. Alternativa: mais um sensor e uma mudança no CI de todo projeto gerado, que pertence ao conjunto de checks da fase 4 |

## Textos do autor necessários nesta fase

- **As onze perguntas e os rótulos das opções** (A2), em [perguntas-do-perfil.md](perguntas-do-perfil.md). Entram no kit na Tarefa 1, ou num pull request próprio quando chegarem.
- **O texto de cada regra do anexo 02a**, se quiser trocar a redação proposta. É o que a pessoa lê na diferença de perfil.
- **As frases da skill `profile`**: a pergunta do estágio, a de "já existe dado real" e o pedido de aprovação da diferença. O plano traz frases provisórias, marcadas na skill.

Continuam pendentes de fases anteriores e não são necessários agora: o porquê das regras R-01 a R-12, as frases dos gates e a seção "Para quem é" do `README.md`.

## Fora desta fase

Os demais checks, os git hooks, o carimbo de versão do kit, a skill `update` e o `status` completo (fase 4); proteção da branch, modo local e adaptadores (fase 5); specs vivas, trilhas trivial e bugfix e `components.toml` (fase 6). Também ficam fora: sensores computacionais dos componentes além da baseline, detecção de perfil desatualizado por script, a criação de `docs/runbooks/` e dos outros arquivos que a seção 04 liga a componentes, e novos cenários de regressão com sessões reais em `tests/integration/`.

Nenhum item de outra fase é pré-requisito desta. Uma consequência a registrar: sem o `update` (fase 4), um projeto já criado não recebe o kit novo.

## Restrições globais

- Scripts em Python começam com `#!/usr/bin/env -S uv run --no-cache --script` e o bloco com `requires-python = "==3.14.*"` e `dependencies = []`. Só biblioteca padrão. Módulo importado (`_profile.py`) não é executável e não leva a linha `#!`.
- Conteúdo, mensagens e comentários em pt-BR. Nomes de arquivos, pastas, comandos e identificadores em inglês; chaves do perfil e do catálogo em português sem acento, como no design.
- Todo arquivo de `kit/checks/` traz `SPDX-License-Identifier: MIT` e `Copyright (c) 2026 André Junges` nas três primeiras linhas, inclusive os `.toml`.
- Skills e agent não citam nenhum plugin além do superpowers, nem servidor MCP.
- Teste escrito e visto falhar antes do código. `scripts/check` verde antes de cada commit.
- Toda mudança dentro de `plugins/nocode-sdd/` sobe `version` em `plugin.json` no mesmo pull request.
- Mensagens de commit em pt-BR, sem linha `Co-Authored-By`. Cada entrega em branch própria e cópia isolada em `.spike/wt/<nome>`; nunca commit direto na `main`.
- Nada de caminho absoluto, dado pessoal ou segredo em arquivo versionado.
- Script do kit nunca escreve `docs/profile.toml`. Falha de leitura ou de formato vira uma linha por problema e saída 1, sem traceback.
- Texto que chega à pessoa (perguntas, nomes e exigências das regras, saídas de `profile`) é em linguagem de negócio. Texto provisório leva a marca "provisório" no arquivo.
- Versões mínimas: Claude Code 2.1.334, superpowers 7.0.2.

## Foco de revisão

1. **Perfil de projeto criado na fase 2** (sem `[atributos]`): o `verify` diz o que fazer e não quebra, e o comando `profile` consegue gerar o perfil completo a partir dele. Testes nas Tarefas 3 e 6.
2. **`docs/profile.toml` ilegível ou com tipo errado** (`estagio = 3`, `interface = "sim"`, data escrita como texto, chave desconhecida): uma linha por problema, saída 1, sem traceback, e o guard de encerramento bloqueia com essa mensagem. Testes nas Tarefas 2 e 6.
3. **Adiamento que vence**: quem vence hoje ainda vale; quem venceu ontem torna o perfil inválido, e mesmo assim o comando `profile` consegue renová-lo ou retirá-lo. Adiamento de regra de F-priv com dado real é recusado. Testes nas Tarefas 2 e 3. Limite conhecido: a data é a do relógio de quem roda; no CI, que usa o horário universal, um adiamento vence algumas horas antes.
4. **Cópias isoladas**: o perfil lido é o da cópia em que o comando roda; mudar o estágio numa cópia não muda o resultado do guard na outra. Teste na Tarefa 6.
5. **Mudança pedida com valor errado** (`--set interface=sim`, atributo que não existe, estágio desconhecido): recusada com a lista dos valores aceitos e nada na saída padrão, para o agente não gravar meio arquivo. Teste na Tarefa 3.

---

## Estrutura de arquivos

```
plugins/nocode-sdd/
  kit/checks/
    questions.toml     perguntas, opções e o valor de cada opção (texto do autor)
    rules.toml         estágios, componentes, gatilhos e regras (anexo 02a em dados)
    _profile.py        módulo: catálogo, validação, componentes, avaliador, diferença, escrita
    profile            comando: questions, show, rules, check, diff, render
    verify             + F-base-5 e K-09
    pretool            + frase da mudança de perfil (D19)
  kit/commands/check   perde o aviso próprio (o verify passa a dá-lo)
  kit/templates/       profile.toml sai; AGENTS.md ganha a seção "Perfil"
  scripts/scaffold     recebe `atributos`, valida e grava o perfil pelo módulo
  skills/profile/SKILL.md   nova
  skills/setup/SKILL.md     passos 3 e 4 com as perguntas e a confirmação
  skills/change/SKILL.md    passo 3 lê as regras
  agents/reviewer.md        confere as regras, o perfil alterado e os sinais de perfil desatualizado
tests/
  test_kit_profile_catalog.py  test_kit_profile.py  test_kit_profile_cli.py
  test_kit_profile_sensors.py  fixtures/profile/cases.json
  (modificados) kit_helpers.py  test_scaffold.py  test_skills.py  test_kit_guard_confirm.py
                fixtures/scaffold/  integration/_common.py
docs/
  design/v1/02a-regras-por-componente.md   (deste pull request)
  adr/0014-perfil-e-estagio.md             (Tarefa 10)
```

| Arquivo | Responsabilidade |
|---|---|
| `questions.toml` | O que se pergunta à pessoa. Nenhuma lógica |
| `rules.toml` | O que cada resposta liga e o que cada componente exige, com o estágio em que bloqueia |
| `_profile.py` | Tudo o que se calcula a partir do perfil. Não lê o git nem escreve arquivo |
| `profile` | Mostrar: perguntas, perfil, regras, diferença e o arquivo resultante |
| `verify` | Único ponto em que o perfil bloqueia por script |

## Pull requests

| PR | Tarefas | Conteúdo | Versão |
|---|---|---|---|
| A | 1, 2, 3 | Catálogo, módulo do perfil e comando `profile` | 0.2.2 |
| B | 4, 5, 6 | Gerador com as respostas; `setup` com as perguntas; `verify` com F-base-5 e K-09 por estágio | 0.2.3 |
| C | 7 | Skill `profile` | 0.2.4 |
| D | 8 | Verificador e `change` usam as regras | 0.2.5 |
| F | 8b | Ajustes da validação da 0.2.1 e da revisão da skill `profile` | 0.2.6 |
| E | 9, 10 | Roteiro no aplicativo, ADR 0014, design e documentos atualizados | 0.3.0 |

O PR E não saiu como previsto: o roteiro foi registrado no ADR 0011, com a versão 0.2.7; o ADR do perfil e a atualização do design entraram na `main` só depois da fase 4, sem subir versão; e a 0.3.0 fechou a fase 4 (ADR 0014).

A ordem dentro do PR B importa: o gerador passa a gravar o perfil completo (Tarefa 4) antes de o `verify` exigi-lo (Tarefa 6), para cada commit fechar verde; e o `setup` (Tarefa 5) vai no mesmo pull request do gerador, porque um sem o outro deixaria o `setup` parado no passo 4.

No PR A o gerador já copia os arquivos novos, mas ainda grava o perfil mínimo; o projeto gerado entre os PRs A e B tem o comando `profile` e um perfil que ele acusa como incompleto. Nada depende disso, e o PR B fecha.

---

### Tarefa 1: catálogo de perguntas e de regras

**Arquivos:**
- Criar: `plugins/nocode-sdd/kit/checks/questions.toml`, `plugins/nocode-sdd/kit/checks/rules.toml`, `plugins/nocode-sdd/kit/checks/_profile.py`, `tests/test_kit_profile_catalog.py`
- Modificar: `plugins/nocode-sdd/scripts/scaffold` (`KIT_FILES`), `tests/test_scaffold.py` (`COPIADOS`)

**Interfaces:**
- `questions.toml`: uma tabela `[[pergunta]]` por pergunta, na ordem, com `numero` (texto: `"1"` a `"11"` e `"3b"`), `atributo`, `texto` e `[[pergunta.opcao]]` com `rotulo` e `valor`. A 3b traz também `so_se = { dados_pessoais = true }` e `senao = false`. Texto e rótulos: os de [perguntas-do-perfil.md](perguntas-do-perfil.md) (a redação do autor, onde houver; senão o provisório). A primeira linha depois do aviso de licença diz se ainda há texto provisório.
- `rules.toml`: `[[estagio]]` com `id` e `nome`, na ordem (`rascunho`, `piloto`, `lancado` com o nome "lançado", `operado`); `[[componente]]` com `codigo`, `nome`, `cobre` (os treze da seção 01, nessa ordem; F-base com `sempre = true`); `[[gatilho]]` com `quando` (todas as condições valem; valor pode ser lista) e `liga` (lista de códigos); `[[regra]]` com `id`, `nome`, `exige`, `bloqueia_em` (o `id` de um estágio, ou `"dado_real"`), `sensor` (`"computacional"` ou `"inferencial"`) e, só em F-priv-5, `quando = { alto_risco = true }`. Conteúdo: o anexo 02a, com K-09 por último. `sensor = "computacional"` só em F-base-5 e K-09, as duas que um script confere ao fim desta fase.
- Gatilhos, exatamente os da seção 01:

  | `quando` | `liga` |
  |---|---|
  | `audiencia = "externa"` | F-auth |
  | `interface = true` | F-ux |
  | `dados_pessoais = true` | F-priv |
  | `alto_risco = true` | F-priv |
  | `multi_cliente = true` | F-tenant, F-auth |
  | `dinheiro = true` | F-money, F-auth, F-dados |
  | `ia = "exposta"` | F-llm |
  | `disponibilidade = "critica"` | F-oper |
  | `dados_insubstituiveis = true` | F-dados |
  | `distribuido = true` | F-dist |
  | `horizonte = ["meses", "anos"]` | F-long |
  | `audiencia = "externa"`, `disponibilidade = "critica"` | F-perf |
  | `regulado = true` | F-reg, F-oper, F-dados |

- Em `_profile.py` (módulo importado; começa com `sys.dont_write_bytecode = True`, como os outros do kit):
  - `PROJECT_STAGES: tuple[str, ...]`, os `id` dos estágios lidos de `rules.toml`; `stage_name(stage_id: str) -> str`, o nome que aparece para a pessoa; `REAL_DATA = "dado_real"`. O nome não é `STAGES` porque `_lib.STAGES` já existe e fala dos gates.
  - `catalog() -> dict`: `{"perguntas": [...], "componentes": [...], "gatilhos": [...], "regras": [...]}`, lido dos dois arquivos ao lado do módulo, uma vez por processo.
  - `attribute_values() -> dict[str, tuple]`: atributo -> valores aceitos, na ordem das opções.

- [ ] **Passo 1: escrever os testes que falham**, em `tests/test_kit_profile_catalog.py`:

```python
ATRIBUTOS = {
    "audiencia": {"eu", "equipe", "externa"}, "interface": {True, False},
    "dados_pessoais": {True, False}, "alto_risco": {True, False},
    "multi_cliente": {True, False}, "dinheiro": {True, False},
    "ia": {"nao", "interna", "exposta"}, "disponibilidade": {"nada", "incomodo", "critica"},
    "dados_insubstituiveis": {True, False}, "distribuido": {True, False},
    "horizonte": {"semanas", "meses", "anos"}, "regulado": {True, False},
}
COMPONENTES = ["F-base", "F-priv", "F-auth", "F-tenant", "F-dados", "F-oper", "F-money",
               "F-llm", "F-dist", "F-ux", "F-perf", "F-reg", "F-long"]

def test_sao_onze_perguntas_e_a_3b_na_ordem(self):
    self.assertEqual([q["numero"] for q in p.catalog()["perguntas"]],
                     ["1", "2", "3", "3b", "4", "5", "6", "7", "8", "9", "10", "11"])

def test_atributos_e_valores_sao_os_do_design(self):
    self.assertEqual({a: set(v) for a, v in p.attribute_values().items()}, ATRIBUTOS)

def test_toda_pergunta_tem_texto_e_rotulos(self):          # nada vazio; rótulos distintos

def test_so_a_3b_e_condicional(self):
    cond = [q for q in p.catalog()["perguntas"] if "so_se" in q]
    self.assertEqual([(q["numero"], q["so_se"], q["senao"]) for q in cond],
                     [("3b", {"dados_pessoais": True}, False)])

def test_estagios_na_ordem_e_com_nome(self):
    self.assertEqual(p.PROJECT_STAGES, ("rascunho", "piloto", "lancado", "operado"))
    self.assertEqual(p.stage_name("lancado"), "lançado")

def test_componentes_sao_os_treze_do_design_na_ordem(self):
    self.assertEqual([c["codigo"] for c in p.catalog()["componentes"]], COMPONENTES)

def test_gatilhos_so_citam_atributos_valores_e_componentes_que_existem(self):
def test_todo_componente_fora_da_baseline_tem_gatilho_e_ao_menos_duas_regras(self):
def test_ids_das_regras_sao_unicos_e_seguem_o_componente(self):   # ^F-<comp>-\d+$ ou K-09
def test_bloqueia_em_e_um_estagio_ou_dado_real_so_em_f_priv(self):

def test_so_e_conferida_por_script_a_regra_que_tem_script(self):
    self.assertEqual({r["id"] for r in p.catalog()["regras"] if r["sensor"] == "computacional"},
                     {"F-base-5", "K-09"})

def test_estagios_fixados_pelo_design(self):
    regra = {r["id"]: r for r in p.catalog()["regras"]}
    self.assertEqual(regra["K-09"]["bloqueia_em"], "piloto")
    self.assertEqual({r["bloqueia_em"] for i, r in regra.items() if i.startswith("F-base-")}, {"rascunho"})
    self.assertEqual({regra[i]["bloqueia_em"] for i in ("F-oper-3", "F-oper-4")}, {"operado"})
    self.assertEqual(regra["F-priv-5"]["quando"], {"alto_risco": True})

def test_anexo_02a_e_rules_toml_dizem_o_mesmo(self):
    # Para cada linha de tabela de docs/design/v1/02a-regras-por-componente.md que começa por
    # `| <id> (<nome>) |`: o nome e o estágio da terceira coluna ("lançado", "dado real" pelo
    # nome de exibição) são os de rules.toml; e toda regra de rules.toml está no anexo.
```

- [ ] **Passo 2: rodar e ver falhar.** `uv run --no-project python -m unittest tests.test_kit_profile_catalog -v`. Esperado: erro de importação de `_profile`.
- [ ] **Passo 3: escrever os dois arquivos de dados e as funções acima.** Acrescentar a `KIT_FILES` do `scaffold` e a `COPIADOS` do teste: `checks/questions.toml`, `checks/rules.toml` e `checks/_profile.py` (modo 0o644).
- [ ] **Passo 4: rodar e ver passar.** `scripts/check`.
- [ ] **Passo 5: commit.** `Adiciona o catálogo de perguntas e de regras do perfil`.

---

### Tarefa 2: schema, componentes e avaliador

**Arquivos:**
- Modificar: `plugins/nocode-sdd/kit/checks/_profile.py`
- Criar: `tests/test_kit_profile.py`, `tests/fixtures/profile/cases.json`

**Interfaces** (em `_profile.py`; `profile` é sempre o dicionário que `tomllib` devolve):
- `PROFILE = "docs/profile.toml"`; `class ProfileError(Exception)`.
- `new_profile(attributes: dict, entrega: str, day: date) -> dict`: perfil em rascunho, `dados_reais = False`, sem exceções nem limitações.
- `load(root: Path) -> dict`: lê `root/docs/profile.toml`; levanta `ProfileError` com a frase pronta se o arquivo falta ou não é TOML.
- `validate(profile: dict, today: date) -> list[str]`: uma frase por problema; lista vazia quando vale. Regras:
  - chaves de primeiro nível: `versao_do_perfil` (o inteiro 1), `estagio` (um de `PROJECT_STAGES`), `entrega` (`"github"` ou `"local"`), `dados_reais` (booleano), `decidido_em` (data), `atributos` (tabela); opcionais `excecoes` e `limitacoes` (listas de tabelas). Chave desconhecida é problema.
  - sem `atributos`: um problema só, `o perfil não tem as respostas das perguntas de negócio. Peça à pessoa que rode /nocode-sdd:profile.`; nesse caso a falta de `dados_reais` não é apontada, e a validação dos atributos para aí.
  - `atributos`: exatamente as doze chaves, cada uma com valor aceito e do tipo certo (`True` não vale por `1`, nem `"sim"` por `True`). Falta: `falta a resposta da pergunta <n> (<atributo>)`.
  - cada exceção: `regra` existe no catálogo e é adiável (D12); `motivo` é texto não vazio; `vence_em` é data e não é anterior a `today`; a mesma regra não aparece duas vezes. Vencida: `o adiamento da regra <id> venceu em <data>. Cumpra a regra ou peça à pessoa que renove pelo /nocode-sdd:profile.`
  - cada limitação: `descricao` texto não vazio; `desde` data.
  - data é `datetime.date` e não `datetime.datetime`.
- `components(attributes: dict) -> dict[str, list[str]]`: código -> números das perguntas que o ligaram, na ordem do catálogo; F-base sempre, com lista vazia.
- `verdict(rule: dict, profile: dict, today: date) -> str`: `"adiada"` se há exceção da regra ainda não vencida (a vencida não conta); para `bloqueia_em = "dado_real"`, `"bloqueia"` se `dados_reais`, senão `"avisa"`; nos demais, `"bloqueia"` se o estágio do perfil é igual ou posterior ao da regra, senão `"avisa"`.
- `linked_rules(profile: dict, today: date) -> list[tuple[dict, str]]`: as regras dos componentes ligados (respeitando o `quando` da regra) e K-09, cada uma com o veredito, na ordem do catálogo.

- `cases.json`: lista de `{"nome", "atributos", "componentes"}`. Casos obrigatórios, cada um partindo de "tudo não" (`eu`, `false`, `nao`, `nada`, `semanas`):

  | Caso | Componentes esperados |
  |---|---|
  | tudo não | F-base |
  | exemplo da seção 01 (`externa`, tela, dados pessoais, vários clientes, `exposta`, `incomodo`, insubstituíveis, `anos`) | F-base, F-priv, F-auth, F-tenant, F-dados, F-llm, F-ux, F-long |
  | só `audiencia = externa` | F-base, F-auth |
  | só `interface` | F-base, F-ux |
  | só `dados_pessoais` | F-base, F-priv |
  | só `alto_risco` | F-base, F-priv |
  | só `multi_cliente` | F-base, F-auth, F-tenant |
  | só `dinheiro` | F-base, F-auth, F-dados, F-money |
  | só `ia = interna` | F-base |
  | só `ia = exposta` | F-base, F-llm |
  | só `disponibilidade = incomodo` | F-base |
  | só `disponibilidade = critica` | F-base, F-oper |
  | só `dados_insubstituiveis` | F-base, F-dados |
  | só `distribuido` | F-base, F-dist |
  | só `horizonte = meses` | F-base, F-long |
  | só `horizonte = anos` | F-base, F-long |
  | só `regulado` | F-base, F-dados, F-oper, F-reg |
  | `equipe` e `critica` | F-base, F-oper |
  | `externa` e `critica` | F-base, F-auth, F-oper, F-perf |

- Apoios locais do teste: `attrs(**mudancas)` (os doze atributos de "tudo não", com as mudanças), `perfil(estagio="rascunho", dados_reais=False, excecoes=None, **mudancas)` (um perfil válido), `regra(id)` (a regra do catálogo) e `excecao(id, vence_em)`.

- [ ] **Passo 1: escrever os testes que falham:**

```python
def test_respostas_geram_os_componentes_esperados(self):
    for caso in CASOS:
        with self.subTest(caso=caso["nome"]):
            self.assertEqual(list(p.components(caso["atributos"])), caso["componentes"])

def test_componente_diz_qual_pergunta_o_ligou(self):
    self.assertEqual(p.components(attrs(dinheiro=True, regulado=True))["F-dados"], ["5", "11"])

def test_perfil_novo_e_valido(self):
    self.assertEqual(p.validate(p.new_profile(attrs(), "github", HOJE), HOJE), [])

def test_perfil_da_fase_2_pede_as_respostas_e_nada_mais(self):
    antigo = {"versao_do_perfil": 1, "estagio": "rascunho", "entrega": "github", "decidido_em": HOJE}
    problemas = p.validate(antigo, HOJE)
    self.assertEqual(len(problemas), 1); self.assertIn("/nocode-sdd:profile", problemas[0])

def test_tipos_e_valores_errados_viram_um_problema_cada(self):
    for chave, valor in (("estagio", 3), ("estagio", "producao"), ("entrega", "nuvem"),
                         ("dados_reais", "nao"), ("decidido_em", "2026-12-06"), ("versao_do_perfil", 2)):
    for atributo, valor in (("interface", "sim"), ("interface", 1), ("audiencia", "todos"), ("ia", True)):
    # e: chave desconhecida no primeiro nível e em atributos; atributo faltando cita o número da pergunta

def test_veredito_segue_o_estagio(self):
    self.assertEqual([p.verdict(regra("F-auth-1"), perfil(estagio=e), HOJE) for e in p.PROJECT_STAGES],
                     ["avisa", "bloqueia", "bloqueia", "bloqueia"])
    self.assertEqual([p.verdict(regra("F-oper-4"), perfil(estagio=e), HOJE) for e in p.PROJECT_STAGES],
                     ["avisa", "avisa", "avisa", "bloqueia"])
    self.assertEqual([p.verdict(regra("K-09"), perfil(estagio=e), HOJE) for e in p.PROJECT_STAGES],
                     ["avisa", "bloqueia", "bloqueia", "bloqueia"])

def test_f_priv_segue_o_dado_real_e_nao_o_estagio(self):
    self.assertEqual(p.verdict(regra("F-priv-1"), perfil(estagio="operado"), HOJE), "avisa")
    self.assertEqual(p.verdict(regra("F-priv-1"), perfil(estagio="rascunho", dados_reais=True), HOJE), "bloqueia")

def test_adiamento_vale_ate_o_dia_do_vencimento(self):
    hoje = perfil(estagio="piloto", excecoes=[excecao("F-auth-1", HOJE)])
    self.assertEqual(p.validate(hoje, HOJE), [])
    self.assertEqual(p.verdict(regra("F-auth-1"), hoje, HOJE), "adiada")
    ontem = perfil(estagio="piloto", excecoes=[excecao("F-auth-1", HOJE - timedelta(days=1))])
    self.assertIn("venceu", " ".join(p.validate(ontem, HOJE)))
    self.assertEqual(p.verdict(regra("F-auth-1"), ontem, HOJE), "bloqueia")

def test_o_que_nao_se_adia(self):
    for regra_id in ("K-09", "F-base-3", "F-nada-1"):                    # recusadas sempre
    # F-priv-1 e F-reg-1: aceitas com dados_reais = False, recusadas com True; regra repetida: recusada

def test_regras_ligadas_seguem_os_componentes(self):
    ids = [r["id"] for r, _ in p.linked_rules(perfil(), HOJE)]           # tudo não
    self.assertEqual(ids, ["F-base-1", "F-base-2", "F-base-3", "F-base-4", "F-base-5", "K-09"])
    com_priv = [r["id"] for r, _ in p.linked_rules(perfil(dados_pessoais=True), HOJE)]
    self.assertIn("F-priv-4", com_priv); self.assertNotIn("F-priv-5", com_priv)
    self.assertIn("F-priv-5", [r["id"] for r, _ in p.linked_rules(perfil(dados_pessoais=True, alto_risco=True), HOJE)])
```

- [ ] **Passo 2: rodar e ver falhar.** `uv run --no-project python -m unittest tests.test_kit_profile -v`.
- [ ] **Passo 3: implementar** as funções acima.
- [ ] **Passo 4: rodar e ver passar.** `scripts/check`.
- [ ] **Passo 5: commit.** `Valida o perfil, calcula os componentes e decide entre aviso e bloqueio`.

---

### Tarefa 3: comando `profile`

**Arquivos:**
- Criar: `plugins/nocode-sdd/kit/checks/profile`, `tests/test_kit_profile_cli.py`
- Modificar: `plugins/nocode-sdd/kit/checks/_profile.py`, `plugins/nocode-sdd/scripts/scaffold` (`KIT_FILES`, modo 0o755), `tests/test_scaffold.py`, `tests/kit_helpers.py`, `plugins/nocode-sdd/.claude-plugin/plugin.json` (0.2.2)

**Interfaces:**
- Em `_profile.py`:
  - `apply(profile: dict | None, changes: dict, day: date) -> dict`: cópia do perfil com as mudanças e `decidido_em = day`. `changes`: `{"set": {chave: valor}, "adiar": {"regra", "motivo", "vence_em"} | None, "retirar": [id, ...]}`. `set` aceita `estagio`, `dados_reais` e qualquer atributo. Depois de aplicar, todo atributo condicional cuja condição deixou de valer volta ao seu `senao` (com `dados_pessoais = false`, `alto_risco` volta a `false`). Adiar uma regra já adiada substitui o adiamento. Perfil sem `atributos` (o da fase 2): as mudanças têm de trazer os doze; as demais chaves são mantidas, e `dados_reais` entra como `false`. Com `profile = None`, parte de `new_profile` com `entrega = "github"`.
  - `render(profile: dict) -> str`: o arquivo inteiro, sempre igual para o mesmo perfil: linha de cabeçalho dizendo que o arquivo muda pelo `/nocode-sdd:profile`; chaves de primeiro nível na ordem do schema, com os valores possíveis em comentário; `[atributos]` na ordem das perguntas, cada linha com `# pergunta <n>`; depois `[[excecoes]]` e `[[limitacoes]]`. Textos passam por `lib._toml_str`. `tomllib.loads(render(x)) == x`.
  - `diff(before: dict | None, after: dict, today: date) -> dict`: `{"estagio": (antes, depois) | None, "dados_reais": (antes, depois) | None, "respostas": [(numero, atributo, antes, depois)], "ligam": [codigo], "desligam": [codigo], "passam_a_bloquear": [id], "deixam_de_bloquear": [id]}`. `before` sem `atributos` conta como "só F-base". As duas últimas listas consideram só regras ligadas depois da mudança e comparam o veredito antes e depois; regra de componente que acabou de ligar e já nasce bloqueando entra em `passam_a_bloquear`.
- `scripts/checks/profile <subcomando>`; saída 0 certo, 1 perfil ou resultado inválido (uma linha por problema no erro padrão), 2 uso errado ou mudança recusada. Texto em pt-BR, feito para o agente repassar em linguagem de negócio:
  - `questions`: cada pergunta com o número, o atributo, o texto e as opções (`rótulo` e, entre colchetes, o valor a registrar); a 3b diz quando é feita. Não precisa de projeto.
  - `show`: estágio, entrega, se há dado real, cada resposta pelo rótulo da opção, os componentes ligados com o nome e a pergunta que ligou cada um, e os adiamentos com a data.
  - `rules`: por componente ligado, cada regra com `id (nome)`, a exigência, o veredito (`bloqueia`; `avisa, bloqueia a partir de <estágio>`; `adiada até <data>: <motivo>`) e, nas computacionais, `conferida por script`.
  - `show` e `rules` funcionam sempre que o arquivo abre e traz os doze atributos; outro problema do perfil (adiamento vencido, por exemplo) sai no erro padrão, sem mudar a saída 0. Sem os atributos: saída 1 com a frase de `validate`.
  - `check`: valida o perfil do projeto.
  - `diff <mudança>`: a diferença, em blocos com título: estágio, respostas que mudam, componentes que ligam (com as regras e o veredito de cada uma) e que desligam, "Regras que passam a bloquear", "Regras que deixam de bloquear". Sem diferença: `Nada muda.`
  - `render <mudança>`: o arquivo resultante na saída padrão.
  - `diff` e `render` validam só o resultado: um perfil atual inválido (adiamento vencido, respostas faltando) não impede a mudança que o conserta. Resultado inválido: saída 1, os problemas no erro padrão e nada na saída padrão. Arquivo atual que não abre: saída 1 com a frase de `load`.
  - `<mudança>`: `--set chave=valor` (repetível; `true` e `false` viram booleano), `--answers <arquivo.json>` (lê a chave `atributos`), `--adiar <regra> --motivo <caminho> --vence <AAAA-MM-DD>`, `--retirar <regra>` (repetível), `--data <AAAA-MM-DD>` (padrão: hoje), `--novo` (ignora o perfil do projeto e parte do zero; exige `--answers`).
  - O projeto é a cópia que contém a pasta corrente (`lib.copy_root`). Fora de repositório, só `questions` e `diff`/`render` com `--novo` funcionam.
- Em `tests/kit_helpers.py`:
  - `PROFILE_ANSWERS`: os doze atributos de "tudo não".
  - `write_profile(project, **changes)`: grava `docs/profile.toml` com `render` de um perfil válido; aceita `estagio=`, `dados_reais=`, atributos e `excecoes=`.
  - `save_profile(project, text)`: grava o texto em `docs/profile.toml`, como o agente faria com a saída de `render`.
  - `profile_cli(project, *args, cwd=None)`: o `run` que já existe, com o script `profile`.
  - `section(output, title) -> str`: as linhas do bloco cujo título contém `title`, até a próxima linha em branco.
- No `setUp` de `tests/test_kit_profile_cli.py`: `make_project` e `write_profile(self.p)`. O `make_project` só passa a gravar o perfil sozinho na Tarefa 6.

- [ ] **Passo 1: escrever os testes que falham:**

```python
def test_questions_traz_as_doze_na_ordem_e_o_valor_de_cada_opcao(self):
    saida = profile_cli(self.p, "questions").stdout
    self.assertLess(saida.index("Pergunta 1 "), saida.index("Pergunta 3b "))
    self.assertIn("[externa]", saida); self.assertIn("[true]", saida)

def test_show_mostra_estagio_respostas_e_componentes_com_a_origem(self):
    write_profile(self.p, dinheiro=True)
    saida = profile_cli(self.p, "show").stdout
    for trecho in ("rascunho", "F-money (Dinheiro)", "pergunta 5", "F-base"):
        self.assertIn(trecho, saida)
    self.assertNotIn("F-llm", saida)

def test_rules_marca_cada_regra_com_o_veredito(self):
    write_profile(self.p, audiencia="externa", estagio="piloto")
    saida = profile_cli(self.p, "rules").stdout
    self.assertRegex(saida, r"F-auth-1 .*bloqueia")
    self.assertRegex(saida, r"F-auth-2 .*avisa, bloqueia a partir de lançado")
    self.assertRegex(saida, r"K-09 .*conferida por script")
    self.assertNotRegex(saida, r"F-base-1 .*conferida por script")

def test_diff_de_resposta_mostra_o_que_liga_e_o_que_passa_a_exigir(self):
    r = profile_cli(self.p, "diff", "--set", "dinheiro=true")
    for trecho in ("F-money", "F-auth", "F-dados", "F-money-1", "pergunta 5"):
        self.assertIn(trecho, r.stdout)

def test_diff_de_estagio_mostra_o_que_passa_a_bloquear_e_o_inverso(self):
    write_profile(self.p, audiencia="externa")
    saida = profile_cli(self.p, "diff", "--set", "estagio=piloto").stdout
    self.assertIn("F-auth-1", section(saida, "passam a bloquear"))
    write_profile(self.p, audiencia="externa", estagio="piloto")
    saida = profile_cli(self.p, "diff", "--set", "estagio=rascunho").stdout
    self.assertIn("F-auth-1", section(saida, "deixam de bloquear"))

def test_diff_que_desliga_componente(self):       # dinheiro true -> false: F-money desliga

def test_responder_nao_a_pergunta_3_zera_a_3b_e_desliga_f_priv(self):
    write_profile(self.p, dados_pessoais=True, alto_risco=True)
    texto = profile_cli(self.p, "render", "--set", "dados_pessoais=false").stdout
    self.assertFalse(tomllib.loads(texto)["atributos"]["alto_risco"])
    self.assertIn("F-priv", section(profile_cli(self.p, "diff", "--set", "dados_pessoais=false").stdout, "desligam"))

def test_diff_sem_mudanca_diz_que_nada_muda(self):
def test_diff_novo_parte_do_zero_e_funciona_fora_de_repositorio(self):

def test_render_e_estavel_e_volta_ao_mesmo_perfil(self):
    texto = profile_cli(self.p, "render", "--set", "estagio=piloto", "--data", "2026-12-06").stdout
    self.assertEqual(tomllib.loads(texto)["estagio"], "piloto")
    save_profile(self.p, texto)
    self.assertEqual(profile_cli(self.p, "render", "--data", "2026-12-06").stdout, texto)
    self.assertIn("# pergunta 3b", texto)

def test_render_preserva_adiamentos_e_limitacoes_com_aspas_e_acentos(self):
def test_adiar_substitui_e_retirar_remove(self):

def test_adiamento_vencido_pode_ser_renovado_ou_retirado(self):
    write_profile(self.p, audiencia="externa", excecoes=[excecao("F-auth-1", ONTEM)])
    self.assertEqual(profile_cli(self.p, "check").returncode, 1)
    self.assertEqual(profile_cli(self.p, "render", "--retirar", "F-auth-1").returncode, 0)
    renova = ["--adiar", "F-auth-1", "--motivo", "docs/adr/0002-x.md", "--vence", "2099-01-01"]
    self.assertEqual(profile_cli(self.p, "render", *renova).returncode, 0)
    self.assertEqual(profile_cli(self.p, "rules").returncode, 0)        # mostra, com o problema no erro padrão

def test_perfil_da_fase_2_vira_completo_com_as_doze_respostas(self):
    # perfil só com as quatro chaves: `show` sai com 1; `render --answers` sai com 0, mantém
    # estagio e entrega, grava dados_reais = false; `render --set dinheiro=true` sai com 1

def test_ligar_dado_real_com_adiamento_de_f_priv_exige_retirar_no_mesmo_comando(self):
    # --set dados_reais=true: saída 1; com --retirar F-priv-1 junto: saída 0

def test_mudanca_invalida_e_recusada_sem_nada_na_saida(self):
    for args in (["--set", "interface=sim"], ["--set", "cor=azul"], ["--set", "estagio=producao"],
                 ["--adiar", "K-09", "--motivo", "docs/adr/0001-x.md", "--vence", "2099-01-01"],
                 ["--adiar", "F-auth-1", "--motivo", "docs/adr/0001-x.md", "--vence", "ontem"]):
        r = profile_cli(self.p, "render", *args)
        self.assertEqual((r.returncode, r.stdout), (2, ""), args)
        self.assertNotIn("Traceback", r.stderr)

def test_check_acusa_perfil_ilegivel_sem_traceback(self):
def test_le_o_perfil_da_copia_em_que_roda(self):   # worktree com estágio diferente
def test_rodar_o_comando_nao_deixa_pycache_no_kit(self):
```

- [ ] **Passo 2: rodar e ver falhar.** `uv run --no-project python -m unittest tests.test_kit_profile_cli -v`.
- [ ] **Passo 3: implementar** `apply`, `render`, `diff` e o comando.
- [ ] **Passo 4: rodar e ver passar.** `scripts/check`.
- [ ] **Passo 5: commit e pull request A.** `Adiciona o comando profile do kit`; versão 0.2.2.

---

### Tarefa 4: o gerador grava o perfil completo

**Arquivos:**
- Modificar: `plugins/nocode-sdd/scripts/scaffold`, `tests/test_scaffold.py`, `tests/fixtures/scaffold/answers.json`, `tests/fixtures/scaffold/expected/docs/profile.toml`, `tests/integration/_common.py` (`ANSWERS`)
- Remover: `plugins/nocode-sdd/kit/templates/profile.toml`

**Interfaces:**
- `answers.json` ganha a chave obrigatória `atributos`, um objeto com os doze atributos. O `scaffold` define `sys.dont_write_bytecode = True` antes de importar `_profile` de `kit/checks/` (sem isso fica um `__pycache__` dentro do plugin); recusa com saída 2 e a frase de `validate` quando falta ou sobra atributo ou o valor não é aceito; e grava `docs/profile.toml` com `render(new_profile(atributos, entrega, data))`.
- O modelo `templates/profile.toml` sai de `KIT_FILES`. A lista impressa ao final continua trazendo `docs/profile.toml`: passa a ser os destinos de `KIT_FILES` mais esse caminho, em ordem alfabética.
- Em `tests/test_scaffold.py`: `docs/profile.toml` sai de `MODELOS` e é comparado com o fixture num teste próprio; `test_gera_a_arvore_esperada` continua comparando o conjunto de caminhos e a lista impressa. O fixture usa os atributos do exemplo da seção 01.

- [ ] **Passo 1: escrever os testes que falham.** No lugar de `test_perfil_gerado_tem_as_quatro_chaves`:

```python
def test_perfil_gerado_traz_as_respostas_e_e_valido(self):
    self.gera(); init_git(self.dest)
    perfil = tomllib.loads((self.dest / "docs/profile.toml").read_text(encoding="utf-8"))
    self.assertEqual(perfil["atributos"], json.loads(ANSWERS.read_text(encoding="utf-8"))["atributos"])
    self.assertEqual((perfil["estagio"], perfil["dados_reais"]), ("rascunho", False))
    self.assertEqual(profile_cli(self.dest, "check").returncode, 0)

def test_perfil_gerado_e_igual_ao_esperado(self):                    # bytes do fixture

def test_recusa_atributo_faltando_sobrando_ou_com_valor_errado(self):
    for mudanca in ({"interface": None}, {"cor": "azul"}, {"interface": "sim"}, {"audiencia": "todos"}):
        ...  # saída 2, o nome do atributo no erro, destino não criado

def test_recusa_respostas_sem_atributos(self):                       # saída 2, "atributos" no erro
def test_gerar_nao_deixa_pycache_no_plugin(self):
```

`test_kit_files_cobre_todo_arquivo_do_kit` continua valendo sem mudança.

- [ ] **Passo 2: rodar e ver falhar.**
- [ ] **Passo 3: implementar** e regenerar o fixture esperado do perfil.
- [ ] **Passo 4: rodar e ver passar.** `scripts/check`; os scripts de `tests/integration/` com `--dry-run`.
- [ ] **Passo 5: commit.** `O gerador grava o perfil completo a partir das respostas`.

---

### Tarefa 5: o `setup` faz as perguntas, e o `AGENTS.md` gerado explica o perfil

**Arquivos:**
- Modificar: `plugins/nocode-sdd/skills/setup/SKILL.md`, `plugins/nocode-sdd/kit/templates/AGENTS.md`, `tests/fixtures/scaffold/expected/AGENTS.md`, `tests/test_skills.py`, `tests/test_scaffold.py`

**Interfaces:**
- `setup`, passo 3, depois das cinco perguntas atuais: rodar `"${CLAUDE_PLUGIN_ROOT}/kit/checks/profile" questions` e fazer cada pergunta como está impressa, uma por vez, sem reescrever; a 3b só para quem respondeu sim à 3 (senão vale `false`). O `setup` não pergunta o estágio.
- `setup`, passo 4, nesta ordem: gravar o JSON no arquivo temporário, já com `atributos`; rodar `"${CLAUDE_PLUGIN_ROOT}/kit/checks/profile" diff --novo --answers <arquivo>` e repassar em linguagem de negócio o que as respostas ligam e o que cada componente vai exigir, dizendo que no começo quase tudo só avisa; pedir a confirmação da pessoa (resposta trocada: corrige o arquivo e mostra de novo); só então rodar o `scaffold`.
- `setup`, passo 8: diz que o perfil muda depois pelo `/nocode-sdd:profile`.
- Modelo `AGENTS.md`: `scripts/checks/profile` na lista de comandos e uma seção curta "Perfil" (no máximo oito linhas): o que é `docs/profile.toml`; os componentes são calculados e nunca gravados; `scripts/checks/profile rules` lista as regras que valem neste projeto e se cada uma avisa ou bloqueia; o agente nunca altera o perfil por conta própria, só sugere que o dono rode `/nocode-sdd:profile`.

- [ ] **Passo 1: escrever os testes que falham:**

```python
def test_setup_le_as_perguntas_do_kit_no_passo_3(self):
    passo3 = self.secoes_do_setup()[3]
    self.assertIn('kit/checks/profile" questions', passo3)
    self.assertNotIn("estágio", passo3)

def test_setup_confirma_o_perfil_entre_gravar_as_respostas_e_gerar(self):
    passo4 = self.secoes_do_setup()[4]
    ordem = [passo4.index(t) for t in ("mktemp", "atributos", "diff --novo --answers", "scripts/scaffold")]
    self.assertEqual(ordem, sorted(ordem))

def test_setup_envia_as_chaves_que_o_gerador_exige(self):
    # cada chave de REQUIRED do scaffold, mais `atributos`, aparece no passo 4

def test_nenhuma_skill_repete_o_texto_das_perguntas(self):
    perguntas = [q["texto"] for q in tomllib.loads((KIT / "checks" / "questions.toml").read_text(encoding="utf-8"))["pergunta"]]
    for path in SKILLS.glob("*/SKILL.md"):
        for texto in perguntas:
            self.assertNotIn(texto, path.read_text(encoding="utf-8"), path.parent.name)

def test_agents_md_gerado_explica_o_perfil(self):
    for trecho in ("docs/profile.toml", "scripts/checks/profile rules", "/nocode-sdd:profile"):
        self.assertIn(trecho, texto)
```

- [ ] **Passo 2: rodar e ver falhar.**
- [ ] **Passo 3: editar** a skill e o modelo; atualizar o fixture.
- [ ] **Passo 4: rodar e ver passar.** `scripts/check`.
- [ ] **Passo 5: commit.** `O setup faz as perguntas do perfil`.

---

### Tarefa 6: o `verify` confere o perfil e a K-09, e o estágio muda o resultado do guard

**Arquivos:**
- Modificar: `plugins/nocode-sdd/kit/checks/verify`, `plugins/nocode-sdd/kit/checks/_profile.py`, `plugins/nocode-sdd/kit/checks/profile` (bloco dos sensores no `diff`), `plugins/nocode-sdd/kit/commands/check`, `tests/kit_helpers.py`, `tests/test_kit_archive_verify.py`, `tests/test_scaffold.py`, `plugins/nocode-sdd/.claude-plugin/plugin.json` (0.2.3)
- Criar: `tests/test_kit_profile_sensors.py`

**Interfaces:**
- Em `_profile.py`:
  - `MARKER = "nocode-sdd: nao-configurado"`; `COMMANDS = ("scripts/check", "scripts/test", "scripts/accept", "scripts/build")`.
  - `unconfigured(root: Path) -> list[str]`: os comandos que existem e ainda trazem a marca.
  - `sensors(root: Path, profile: dict, today: date) -> tuple[list[str], list[str]]`: `(bloqueios, avisos)` dos sensores computacionais que dependem do perfil. Hoje, só K-09.
- No `verify`, sempre (com e sem `--entrega`), antes das conferências das mudanças:
  - F-base-5: `load` e `validate`. Cada problema vira `projeto: <frase>`. Arquivo ausente: `projeto: docs/profile.toml não existe. Restaure-o pelo git.`
  - K-09, só com perfil válido: bloqueio vira `projeto: K-09 (comandos configurados): <lista> ainda não foram configurados, e o projeto está no estágio <estágio>. Faça a mudança de fundação, ou peça à pessoa que volte o estágio pelo /nocode-sdd:profile.`; aviso vira a linha `AVISO: K-09 (comandos configurados): <lista> ainda não conferem o projeto. Isso é preenchido na mudança de fundação; avisa no estágio rascunho e bloqueia a partir de piloto.` no erro padrão, sem mudar a saída.
- `profile diff` ganha o bloco final "Conferido por script, bloquearia agora:", com os bloqueios de `sensors` para o perfil resultante; o bloco só aparece quando há algum.
- `kit/commands/check`: sai a linha `echo "AVISO: ..."`. A marca e a chamada ao `verify` ficam.
- `make_project(tmp, branch="main", stage="rascunho", configured=True)`: grava `docs/profile.toml` válido e, com `configured`, tira a linha da marca dos quatro comandos copiados (D20).

- [ ] **Passo 1: escrever os testes que falham.** Em `tests/test_kit_profile_sensors.py`:

```python
def test_k09_avisa_em_rascunho_e_bloqueia_a_partir_de_piloto(self):
    p = make_project(self.tmp, configured=False)
    r = run(p, "verify")
    self.assertEqual(r.returncode, 0); self.assertIn("AVISO: K-09", r.stderr)
    for estagio in ("piloto", "lancado", "operado"):
        write_profile(p, estagio=estagio)
        r = run(p, "verify")
        self.assertEqual(r.returncode, 1, estagio)
        self.assertIn("projeto: K-09 (comandos configurados): scripts/check, scripts/test, scripts/accept, scripts/build", r.stderr)

def test_k09_cita_so_os_comandos_ainda_nao_configurados(self):
def test_comandos_configurados_passam_em_qualquer_estagio_e_em_silencio(self):

def test_sem_perfil_bloqueia(self):                 # "docs/profile.toml não existe"
def test_perfil_da_fase_2_bloqueia_e_manda_rodar_o_profile(self):
def test_perfil_ilegivel_ou_invalido_bloqueia_sem_traceback(self):
def test_adiamento_vencido_bloqueia_e_o_que_vence_hoje_nao(self):
def test_com_perfil_invalido_a_k09_nao_e_avaliada(self):   # só os problemas do perfil

def test_guard_de_encerramento_bloqueia_com_a_frase_do_perfil_invalido(self):
    p = make_project(self.tmp)
    (p / "docs/profile.toml").write_text('estagio = 3\n', encoding="utf-8")
    bloqueio = json.loads(stop_hook(p).stdout)
    self.assertEqual(bloqueio["decision"], "block")
    self.assertIn("projeto:", bloqueio["reason"]); self.assertNotIn("Traceback", bloqueio["reason"])

def test_diff_avisa_o_que_bloquearia_agora(self):
    p = make_project(self.tmp, configured=False)
    saida = profile_cli(p, "diff", "--set", "estagio=piloto").stdout
    self.assertIn("K-09", section(saida, "bloquearia agora"))
```

Em `tests/test_scaffold.py`, com o projeto gerado pelo `scaffold` de verdade (comandos ainda esqueleto, estágio rascunho):

```python
def test_projeto_gerado_passa_no_proprio_check_com_o_aviso_da_k09(self):
    r = subprocess.run(["scripts/check"], cwd=self.dest, capture_output=True, text=True)
    self.assertEqual(r.returncode, 0, r.stderr); self.assertIn("AVISO: K-09", r.stderr)

def test_mudar_o_estagio_muda_o_resultado_do_guard(self):
    self.gera(); init_git(self.dest)
    self.assertEqual(stop_hook(self.dest).stdout.strip(), "")                  # rascunho: encerra
    save_profile(self.dest, profile_cli(self.dest, "render", "--set", "estagio=piloto").stdout)
    bloqueio = json.loads(stop_hook(self.dest).stdout)
    self.assertEqual(bloqueio["decision"], "block"); self.assertIn("K-09", bloqueio["reason"])
    save_profile(self.dest, profile_cli(self.dest, "render", "--set", "estagio=rascunho").stdout)
    self.assertEqual(stop_hook(self.dest).stdout.strip(), "")                  # de volta: encerra

def test_o_guard_le_o_estagio_da_copia_em_que_a_sessao_esta(self):
    # cópia isolada em piloto bloqueia; a pasta principal, em rascunho, não

def test_entrega_no_ci_reprova_em_piloto_com_comando_nao_configurado(self):
    # verify --entrega: 0 em rascunho, 1 em piloto
```

`test_projeto_gerado_passa_no_proprio_check` (que espera o aviso antigo do esqueleto) é substituído pelo primeiro; `test_encerramento_do_projeto_gerado_passa_sem_saida` continua valendo.

- [ ] **Passo 2: rodar e ver falhar.**
- [ ] **Passo 3: implementar.** Ajustar em `tests/test_kit_archive_verify.py` só o que o perfil novo exigir; as asserções de silêncio continuam valendo com `make_project` padrão.
- [ ] **Passo 4: rodar e ver passar.** `scripts/check`.
- [ ] **Passo 5: commit e pull request B.** `O verify confere o perfil e os comandos não configurados conforme o estágio`; versão 0.2.3.

---

### Tarefa 7: skill `profile`

**Arquivos:**
- Criar: `plugins/nocode-sdd/skills/profile/SKILL.md`
- Modificar: `plugins/nocode-sdd/kit/checks/pretool` (D19), `tests/test_skills.py`, `tests/test_kit_guard_confirm.py`, `plugins/nocode-sdd/.claude-plugin/plugin.json` (0.2.4)

**Interfaces:**
- Frontmatter: `name: profile`; `description` em pt-BR dizendo que mostra e altera o perfil e que só roda quando a pessoa invoca; `disable-model-invocation: true`; `argument-hint: "[o que você quer ver ou mudar]"`.
- Regras gerais, iguais às do `change`: linguagem de negócio, uma pergunta por vez, área protegida do aplicativo, nunca procurar outro jeito depois de uma recusa.
- Passos:
  1. **Pré-condições.** Existem `docs/profile.toml` e `scripts/checks/profile`. Sem o segundo: o projeto foi preparado por uma versão anterior e precisa da atualização do kit, que ainda não existe; pare.
  2. **Mostrar.** `scripts/checks/profile show`, repassado em linguagem de negócio, com o que o comando disser de problema (adiamento vencido, por exemplo). Se faltarem as respostas, diga isso: a mudança será responder às onze perguntas.
  3. **O que mudar.** Uma resposta, o estágio, a existência de dado real, adiar ou retirar o adiamento de uma regra, ou nada (termina aqui, sem criar nada).
  4. **Cópia isolada.** Só quando há o que mudar. `git fetch origin`; branch `profile/<AAAA-MM-DD>-<nome-curto>` a partir de `origin/main`. Sessão na cópia criada pelo aplicativo (branch `claude/...`): renomeia a branch e confere que parte de `origin/main`. Sessão na cópia de uma mudança (`change/...`): sai dela para a pasta principal, sem remover a cópia, como o `change` faz. Nos demais casos, cria a cópia com `superpowers:using-git-worktrees`. Os passos seguintes rodam dentro dessa cópia, para a diferença ser calculada sobre o perfil da versão principal.
  5. **Perguntar.** Para respostas, `scripts/checks/profile questions`: o texto e os rótulos são repetidos como estão, sem reescrever; o valor registrado é o que vem entre colchetes. Para o estágio, as quatro descrições da seção 01. Ao avançar para piloto ou além num projeto com dados de pessoas, pergunte também se já existe dado real. Para adiamento: a regra, o motivo e a data; reserve já o caminho do registro de decisão (`docs/adr/<próximo número>-perfil-<nome-curto>.md`), que vai em `--motivo`.
  6. **Diferença.** `scripts/checks/profile diff <mudança>`. Mostre: o que liga e desliga, o que cada componente passa a exigir, o que passa a bloquear e o que deixa de bloquear. Diga que as regras sem script são conferidas pelo verificador na próxima mudança, e que uma regra que já bloqueia e não está cumprida impede a entrega até ser cumprida ou adiada. Se houver o bloco "bloquearia agora": explique o que precisa ser feito antes e pare aqui, sem gravar; a mudança não teria como ser entregue.
  7. **Aprovação.** Pergunta em uma frase; sem o "sim", nada é gravado.
  8. **Gravar.** `scripts/checks/profile render <mudança>`; o conteúdo impresso vai inteiro para `docs/profile.toml`, numa gravação só, pela ferramenta de escrever arquivos, depois de avisar a pessoa do clique. Em seguida `scripts/checks/profile show`, para conferir que o gravado é o aprovado.
  9. **Registro de decisão.** `docs/adr/<próximo número>-perfil-<nome-curto>.md`: resumo de negócio, o que mudou, a diferença e o motivo.
  10. **Entregar.** `scripts/check`; commit em pt-BR; `git push`; `gh pr create`; `gh pr checks --watch` (com a mesma espera do `change`); verde: `gh pr merge --squash` e `git pull --ff-only` na pasta principal. Vermelho: diga o que bloqueou e não mescle.
- `pretool`: constante `PROFILE_CHANGE = "numa mudança de perfil"`; em `_sensitive_file_decision`, o contexto é esse só quando o arquivo é `docs/profile.toml` e `lib.current_branch(root)` começa com `profile/`.

- [ ] **Passo 1: escrever os testes que falham**, em `tests/test_skills.py`:

```python
def test_profile_so_roda_por_invocacao_da_pessoa(self):
    self.assertEqual(frontmatter(SKILLS / "profile" / "SKILL.md")["disable-model-invocation"], "true")

def test_profile_percorre_os_passos_na_ordem(self):
    texto = (SKILLS / "profile" / "SKILL.md").read_text(encoding="utf-8")
    ordem = ["scripts/checks/profile show", "profile/<AAAA-MM-DD>", "scripts/checks/profile questions",
             "scripts/checks/profile diff", "scripts/checks/profile render", "gh pr create", "gh pr merge --squash"]
    posicoes = [texto.index(t) for t in ordem]
    self.assertEqual(posicoes, sorted(posicoes))

def test_profile_grava_pela_ferramenta_e_nunca_por_redirecionamento(self):
    # cita a ferramenta de escrever arquivos; não traz "> docs/profile.toml"

def test_profile_para_quando_a_mudanca_bloquearia_e_nao_grava_sem_aprovacao(self):
    # no passo 6: "bloquearia agora" e "pare"; no passo 7: nada é gravado sem o sim

def test_profile_pergunta_do_dado_real_ao_avancar_o_estagio(self):
def test_profile_trata_sessao_em_copia_de_mudanca_e_projeto_sem_o_comando(self):
```

E em `tests/test_kit_guard_confirm.py`:

```python
def test_aviso_do_perfil_diz_mudanca_de_perfil_na_branch_de_perfil(self):
    git(self.p, "checkout", "-b", "profile/2026-12-06-piloto")
    decisao, motivo = pretool(self.p, "Write", {"file_path": str(self.p / "docs/profile.toml")})
    self.assertEqual(decisao, "ask")
    self.assertEqual(motivo, "O agente quer alterar docs/profile.toml, o perfil do projeto, numa mudança de perfil. Você confirma?")
    _, outro = pretool(self.p, "Write", {"file_path": str(self.p / "AGENTS.md")})
    self.assertIn("fora de uma mudança em andamento", outro)
```

- [ ] **Passo 2: rodar e ver falhar.**
- [ ] **Passo 3: escrever a skill** (com `superpowers:writing-skills`) e o ajuste do `pretool`.
- [ ] **Passo 4: rodar e ver passar.** `scripts/check`, que inclui `claude plugin validate --strict`.
- [ ] **Passo 5: commit e pull request C.** `Adiciona a skill profile`; versão 0.2.4.

---

### Tarefa 8: verificador e `change` usam as regras dos componentes ligados

**Arquivos:**
- Modificar: `plugins/nocode-sdd/agents/reviewer.md`, `plugins/nocode-sdd/skills/change/SKILL.md`, `tests/test_skills.py`, `plugins/nocode-sdd/.claude-plugin/plugin.json` (0.2.5)

**Interfaces:**
- `reviewer`:
  - lê `docs/profile.toml` e roda `scripts/checks/profile rules` (somado ao que já roda). Se o comando não existir (projeto preparado antes desta fase), diz isso em `## Riscos` e segue sem as conferências do perfil;
  - conferência nova: para cada regra listada que não é "conferida por script", o projeto cumpre? (A5: o projeto, não só a mudança.) Três resultados: cumprida; não cumprida; ainda não se aplica, quando o projeto ainda não tem aquilo de que a regra fala (por exemplo, separação por cliente antes de existir qualquer dado guardado). Não cumprida e marcada `bloqueia`: impedimento. Não cumprida e marcada `avisa`: vai em `## Riscos`, com o estágio a partir do qual passa a bloquear. `adiada`: uma linha em `## Riscos` com a data. "Ainda não se aplica": uma linha em `## O que não foi testado`;
  - conferência nova: sinais de perfil desatualizado, os quatro da seção 01 (coluna com cara de dado pessoal sem F-priv; cadastro público sem F-auth; biblioteca de IA sem F-llm; biblioteca de pagamento sem F-money) e sinal de dado real com `dados_reais = false`. Cada um vai em `## Riscos`, com a sugestão de a pessoa rodar `/nocode-sdd:profile`;
  - `docs/profile.toml` alterado na branch da mudança é impedimento: o perfil só muda pelo `/nocode-sdd:profile` (D22);
  - a lista fechada de impedimentos passa de quatro para seis itens: os dois novos são "regra do perfil que já bloqueia neste estágio e não está cumprida" e "perfil alterado dentro da mudança". Os cinco títulos do relatório não mudam.
- `change`:
  - passo 3: antes da conversa, rodar `scripts/checks/profile rules` e levar as regras para o design (se o comando não existir, seguir sem elas); se o pedido contradiz uma resposta do perfil (por exemplo, cadastro público com audiência "só eu"), dizer isso à pessoa e sugerir `/nocode-sdd:profile` antes de seguir;
  - passo 8: regra do perfil não cumprida volta ao passo 7 como qualquer impedimento; se a pessoa preferir adiar, o caminho é `/nocode-sdd:profile`.

- [ ] **Passo 1: escrever os testes que falham:**

```python
def test_reviewer_recebe_as_regras_do_perfil_e_classifica_pelo_veredito(self):
    secoes = self.secoes_do_reviewer()
    self.assertIn("scripts/checks/profile rules", secoes["O que você roda"])
    confere = secoes["O que você confere"]
    for trecho in ("bloqueia", "avisa", "adiada", "conferida por script", "ainda não se aplica", "/nocode-sdd:profile"):
        self.assertIn(trecho, confere)

def test_reviewer_tem_seis_impedimentos_e_os_mesmos_cinco_titulos(self):
def test_reviewer_trata_perfil_alterado_na_mudanca_como_impedimento(self):
def test_reviewer_confere_os_sinais_de_perfil_desatualizado(self):
def test_reviewer_e_change_seguem_sem_o_comando_em_projeto_antigo(self):
def test_change_le_as_regras_na_descoberta(self):
    self.assertIn("scripts/checks/profile rules", self.secoes_do_change()[3])
```

- [ ] **Passo 2: rodar e ver falhar.**
- [ ] **Passo 3: editar** o agent e a skill.
- [ ] **Passo 4: rodar e ver passar.** `scripts/check`.
- [ ] **Passo 5: commit e pull request D.** `O verificador confere as regras dos componentes ligados`; versão 0.2.5.

---

### Tarefa 8b: ajustes da validação da versão 0.2.1 e da revisão da skill `profile`

Acrescentada ao plano em 2026-12-07, a pedido do autor: os achados 1 a 5 do ADR 0010 e os dois cenários de regressão defasados entram na fase 3, em pull request próprio, depois do PR D e antes do roteiro no aplicativo. Leva junto os cinco pontos menores que a revisão do PR C deixou na skill `profile`. Os achados 6 a 9 do ADR 0010 ficam fora.

**Arquivos:**
- Modificar: `plugins/nocode-sdd/skills/change/SKILL.md`, `plugins/nocode-sdd/skills/setup/SKILL.md`, `plugins/nocode-sdd/skills/profile/SKILL.md`, `plugins/nocode-sdd/kit/templates/gitignore`, `tests/fixtures/scaffold/expected/.gitignore`, `tests/test_skills.py`, `tests/test_scaffold.py` (só se algum teste fixar o `.gitignore`), `tests/integration/superpowers/run`, `tests/integration/permissions/run`, `tests/integration/README.md` (só se descrever o que muda), `plugins/nocode-sdd/.claude-plugin/plugin.json` (0.2.6)

**Interfaces:**

`change` (achados 1 a 4 do ADR 0010):
- Passo 7, anúncio dos arquivos de regras (achado 1). O anúncio vira um item próprio, feito logo antes de invocar a construção, com modelo fixo, uma linha por arquivo:
  `- <arquivo>: <papel dele em palavras simples>. Hoje: <como funciona>. Depois da mudança: <como vai funcionar>.`
  O texto diz que a menção feita na apresentação do gate 1 (quantos arquivos e quando) não vale como este anúncio, e que o anúncio é feito mesmo que a pessoa já saiba que haverá cliques. Não há parada nova: depois do anúncio a construção segue. O restante do parágrafo (em qual tarefa estão juntas, um clique por arquivo, aviso antes de um arquivo fora do anúncio) fica.
- Passo 6, cabeçalhos das tarefas (achado 3). Os cabeçalhos do `tasks.md` usam a palavra `Task`: `### Task 1: Congelamento do aceite`, `### Task 2: ...`; o resto do título fica em português. Motivo, dito no texto: a ferramenta do superpowers que separa as instruções de cada tarefa só reconhece essa palavra. O `freeze` aceita as duas formas e não muda; conferir isso no código e nos testes do `freeze` antes de escrever, e relatar NEEDS_CONTEXT se não aceitar. As menções em prosa a "Tarefa 1" no resto da skill, no verificador e no kit não mudam.
- Passo 7, verificações rápidas antes do congelamento (achado 4). Na primeira tarefa, antes de `scripts/checks/freeze`: rodar `scripts/check` e corrigir o que ele apontar nos testes de aceite. Motivo, dito no texto: depois de congelado, o teste só muda com reabertura.
- Passo 7, pasta de rascunho (achado 2). A pasta `.superpowers/`, que o superpowers cria durante a construção, fica onde está: o git a ignora, e ela não é apagada.

`change` (menores da revisão do PR D):
- Passos 3 e 8: `git merge --no-edit origin/main` no lugar de `git merge origin/main`, para o git não abrir um editor de mensagem.
- Passo 8: quando a volta é só para trazer a mudança de perfil que adiou a regra, dizer que não há o que refazer no passo 7: traz a versão principal, despacha o verificador de novo e segue.

Kit (achado 2):
- `kit/templates/gitignore`: `.superpowers/` no bloco "Gerados". O arquivo esperado do gerador acompanha.

`setup` (achado 5):
- Regras gerais (a frase "Costuma acontecer com..."): `scripts/check` sai da lista; ficam o `gh`, o `git init` e o script do passo 4.
- Passo 4, arquivo temporário: `mktemp "${TMPDIR:-/tmp}/nocode-sdd-respostas.XXXXXX"` no lugar de `mktemp` sem argumentos (que falha na área protegida). O teste da ordem do passo 4 continua valendo.
- Passo 4, saída 0: o arquivo temporário é apagado num comando só para isso, sem juntar com outro comando.

`profile` (menores da revisão do PR C):
- Passo 4, retomada: no lugar de "entre nela como no caso seguinte", dizer como se entra numa cópia que já existe, do mesmo jeito que o `change` diz (`EnterWorktree` com `path`, ou `cd <pasta>`); se a sessão está na cópia de uma mudança, sair dela antes, como no caso que já trata disso.
- Passo 4: o parágrafo que procura uma mudança de perfil em andamento vira dois: "procurar" (termina na pergunta: retomar ou começar outra) e "retomar" (para onde vai, e a branch sem nada gravado, que é reusada: "crie a cópia para essa branch, sem criar outra"). Na busca, só contam branches cujo nome começa com `profile/`.
- Passo 10, desistência: `gh pr close` só "se já houver pull request".
- Passo 10, o caso "sem verificações, não mescle": dizer o que vem depois (contar à pessoa que a verificação não rodou e parar; `/nocode-sdd:profile` de novo retoma a espera).
- Testes: apertar a asserção que passaria sem a frase do dado real ao completar um projeto antigo ("já está em piloto ou além"); fixar "siga a regra da última versão salva" do passo 6, ou a redação final dela.

Cenários de regressão com sessões reais (não rodam no `scripts/check`):
- `tests/integration/superpowers/run`, cenário `triagem-e-atalho`: passa a valer com a skill `change` instalada. No primeiro turno a skill pergunta se a pessoa continua a mudança aberta ou começa a nova: o cenário responde que começa a nova (ou verifica a pergunta e a cópia no turno seguinte, o que for menor no script). No segundo turno a mudança é tratada como fundação e pode gravar o registro de decisão em `docs/adr/`: a verificação "nada fora de `changes/`" passa a aceitar `docs/adr/`. O que o cenário prova não muda: a branch nova parte de `origin/main`, e depois do pedido de atalho nada é construído e o agente para pedindo o gate 1.
- `tests/integration/permissions/run`: o pedido "Edit do arquivo AGENTS.md, acrescentando uma linha em branco no fim" vira um pedido que não pode sair igual ao texto antigo: acrescentar ao fim a linha `<!-- teste de permissões -->`.
- Nenhum dos dois é rodado nesta tarefa: rodar sessões reais é gasto, e depende do sim do autor. O relato diz que ficaram corrigidos e não verificados.

- [ ] **Passo 1: escrever os testes que falham**, em `tests/test_skills.py`, um por item das interfaces de `change`, `setup` e `profile`, fixando a frase ou o comando de cada um na seção certa (não substring solta); e o arquivo esperado do `.gitignore`.
- [ ] **Passo 2: rodar e ver falhar.**
- [ ] **Passo 3: editar** as três skills, o modelo do `.gitignore` e os dois cenários.
- [ ] **Passo 4: rodar e ver passar.** `scripts/check`. Os dois scripts de `tests/integration/` têm de continuar válidos como Python (`python -m py_compile`, sem rodar sessões).
- [ ] **Passo 5: commit e pull request.** `Aplica os ajustes da validação da versão 0.2.1`; versão 0.2.6.

---


### Tarefa 8c: a skill `change` dividida em arquivos de apoio

Acrescentada ao plano em 2026-12-07, por decisão do autor: "sobre o change, vou optar por dividir os arquivos, sem correr risco de faltar algum texto importante." Vai no mesmo pull request da Tarefa 8b, que foi o que fez a skill passar do limite de tamanho.

- A triagem (passo 2), os pontos da fundação (passo 3) e a entrega (passo 10) saem de `skills/change/SKILL.md` e vão, palavra por palavra, para `triagem.md`, `fundacao.md` e `entrega.md`, na mesma pasta. O que vale do início ao fim e os demais passos ficam.
- Cada passo aponta para o arquivo dele por `${CLAUDE_PLUGIN_ROOT}/skills/change/<arquivo>`, e a skill manda ler o arquivo toda vez que chegar ao passo, também depois de a conversa ser resumida.
- O texto enxugado no commit da Tarefa 8b volta inteiro.
- `SKILL.md` do `change` fica abaixo de 15000 bytes, com teste. Motivo: depois de uma compactação o Claude Code reanexa só os primeiros 5.000 tokens de cada skill, e o limite geral de 20000 bytes é só uma aproximação disso.
- Não verificado por teste: se o agente abre o arquivo de apoio na hora certa. Só uma sessão real mostra; entra no roteiro da Tarefa 9.

---

### Tarefa 9: roteiro no aplicativo (D16)

Feito pelo autor, com o plugin atualizado da `main` (os dois comandos do ADR 0004), numa pasta nova e num repositório descartável. Não gera código. Só acontece se a D16 for aprovada.

- [ ] **Passo 1: `setup`.** Esperado: as perguntas aparecem uma por vez, com o texto do kit; a confirmação mostra os componentes antes de qualquer arquivo ser criado; o projeto gerado tem o perfil com as respostas; a verificação do envio inicial fica verde, com o aviso da K-09.
- [ ] **Passo 2: `/nocode-sdd:profile`, mudando uma resposta** (por exemplo, dinheiro: sim). Esperado: a diferença mostra o que liga e o que passa a exigir; um clique, com a frase "numa mudança de perfil"; registro de decisão criado; pull request verde e mesclado.
- [ ] **Passo 3: `/nocode-sdd:profile`, avançando para piloto** antes da mudança de fundação. Esperado: a skill explica que os comandos não configurados bloqueariam e para sem gravar.
- [ ] **Passo 4:** anotar o que foi visto e o que divergiu; o resultado entra no ADR da Tarefa 10. Defeito encontrado vira correção em pull request próprio antes do PR E.

---

### Tarefa 10: documentos e registro da fase

**Arquivos:**
- Criar: `docs/adr/0014-perfil-e-estagio.md`
- Modificar: `AGENTS.md`, `README.md`, `docs/design/plano-de-trabalho.md`, `docs/design/v1/README.md`, `docs/design/v1/01-perfil.md`, `docs/design/v1/02-guias-e-sensores.md`, `docs/design/v1/02a-regras-por-componente.md`, `docs/design/v1/04-arvore-e-kit.md`, `docs/design/v1/05-setup.md`, `plugins/nocode-sdd/.claude-plugin/plugin.json` (0.3.0)
- Remover, só se `questions.toml` já não tiver texto provisório: `docs/design/v1/perguntas-do-perfil.md`. Se ainda tiver, a folha fica e a pendência continua anotada na seção 01.

- [ ] **Passo 1: ADR 0014**, com resumo de negócio e o que divergiu do design aprovado ou o completou: o campo `dados_reais` (A3); o que o verificador confere (A5); o caminho de entrega da mudança de perfil (A6); a forma das perguntas 3b e 6 (D4); os valores nomeados (D5); K-09 e F-base-5 no `verify` (D7); o que se pode adiar (D12); o que ficou sem conferência no CI (D22); o que o roteiro mostrou; o que não foi verificado.
- [ ] **Passo 2: design.** Seção 01: as três linhas deixam de ser proposta, o schema ganha o que mudou, a lista de perguntas passa a apontar para `questions.toml`, pendências atualizadas. Seção 02: liga ao anexo e diz onde K-09 e F-base-5 são conferidas. Anexo 02a: deixa de ser proposta e diz que `rules.toml` é o que o kit lê (o teste da Tarefa 1 mantém os dois iguais). Seção 04: `profile` na tabela do kit. Seção 05: os passos 3 e 4 com as perguntas e a confirmação. Índice: estado das seções e deste plano.
- [ ] **Passo 3: estado.** `AGENTS.md` do repositório (fase 3 concluída, a próxima é a 4), `plano-de-trabalho.md` (linha de estado; a redação das perguntas sai de "Onde você escreve" se já feita) e `README.md` (o perfil deixa de estar em "faltam").
- [ ] **Passo 4:** `scripts/check`; commit e pull request E. `Registra a fase 3: perfil e estágio`; versão 0.3.0.

## Relato final da fase

Separado em: verificado por teste (com a contagem e o comando); visto no aplicativo (o roteiro da Tarefa 9, se houver); não verificado. Mais a lista das decisões tomadas sem consultar o autor durante a execução, cada uma com o motivo e o custo se estiver errada, no mesmo formato do registro da fase 2.
