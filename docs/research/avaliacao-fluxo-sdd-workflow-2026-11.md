# Avaliação do fluxo sdd-workflow: o que falta, o que sobra e o fluxo-alvo recomendado (nov/2026)

O fluxo sdd-workflow é conceitualmente sólido, mas não é adequado no formato atual para quem não lê código: ele aposta quase tudo em instruções em prompt e em gates humanos sobre artefatos técnicos, enquanto o que de fato reduz alucinação e erro em 2026 são verificações executáveis (hooks, CI, testes de aceite congelados, revisão por subagent de contexto limpo). A recomendação central é **enxugar o plugin para uma camada fina de governança** (tier, constitution curta, H1, registro de componentes, CI por tier) e **apoiar-se no superpowers v7 e nos recursos nativos do Claude Code** para brainstorming, planejamento, execução e verificação, em vez de migrar para outro framework ou continuar expandindo o plugin.

## TL;DR

- O plugin está defasado em relação ao ecossistema: seu último commit (14/06/2026) é anterior ao superpowers v6.0.0 (16/06/2026) e a seis releases seguintes que já fazem nativamente parte do que o plugin tenta impor (dimensionar cerimônia pelo tamanho da tarefa, revisão por subagent, plano com "Review Focus", execução nativa com revisão final), e a SKILL.md de cerca de 30 KB excede o limite de 20.000 caracteres a partir do qual o Claude Code corta skills reanexadas após compaction.
- Para os seus requisitos (não alucinar, ser assertivo em testes), o maior ganho não vem de mais fases, e sim de controles determinísticos: Stop hook que bloqueia "pronto" sem testes, CI desde o tier 1, allowlist de pacotes contra slopsquatting, testes de aceite derivados da spec e protegidos contra edição pela IA, e verificação contra o app rodando (/verify, preview deploy).
- Fluxo-alvo: spec por mudança (não monolítica), dois gates humanos em linguagem de negócio (aprovar comportamento e critérios de aceite; aprovar a demonstração no preview), trilhas rápidas para bugfix e mudanças pequenas, pesquisa com artefato persistente (research.md) e um registro de componentes de comunidade com versão, licença, origem e risco.

## 1. Veredito executivo

**O fluxo é adequado?** Parcialmente. A tese de fundo ("rigor escala pelo destino") e várias heurísticas são boas práticas reais. O problema é a implementação: 11 fases com gate explícito, enforcement 100% por prompt, spec monolítica, nenhuma trilha para manutenção, e acoplamento rígido a nomes de skills de um plugin de terceiros que mudou bastante desde junho.

Principais conclusões:

1. **Enforcement por prompt é o elo fraco.** A documentação oficial do Claude Code trata CLAUDE.md como contexto, não como configuração imposta, e os guias de boas práticas da Anthropic colocam "dar ao Claude uma forma de verificar o próprio trabalho" como a prática de maior alavancagem.\[1\]\[2\] O plugin não tem hooks, agents, scripts nem MCP; todos os seus gates, TDD e auditorias dependem de o modelo obedecer.
2. **Gates humanos sobre schema, rotas de API e design viram rubber stamp para um aprovador que não é programador.** O valor do seu julgamento está em comportamento, risco e custo, não em DDL. Os gates devem mudar de natureza, não apenas de quantidade.
3. **TDD canônico universal não se paga com agentes.** A avaliação de Birgitta Böckeler (Thoughtworks), "TDD inside the agent loop - theater or actual value?" (martinfowler.com, 10/08/2026), com tarefas pequenas, médias e grandes executadas pelo Sonnet 4.6 em cinco lotes e julgadas às cegas pelo Opus 4.8, não encontrou diferença perceptível de qualidade entre execuções com e sem instrução de TDD, com custo de tokens de 8,50 vezes (tarefas pequenas), 2,96 vezes (médias) e 4,89 vezes (grandes); a autora declarou ter parado de pedir aos agentes que escrevam testes primeiro. O que tem valor é teste escrito a partir da spec, cenários confirmados por humano e congelados, e mutation testing como sensor.
4. **O ecossistema convergiu para "cerimônia proporcional".** Superpowers v6.3.0 (12/08/2026) passou a classificar pedidos como spike, bounded ou architectural; Spec Kit oferece o preset lean e uma extensão de bug; Kiro tem Quick Spec e Bugfix Specs; BMAD tem Quick Dev;\[3\] OpenSpec permite mudanças sem alteração de spec.\[4\]\[5\]\[6\]\[7\] O plugin é o único da lista sem caminho rápido.
5. **Faltam as trilhas que dominam a vida real**: brownfield, bugfix, manutenção e reconciliação spec x código (o próprio autor mapeou isso no BACKLOG). Spec Kit tem /speckit.converge; OpenSpec tem delta specs com archive.\[8\]\[9\]
6. **Memória e pesquisa estão subdimensionadas** para quem vai usar muito componente de comunidade: não há research.md, não há registro estruturado de skills/MCP/plugins adotados, e o risco de supply chain em skills é hoje documentado (o estudo ToxicSkills da Snyk, de 05/02/2026, analisou 3.984 skills do ClawHub e do skills.sh e encontrou ao menos uma falha de segurança em 1.467 delas, 36,82%, sendo 534 críticas).
7. **Há erros de formato** que fazem o plugin funcionar diferente do que declara: `triggers:` e `tags:` não são campos reconhecidos de frontmatter de skill no Claude Code, e com `disable-model-invocation: true` a descrição da skill nem entra no contexto, então a ativação por "frase gatilho" não ocorre automaticamente.\[10\]\[11\]\[12\]\[13\]

**Recomendação central:** evoluir para uma versão 2 enxuta, que delega o "como" ao superpowers e ao Claude Code nativo e se concentra no "o quê" e no "quanto rigor". Não migrar para Spec Kit, Kiro ou BMAD: todos pressupõem alguém capaz de revisar artefatos técnicos e código, e nenhum resolve melhor que hooks e CI o seu problema principal. Pegar emprestado de OpenSpec o modelo de mudança com delta e archive, e de Spec Kit o clarify, o analyze e o converge.

## 2. Scorecard do plugin por critério do usuário

| Critério | Nota (0 a 10) | Justificativa |
|---|---|---|
| Anti-alucinação | 4 | Boas intenções (H1 dados reais, H6 defensividade, NEEDS CLARIFICATION, Context7 recomendado), mas nada é verificado mecanicamente. Sem CI nos tiers 1 e 2, sem checagem de existência de pacotes, Context7 apenas "recomendado", sem evidência obrigatória de comando antes de "pronto". |
| Apoio ao raciocínio | 6 | Discovery, constitution, ADRs e EARS ajudam a pensar. Porém o brainstorming do superpowers v7 já faz isso melhor (pergunta o porquê, oferece opções com recomendação, "builder check" por subagent), e o plugin sobrepõe um segundo processo. Falta clarify estruturado e tradução sistemática para linguagem de negócio. |
| Testes e correções | 4 | TDD universal (inclusive markdown/JSON) é cerimônia cara; BDD só em tasks [H1]; sem fluxo de bugfix com teste de reprodução; sem proteção contra a IA enfraquecer testes; sem testes de aceite derivados da spec. |
| Memória, contexto, documentação | 5 | constitution, progress.md e revisão do CLAUDE.md são positivos. Mas a SKILL.md grande compete por contexto e é truncada após compaction; não usa auto memory nem `.claude/rules/` com escopo por caminho; não há registro de componentes de comunidade.\[4\]\[14\] |
| Pesquisa | 3 | Não há fase nem artefato de pesquisa; WebSearch e firecrawl aparecem como ferramentas soltas. Spec Kit gera research.md no plan; as boas práticas da Anthropic recomendam delegar investigação a subagents.\[15\] |
| Adequação a não programador | 5 | Público-alvo correto e linguagem acessível, mas os gates pedem aprovação de artefatos que você não consegue julgar com autoridade, e a carga de 9 heurísticas, princípios por tipo, disciplinas por tier e Audit 14x5 é alta. |
| Custo de processo | 3 | 11 fases com pausa por default, ADR até para mudar modo de gate, spec do sistema inteiro antes de começar, TDD em tudo. Böckeler descreve exatamente esse risco nas ferramentas de SDD: excesso de markdown para revisar.\[16\]\[17\] |

## 3. Tabela comparativa

Estado verificado em nov/2026 (versões citadas na seção 9).

| Dimensão | sdd-workflow | Spec Kit 1.x | Kiro | BMAD v6 | OpenSpec 1.13 | superpowers 7.0 | Claude Code nativo |
|---|---|---|---|---|---|---|---|
| Unidade de spec | Sistema inteiro (requirements.md único) | Por feature | Por feature (requirements, design, tasks) | PRD, arquitetura, stories | Por mudança, com delta sobre specs vivas | Design doc por tópico | Plano em plan mode |
| Descoberta | Discovery + constitution | constitution + specify | Requirements em EARS | Analyst, PM, brief | /opsx:explore | Brainstorming que dimensiona a tarefa | Explore, plan mode |
| Pesquisa com artefato | Não | research.md no plan | Não dedicado | Pesquisa de mercado e domínio | Não dedicado | Oferece olhar prior art, projeto, web | Subagents de investigação |
| Clarify estruturado | Marker NEEDS CLARIFICATION | /speckit.clarify | Analyze Requirements | Elicitation | Explore | Pergunta só o que muda o resultado | Não |
| Consistência entre artefatos | Não | /speckit.analyze e checklist | Rastreabilidade em PBT | Revisões por papel | openspec validate | Builder check por subagent | Não |
| Verificação pós-implementação | Audit 14x5 por prompt | /speckit.converge | Property-based tests | Code review skill | /opsx:verify (perfil expandido) | Revisão por task e revisão final da branch | /verify, /code-review, Stop hooks |
| Enforcement determinístico | Nenhum | CLI e scripts | Agent hooks | Pouco | CLI de validação | Scripts helpers e ledger | Hooks, permissions, sandbox |
| Brownfield | Backlog | Extensões de comunidade | Sim | Sim | Foco declarado | Lê o projeto antes de perguntar | Sim |
| Bugfix | Backlog | Extensão bug (bundled) | Bugfix Specs | Quick Dev | Change de fix | systematic-debugging | /debug |
| Modo leve | Backlog | Preset lean | Quick Spec | Quick Dev | Núcleo é leve | Cerimônia escala com a tarefa | "Pule o plano se o diff cabe numa frase"\[18\] |
| Memória | constitution, progress, CLAUDE.md | Constitution e specs por feature | Steering files | _bmad/ e contexto de épico\[19\]\[20\] | Specs vivas e archive | Plans e ledger | CLAUDE.md, rules, auto memory |

Leitura da tabela: o plugin ganha em governança por destino (tier) e em atenção a dados reais; perde em todas as dimensões de verificação executável, granularidade de spec e trilhas de manutenção.

## 4. O que falta (priorizado)

### Crítico

1. **Controles determinísticos de conclusão.** Stop hook que roda testes, typecheck, lint e build e devolve `decision: "block"` com o motivo enquanto falharem (documentado na referência de hooks do Claude Code, que também aceita hooks baseados em prompt ou agente com condição do tipo "todos os testes passam").\[21\]\[22\]\[23\] Complementar com a skill nativa `/verify`, que constrói e roda o app para confirmar a mudança, e com `/run-skill-generator`, que grava a receita de execução do projeto em `.claude/skills/`. Desde a versão 2.1.286, se existir uma skill de projeto chamada `verify`, o Claude é instruído a rodá-la antes de cada commit.\[24\]
2. **CI desde o tier 1.** Para quem não lê código, a CI é o único árbitro neutro. Mínimo para todo tier: install com lockfile, typecheck, lint, testes e build em cada PR. A diferença entre tiers deve estar na profundidade (smoke, e2e, cobertura, release gates), não na existência.
3. **Defesa contra pacotes alucinados e skills maliciosas.** A nota da Cloud Security Alliance (abril/2026) registra 205.474 nomes de pacotes inventados num estudo de grande escala e o caso react-codeshift, um pacote alucinado que se espalhou por 237 repositórios via skills geradas por IA. A versão 4 da replicação arXiv 2605.17062 (Aleksandr Churilov, 10/11/2026), que refaz o estudo de Spracklen et al. (USENIX Security '25) com 199.840 gerações em cinco modelos de fronteira de 2026, mede alucinação em 3,6% a 5,0% das menções a pacotes (2,2% a 3,4% das gerações). Incorporar: PreToolUse hook que intercepta `npm install`/`pip install` e exige o pacote numa allowlist ou checagem de registro, lockfile obrigatório, e revisão de toda skill, plugin ou MCP de terceiros antes de instalar.\[25\]\[26\]\[27\]
4. **Testes de aceite derivados da spec e protegidos.** Critérios de aceite em Given/When/Then para todo requisito de comportamento (não só [H1]), convertidos em testes end-to-end (Playwright para web) e marcados como "congelados": um hook ou regra de CODEOWNERS impede a IA de editá-los sem sua aprovação explícita. Isso é o que Böckeler recomenda no lugar do TDD no loop: cenários confirmados por humano e congelados.\[28\]
5. **Spec por mudança com reconciliação.** Trocar o requirements.md monolítico por `specs/` vivas por capacidade mais `changes/<id>/` (proposta, delta de requisitos, design curto, tasks), com archive ao final, no modelo do OpenSpec, e um passo de "converge" ao estilo Spec Kit que compara código e spec e lista o que falta.\[8\]\[29\]\[30\] Isso resolve phantom completion e drift ao mesmo tempo.

### Importante

6. **Trilha de bugfix**: reproduzir o bug num teste que falha, só então corrigir, e anexar o teste à suíte de regressão (padrão do Kiro Bugfix Specs e da systematic-debugging do superpowers).\[31\]
7. **Fase de pesquisa com artefato**: `research.md` por mudança, gerado por subagents (docs atuais via Context7, alternativas com trade-offs, custo, licença, maturidade), consultado obrigatoriamente antes de adotar lib ou serviço.
8. **Registro de componentes de comunidade**: arquivo único (por exemplo `docs/components.md` ou YAML) com nome, versão fixada, origem, licença, permissões/ferramentas que usa, data de revisão, risco e motivo da adoção. Vale para skills, plugins, MCP servers, starters e libs críticas.
9. **Revisão independente com contexto limpo** antes do merge: `/code-review` nativo ou o reviewer do superpowers, com saída traduzida em linguagem de negócio (o que muda para o usuário, riscos, o que não foi testado).\[24\]
10. **Trilha brownfield**: onboarding de repositório existente que gera specs vivas a partir do código atual, em vez de forçar o fluxo greenfield.

### Desejável

11. Evals da própria skill (cenários de teste que verificam se o fluxo se comporta como esperado, como o superpowers faz com a pasta evals/).\[32\]
12. Pre-flight leve: checagem de dependências do plugin. O `/doctor` nativo já cobre saúde da instalação, custo de extensões e, com `/doctor prompt-audit`, instruções desatualizadas ou conflitantes.\[24\]
13. Mutation testing periódico (por exemplo, em CI agendado no tier beta e acima) para medir se os testes realmente detectam defeitos.\[4\]

## 5. O que é excesso ou trava (priorizado)

| Item | Problema | Recomendação |
|---|---|---|
| SKILL.md de cerca de 30 KB com 17 references e cerca de 70% de duplicação | Acima das 500 linhas recomendadas pela Anthropic e acima dos 20.000 caracteres a partir dos quais o Claude Code corta skills reanexadas após compaction (relatado nas release notes do superpowers v7.0.1, que adotou teste automático para esse limite)\[4\]\[33\] | Cortar para menos de 15 KB, uma única fonte por regra, references carregadas só no passo que as usa |
| 11 fases com gate explícito por default | Rubber stamp e fadiga; a própria Anthropic orienta pular o plano quando o diff cabe numa frase\[18\] | Dois gates humanos fixos (seção 7) e um terceiro só para mudança arquitetural ou tier beta e acima |
| ADR obrigatório para mudar modo de gate | Burocracia sobre a própria burocracia | Registrar o modo na constitution; ADR só para decisões de produto e arquitetura |
| TDD canônico universal, inclusive markdown/JSON | Custo de 3 a 8,5 vezes em tokens sem ganho medido; o superpowers v6.2.0 nomeia explicitamente a "armadilha de presença de string" em testes de skills e prompts\[4\]\[34\] | Testes de aceite primeiro; teste de reprodução primeiro em bugs; TDD livre na implementação; nada de TDD em markdown/JSON (usar validação de schema e lint) |
| Spec monolítica do sistema inteiro | Exige decidir tudo antes de aprender algo; dificulta revisão e manutenção | Specs vivas por capacidade e mudanças com delta |
| Bloqueio duro se faltar skill do superpowers | Acoplamento a nomes que mudam: v5.1.0 removeu slash commands e o agent code-reviewer, v6.0.0 fundiu os prompts de revisão, v6.4.1 reconstruiu executing-plans\[4\]\[32\]\[35\] | Fixar versão do superpowers, verificar capacidades no pre-flight e degradar com aviso em vez de bloquear |
| Audit 14x5 como fase única no fim | Auditoria por prompt no fim chega tarde e não é verificável | Converter dimensões em checks de CI por tier; manter só o resumo de riscos em linguagem de negócio |
| Tier projetado impondo rigor de produção desde o dia 1 | Bom princípio, aplicação excessiva | Manter o tier, mas o rigor de produção entra por estágio (o tier define o destino, o estágio define o que é exigido agora) |
| Dois brainstormings e dois sistemas de gates (plugin e superpowers) | Superpowers grava specs em docs/superpowers/specs e planos em docs/superpowers/plans; o plugin usa specs/\[4\] | Delegar brainstorming e planejamento ao superpowers e apontar seus caminhos para a estrutura do projeto, ou ler de lá |
| Campos `triggers:` e `tags:` no frontmatter | Não constam nem no padrão Agent Skills nem nas extensões do Claude Code\[12\]\[13\] | Remover; usar `description` e `when_to_use`; se quiser ativação por frase, não usar `disable-model-invocation: true`\[11\]\[36\] |

## 6. O que manter

- **Tier por destino**: é a melhor ideia do plugin e não aparece com essa clareza em nenhum framework de referência. Mantê-la como chave que calibra CI, observabilidade, backup e checks.
- **H1, dados reais sempre**: alinhada à orientação da Anthropic de verificar contra saídas esperadas e ao uso de `/verify` contra o app rodando.\[2\]\[24\] Promover de heurística a check executável (teste de aceite com dados reais ou amostra anonimizada).
- **NEEDS CLARIFICATION como gate**: mesmo padrão do Spec Kit; manter, mas exigir que cada marker venha com opções e uma recomendação, como o brainstorming do superpowers v7.0.2 passou a fazer.\[4\]
- **EARS em requisitos**: mesma notação do Kiro; útil porque gera critérios testáveis.\[37\] Manter para requisitos de comportamento e escrever os critérios em linguagem de negócio.
- **ADRs, H2 reuso, H3 simplicidade, H7 custo consciente**: baratos e úteis para um decisor executivo.
- **Constitution com inventário de dependências**: base natural para o registro de componentes de comunidade.
- **Decisões de não adotar** Library-First universal, CLI mandate e multi-agente do Spec Kit: corretas para um usuário solo em Claude Code.

## 7. Fluxo-alvo recomendado

### Princípio

Humanos aprovam **intenção e evidência**; máquinas aprovam **correção técnica**. Você decide o quê, por quê, quanto risco e se o resultado demonstrado serve. Hooks, CI e subagents revisores decidem se o código está certo.

### Setup do projeto (uma vez, cerca de 1 hora)

1. Constitution curta (tipo de projeto, tier de destino, estágio atual, stack, alvos de deploy, restrições).
2. CLAUDE.md com menos de 200 linhas; regras específicas em `.claude/rules/` com escopo `paths`; auto memory ligada (o Claude Code carrega as primeiras 200 linhas ou 25 KB do MEMORY.md por sessão).\[38\]\[39\]\[40\]
3. Hooks: Stop (testes, typecheck, lint, build), PreToolUse (instalação de pacotes só via allowlist; bloqueio de edição em `tests/acceptance/` sem aprovação; bloqueio de leitura de `.env`).\[22\]\[41\]
4. CI no GitHub Actions desde o primeiro commit, com branch protection exigindo CI verde.
5. `/run-skill-generator` para gravar a receita de execução; preview deploy por PR (Vercel ou equivalente).
6. Registro de componentes iniciado com superpowers (versão fixada), Context7 e demais plugins.

### Ciclo por mudança

| Passo | Quem conduz | Artefato | Gate |
|---|---|---|---|
| 1. Triagem | Claude (brainstorming do superpowers) | Classificação: trivial, bugfix, feature, arquitetural | Nenhum |
| 2. Pesquisa | Subagents + Context7 + web | `changes/<id>/research.md` com alternativas, trade-offs, custo, licença | Nenhum (lido no gate 1) |
| 3. Spec da mudança | Claude | `proposal.md` (porquê, escopo, fora de escopo, riscos em linguagem simples) + delta de requisitos EARS + critérios de aceite Given/When/Then | **Gate humano 1**: você aprova comportamento, critérios de aceite e riscos, não o schema |
| 4. Testes de aceite | Claude | Testes e2e/aceite gerados dos critérios, que falham antes da implementação | Congelados após o gate 1 |
| 5. Plano e design técnico | superpowers writing-plans + builder check por subagent | Plano com Review Focus | Humano só se arquitetural ou tier beta e acima |
| 6. Implementação | superpowers (subagent-driven ou native) | Código + testes | Stop hook e CI como árbitros |
| 7. Verificação independente | `/verify`, `/code-review`, converge spec x código | Relatório em linguagem de negócio: o que mudou, evidências (saída de comandos), riscos, o que não foi testado | Automático |
| 8. Demonstração | Você, no preview deploy | Checklist de aceite marcado | **Gate humano 2**: aceite pela demonstração |
| 9. Archive | Claude | Delta mesclado nas specs vivas, ADR se houve decisão, CLAUDE.md e registro de componentes atualizados | Nenhum |

Trilhas rápidas: **trivial** (diff de uma frase) vai direto para implementação com Stop hook e CI; **bugfix** começa com teste de reprodução que falha, depois correção, depois gate 2; **brownfield** começa com um passo de "inventário" que gera specs vivas a partir do código.

### Como a pesquisa entra

No passo 2, sempre que houver lib nova, serviço externo, decisão de stack ou dúvida de mercado. Regra: nenhuma dependência nova entra sem linha em research.md e no registro de componentes. Para libs, consultar a documentação atual via Context7 antes de escrever código (tornar obrigatório, não "recomendado").

### Roadmap de mudanças no plugin

| Ordem | Mudança | Esforço |
|---|---|---|
| 1 | Stop hook + PreToolUse de pacotes + proteção de testes de aceite, empacotados no próprio plugin (pasta hooks/) | Baixo |
| 2 | CI mínima em todos os tiers (template de GitHub Actions por tipo de projeto) | Baixo |
| 3 | Corrigir frontmatter (remover triggers/tags, revisar disable-model-invocation) e alinhar versões entre SKILL.md e HANDOFF.md | Baixo |
| 4 | Enxugar SKILL.md para menos de 15 KB, eliminando a duplicação com references/fluxo-*.md | Médio |
| 5 | Substituir 11 fases por triagem + 2 gates + trilhas trivial, bugfix e feature | Médio |
| 6 | Delegar brainstorming, planos e execução ao superpowers fixado em versão, com checagem de capacidade e degradação suave | Médio |
| 7 | Spec por mudança com delta, archive e passo converge | Médio |
| 8 | research.md e registro de componentes com template e regra de bloqueio | Baixo |
| 9 | Trilha brownfield (inventário do código para specs vivas) | Alto |
| 10 | Converter a Audit 14x5 em checks de CI por tier e evals da skill | Alto |

## 8. Melhor contra-argumento e riscos

**Contra-argumento mais forte:** "Não mantenha um framework próprio; adote o Spec Kit com o preset lean." O Spec Kit chegou à 1.0 em agosto/2026, tem release frequente (v1.4.0 em 10/11/2026), clarify, checklist, analyze, converge, extensões de bug e brownfield, e uma comunidade grande.\[7\]\[42\]\[43\] Manter um plugin pessoal tem custo real, e este ficou cinco meses parado. Resposta: o Spec Kit continua pressupondo um revisor técnico de artefatos (é justamente a crítica de Böckeler), não traz hooks determinísticos nem a noção de tier, e adicionaria um terceiro sistema de artefatos ao lado do superpowers.\[44\] Se você não quiser manter nada, a alternativa aceitável é superpowers puro + hooks + CI + um CLAUDE.md com tier e regras, sem plugin próprio; você perderia o tier e o registro de componentes como disciplina explícita.

**Outro contra-argumento:** modelos de fronteira já acertam sem harness. No experimento de Naresh Jain, "Are Harnesses Worth the Cost?" (martinfowler.com, 13/10/2026), o modelo de fronteira GPT-6 Sol passou nos 178 testes de aceite em 10 de 10 execuções com e sem harness, mas com harness usou cerca de 10,5 vezes mais tokens, levou quase 3 vezes mais tempo e custou cerca de 7 vezes mais (aproximadamente US$ 2,68 contra US$ 0,41 por execução), enquanto o modelo otimizado para custo GPT-6 Luna foi de 3 de 10 para 10 de 10 com harness, a US$ 0,273 por execução. Isso reforça a recomendação em vez de enfraquecê-la: cortar cerimônia dentro do loop, mas manter uma checagem independente final em todos os casos, que é a conclusão do próprio autor.\[45\]\[46\]

**Riscos da recomendação:**
- Dependência maior do superpowers, que muda rápido (sete releases relevantes entre junho e novembro). Mitigação: fixar versão e revisar release notes antes de atualizar.
- Hooks mal escritos podem travar a sessão; a referência oficial de hooks do Claude Code define um limite de oito continuações consecutivas, após o qual o bloqueio seguinte é ignorado e o turno termina (configurável via `CLAUDE_CODE_STOP_HOOK_BLOCK_CAP`). Mitigação: usar `stop_hook_active` e testar o hook isoladamente.
- Testes de aceite gerados pela IA podem testar a coisa errada. Mitigação: você lê os critérios em Given/When/Then (linguagem de negócio) antes do congelamento, e mutation testing periódico.
- Menos gates pode dar sensação de perda de controle. Mitigação: o gate 2 com demonstração em preview é mais informativo que aprovar um schema.

## 9. Premissas, fatos verificados e inferências

### Fatos verificados (fonte e data)

- **superpowers**: release notes no GitHub registram v5.0.0 (09/03/2026, specs em docs/superpowers/specs e planos em docs/superpowers/plans), v5.1.0 (30/04/2026, remoção de slash commands e do agent code-reviewer), v6.0.0 (16/06/2026, prompts de revisão fundidos), v6.2.0 (23/07/2026, guia de bons testes com checagem de mutação), v6.3.0 (12/08/2026, cerimônia proporcional), v6.4.1 (18/09/2026, diagnosing-superpowers, execução nativa, Review Focus, suíte inteira define o verde), v6.4.2 (25/09/2026), v7.0.0 (09/10/2026, brainstorming reconstruído com builder check), v7.0.1 (21/10/2026, limite de 20.000 caracteres após compaction e teste de tamanho de SKILL.md) e v7.0.2 (03/11/2026).\[4\]\[35\]\[47\]\[48\]
- **Claude Code** (documentação oficial em code.claude.com, consultada em nov/2026): skills bundled `/verify`, `/run`, `/run-skill-generator`, `/code-review`, `/doctor` e `/doctor prompt-audit`; comandos customizados fundidos em skills; `disable-model-invocation: true` retira a descrição do contexto;\[24\] Stop hooks com `decision: "block"` e hooks baseados em prompt ou agente; memória com CLAUDE.md, `.claude/rules/` e auto memory (200 linhas ou 25 KB do MEMORY.md).\[14\]\[22\]
- **Anthropic, boas práticas de skills**: manter o corpo da SKILL.md abaixo de 500 linhas e usar progressive disclosure (platform.claude.com).\[33\]
- **Spec Kit**: 1.0 em agosto/2026, v1.4.0 em 10/11/2026, converge adicionado na 0.11.2 (18/06/2026), preset lean e extensão de bug (fontes secundárias que documentam releases; não li o repositório diretamente).\[7\]\[9\]\[42\]
- **Kiro**: GA em 17/11/2025 segundo o blog oficial, com property-based testing, checkpoints e CLI; a documentação lista Feature Specs, Bugfix Specs, Quick Spec e Analyze Requirements. Algumas fontes secundárias citam GA em maio/2026; prevalece o blog oficial.\[5\]\[37\]\[49\]\[50\]
- **OpenSpec**: série 1.13 (setembro/2026), fluxo propose, apply, archive com delta specs; v1.7.0 permite mudanças com `skip_specs`.\[6\]\[8\]\[51\]
- **BMAD**: v6 estável desde a 6.0.4 (março/2026);\[52\] v6.3.0 (10/04/2026) consolidou agentes;\[20\]\[53\] três fluxos (Full Method, Quick Dev, BMad Loop) desde junho/2026.\[3\]
- **Böckeler**: análise de Kiro, Spec Kit e Tessl em 15/10/2025 (taxonomia spec-first, spec-anchored, spec-as-source; Kiro transformou um bug pequeno em 4 user stories com 16 critérios de aceite); avaliação de TDD no loop do agente em 10/08/2026 (números via resumos secundários, pois o texto integral não pôde ser lido).\[16\]\[44\]\[54\]\[55\]\[56\]
- **Naresh Jain**: "Are Harnesses Worth the Cost?", martinfowler.com, 13/10/2026.\[57\]\[58\]
- **Segurança**: Cloud Security Alliance (19/04/2026) sobre slopsquatting; arXiv 2605.17062 (replicação de 2026, v4 de 10/11/2026); Snyk ToxicSkills (05/02/2026).

### Inferências minhas

- Que os gates técnicos viram rubber stamp para você é inferência a partir do seu perfil e da crítica de Böckeler, não medição.
- Que `triggers:` e `tags:` são ignorados é inferência: eles não aparecem nas listas de campos do padrão nem das extensões do Claude Code.
- As notas do scorecard e as estimativas de esforço são julgamento profissional.

### O que não pôde ser verificado

- **Não consegui ler o repositório do plugin**: as ferramentas de acesso não alcançaram o repositório do plugin no GitHub, nem diretamente nem via busca (um subagent dedicado também falhou). Toda descrição do plugin aqui vem do resumo estrutural que você forneceu como verificado por leitura direta; tamanho, campos de frontmatter, lista de skills bloqueantes e política de CI por tier não foram reconferidos por mim.
- **Stack default** (Next.js 16+, Tailwind v4, Prisma, Supabase, Vercel): não consegui verificar o estado em nov/2026, nem a comparação Prisma x Drizzle ou TanStack Start. Trate como ponto a revisar no research.md do próximo projeto, não como conclusão.
- O texto integral do artigo de Böckeler sobre TDD e do artigo de Jain; os números citados vêm de resumos consistentes entre si.
- O limite de 20.000 caracteres após compaction é relatado pelo superpowers sobre o comportamento do Claude Code; não encontrei a confirmação na documentação oficial.

## Fontes

1. [Claude Code Best Practices: 10 Habits From Anthropic's Docs · Taku](https://taku.ai/blog/claude-code-best-practices)
2. [Howardism](https://www.howardism.dev/articles/claude-code-best-practices)
3. [BMad Code](https://bmadcodes.com/)
4. [superpowers/RELEASE-NOTES.md at main · obra/superpowers](https://github.com/obra/superpowers/blob/main/RELEASE-NOTES.md)
5. [Specs - Features - Docs - Kiro](https://kiro.dev/docs/specs/)
6. [Fission-AI/OpenSpec v1.7.0 on GitHub](https://newreleases.io/project/github/Fission-AI/OpenSpec/release/v1.7.0)
7. [GitHub Spec Kit (Sep 2026): A Practitioner's Guide to Spec Kit 1.0](https://felipefontoura.com/articles/github-spec-kit/)
8. [OpenSpec: Make AI Coding Assistants Follow a Spec, Not Just Guess](https://recca0120.github.io/en/2026/03/08/openspec-sdd/)
9. [GitHub Spec Kit: How Spec-Driven Development Turns AI Agents from Vibe Coders into Engineers](https://www.paperclipped.de/en/blog/github-spec-kit-spec-driven-development/)
10. [Claude Code Skills Complete Guide - Creating, Testing, and Distributing Agent Skills](https://hidekazu-konishi.com/entry/claude_code_skills_complete_guide.html)
11. [SKILL.md Frontmatter Reference: All Fields Explained — AgentPatterns.ai](https://agentpatterns.ai/tool-engineering/skill-frontmatter-reference/)
12. [Claude Code Skills: The Complete Guide](https://neuraltrust.ai/blog/claude-code-skills)
13. [Build a Claude Skill: YAML Frontmatter, SKILL.md Instructions, and Testing Guide](https://sjramblings.io/building-skills-for-claude-part-2/)
14. [How Claude remembers your project - Claude Code Docs](https://code.claude.com/docs/en/memory)
15. [Claude Code Best Practices: 9 Habits From Anthropic's Docs — Munder Difflin Blog](https://munderdiffl.in/blog/claude-code-best-practices/)
16. [Spec-Driven Development: Spec Kit, Kiro, OpenSpec Compared](https://juliantellez.com/blog/what-spec-driven-development-is)
17. [Spec-Driven Development and GitHub Spec Kit](https://aridanemartin.dev/blog/spec-driven-development-github-spec-kit/)
18. [What Is Claude Code? A Practical 2026 Guide for Developers](https://handicraftm.com/blog/what-is-claude-code/)
19. [BMAD v6 + Claude Code: How to Build Software With AI Without Losing Your Mind](https://medium.com/@pani.chinmaya/bmad-v6-claude-code-how-to-build-software-with-ai-without-losing-your-mind-fbbfd4909dec)
20. [bmad-code-org/BMAD-METHOD v6.3.0 on GitHub](https://newreleases.io/project/github/bmad-code-org/BMAD-METHOD/release/v6.3.0)
21. [Claude Code Stop Hook: Block Early Exit Without Loops - DEV Community](https://dev.to/aobaworks/claude-code-stop-hook-block-early-exit-without-loops-416l)
22. [Hooks reference - Claude Code Docs](https://code.claude.com/docs/en/hooks)
23. [Claude Code Stop Hook: Verify Before It Stops — AgentKoji](https://agentkoji.com/en/articles/claude-code-stop-hook/)
24. <https://code.claude.com/docs/en/skills>
25. [Technical Report: Exploring the Emerging Threats of the Agent Skill Ecosystem](https://arxiv.org/html/2605.28588v1)
26. [Slopsquatting: AI Code Hallucinations Fuel Supply Chain Attacks](https://labs.cloudsecurityalliance.org/wp-content/uploads/2026/04/CSA_research_note_slopsquatting-ai-supply-chain_20260419-csa-styled-1.pdf)
27. [Slopsquatting: How Hallucinated Packages Become Supply Chain Weapons and Five Codex CLI Defences That Stop Them](https://codex.danielvaughan.com/2026/06/16/slopsquatting-hallucinated-packages-codex-cli-supply-chain-defence-pretooluse-hooks-lockfile-discipline/)
28. [GitHub - localhost433/agile-git-practice: A simple project to practice a few git/github workflows. · GitHub](https://github.com/localhost433/agile-git-practice)
29. [OpenSpec: Make AI Coding Assistants Follow a Spec, Not Just Guess - DEV Community](https://dev.to/recca0120/openspec-make-ai-coding-assistants-follow-a-spec-not-just-guess-22dp)
30. [GitHub - tikalk/agentic-sdlc-spec-kit: 🐙 Agentic SDLC toolkit for Spec-Driven Development with bundled extensions and AI agent support · GitHub](https://github.com/tikalk/agentic-sdlc-spec-kit)
31. [Advanced Kiro Workflow: Specs, Hooks, Agents, Permissions](https://kirotutorial.com/advanced-tutorial/)
32. [obra/superpowers v6.0.0 on GitHub](https://newreleases.io/project/github/obra/superpowers/release/v6.0.0)
33. [Skill authoring best practices - Claude Platform Docs](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices)
34. [Birgitta Böckeler · tomrochette.com](https://tomrochette.com/agents/people-and-publications/birgitta-bockeler/)
35. [superpowers/RELEASE-NOTES.md at 6fd4507659784c351abbd2bc264c7162cfd386dc · obra/superpowers · GitHub](https://github.com/obra/superpowers/blob/6fd45076/RELEASE-NOTES.md?plain=1)
36. [Fix: SKILL.md Must Start With YAML Frontmatter (---)](https://www.aipm-registry.com/guides/skill-md-frontmatter-reference)
37. [Kiro is generally available: Build with your team in the IDE and terminal - Kiro](https://kiro.dev/blog/general-availability/)
38. [Claude Code Skills: A Deep Dive into Teaching Claude How You Work](https://www.damiandemasi.com/blog/claude-code-skills-deep-dive)
39. [Claude Code Memory System: CLAUDE.md, Auto Memory, and Rules Complete Guide (2026) — The Prompt Shelf](https://thepromptshelf.dev/blog/claude-code-memory-auto-memory-system-2026/)
40. [Claude Code Memory: CLAUDE.md, Auto Memory & MCP (2026)](https://ivgraph.com/journal/claude-code-memory/)
41. [Claude Code Hooks: Events, Config and Examples (2026)](https://alexcloudstar.com/blog/claude-code-hooks-guide-2026/)
42. [GitHub Spec Kit Review for Production Teams - Wavect.io](https://wavect.io/blog/github-spec-kit-production-guide/)
43. [Community Extensions](https://github.github.com/spec-kit/community/extensions.html)
44. [Understanding Spec-Driven-Development: Kiro, spec-kit, and Tessl](https://daniliants.com/insights/understanding-spec-driven-development-kiro-spec-kit-and-tessl/)
45. [The Harness That Works Is A Contract - API Evangelist](https://apievangelist.com/2026/10/19/the-harness-that-works-is-a-contract/)
46. [Wednesday 14 October 2026 - how teams work with AI agents](https://workingsurface.ai/issues/2026-10-14/)
47. [Release v6.2.0 · obra/superpowers · GitHub](https://github.com/obra/superpowers/releases/tag/v6.2.0)
48. [Release v6.1.1 · obra/superpowers · GitHub](https://github.com/obra/superpowers/releases/tag/v6.1.1)
49. [Kiro Review 2026: AWS Spec-Driven AI IDE Pricing & Alternatives](https://aitrendtool.com/tools/kiro)
50. [Kiro Review 2026: Specs, Tests, Pricing and Safety](https://axonbuild.com/blog/kiro-ide-review/)
51. [OpenSpec Tutorial: Spec-Driven Development with Your AI Coding Agent](https://zagran.dev/blog/getting-started-with-openspec)
52. [BMAD v6.0.4: Two Minutes from Beta to Stable](https://www.vibesparking.com/en/blog/ai/bmad-method/2026-03-02-bmad-v6-stable-release-upgrade-guide/)
53. [BMAD v6.3.0: Marketplace Ecosystem, 4 Agents Merged into 1, Parallel Story Development — The Biggest AI Dev Framework Update Yet](https://www.vibesparking.com/en/blog/ai/bmad/2026-04-11-bmad-v630-changelog/)
54. [TDD inside the agent loop - theater or actual value?](https://birgitta.info/pubs/2026-08-10-tdd-inside-the-agent-loop)
55. [Spec-Driven Development Tools Compared (2026)](https://agileailabs.com/spec-driven-development-tools-compared.html)
56. [skill regras-de-negocio: a frase 'TDD no loop do agente não compensou (Thoughtworks)' precisa apontar a fonte (Böckeler, 2026) · Issue #2 · whitebeardit/agentic-engineering-kit · GitHub](https://github.com/whitebeardit/agentic-engineering-kit/issues/2)
57. [\[source\] Are Harnesses Worth the Cost? · Issue #4099 · steveash/hitchhikers-guide-to-ai-native-engineering · GitHub](https://github.com/steveash/hitchhikers-guide-to-ai-native-engineering/issues/4099)
58. [martinfowler.com](https://martinfowler.com/?amp=&amp=)
