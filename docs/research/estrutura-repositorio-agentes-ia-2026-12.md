# Estrutura de repositório para software com agentes de IA (dezembro de 2026): camada neutra, adaptadores finos e enforcement fora do prompt

A estrutura correta hoje tem três camadas. A primeira é neutra, em Markdown, e qualquer LLM ou humano a lê: AGENTS.md curto como mapa, docs/ como system of record, specs vivas e changes/ por mudança. A segunda são adaptadores finos por ferramenta: CLAUDE.md com "@AGENTS.md", .claude/ e, só quando a ferramenta for usada, .codex/, .cursor/, .gemini/ e .github/. A terceira é o enforcement determinístico em scripts neutros, git hooks e CI, a única camada que funciona igual em todas as ferramentas.

**TL;DR**
- Torne o AGENTS.md o arquivo canônico, com até cerca de 150 linhas: mapa, comandos e R1 a R12 com o porquê. O CLAUDE.md fica fino: importa "@AGENTS.md" e só acrescenta o que é do Claude. As skills reais ficam em .agents/skills, com symlink em .claude/skills. Os subagents ficam em .claude/agents/*.md, hoje o formato de subagent mais portável.
- Markdown continua sendo o melhor formato para instrução e prosa, mas é fraco para validação. A regra é: metadado em frontmatter YAML validado por schema, configuração no formato nativo de cada ferramenta (JSON ou TOML), contratos em OpenAPI, JSON Schema e SQL, e critérios de aceite em Given/When/Then que viram testes congelados em tests/acceptance/.
- O que faz qualquer LLM entender o projeto é o que está no repositório: docs/STATUS.md como handoff (no lugar da auto memory e do progress.md), changes/<id>/, ADRs e glossário. O que faz a LLM obedecer são hooks, git hooks e CI, porque a adesão a instruções cai ao longo da sessão, seja qual for o arquivo.

## 1. Veredito executivo

1. **AGENTS.md é o canônico.** É padrão aberto da Agentic AI Foundation, fundada em 09/12/2025 com MCP, goose e AGENTS.md. Segundo o comunicado da Linux Foundation dessa data, já tinha sido adotado por mais de 60 mil projetos open source e frameworks de agentes, incluindo Amp, Codex, Cursor, Devin, Factory, Gemini CLI, GitHub Copilot, Jules e VS Code. Codex, Cursor, Copilot, Kiro, Windsurf/Devin, opencode e Antigravity o leem nativamente; o Gemini CLI, via context.fileName.\[1\]\[2\]\[3\]\[4\]\[5\]\[6\] O Claude Code o lê como fallback desde a v2.1.277, mas, se houver CLAUDE.md, por padrão lê só o CLAUDE.md.\[5\]\[7\] Por isso o CLAUDE.md precisa ser um adaptador que importa o AGENTS.md.
2. **A configuração do Claude virou um "segundo padrão de facto".** Hooks, subagents, MCP e ignore não têm padrão. Ainda assim, o Cursor importa hooks de .claude/settings.json por padrão, e o Copilot CLI lê .claude/settings.json, .claude/rules, .claude/agents e CLAUDE.md como compatibilidade.\[5\]\[8\] O .mcp.json na raiz serve a Claude Code e Copilot.\[5\] Para quem é focado em Claude, isso corta adaptadores.
3. **Skills têm formato padrão, mas não um caminho padrão.** O formato Agent Skills entrou na AAIF em 22/10/2026. O caminho .agents/skills é o mais amplo, mas o Claude Code só lê .claude/skills.\[5\] Solução: pasta real em .agents/skills e symlink em .claude/skills.
4. **A evidência confirma a linha das pesquisas anteriores.** No estudo da ETH Zurich (Gloaguen et al., arXiv 2602.11988), arquivos gerados por LLM derrubaram o desempenho em 5 de 8 cenários e aumentaram o custo em 20% e 23% (SWE-bench Lite e AGENTbench). Os escritos por desenvolvedores deram em média +4%, com até 19% de custo a mais. Um estudo fatorial com 1.650 sessões de Claude Code (McMillan, arXiv 2605.10039) não achou efeito detectável de tamanho (25 a 500 linhas), posição, divisão em arquivos ou conflito entre CLAUDE.md e AGENTS.md. Achou, porém, 5,6% menos odds de adesão a cada função gerada (OR = 0,944, IC 95% de 0,937 a 0,951, em 16.050 observações com Sonnet 4.6 e Opus 4.6/4.7), e recomenda hooks, linters e CI.
5. **Markdown serve para instrução, não como contrato.**\[9\] O que precisa ser verificado vai em formato validável. TOON não se aplica a documentação de repositório.
6. **O handoff precisa morar no repositório.** A auto memory fica em ~/.claude/projects, fora do git. STATUS.md, tasks.md e commits com o id da mudança são o estado que qualquer modelo novo lê.
7. **Arquivos de configuração de agente são superfície de ataque executável.** Três CVEs mostram que um clone malicioso pode executar código: CVE-2025-59536 (Claude Code), CVE-2025-54136 (Cursor) e CVE-2025-61260 (Codex).\[10\]\[11\]\[12\] CODEOWNERS, scan de Unicode oculto e cuidado com execução headless são requisitos.
8. **Ferramentas de sincronização ainda não compensam.** Para quem trabalha solo, rulesync e Ruler, ambos de mantenedor único, não compensam ainda.\[13\] Adaptadores manuais com check de drift em CI resolvem com menos peças. Reavalie com três ou mais ferramentas em uso ativo.

**Recomendação central:** adotar AGENTS.md canônico, docs/ como system of record, specs/ e changes/ no modelo OpenSpec, e scripts/checks/ neutros chamados por .claude/settings.json, lefthook e GitHub Actions. Crie adaptadores de outras ferramentas só quando forem usadas, e faça o sdd-workflow gerar essa estrutura.

## 2. Árvore-alvo anotada (completa) e árvore mínima

### 2.1 Versão completa (mvp em diante)

**(a) Camada neutra**

```
.
|-- README.md                  # humano: o que é, como rodar, onde está cada coisa
|-- AGENTS.md                  # canônico: mapa comprimido, comandos, R1 a R12, índice de docs
|-- ARCHITECTURE.md            # módulos, fronteiras, fluxos, invariantes, Mermaid
|-- CONTRIBUTING.md            # fluxo de mudança, commits, como rodar checks
|-- SECURITY.md                # reporte, segredos, superfície de agentes
|-- CHANGELOG.md               # gerado
|-- LICENSE
|-- components.yaml            # registro de componentes de comunidade (JSON Schema no CI)
|-- docs/
|   |-- STATUS.md              # handoff: estado, mudança ativa, próximo passo, último verde
|   |-- constitution.md        # frontmatter (tier_alvo, estagio, tipo_projeto) + princípios
|   |-- glossary.md            # linguagem ubíqua
|   |-- controls.md            # catálogo C-xx: o que verifica, onde, tier em que bloqueia
|   |-- standards/             # P-xx com frontmatter paths:, fonte dos adaptadores
|   |-- adr/                   # MADR + "Resumo de negócio"; exceções com type: exception
|   |-- runbooks/              # deploy, rollback, restore, rotação de segredo, incidente
|   |-- audits/                # AAAA-MM-DD.md
|   |-- references/            # llms.txt e docs vendorizadas de libs críticas
|   `-- generated/             # não editar: db-schema.md, api.md (CI checa frescor)
|-- specs/<capacidade>/spec.md # specs vivas: EARS + cenários (o que o sistema FAZ hoje)
`-- changes/
    |-- <id>/
    |   |-- proposal.md        # por quê, escopo, fora de escopo, tier, riscos
    |   |-- research.md        # fontes com versão e data, descartes
    |   |-- specs/<cap>/spec.md # delta ADDED / MODIFIED / REMOVED
    |   |-- acceptance.md      # Given/When/Then com IDs AC-<id>-NN
    |   |-- design.md          # só o que muda
    |   `-- tasks.md           # checklist executável (exec plan ativo)
    `-- archive/AAAA-MM-DD-<id>/ # concluídas, somente leitura
```

**(b) Adaptadores finos**

```
|-- CLAUDE.md                  # "@AGENTS.md" + específico do Claude (menos de 40 linhas)
|-- .mcp.json                  # MCP do time (Claude Code e Copilot); segredos via ${VAR}
|-- .agents/skills/<nome>/SKILL.md  # skills reais
|-- .claude/
|   |-- settings.json          # permissions (deny .env), hooks -> scripts/checks
|   |-- rules/                 # P-xx (symlink ou cópia gerada de docs/standards)
|   |-- skills -> ../.agents/skills
|   |-- agents/                # subagents (reviewer.md em contexto limpo)
|   `-- workflows/ output-styles/  # só Claude
|-- .gemini/settings.json      # SOB DEMANDA: context.fileName ["AGENTS.md","GEMINI.md"]
|-- .codex/                    # SOB DEMANDA: config.toml, hooks.json, agents/*.toml
|-- .cursor/                   # SOB DEMANDA: mcp.json
`-- .github/copilot-instructions.md  # SOB DEMANDA: só adições do Copilot
```

**(c) Código e testes**

```
|-- src/
`-- tests/
    |-- unit/ integration/ e2e/
    `-- acceptance/            # CONGELADO: derivado de acceptance.md; hook + CODEOWNERS + CI
```

**(d) Automação e enforcement**

```
|-- Makefile                   # superfície única: setup | check | test | accept | build | handoff
|-- package.json + lockfile    # scripts espelham o Makefile; packageManager fixado
|-- mise.toml (ou .nvmrc)      # runtime fixado
|-- lefthook.yml               # git hooks chamam scripts/checks
|-- scripts/checks/            # exit 0 permite, 2 bloqueia
|   |-- guard-env-read.sh  guard-acceptance.sh  verify-package.sh
|   `-- check-drift.sh  check-docs.sh  check-status-fresh.sh  check-unicode.sh
`-- .github/
    |-- CODEOWNERS             # AGENTS.md, CLAUDE.md, .claude/, .mcp.json, tests/acceptance/
    |-- pull_request_template.md  ISSUE_TEMPLATE/  dependabot.yml
    `-- workflows/ pr.yml security.yml release.yml agent-readiness.yml doc-gardening.yml
```

**(e) Nunca commitar:** .env e variantes (só .env.example), .claude/settings.local.json, CLAUDE.local.md, AGENTS.local.md, transcripts e logs de agente, .vercel/, supabase/.temp/, hubspot.config.yml, chaves, dumps, artefatos de teste e build.

### 2.2 Versão mínima (protótipo e uso interno)

```
.
|-- README.md  AGENTS.md  CLAUDE.md
|-- docs/STATUS.md  docs/constitution.md  docs/adr/ (quando houver decisão)
|-- changes/<id>/              # proposal.md + acceptance.md + tasks.md (+ research.md)
|-- src/  tests/acceptance/
|-- scripts/checks/            # guard-env-read, guard-acceptance, verify-package
|-- .claude/settings.json      # deny .env, Stop hook (test, typecheck, lint, build), PreToolUse
|-- .mcp.json  components.yaml # se houver MCP ou componentes de comunidade
|-- package.json + lockfile + .nvmrc  .gitignore  .env.example
`-- .github/workflows/pr.yml   # CI em todos os tiers
```

No protótipo, specs/ vivas são opcionais. A capacidade nasce no primeiro archive.

## 3. Tabela de documentos

Tiers: Pt protótipo, In interno, Mv mvp, Bt beta público, Pr produção. O obrigatório, R recomendado, Op opcional.

| Documento | Conteúdo | Tamanho | Leitor e carga | Mantém | Por tier |
|---|---|---|---|---|---|
| README.md | O que é, como rodar, onde está cada coisa, tier | 50 a 150 linhas | Humano; agente sob demanda | Você | O em todos |
| AGENTS.md | Índice comprimido, comandos exatos, R1 a R12 com porquê, protocolo de handoff, "caminho -> P-xx", proibições | Até 150 linhas / 8 KB | Agente, sempre carregado | Você, via CODEOWNERS | O em todos |
| CLAUDE.md | "@AGENTS.md" + específico do Claude | Menos de 40 linhas | Claude, sempre | Você | O em todos |
| ARCHITECTURE.md | Módulos, fronteiras, fluxos, invariantes, Mermaid | 100 a 300 linhas | Ambos, sob demanda | Agente propõe, você aprova | R em Pt/In; O de Mv em diante |
| docs/constitution.md | Frontmatter (tier, estágio, tipo, stack), princípios, P e C ativos | Até 150 linhas | Ambos; CI lê frontmatter | Você | O em todos |
| docs/glossary.md | Termo, definição de negócio, nome no código | Cresce | Ambos | Agente propõe | R em In; O de Mv em diante |
| docs/adr/ (MADR) | Contexto, decisão, alternativas, consequências, resumo de negócio; exceções com validade | 1 página | Ambos | Agente redige, você aprova | O sempre que houver decisão ou exceção |
| specs/<cap>/spec.md | Comportamento atual em EARS + cenários | Até 300 linhas | Ambos | Atualizado no archive | Op Pt; R In; O de Mv em diante |
| changes/<id>/ | proposal, delta, acceptance, design, tasks | 1 a 3 páginas | Ambos; STATUS aponta a ativa | Agente; você aprova proposal e acceptance | O em todos (leve no Pt) |
| research.md | Perguntas, fontes com versão e data, descartes | Livre | Ambos | Agente | O quando houver pesquisa |
| components.yaml | Nome, versão fixada, origem, licença, permissões, revisão, risco | 1 entrada cada | CI e humano | Você | O com componente de comunidade |
| docs/STATUS.md | Estado, mudança ativa, último commit verde, bloqueios, "não repetir" | Até 60 linhas | Agente (primeira leitura) | Agente no fim da sessão | O em todos |
| docs/controls.md | Catálogo C-xx | 1 linha por controle | Ambos | Você | R In; O de Mv em diante |
| docs/runbooks/ | Deploy, rollback, restore, segredo, incidente | 1 por procedimento | Ambos | Você | R Mv; O de Bt em diante |
| SECURITY.md / CONTRIBUTING.md / CHANGELOG.md | Reporte e segredos / fluxo de mudança / versões | Curtos | Humano e agente | Você / gerado | R Mv; O de Bt em diante |
| LICENSE | Licença | n/a | Humano | Você | O se público ou distribuído |
| docs/generated/ | db-schema, API | Gerado | Agente | CI | R Mv; O de Bt em diante |
| docs/references/ | llms.txt, docs vendorizadas | Poucos KB por lib | Agente, sob demanda | Script | Op; R com lib nova |

ADRs ficam em docs/adr. Exceções são ADRs com type: exception e expires:, e o CI falha quando vencem. O "exec plan" ativo e concluído do modelo OpenAI corresponde aqui a changes/<id>/tasks.md e changes/archive/. Não crie uma terceira pasta de planos.

## 4. Markdown ainda é o melhor formato?

**Veredito: sim para instrução, prosa e decisões; não para o que precisa ser verificado mecanicamente.** Todas as ferramentas leem Markdown nativamente, AGENTS.md e SKILL.md são Markdown por especificação, e o formato é legível para não programadores e gera diffs limpos.

**Evidência de 2025 e 2026:**
- Não há vencedor universal. McMillan (2026) rodou 9.649 tentativas com 11 modelos e 4 formatos (YAML, Markdown, JSON, TOON) em geração de SQL e não achou efeito agregado significativo (p = 0,484). Por modelo, o efeito variou de -7,7% a +2,7%,\[14\] o que é coerente com He et al. (arXiv 2411.10541).
- TOON economiza tokens, mas o ganho de acurácia não se sustenta. O benchmark oficial v4.1 dá 72,2% contra 71,4% do JSON, com 42,6% menos tokens.\[15\] O teste independente da Improving Agents deu TOON 47,5%, JSON 52,3% e Markdown-KV 60,7% em dados tabulares; em dados aninhados com GPT-5 nano, TOON ficou em último (43,1%), atrás de YAML (62,1%).\[16\] "Notation Matters" (arXiv 2605.29676) mostra que ensinar a sintaxe no prompt pode anular a economia em saídas curtas.\[14\]
- Fornecedores: a Anthropic recomenda tags XML para separar instruções, contexto e exemplos em prompts complexos.\[17\] O guia da OpenAI fala em combinar Markdown e XML como delimitadores (fonte secundária).\[18\] A doc do Windsurf/Devin pede regras em bullets e headers.\[19\] Não encontrei recomendação de formato do Google além do GEMINI.md em Markdown com imports.\[20\]

**Regra prática (confirmada, com duas correções):**

| Conteúdo | Formato | Validação |
|---|---|---|
| Instrução, regra, decisão, spec, STATUS | Markdown com headers e bullets curtos | markdownlint, links, tamanho |
| Metadado (tier, paths, status, validade) | Frontmatter YAML | JSON Schema; skills-ref validate |
| Dados de registro (componentes) | YAML | JSON Schema |
| Configuração de ferramenta | Nativo: JSON (Claude, Cursor, Copilot, Gemini), TOML (Codex, Supabase, mise) | Schema da ferramenta |
| Contratos | OpenAPI, JSON Schema, migrations SQL, tipos gerados | Gerado x commitado no CI |
| Requisitos | EARS dentro do Markdown | Lint de padrão (opcional) |
| Critérios de aceite | Given/When/Then com IDs, viram testes. Correção 1: Gherkin .feature só se for executado (por exemplo playwright-bdd); senão vira uma segunda fonte da verdade não verificada | Check "todo AC-ID tem teste" |
| Diagramas | Mermaid no Markdown; LikeC4 ou Structurizr só em sistema grande | Render (opcional) |
| Delimitar dado e instrução em prompt ou skill | Tags XML dentro do Markdown. Correção 2: é técnica de prompt, não formato de arquivo | n/a |
| Dados volumosos em pipeline | TOON ou CSV caso a caso, com eval próprio | Eval |

**Onde o Markdown é fraco e como compensar:**
1. **Sem schema:** use frontmatter validado e templates.
2. **Sem enforcement:** a doc do Claude distingue CLAUDE.md (orientação) de settings.json (enforced); use hooks e CI.
3. **Apodrece em silêncio:** cheque comandos e links citados.
4. **Esconde conteúdo:** Unicode invisível passa na revisão (Rules File Backdoor); rode scan.\[21\]\[22\]
5. **Tabelas grandes são caras:** dados vão em YAML.
6. **Não expressa precedência:** o Kiro, por exemplo, não define precedência entre AGENTS.md e steering.\[23\]

## 5. Arquivos de configuração: mínimo viável versus completo

| Grupo | Arquivo | Propósito | Mínimo | Completo |
|---|---|---|---|---|
| Agentes | .claude/settings.json | deny Read(./.env) e Read(./.env.*), ask para instalar pacote, hooks Stop e PreToolUse\[24\]\[25\] | Sim | Sim + sandbox |
| Agentes | .mcp.json | MCP do time sem segredo literal | Se usar MCP | Sim |
| Agentes | .claude/rules/, .claude/agents/, .agents/skills + symlink | P-xx, subagents, skills | Revisor | Sim |
| Agentes | .gemini/settings.json, .codex/*, .cursor/*, .github/copilot-instructions.md, .github/hooks/, copilot-setup-steps.yml | Adaptadores | Não | Só se usar a ferramenta |
| Agentes | .cursorignore, .geminiignore, .aiignore; .agentignore e .llmignore são propostas comunitárias | Reduzir ruído, não proteger segredo: o Cursor documenta que terminal e MCP não respeitam .cursorignore, e o GitHub diz que content exclusion não é fronteira de segurança\[26\]\[27\] | Não | Só para ruído |
| Git e GitHub | .gitignore | .env*, arquivos pessoais, artefatos | Sim | Sim |
| Git e GitHub | .gitattributes | eol=lf em scripts, linguist-generated em gerados | Não | Sim |
| Git e GitHub | CODEOWNERS + rulesets | Revisão obrigatória em arquivos de agente e aceite; checks exigidos em main | Ruleset | Sim |
| Git e GitHub | Templates de PR e issue | Id da mudança, evidência de R2 (evidência antes de pronto) | Não | Sim |
| Git e GitHub | dependabot.yml ou renovate.json | Dependências e actions | Não | Sim |
| Git e GitHub | workflows pr, security, release, agent-readiness, doc-gardening; Claude Code no GitHub Actions | Validação, scan, release, higiene | pr.yml | Todos |
| Ambiente | .env.example, lockfile + packageManager, .nvmrc ou mise.toml | Reprodutibilidade | Sim | mise.toml |
| Ambiente | Makefile ou justfile | Superfície única citada no AGENTS.md | Scripts do package.json | Makefile |
| Ambiente | devcontainer, Dockerfile, IaC | Ambiente para agente cloud; infra | Não | Conforme projeto |
| Qualidade | .editorconfig, eslint ou biome, prettier, tsconfig strict | Sensores | Lint + tsconfig | Sim, com mensagens que ensinam o agente |
| Qualidade | vitest.config.ts, playwright.config.ts | Unit, e2e, aceite | Playwright | Ambos |
| Qualidade | lefthook.yml | Git hooks neutros | Recomendado | Sim |
| Qualidade | gitleaks + dependency review; markdownlint e link checker | Segredos, CVEs, docs | gitleaks | Sim |

**Mínimo viável (cerca de 12 arquivos):**
- .claude/settings.json;
- .gitignore e .env.example;
- lockfile e .nvmrc;
- package.json com scripts check, test e build;
- tsconfig, lint e playwright.config.ts;
- scripts/checks/;
- pr.yml com gitleaks;
- .mcp.json, se houver MCP.

## 6. Portabilidade entre LLMs e ferramentas

### 6.1 Matriz ferramenta x mecanismo

(compat) = lê formato de outra ferramenta; (n/v) = não verificado nesta pesquisa.

| Ferramenta | Instruções | Regras por caminho | Skills | Subagents | Hooks | MCP | Ignore/bloqueio | Memória |
|---|---|---|---|---|---|---|---|---|
| Claude Code | CLAUDE.md; AGENTS.md só sem CLAUDE.md (v2.1.277+) | .claude/rules com paths | .claude/skills | .claude/agents/*.md | .claude/settings.json (cerca de 33 eventos) | .mcp.json\[5\] | permissions.deny + sandbox; .claudeignore sem efeito | Auto memory fora do repo |
| Codex | AGENTS.md, AGENTS.override.md, aninhados | AGENTS.md aninhado | .agents/skills | .codex/agents/*.toml | .codex/hooks.json (só projeto confiável) | .codex/config.toml\[5\]\[28\] | Sandbox; sem ignore documentado\[26\] | (n/v) |
| Cursor | AGENTS.md, .cursor/rules/*.mdc | .mdc com globs | .cursor/skills, .agents/skills; .claude/skills (compat) | .cursor/agents; .claude/agents (compat) | .cursor/hooks.json; importa .claude/settings.json (compat) | .cursor/mcp.json | .cursorignore (não cobre terminal nem MCP)\[5\]\[29\] | Fora do repo |
| GitHub Copilot | copilot-instructions.md, AGENTS.md; CLAUDE.md e GEMINI.md no CLI e cloud (compat) | .github/instructions (applyTo); .claude/rules no CLI (compat) | .github/skills, .claude/skills, .agents/skills\[30\] | .github/agents; .claude/agents no CLI e VS Code (compat) | .github/hooks/*.json; .claude/settings.json (compat) | .mcp.json, .github/mcp.json, .vscode/mcp.json | Content exclusion (não é fronteira) | (n/v) |
| Gemini CLI / Antigravity | GEMINI.md; AGENTS.md via context.fileName; Antigravity lê ambos | GEMINI.md aninhado; .agents/rules | .gemini/skills; Antigravity .agents/skills | .gemini/agents; .agents/agents | .gemini/settings.json; .agents/hooks.json | .gemini/settings.json; .agents/mcp_config.json | .geminiignore (parcial) | ~/.gemini/GEMINI.md\[31\] |
| Kiro | AGENTS.md (sempre incluído), .kiro/steering | steering fileMatch | SKILL.md (secundário) | Custom agents | .kiro/hooks/*.json\[4\]\[32\] | (n/v) | (n/v) | Steering versionado |
| Windsurf (Devin Desktop) | AGENTS.md raiz e por diretório; AGENTS.local.md pessoal | .devin/rules ou .windsurf/rules | .devin/skills, .agents/skills; .claude/skills (compat) | (n/v) | (n/v) | (n/v) | (n/v) | Fora do repo |
| opencode | AGENTS.md; CLAUDE.md como fallback (V1) | instructions em opencode.json | .opencode/skills, .claude/skills, .agents/skills\[33\]\[34\] | (n/v) | (n/v) | opencode.json | (n/v) | (n/v) |

**Classificação:**
- **Padrão aberto:** AGENTS.md, Agent Skills e o protocolo MCP (o protocolo, não o arquivo de configuração). Há também o Agent Plugins 1.0 (plugin.json na raiz, só skills e MCP), lido por Copilot, Codex e Cursor, mas não pelo Claude Code.\[5\]
- **Compatível por conveniência:** .claude/skills, .claude/agents, .claude/rules, hooks do .claude/settings.json, CLAUDE.md e .mcp.json.
- **Proprietário:** todo o resto.

### 6.2 Fonte única da verdade: opções

| Opção | Prós | Contras |
|---|---|---|
| **A. AGENTS.md canônico + CLAUDE.md com "@AGENTS.md" e adições do Claude (RECOMENDADA)** | Garantia em nível de repositório, recomendada pela doc do Claude Code; todas as ferramentas leem o mesmo núcleo; o Copilot CLI, que lê os dois, só vê uma linha extra | Dois arquivos para vigiar (check de drift) |
| A'. Só AGENTS.md, confiando no fallback | Um arquivo | Depende de versão e da configuração "Project instructions"; a matriz de novembro registra sessões do Claude que ainda exigem o import\[5\] |
| B. CLAUDE.md canônico + AGENTS.md como symlink | Zero mudança para o Claude | Específico do Claude vaza para outras ferramentas; o Copilot CLI carrega o conteúdo duas vezes |
| C. Gerador (rulesync 21.0.0 ou Ruler 0.3.44) | Sincroniza também MCP, hooks e subagents | Mantenedor único (1.474 e 2.934 estrelas em 26/09/2026); gerados precisam ser commitados; drift quando se edita o gerado; existe um "rulesync" homônimo no PyPI de outro autor |

**Recomendação:** opção A, com adaptadores manuais sob demanda e check-drift.sh no CI. Considere a C com três ou mais ferramentas em uso ativo.

### 6.3 Respostas diretas

**(b) Skills.** Pasta real em .agents/skills e symlink de diretório .claude/skills -> ../.agents/skills, que é o arranjo do "npx skills add" segundo fonte secundária.\[35\] Risco: Copilot e Cursor leem os dois caminhos e podem duplicar a skill; confira com /skills. Valide com skills-ref validate no CI.\[36\]

**(c) Hooks.** A lógica fica em scripts/checks/, com JSON por stdin e exit code 0 ou 2. O .claude/settings.json só aponta para os scripts. Cursor e Copilot já importam esses hooks, então não precisam de adaptador.\[5\] Codex (.codex/hooks.json, só com projeto confiável) e Gemini (.gemini/settings.json) recebem um arquivo fino que chama os mesmos scripts.\[28\] A camada realmente neutra é lefthook + CI rodando os mesmos scripts. Prefira adaptador manual a tradutor automático, porque os eventos e payloads diferem entre ferramentas.

**(d) Subagents e MCP.** .claude/agents/*.md é o formato mais reaproveitado: Copilot CLI, VS Code e Cursor o leem.\[5\] Para o Codex, crie um TOML em .codex/agents cujo developer_instructions manda ler o .md. Escreva o corpo em linguagem neutra; campos exclusivos do Claude ficam no frontmatter. O MCP em .mcp.json cobre Claude e Copilot; as outras ferramentas recebem cópia quando usadas.\[5\] Segredos só por variável de ambiente, e todo servidor entra no components.yaml.

**(e) O que precisa estar no repo para um modelo novo entender tudo:**
- mapa e comandos (AGENTS.md);
- estado (docs/STATUS.md: tier, mudança ativa, último commit verde, bloqueios, "já tentado");
- trabalho em andamento (changes/<id>/);
- decisões (docs/adr/, changes/archive/);
- convenções (R1 a R12, docs/standards, glossário);
- arquitetura e dados (ARCHITECTURE.md, docs/generated/);
- commits em Conventional Commits que citam o id da mudança.

O protocolo fica escrito no AGENTS.md, então vale para qualquer ferramenta:
1. No início da sessão, ler AGENTS.md, STATUS.md e a tasks.md ativa.
2. No fim, atualizar STATUS.md e os checkboxes e fazer commit "chore(handoff)".
3. O Stop hook avisa e o check-status-fresh.sh bloqueia no CI quando tasks.md mudou sem STATUS.md.

**(f) O que fica preso ao Claude:**
- plugins (incluindo superpowers);
- dynamic workflows e output styles;
- auto memory e agent-memory;
- hooks dos tipos prompt, agent e http.

Isolamento:
1. Tudo isso fica só em .claude/ ou CLAUDE.md.
2. O AGENTS.md nunca depende disso.
3. Aprendizado relevante é promovido para docs/ (erro recorrente vira teste, check ou regra).
4. O superpowers grava em docs/superpowers/specs e plans. Trate isso como rascunho e faça o sdd-workflow convergir para changes/<id>/, para não existirem duas árvores de planos.

**(g) Drift.** No estudo fatorial, conflito entre os arquivos não reduziu a adesão de forma detectável.\[37\] O risco real é outro: cada ferramenta operar com regras diferentes sem ninguém notar. O check-drift.sh falha quando:
- falta "@AGENTS.md" no CLAUDE.md ou ele passa do limite;
- aparece texto de R-xx dentro do CLAUDE.md;
- .claude/skills não é symlink;
- .gemini/settings.json não inclui AGENTS.md;
- um P-xx não tem correspondente em .claude/rules;
- um adaptador repete conteúdo do AGENTS.md.

## 7. Tamanho, carga e evidência

As evidências medem coisas diferentes:
- **ETH Zurich (Gloaguen et al., arXiv 2602.11988, ICLR 2026 workshop):** arquivos gerados por LLM derrubaram o desempenho em 5 de 8 cenários e aumentaram o custo em 20% e 23% (SWE-bench Lite e AGENTbench). Os escritos por desenvolvedores deram em média +4%, com até 19% de custo a mais. Visões gerais não ajudam e requisitos desnecessários atrapalham; os autores recomendam descrever só requisitos mínimos.
- **McMillan:** o tamanho não muda a adesão, e ela cai durante a sessão. O tipo de tarefa pesa mais: a refatoração de uma sidebar teve 45,1% de adesão, contra 71,3% de um dashboard de analytics, o maior contraste do estudo.
- **Vercel (verificado por você em 02/12):** um índice comprimido de 8 KB no AGENTS.md chegou a 100%, contra 79% com skills, porque o agente às vezes não carrega a skill.
- **OpenAI ("Harness engineering"):** um AGENTS.md curto, de cerca de 100 linhas, injetado no contexto e usado principalmente como mapa. **Anthropic (code.claude.com/docs/en/memory):** alvo de menos de 200 linhas por CLAUDE.md, porque arquivos maiores consomem mais contexto e reduzem a adesão.

**Orientação prática:**
1. **Sempre carregado (até 150 linhas e 8 KB somando AGENTS.md e CLAUDE.md):** só o que o agente não descobre sozinho.
   - comandos exatos;
   - R1 a R12 em uma linha com o porquê;
   - proibições;
   - índice comprimido "caminho -> propósito / P-xx / doc";
   - protocolo de handoff.
   - Não entram descrição do produto nem visão geral em prosa.
2. **Sob demanda:** docs/, specs/, changes/, .claude/rules com paths e skills.
3. **Check mecânico:** tudo que um programa consegue verificar. Se a regra é verificável, o texto no AGENTS.md vira uma linha que aponta para o check.
4. **Orçamento como controle:** o check-docs.sh falha acima do limite. No Codex, o código (PROJECT_DOC_MAX_BYTES = 32 * 1024, citado na issue #7138 do openai/codex) trunca os AGENTS.md quando o tamanho combinado chega a 32 KiB.

**Monorepo:**
- Um AGENTS.md por package, só com o que difere da raiz.
- Codex e Cursor dão precedência ao mais próximo; o Kiro não define precedência, então evite contradições.\[5\]\[23\]
- Para o Claude, um CLAUDE.md com "@AGENTS.md" em cada package.

## 8. Segurança e higiene

**Nunca commitar:**
- .env e variantes;
- chaves, service role do Supabase e hubspot.config.yml (confirme o nome na sua CLI);
- arquivos pessoais (settings.local.json, CLAUDE.local.md, AGENTS.local.md);
- .mcp.json com segredo literal;
- transcripts e logs de agente;
- docs vendorizadas com licença restritiva.

**Bloquear para o agente:**
- Read(./.env) e Read(./.env.*), exemplo oficial. O deny prevalece sobre allow, mas não cobre grep -r nem scripts que abrem arquivos. Por isso, ative o sandbox do sistema operacional e mantenha o guard-env-read.sh no PreToolUse.
- Edição em tests/acceptance/ e em migrations aplicadas.
- Instalação de pacote sem verificação.
- push --force e leitura de ~/.ssh e ~/.aws.

**Terceiros:** antes de commitar configuração que habilita plugin, MCP ou skill:
1. Crie a entrada em components.yaml.
2. Leia SKILL.md e os scripts.
3. Inspecione os hooks e MCP embutidos em plugins.
4. Rode o scan de Unicode.

**Prompt injection via arquivos do repositório:**

| Caso | Mecanismo | Lição |
|---|---|---|
| Rules File Backdoor (Pillar Security, mar/2025) | Unicode invisível em regras do Cursor e do Copilot inseria backdoor; o GitHub passou a avisar sobre Unicode oculto em 01/05/2025 | check-unicode.sh |
| CVE-2025-54136 MCPoison (Cursor, Check Point, ago/2025) | MCP aprovado trocado sem nova aprovação; corrigido na 1.3 | MCP sob CODEOWNERS\[11\]\[38\] |
| CVE-2025-54135 CurXecute (Cursor) | Injeção indireta escrevia em .cursor/mcp.json | Config de agente protegida contra escrita\[39\]\[40\] |
| CVE-2025-64109 (Cursor CLI, nov/2025) | .cursor/mcp.json de repo clonado executava ao abrir | Revisar .cursor, .claude, .codex, .mcp.json antes de abrir\[41\]\[42\]\[43\] |
| CVE-2025-61260 (Codex CLI, Check Point) | .env do repo redirecionava CODEX_HOME e o MCP rodava sem aprovação | .env nunca no repo\[44\]\[45\]\[46\] |
| CVE-2025-59536 e CVE-2026-21852 (Claude Code, Check Point, 25/02/2026) | Hooks e MCP do repo antes do trust; ANTHROPIC_BASE_URL vazava a API key | Trust dialog; revisar .claude/settings.json\[10\]\[47\]\[48\] |
| Gemini CLI (Tracebit, jul/2025) | Injeção em README/GEMINI.md + allowlist frouxa; corrigido na v0.1.14 | Allowlists estreitas\[49\]\[50\]\[51\] |

**Confiança de projeto:**
- **Claude Code:** em sessão interativa, hooks, allow rules do projeto e o .mcp.json esperam o trust dialog. Em -p ou SDK, a pasta é tratada como confiável e os hooks do repositório rodam. A doc recomenda revisar .claude/, usar --bare ou disableAllHooks em repositórios de terceiros.\[9\]\[52\]\[53\]
- **Codex:** ignora .codex/ de projeto não confiável.\[28\]
- **Copilot CLI:** lê .github/mcp.json só depois de confiar na pasta.\[5\]

Para você, isso significa:
1. Nunca rode claude -p sobre branch de PR de terceiros.
2. PR externo no Actions roda com ferramentas restritas.
3. Mudanças em AGENTS.md, CLAUDE.md, .claude/**, .mcp.json, .cursor/**, .codex/**, .gemini/** e .github/** exigem CODEOWNERS.
4. Inferência não verificada: node_modules pode trazer seus próprios AGENTS.md ou CLAUDE.md; mantenha-o fora do alcance de leitura.

## 9. Validação contínua

| Check | Ferramenta | Onde | Bloqueia a partir de |
|---|---|---|---|
| Lint, typecheck, unit, build | Stack | Stop hook, pre-push, CI | Todos |
| Aceite congelado intacto e verde | Playwright + guard + CODEOWNERS | PreToolUse, CI | Todos |
| Segredos e Unicode oculto | gitleaks, check-unicode.sh | pre-commit, CI | Todos |
| Drift, comandos citados, links, tamanho | check-drift.sh, check-docs.sh (ou agentsync lint) | CI | In |
| STATUS.md fresco | check-status-fresh.sh | Stop hook, CI | In |
| Skills válidas | skills-ref validate | CI | Com skill |
| Specs e mudanças; archive sem tasks abertas | openspec validate --strict e --archived, ou validador do sdd-workflow | CI | Mv |
| Todo AC-ID tem teste; gerados frescos | Scripts | CI | Mv |
| components.yaml e exceções vencidas | Script + JSON Schema | CI | In |
| Agent readiness | Factory /readiness-report (proprietário); agent-ready (open source); npx @wondelai/harness-audit\[13\]\[54\]\[55\] | Agendado mensal | Só relatório |
| Evals simples | 3 a 5 tarefas headless no próprio repo | Após mudar AGENTS.md | Informativo |
| Doc-gardening | Claude Code no GitHub Actions, semanal, abrindo PR | Agendado | Bt |

O modelo da Factory foi lançado em jan/2026 com 8 pilares. A documentação atual fala em 9 pilares e 5 níveis, e cada nível exige 80% dos critérios dele e dos anteriores.\[56\]\[57\]\[58\] Corrija as notas anteriores.

## 10. Aplicação ao seu caso

### 10.1 Variações por tipo de projeto

**Web SaaS (Next.js + Supabase + Vercel):**
- supabase/config.toml, migrations/*.sql (migration aplicada nunca é editada: P-xx + hook), seed.sql e supabase/tests/ (pgTAP para RLS).
- Tipos gerados comparados no CI e docs/generated/db-schema.md.
- next.config.ts, playwright.config.ts, vitest.config.ts.
- .env.example separando NEXT_PUBLIC_ do que é servidor; .vercel/ e supabase/.temp/ no .gitignore.

**Plugin do Claude Code:**
- Na raiz do plugin: .claude-plugin/plugin.json, skills/, agents/, hooks/, commands/, output-styles/ e .mcp.json; marketplace.json se o repo for marketplace.\[5\]
- Subagents de plugin não aceitam hooks, mcpServers nem permissionMode no frontmatter.\[5\]
- O AGENTS.md e o CLAUDE.md de desenvolvimento não fazem parte do pacote; deixe isso explícito.\[59\]
- Validação: skills-ref validate e evals de disparo.
- Opcional: um plugin.json Agent Plugins 1.0 na raiz (skills e MCP) para Copilot, Codex e Cursor.\[5\]

**Extensão HubSpot:**
- hsproject.json na raiz e o código sob o srcDir declarado (confirme o esquema atual na doc do HubSpot).
- hubspot.config.yml fora do git.
- docs/references/ com a plataforma e os limites de API da versão usada, que é onde os modelos mais erram por conhecimento desatualizado.

### 10.2 Onde mora cada artefato

| Artefato | Onde | Quem lê nativamente | Neutro? |
|---|---|---|---|
| Regras de trabalho R1 a R12 | AGENTS.md, uma linha cada com o porquê | Todas; Claude via import | Sim |
| Padrões por tipo P-xx | docs/standards/ (frontmatter paths:) + .claude/rules + índice no AGENTS.md | Claude, Copilot CLI (compat); demais pelo índice | Fonte neutra |
| Controles por tier C-xx | docs/controls.md; scripts/checks, lefthook, workflows, hooks | CI e git hooks: todas; hooks: Claude, Cursor, Copilot | Sim (lógica) |
| Constitution e tier | docs/constitution.md (tier_alvo, estagio) | Sob demanda; CI lê | Sim |
| Exceções (ADR) | docs/adr/ com type: exception, expires: | Sob demanda; CI checa | Sim |
| Specs vivas / mudanças / research.md | specs/<cap>/, changes/<id>/, changes/<id>/research.md | Sob demanda; STATUS aponta | Sim |
| Registro de componentes | components.yaml | CI | Sim |
| Glossário | docs/glossary.md | Sob demanda | Sim |
| Testes de aceite congelados | tests/acceptance/ | Runner; proteção por hook, CODEOWNERS, CI | Sim |
| Handoff | docs/STATUS.md | Todas, pelo AGENTS.md | Sim |

### 10.3 Plano de migração do sdd-workflow

| Passo | Ação | Prioridade | Esforço |
|---|---|---|---|
| 1 | Criar AGENTS.md com o conteúdo neutro e R1 a R12; CLAUDE.md vira "@AGENTS.md" + específico | P0 | Baixo |
| 2 | Deny de .env, .gitignore, gitleaks, check-unicode, CODEOWNERS | P0 | Baixo |
| 3 | specs/progress.md vira docs/STATUS.md; protocolo de handoff no AGENTS.md | P0 | Baixo |
| 4 | constitution.md vai para docs/ com frontmatter de tier; ADRs embutidos vão para docs/adr/ (MADR); criar glossário | P1 | Médio |
| 5 | requirements.md é quebrado em specs/<cap>/spec.md; design.md vira ARCHITECTURE.md + notas; rodar converge | P1 | Médio a alto |
| 6 | tasks.md e plans/ ativos viram changes/<id>/; os concluídos vão para changes/archive/ | P1 | Médio |
| 7 | audit-<data>.md vai para docs/audits/ | P1 | Baixo |
| 8 | Criar tests/acceptance/ com IDs e proteção | P1 | Médio |
| 9 | Lógica dos hooks vai para scripts/checks/; adicionar lefthook, pr.yml e docs/controls.md | P1 | Médio |
| 10 | Skills vão para .agents/skills + symlink + skills-ref no CI | P2 | Baixo |
| 11 | components.yaml + schema + check | P2 | Baixo a médio |
| 12 | Templates do sdd-workflow geram a nova árvore; comando "migrate" idempotente; versão major | P2 | Médio a alto |
| 13 | Adaptadores de outras ferramentas sob demanda + check-drift | P3 | Baixo |
| 14 | Linha de base de readiness, doc-gardening, evals | P3 | Médio |

Faça os passos 1 a 3 numa PR só. Os passos 5 e 6 são os únicos com risco de perda de informação: rode-os com um revisor em contexto limpo comparando antes e depois.

## 11. Melhor contra-argumento e riscos

**Contra-argumento:** "Portabilidade é YAGNI para quem usa só Claude, sozinho. Pela ETH, arquivos de contexto não ajudam; adaptadores e checks são custo sem retorno."

**Resposta:** o núcleo barato também melhora o uso com o próprio Claude: AGENTS.md com import, .agents/skills com symlink, STATUS.md e scripts neutros. O handoff no repo resolve a auto memory presa a uma máquina. Adaptadores só nascem quando a ferramenta for usada. O contra-argumento acerta num ponto: não escreva documentação "para a LLM" além do mínimo.

**Riscos:**
- **Volatilidade:** a matriz agregada foi verificada em 05/11/2026; revalide a cada trimestre.\[5\]
- **Symlinks no Windows:** o git pode materializá-los como texto; troque por cópia gerada se houver colaborador em Windows.
- **Skills duplicadas** no Copilot e no Cursor.
- **Headless:** em claude -p a pasta é tratada como confiável, o que quebra a barreira de trust.\[60\]\[61\]
- **Burocracia em protótipo:** use a versão leve de changes/.
- **Ferramentas de mantenedor único:** use como relatório, não como dependência.
- **Superpowers e sdd-workflow competindo por planos:** sem convergência, haverá duas fontes da verdade.

## 12. Premissas, fatos verificados, inferências e lacunas

**Premissas:** repositórios simples, trabalho solo em macOS ou Linux, Claude Code como ferramenta principal, GitHub, Next.js + Supabase + Vercel.

**Verificado nesta pesquisa:**
- AAIF: fundação em 09/12/2025 e chegada a 10 projetos em 22/10/2026 (aaif.io, Linux Foundation).
- Confiança de projeto do Codex (developers.openai.com).
- Caminhos de skills do Copilot (docs.github.com).
- Hooks de terceiros no Cursor (cursor.com/docs).
- Steering e AGENTS.md no Kiro (kiro.dev).
- AGENTS.md e AGENTS.local.md no Windsurf/Devin (docs.windsurf.com).
- Regras do opencode (open-code.ai).
- Matriz de compatibilidade de Cody Lindley, verificada em 05/11/2026 (secundária agregadora, com links primários).
- Layout do OpenSpec (Fission-AI/OpenSpec) e do Spec Kit (github/spec-kit; detalhes da 1.0 de fonte secundária).
- Especificação Agent Skills e skills-ref (agentskills/agentskills).
- ETH (arXiv 2602.11988); McMillan (arXiv 2605.10039); benchmarks de TOON (toonformat.dev, improvingagents.com, arXiv 2605.29676).
- Böckeler (martinfowler.com: 17/02, 02/04 e 27/05/2026).\[62\]\[63\]
- Factory (factory.ai, docs.factory.ai).
- Ruler e rulesync (developertoolkit.ai, secundária).
- CVEs (Check Point Research, Pillar Security, Tracebit via BleepingComputer).
- Trust, hooks, MCP e deny de .env (code.claude.com/docs, lidos em 02/12/2026).

**Trazido por você e não reverificado:** páginas da doc do Claude sobre .claude e memória, a data da v2.1.277, os valores de "Project instructions", Vercel, OpenAI harness engineering, guia da Adobe e He et al.

**Inferências minhas:**
- .claude/agents como formato de subagent mais portável;
- duplicidade de skills com symlink;
- lefthook em vez de husky;
- risco de node_modules;
- limites de 150 linhas e 8 KB, 40 linhas e 60 linhas;
- o limiar de três ferramentas para adotar um gerador.

**Não verificado:**
- recomendação de formato do Google;
- hooks, MCP e subagents do Windsurf/Devin e do opencode V2;
- MCP no Kiro;
- esquema do hsproject.json e nome do arquivo de credenciais do HubSpot;
- suporte a symlink em .claude/rules;
- CVE-2025-53773 (Copilot) e CVE-2026-33068 (Claude Code), só em fontes secundárias e por isso fora da tabela;
- a divergência de versão do CVE-2025-61260.

## Fontes

1. [Does Gemini CLI read AGENTS.md? What loads, in what order](https://noteheld.com/guides/gemini-cli-agents-md)
2. [Windsurf Rules Guide: Examples, Locations, and Activation Modes](https://markdific.com/guides/windsurf-rules/)
3. [OpenCode Rules: AGENTS.md Project Guidelines - OpenCode Docs](https://open-code.ai/en/docs/rules)
4. [Steering - Features - Docs - Kiro](https://kiro.dev/docs/steering/)
5. [AI Harness Engineering Compatibility Matrix](https://codylindley.github.io/ai-harness-engineering-compatibility-matrix/)
6. [Gemini CLI Cheat Sheet & Quick Reference](https://cheatsheets.zip/gemini-cli)
7. [AGENTS.md: Which Coding CLIs Actually Read It](https://aicodinghub.app/agents-md/)
8. [Hooks in Claude Code, Cursor and Codex: enforce what rules can't - DEV Community](https://dev.to/eliran_kotzero_e1781dc487/hooks-in-claude-code-cursor-and-codex-enforce-what-rules-cant-4ni2)
9. [Security - Claude Code Docs](https://code.claude.com/docs/en/security)
10. [3 Security Flaws in Claude Code Let Attackers Run Code and Steal API Keys — Before the Trust Prompt Even Appears](https://ccleaks.com/news/claude-code-cve-rce-credential-theft)
11. [Cursor AI Code Editor Vulnerability Enables RCE via Malicious MCP File Swaps Post Approval](https://thehackernews.com/2025/08/cursor-ai-code-editor-vulnerability.html)
12. [Codex CLI Remote Code Execution Flaw - TechNadu](https://www.technadu.com/codex-cli-flaw-allowed-silent-remote-code-execution-through-malicious-repository-configurations/614994/)
13. [One Rules Source for Every Agent: AGENTS.md, Ruler and rulesync](https://developertoolkit.ai/en/ecosystem/frameworks/rules-sync/)
14. [Notation Matters: A Benchmark Study of Token-Optimized Formats in Agentic AI Systems](https://arxiv.org/pdf/2605.29676)
15. [TOON Benchmarks 2026: Token Savings and Accuracy Across GPT-5, Claude, Gemini & Grok](https://json2toon.co/blog/toon-benchmarks-2026)
16. [TOON Benchmarks](https://www.improvingagents.com/blog/toon-benchmarks/)
17. [Prompting best practices - Claude Platform Docs](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices)
18. [Claude XML Tags: How to Use Them in Prompts (With Examples)](https://prompt-architects.com/blog/163-using-xml-tags-in-claude-prompts-with-examples)
19. [Devin Local Customizations](https://docs.windsurf.com/windsurf/cascade/skills)
20. [GEMINI.md Guide: Template, Examples, and Context Rules](https://markdific.com/guides/gemini-md/)
21. [New Vulnerability in GitHub Copilot and Cursor: How Hackers Can Weaponize Code Agents](https://www.pillar.security/blog/new-vulnerability-in-github-copilot-and-cursor-how-hackers-can-weaponize-code-agents)
22. [Rules File Backdoor: AI Code Editors exploited for silent supply chain attacks](https://securityaffairs.com/175593/hacking/rules-file-backdoor-ai-code-editors-silent-supply-chain-attacks.html)
23. [Advanced Kiro Workflow: Specs, Hooks, Agents, Permissions](https://kirotutorial.com/advanced-tutorial/)
24. [Settings files and precedence - Claude Code Docs](https://code.claude.com/docs/en/settings)
25. [Claude Code Managed Settings: Enterprise Policy Guide — localskills.sh blog](https://localskills.sh/blog/claude-code-managed-settings)
26. [Do .claudeignore and .cursorignore protect secrets?](https://jazz.security/dlp-explained/dlp-basics/do-claudeignore-and-cursorignore-keep-secrets-from-ai-coding-agents/)
27. [Do AI Coding Tools Read .env Files? Yes. Here's What to Do](https://keyway.sh/articles/ai-coding-agents-secrets-security)
28. [Advanced Configuration](https://developers.openai.com/codex/config-advanced)
29. [Third Party Hooks](https://cursor.com/docs/reference/third-party-hooks)
30. [Agent skills - GitHub Docs](https://docs.github.com/en/copilot/concepts/agents/about-agent-skills)
31. [Gemini CLI and Antigravity setup: AGENTS.md, skills, rules](https://agenticboilerplate.com/guides/gemini-cli-antigravity-setup)
32. [Kiro Documentation: Specs, Steering, Hooks and Agents for Spec-Driven Development](https://www.beri.net/learning/kiro-docs-spec-driven-agentic-ide)
33. [Migrate From Claude Code to OpenCode (2026 Guide)](https://www.memorylake.ai/en/blogs/migrate-claude-code-to-opencode)
34. [OpenCode Skills: Paths, Frontmatter, Permissions](https://www.skillsboard.sh/opencode-skills)
35. [Agent Skills: How to Write a SKILL.md (2026 Guide)](https://fabwaseem.com/blog/agent-skills)
36. [agentskills/docs/specification.mdx at main · agentskills/agentskills · GitHub](https://github.com/agentskills/agentskills/blob/main/docs/specification.mdx)
37. <https://arxiv.org/pdf/2605.10039>
38. [CVE-2025-54136\<!-- --\>](https://www.tenable.com/cve/CVE-2025-54136)
39. [Vulnerabilities in Cursor AI Could Be Exploited for Arbitrary Code Execution](https://hackmag.com/news/cursor-ai-bugs)
40. [CurXecute (CVE-2025-54135): How a Slack Message Made Cursor's AI Agent Rewrite Its Own Config and Run Code](https://andeavour.io/company/blog/breach-curxecute-cursor-mcp-remote-code-execution)
41. [CVE-2025-64109 - Vulnerability Details - OpenCVE](https://app.opencve.io/cve/CVE-2025-64109)
42. [CVE-2025-64109 - Cursor CLI Beta: Command Injection via Untrusted MCP Configuration](https://cvefeed.io/vuln/detail/CVE-2025-64109)
43. [Cursor CLI Ran Untrusted Repository Code With the Sandbox Switched Off - Manifold Security](https://www.manifold.security/blog/cursor-cli-worktree-pre-trust-execution)
44. [OpenAI Codex CLI Vulnerability: Command Injection](https://research.checkpoint.com/2025/openai-codex-cli-command-injection-vulnerability/)
45. [CVE-2025-61260 — OpenAI Codex CLI: Command Injection via Project-Local Configuration - Malware Analysis - Malware Analysis, News and Indicators](https://malware.news/t/cve-2025-61260-openai-codex-cli-command-injection-via-project-local-configuration/102137)
46. [OpenAI Codex CLI Command Injection via Project-Local Configuration - Advisories](http://advisory.eventussecurity.com/advisory/openai-codex-cli-command-injection-via-project-local-configuration/)
47. [Caught in the Hook: RCE and API Token Exfiltration Through Claude Code Project Files](https://research.checkpoint.com/2026/rce-and-api-token-exfiltration-through-claude-code-project-files-cve-2025-59536/)
48. [Protect coding agents with value and permission controls](https://www.harness.io/blog/ai-coding-assistants-turning-off-the-alarm)
49. [Flaw in Gemini CLI AI coding assistant allowed stealthy code execution](https://www.bleepingcomputer.com/news/security/flaw-in-gemini-cli-ai-coding-assistant-allowed-stealthy-code-execution/)
50. [Google Patches Gemini CLI Vulnerability That Enabled Silent Code Execution and Data Theft - Security Spotlight](https://dailysecurityreview.com/security-spotlight/google-patches-gemini-cli-vulnerability-that-enabled-silent-code-execution-and-data-theft/)
51. [Flaw in Gemini CLI AI coding assistant allowed stealthy code execution - PRSOL:CC](https://www.prsol.cc/2025/07/30/flaw-in-gemini-cli-ai-coding-assistant-allowed-stealthy-code-execution/)
52. [Configure permissions - Claude Code Docs](https://code.claude.com/docs/en/permissions)
53. [Hooks reference - Claude Code Docs](https://code.claude.com/docs/en/hooks)
54. [Readiness Report Command](https://docs.factory.com/agent-readiness/readiness-report)
55. [Agent Ready - AI Agent Readiness Scanner](https://www.agent-ready.org/)
56. [Introducing Agent Readiness](https://factory.ai/news/agent-readiness)
57. [Agent Readiness](https://docs.factory.ai/agent-readiness/overview)
58. [Making Codebases "Agent-Ready"](https://ai.engineer/talks/ShuJ_CN6zr4-making-codebases-agent-ready)
59. [agent-skills/docs/opencode-setup.md at main · addyosmani/agent-skills · GitHub](https://github.com/addyosmani/agent-skills/blob/main/docs/opencode-setup.md)
60. [\[Critical scan\] 30 Nov 2026: a coding agent's project settings file is code — committed agent configuration can run commands and has been used in real intrusions (Concepts, Tech Radar, Maturity; severity 5, High 14/15) · Issue #202 · eitri-edd/AI-PDLC · GitHub](https://github.com/eitri-edd/AI-PDLC/issues/202)
61. [Claude Code Hooks: Deterministic Guardrails for AI Coding Agents — Field Notes - DEV Community](https://dev.to/ahmed_mahmoud360/claude-code-hooks-deterministic-guardrails-for-ai-coding-agents-field-notes-1db5)
62. [2026](https://www.martinfowler.com/tags/2026.html)
63. [Harness Engineering for Coding Agent Users — Guide (Free)](https://www.beri.net/learning/harness-engineering-for-coding-agent-users)
