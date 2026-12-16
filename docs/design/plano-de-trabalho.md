# Plano de trabalho: NoCode Spec Driven Development (plugin `nocode-sdd`)

## Contexto

O `sdd-workflow` atual (v1.4.0, em outro repositório) tem 4.614 linhas de prosa e nenhum hook, agent ou script: todo o enforcement depende de o modelo obedecer. Cita 11 skills do superpowers e cerca de 20 outros plugins e MCPs, nenhum declarado em manifesto. As quatro pesquisas no repositório concluem que o ganho real para quem não lê código vem de verificações executáveis, spec por mudança e gates humanos em linguagem de negócio.

Objetivo: um plugin novo, em repositório público próprio (`ajunges/nocode-sdd`), para não-programadores brasileiros, com o superpowers como única dependência e um comando de setup que monta um repositório git otimizado para agentes de IA. Corte limpo: sem migração e sem reaproveitar código do plugin antigo.

## Decisões tomadas na discussão

| Tema | Decisão |
|---|---|
| Público e idioma | Público amplo de não-programadores BR. Conteúdo em pt-BR, documentação completa, agnóstico de stack |
| Sistemas | macOS e Linux na v1. Windows vira trilha separada no backlog |
| Legado | Corte limpo. Sem `migrate`, sem códigos H/P/D |
| Escopo v1 | Núcleo enxuto: setup, perfil, ciclo por mudança (feature, bugfix, trivial), kit de guards e CI |
| Fonte única | `AGENTS.md` canônico + `CLAUDE.md` fino com `@AGENTS.md` |
| Guards | Scripts em `scripts/checks/` do projeto gerado. O plugin guarda a versão oficial, copia com carimbo de versão e tem comando de atualização |
| Linguagem do kit | Python gerenciado pelo `uv`, na versão fixada em `.python-version` (3.14), só biblioteca padrão. Revisto em 2026-12-02 (ADR 0003): antes era piso 3.9 |
| Rigor | Perfil derivado de perguntas de negócio que ligam componentes sobre uma baseline; estágio define aviso ou bloqueio. Sem presets e sem nomes de tier |
| Nomenclatura | Guias e Sensores, como duas faces de cada regra. Sensor é computacional (script, CI) ou inferencial (revisor) |
| Testes | TDD do superpowers sem alteração para código, mais testes de aceite congelados |
| Superfície de comandos | Um script por comando (`scripts/check`, `test`, `accept`, `build`, `status`), sem Makefile |
| Aceite | Markdown com IDs `AC-<id>-NN`, redigido em Dado/Quando/Então para permitir conversão futura a Gherkin. Sensores: todo AC tem teste, teste vermelho no congelamento, hash do texto aprovado |
| Artefatos do superpowers | Design e plano gravados direto em `changes/<id>/` |
| Dependências | Manifesto declara só o superpowers. O resto usa recursos nativos do Claude Code. Setup recomenda, sem exigir, o plugin oficial de LSP da linguagem |
| Proteção | Com GitHub: PR + CI obrigatório. GitHub é opcional; sem ele, modo local com entrega por comando do kit. Aprovação confirmada por clique no aplicativo. CODEOWNERS quando há mais de uma pessoa |
| Alcance do fluxo | Skills rodam só no Claude Code na v1. O protocolo do ciclo fica em termos neutros no `AGENTS.md` gerado |
| Adaptadores | Só entram na v1 os validados de verdade pelo usuário na ferramenta real |
| Publicação | O repositório é o próprio marketplace. MIT. Plugin `nocode-sdd` |
| Comandos | Em inglês: `setup`, `profile`, `change`, `status`, `update`. Descrições e conversa em pt-BR |
| Motor de specs | Validador próprio, layout `specs/` e `changes/` na raiz, sem OpenSpec |
| Árvore | Mínima no setup; cresce quando um componente é ligado ou o estágio avança |
| Repo existente | Na v1 o setup só entrega diagnóstico (o que existe, o que criaria, o que conflita). Aplicação fica com a trilha brownfield |
| Pesquisas | Públicas em `docs/research/`, depois de revisão das menções pessoais |

## Escolhas menores (revisadas após análise; contestáveis)

- **Git hooks:** nativos via `core.hooksPath` (`.githooks/`), chamando os scripts. lefthook só se os hooks crescerem.
- **Perfil e registro de componentes:** em TOML (`docs/profile.toml`, `components.toml`). No lugar da constitution, um documento curto de produto (`docs/product.md`).
- **Handoff:** notas na pasta de cada mudança e status geral calculado por script (`scripts/status` e `/nocode-sdd:status`). Sem `docs/STATUS.md` global, que geraria conflito entre mudanças paralelas.
- **Revisor:** agent dentro do plugin. Confere o aceite, as regras dos componentes ligados e sinais de perfil desatualizado, e traduz o resultado para linguagem de negócio. A revisão de qualidade de código continua com o superpowers.
- **Segredos:** varredura local antes do commit (gitleaks quando instalado, com check próprio mínimo de reserva), proteção de push do GitHub onde disponível e gitleaks no CI.
- **Runtime:** fixado no arquivo nativo da stack, com um sensor que compara a versão em uso com a fixada. `mise` no backlog.
- **Versionamento do plugin:** versão explícita em `plugin.json`, começando em 0.1.0, com validação estrita. Um sensor no CI reprova o PR que muda o plugin sem subir a versão. O kit tem carimbo de versão próprio. (Revisto em 2026-12-02: o validador oficial reprova, no modo estrito, plugin sem versão.)
- **Plugin em subpasta** (`plugins/nocode-sdd/`), para que pesquisas e testes não sejam instalados na máquina de quem usa.
- **Dogfooding parcial:** o repositório do plugin adota `AGENTS.md`, guards, CI e `changes/<id>/` depois da fase 2, usando a última versão publicada do kit.
- **Identificador + nome** em guias e sensores: o identificador é neutro de idioma e sobrevive a uma edição em inglês.
- **Nomes:** pastas e arquivos em inglês; conteúdo em pt-BR.

## Pontos em aberto, resolvidos no documento de design (fase 1)

Todos os pontos abaixo foram resolvidos em [v1/](v1/README.md). A lista fica como registro do que estava aberto.

- Gatilhos para interface, desempenho e vida longa, órfãos sem presets, e se "horizonte" sobrevive como atributo.
- Estado "aceite pendente da mudança ativa", para o guard de checks verdes não bloquear toda sessão.
- Como o `AGENTS.md` gerado responde de antemão às perguntas técnicas do superpowers. Modo de execução e caminhos dos artefatos já funcionaram em teste (ADR 0005); faltam a aprovação do design e o fechamento da branch.
- Sensor que confirma, no projeto recém-criado, que as instruções foram carregadas na sessão (ADR 0005).
- Como evitar uma segunda cópia do superpowers em quem já o tem pela sincronização da conta (ADR 0001).
- Item de baseline sobre acesso a dados, hoje escrito em termos de RLS, reescrito de forma agnóstica de stack.
- Formato da aprovação registrada.
- Documentação em prosa validada por lint e estrutura (markdown não está nas exceções de TDD do superpowers).
- Formato do perfil e do registro de componentes: JSON ou TOML.
- O que acontece quando o guard não consegue iniciar por falta do `uv`: bloquear ou avisar.

## Estrutura do repositório

```
.claude-plugin/marketplace.json        # source ./plugins/nocode-sdd, allowlist do marketplace do superpowers
plugins/nocode-sdd/
  .claude-plugin/plugin.json           # version; dependencies: superpowers, sem faixa de versão
  skills/{setup,profile,change,status,update}/SKILL.md
  agents/reviewer.md
  kit/                                 # scripts (Python), templates, adaptadores validados, KIT.toml
  evals/
tests/                                 # unittest dos scripts do kit, fixtures, testes de estrutura
docs/{research,design,adr}/
AGENTS.md  CLAUDE.md  README.md  LICENSE  CHANGELOG.md
scripts/                               # comandos do próprio repositório
.github/workflows/
```

## Fases

Cada fase passa por `superpowers:writing-plans` antes da execução. As fases 2 a 7 só começam com o documento de design aprovado.

Estado em 2026-12-16: fases 0 a 4 concluídas. A demonstração da fase 2 e as decisões que saíram dela estão no ADR 0009. A validação da fase 3, feita com a versão 0.2.6, e os ajustes que entraram na 0.2.7 estão no ADR 0011. A fase 4 foi validada pelo roteiro no aplicativo entre 2026-12-10 e 2026-12-15; a última versão validada é a 0.2.19, pela suíte e pelas revisões (a última vista no aplicativo é a 0.2.16), e a fase fecha na 0.3.0. O resultado, os limites e o que não foi verificado estão no ADR 0013. Da fase 6, a trilha leve, para ajustes e correções, foi adiantada e entra na 0.3.1 (ADR 0015); ainda não foi vista no aplicativo. A próxima é a fase 5.

| Fase | Entrega | Pronta quando |
|---|---|---|
| 0. Bootstrap e spikes | `git init`, esqueleto do plugin, manifestos, CI do próprio repo, pesquisas revisadas, repositório público criado. Spikes: instalação limpa resolve o superpowers; `AGENTS.md` redireciona caminhos e responde as perguntas do superpowers; schema do Stop hook; carga direto da pasta local no Desktop; atualização chega a uma instalação existente | `claude plugin validate --strict` verde; instalação em ambiente isolado carrega o plugin com o superpowers; cada spike registrado em ADR com o resultado |
| 1. Design da v1 | Documento de design: catálogo de guias e sensores, schema do perfil e perguntas, árvore mínima e regras de crescimento, protocolo do ciclo, formato de `changes/<id>/` e do delta | Documento aprovado por você; todo guia tem sensor ou justificativa; revisão independente sem contradição em aberto. O formato do delta de specs fica para a fase 6 |
| 2. Fatia fina | Antes de tudo, os testes do que o design marca como não verificado (confirmação por clique em cada modo de permissão; respostas fixadas ao superpowers). Depois: scaffold da árvore mínima, guards de segredos, de aceite congelado e de encerramento, comandos `approve`, `freeze` e `archive`, `pr.yml`, `setup` em pasta nova com GitHub, `change` na trilha feature com dois gates e cópia isolada, revisor | Em repositório descartável: ler `.env` é negado; editar aceite congelado é negado; gravar aprovação pede confirmação; a mudança de fundação e uma feature vão da triagem à entrega com PR verde |
| 3. Perfil e estágio | Schema, perguntas, avaliador de aviso ou bloqueio, skill `profile` com diff de componentes | Respostas de teste geram o perfil esperado; mudar o estágio muda o resultado do guard |
| 4. Kit completo | Demais checks (pacote, Unicode oculto, drift, docs, segredos, runtime), git hooks, carimbo de versão, skill `update`, `status` | Cada script tem teste com entrada e código de saída; atualizar um projeto antigo é idempotente |
| 5. Proteção, modo local e adaptadores | Proteção da branch principal com degradação onde o plano do GitHub não permite, modo local com o comando `land` e o hook de transação de referências, CODEOWNERS opcional, adaptadores validados, diagnóstico de repo existente | Push direto na main é recusado nos dois modos; cada adaptador incluído passou no roteiro de teste na ferramenta real |
| 6. Specs vivas e trilhas | Validador de specs e delta, fusão do delta no arquivamento, alteração do aceite de mudança já entregue (D16 do plano da fase 2), `research.md`, registro de componentes | Delta de exemplo gera spec idêntica à esperada; arquivamento recusa tarefas abertas |
| 7. Release 1.0.0 | Documentação completa, evals das skills, projeto de exemplo, `sdd-workflow` marcado como descontinuado no repositório anterior | `claude plugin eval` acima do limiar combinado; instalação do zero seguindo só o README funciona |

## Reaproveitamento

Depois da análise, nada do repositório anterior é reaproveitado como código:

- `publish.sh`: manipula arquivos internos do Claude Code e assume um layout que não existe mais nesta máquina. Descartado. O ciclo de desenvolvimento usa carga direto da pasta local (a confirmar no spike).
- `validate.sh` e seus testes: os dois checks próprios só existiam pela convenção antiga de versão. Substituídos por `claude plugin validate --strict`.
- `linguagens-especificacao.md`: substituído por um modelo curto de EARS em pt-BR dentro do template de delta.

Aproveitado como abordagem, não como código: os testes estáticos de skill do superpowers (limite de tamanho, frontmatter, arquivos referenciados), implementados com `claude plugin validate`, `claude plugin details` e `claude plugin eval`.

## O que a fase 3 deixou em aberto

Conferido em 2026-12-16; o contexto está no ADR 0014.

- **Fase 5.** Retirar do `agents/reviewer.md` a exceção da regra F-base-2, quando a proteção da branch principal existir e o plugin a configurar.
- **Sem fase definida.** A conferência, no CI, de que `docs/profile.toml` só muda em branch `profile/...`; e o `verify` dizer em frase, e não em erro técnico, que falta um arquivo do kit. As duas tinham ficado para a fase 4 e não entraram no plano dela.

## Onde você escreve

Trechos curtos em que o seu conhecimento de negócio define o resultado. Eu preparo o arquivo e o contexto; você redige:

- A redação das perguntas do perfil, em linguagem que um não-programador responde sem ajuda.
- O porquê de cada guia, em uma linha.
- O que você precisa ver em cada um dos dois gates para aprovar.
- A seção "para quem é" do README.

Decisão sua, sem texto a escrever: se a skill `profile` ganha um limite de tamanho próprio, como a `change` ganhou (ADR 0014).

## Verificar na documentação antes de implementar

- Campos válidos de frontmatter de skill e de agent de plugin (incluindo restrição de ferramentas do revisor).
- Schema de hooks: código de saída 2, `stop_hook_active`, teto de bloqueios do Stop.
- Formato de casos do `claude plugin eval`.
- Nome do marketplace do superpowers a autorizar, e o comportamento quando ele foi instalado pelo Desktop.
- Disponibilidade de rulesets e de proteção de push em repositório privado de conta gratuita do GitHub. Feito: ADR 0008.

## Riscos e limitações conhecidas

- **Atualização para quem instala.** O bug de atualização de plugins do Claude Code (issue 14061) segue aberto. Um usuário pode ficar em versão antiga; o `status` compara a versão instalada com a publicada e orienta.
- **Aprovação registrada é detectiva, não preventiva.** O agente usa as credenciais do dono. Barreira real só com segunda pessoa (CODEOWNERS).
- **Versão do superpowers não é fixável pelo manifesto.** As tags dele não seguem o formato exigido; a checagem é feita pela skill.
- **Dependência opinativa.** Cada versão nova do superpowers pode mudar caminhos ou perguntas; os spikes da fase 0 viram testes de regressão.
- **`uv` como pré-requisito** de todo projeto gerado; o setup confere a presença. Na máquina do autor, um hook disparado pelo aplicativo Desktop encontrou o `uv` (ADR 0006); em outras máquinas isso depende de o perfil do shell expor o `uv` (ADR 0003).
- **Verificação de pacotes agnóstica de stack** significa vários gerenciadores. A v1 cobre um conjunto limitado e declarado.

## Proposta surgida na demonstração da fase 2 (adiada em 2026-12-08)

A lista de arquivos de regras que uma mudança altera, cada um com "hoje funciona assim, depois funcionará assim", passaria a fazer parte do que a pessoa aprova no gate 1. O guard diria, em cada aviso, se o arquivo estava previsto na aprovação, e o clique por arquivo poderia ser dispensado para os previstos. A favor: o porquê de cada alteração deixa de ser só texto do agente, e a fundação pede menos atenção. Contra: muda o formato do que é aprovado e o guard, e a pessoa deixa de ver cada alteração. A demonstração mediu o problema só na fundação, que acontece uma vez por projeto (ADR 0009).

Decisão do autor em 2026-12-08: o assunto sai do radar da v1. A lista "hoje/depois" pedida em texto na skill `change` falhou nas validações da 0.2.1 e da 0.2.6 e foi retirada na 0.2.7 (ADR 0011); ficou o aviso em uma frase, de quantos arquivos mudam e em qual tarefa. A proposta acima vai para o backlog, para ser avaliada de outro jeito quando o plugin estiver robusto.

## Backlog (fora da v1)

A lista de arquivos de regras com "hoje/depois" como parte da aprovação do gate 1 (ver a proposta adiada, acima), Windows nativo, trilha brownfield com aplicação em repo existente, padrões por tipo de projeto, auditoria convertida em CI, porte do plugin para outras ferramentas, adaptadores não validados, Gherkin executável, `mise`, doc-gardening, agent readiness, a revisão de quais guards deveriam viver no plugin e quais no projeto (levantada no plano da fase 4, quando o clique da atualização do kit foi para um hook do plugin: hoje todo guard vive no projeto, para valer em qualquer ferramenta e sem o plugin instalado; no plugin, o guard se atualiza junto com ele e não depende do kit que o projeto tem), e o achado 4 do guard de início de sessão (a busca na rede segue rodando se o aplicativo encerra o hook antes do fim; o processo termina sozinho no limite de rede do sistema e não grava nada na pasta; encerrá-lo junto pediria um vigia em outro processo; decisão A7 do plano da fase 4, ADR 0012).

## Verificação de ponta a ponta

1. `scripts/check` no repositório do plugin: validação de manifesto e testes do kit verdes.
2. Instalação do plugin em ambiente isolado, a partir do marketplace do próprio repositório.
3. `/nocode-sdd:setup` numa pasta vazia: árvore mínima criada, `scripts/check` verde, CI verde no primeiro PR.
4. Tentativas de ler `.env` e de editar `tests/acceptance/` bloqueadas na sessão.
5. Uma mudança de exemplo percorre triagem, gate 1, implementação pelo superpowers, verificação, gate 2 e arquivamento.

## Primeiro passo após a aprovação

Fase 0. Antes do primeiro push público, apresento a lista de menções pessoais nas pesquisas para você decidir o que sai, e confirmo com você a criação do repositório.
