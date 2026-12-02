# Tiers no sdd-workflow: trocar o pacote fechado por um perfil derivado de riscos

Sim, vale a pena sair do tier único travado, mas não para um menu livre de componentes: o desenho certo é um perfil que o agente deriva de 8 perguntas de negócio (atributos de risco), com baseline inegociável, componentes ligados por gatilhos e os 5 tiers rebaixados a presets de destino que você só aprova e ajusta.

## TL;DR

- O tier único mistura pelo menos seis eixos independentes (audiência, dados pessoais, multi-cliente, dinheiro, LLM, vida útil). Nos 8 cenários testados abaixo ele erra para menos em 4 e para mais em 3, e o próprio plugin já admite isso ao usar "perguntar", uma dimensão condicional a LLM e os "sinais de subdeclaração".
- O mercado maduro não usa nem níveis puros nem seleção livre: NIST SP 800-53B parte de uma baseline escolhida por impacto (high-water mark) e depois aplica tailoring e overlays documentados; SOC 2 torna Security obrigatório e o resto escopável; AWS Well-Architected aplica a lente base sem permitir remoção e soma lentes por workload; o checklist de launch do Google SRE é uma lista de perguntas do tipo "você guarda dados persistentes? então implemente backup".
- Recomendação: opção C (baseline + presets + componentes com gatilhos) alimentada pelo mecanismo da opção D (atributos que derivam componentes). O tier vira "destino" e preset, o "estágio" define quando cada controle passa a bloquear, e os 11 passos de promote-tier viram uma atualização de atributo com diff de componentes.

## 1. Veredito executivo

**Resposta direta.** Escolher componentes faz sentido, mas quem escolhe não deve ser você diante de uma lista técnica. O agente propõe o perfil a partir de respostas que você domina (quem usa, que dados, quanto custa ficar fora do ar, se há dinheiro ou IA), e você aprova, ajusta e registra exceções. Isso preserva a proteção que pacotes fechados dão contra "unknown unknowns" e elimina a cerimônia irrelevante que pacotes fechados geram.

**Conclusões.**

1. **A hipótese se confirma: o tier único é um eixo composto.** Os nomes misturam finalidade (protótipo descartável), audiência (uso interno, beta público) e maturidade (mvp, produção). A pesquisa de regras de 02/12 já tinha "movido para baixo" LGPD, RLS, segredos, defesa de LLM e rate limiting caso a caso. Isso é sintoma, não ajuste fino: cada controle movido era um controle que dependia de atributo, não de maturidade.
2. **"Rigor pelo destino" continua certo, mas só para portas de mão única.** Modelo de dados e tenancy, modelo de autenticação, tratamento de dado pessoal, harness de testes e CI, segredos e IaC precisam ser decididos no dia 1. SLO, painéis, CHANGELOG, DR trimestral e rate limiting geral são baratos de adicionar quando o estágio pedir. A tese deve ser reformulada como "rigor pelo risco declarado e pelo destino, aplicado no estágio em que cada controle deixa de ser reversível". Isso corrige parcialmente a pesquisa de 27/11, que chamou o tier por destino de "melhor ideia do plugin" sem separar o que é irreversível.
3. **Seleção livre seria um erro para um não programador.** A evidência de economia comportamental é consistente: defaults pesam muito (meta-análise de Jachimowicz, Duncan, Weber e Johnson, Behavioural Public Policy, 2019, com 58 estudos e 73.675 participantes: d = 0,68, IC 95% de 0,53 a 0,83) e a sobrecarga de escolha aparece justamente quando a tarefa é difícil, o conjunto é complexo e a preferência é incerta (Chernev e colegas, 2015). Um menu de 30 controles técnicos é exatamente essa condição.
4. **O modelo atual já é parcialmente por seleção, só que de forma implícita e tardia.** O valor "perguntar" adia a escolha para o início da auditoria (tarde demais para portas de mão única), e os sinais de subdeclaração coletam atributos de risco só para questionar o tier, não para derivar exigências. A mudança proposta reaproveita esses dois mecanismos em vez de inventar outro.
5. **A granularidade certa para decisão é a família de controles (12 componentes), não o controle individual.** Controles (C-xx) continuam existindo, mas você decide sobre "Dados pessoais e LGPD", não sobre "C-ui1 (logs sem PII)". É o mesmo desenho de SOC 2 (5 categorias), SAMM (15 práticas)\[1\]\[2\] e arc42 (3 a 5 objetivos de qualidade).\[3\]
6. **Cumulatividade estrita deve sair.** Ela gera exigências irrelevantes (responsividade em API sem interface, backup em app sem estado, audit log imutável em página pública sem login) e deixa lacunas (protótipo com dados reais de clientes não exige nada).
7. **A mudança é barata agora e cara depois.** O plugin ainda não rodou um projeto ponta a ponta. Trocar o modelo de exigência antes do primeiro uso real custa uma reescrita de arquivos; trocar depois custa migrar constitutions, auditorias e hábitos.

**Recomendação central.** Adotar a opção C com motor da D: perfil em YAML com atributos, componentes ativos (com origem: baseline, gatilho, preset ou manual) e fase de bloqueio por estágio; manter os nomes dos tiers apenas como presets de destino; trocar "promote-tier" por "atualizar perfil"; e validar em 3 projetos pequenos antes de consolidar.

## 2. Como o mercado resolve

| Referência | Tipo | Como decide o que se aplica | Críticas conhecidas | Lição transferível |
|---|---|---|---|---|
| CIS Controls v8.1 (IG1, IG2, IG3) | Níveis cumulativos | 153 safeguards em 18 controles; IG1 tem 56 ("higiene cibernética essencial"), IG2 soma 74 (130), IG3 soma 23 (153). O grupo é escolhido por sensibilidade de dados, recursos e exposição\[4\]\[5\] | IG vira rótulo de porte da empresa; fontes secundárias lembram que IG não é certificação nem limiar por número de funcionários\[6\] | Um piso pequeno e universal (IG1) funciona; o resto deveria seguir risco |
| OWASP ASVS 5.0.0 (30/05/2025) | Níveis cumulativos, redesenhados | 345 requisitos (70 em L1, 183 em L2 e 92 em L3, por contagens secundárias) em 17 capítulos; nível atribuído pelo peso entre redução de risco e esforço de implementação | Na 4.0.3, o L1 "mínimo" respondia por 46% dos requisitos e desencorajava adoção; no texto da 5.0.0 são 70 requisitos L1 de 345 (20%), restritos a defesas de primeira camada, e foram criadas "decisões de segurança documentadas" | Nível de entrada pesado mata adoção; exigir registro do porquê de cada decisão é mais útil que checkbox |
| NIST SP 800-53B / FedRAMP | Híbrido: baseline + tailoring + overlays | FIPS 199 classifica confidencialidade, integridade e disponibilidade; o maior valor (high-water mark) escolhe a baseline low, moderate ou high; depois vem tailoring documentado (seção 2.4) e overlays (apêndice C). A baseline de privacidade se aplica independentemente do nível de impacto\[7\]\[8\] | Tratar o ponto de partida como linha de chegada; tailoring sem registro\[9\] | Derivar a baseline do pior atributo; privacidade dispara por dado pessoal, não por nível; todo ajuste fica registrado |
| SOC 2 (TSC 2017, pontos de foco revisados em 2022) | Híbrido: obrigatório + escopável | Security (Common Criteria CC1 a CC9) obrigatório; Availability, Confidentiality, Processing Integrity e Privacy escolhidos conforme o que a empresa promete ao cliente\[10\]\[11\] | Escopo escolhido para "passar" em vez de refletir compromissos reais | Componentes opcionais devem ser ligados por compromisso externo (SLA, contrato), não por gosto |
| ISO/IEC 27001 (Statement of Applicability) | Seleção com justificativa | Todos os controles do Anexo A são considerados; cada inclusão ou exclusão é justificada | Documento vira formalidade | "Considerar tudo, justificar exclusões" é o modelo certo para opt-out via ADR |
| PCI DSS (tipos de SAQ) | Seleção por atributo | O jeito de tratar cartão (checkout hospedado, iframe, API própria) define o questionário aplicável | Escolher a arquitetura certa no dia 1 reduz escopo drasticamente; escolher errado é caro | Exemplo perfeito de porta de mão única: usar checkout hospedado é decisão de arquitetura, não controle posterior |
| NIST CSF 2.0 (26/02/2024) | Perfis + tiers descritivos | Current Profile versus Target Profile por resultado; Tiers (Partial a Adaptive) descrevem rigor de gestão e não são níveis de maturidade a escalar\[12\]\[13\]\[14\] | Organizações tratam Tier como nota para maximizar\[15\] | Análogo direto de "estágio atual versus destino"; subir de tier só quando reduz risco de forma custo-efetiva\[13\] |
| CMMI (staged versus continuous) | Níveis versus capacidade por área | V1.3 oferecia as duas representações; a V2.0 (2018) unificou o modelo; a V3.0 saiu em abril de 2023\[16\] | Staged força sequência fixa; continuous exige saber o que priorizar\[17\] | Literatura clássica: staged serve a quem não sabe por onde começar, continuous serve a quem sabe o que importa.\[18\] Daí presets para começar e componentes para ajustar |
| OWASP SAMM v2 | Capacidade por prática | 15 práticas em 5 funções, 3 níveis cada; alvo definido por prática conforme o risco\[1\]\[19\] | Pontuação vira fim em si | Perfil por área, com alvo diferente por área, é o padrão maduro |
| BSIMM16 (Black Duck, janeiro de 2026) | Descritivo | 128 atividades em 12 práticas e 4 domínios, observadas em 111 organizações, sem escada de níveis | Não prescreve | Útil como referência de "o que outros fazem", não como regra |
| ISO/IEC 25010:2023 e arc42 | Seleção por qualidade | arc42 pede só os 3 (no máximo 5) objetivos de qualidade mais importantes, com cenários | Listas longas de "-ilities" sem prioridade | Poucos objetivos explícitos guiam melhor que matriz completa\[3\] |
| Richards e Ford | Seleção mínima | Escolher o menor número possível de architecture characteristics; stakeholders escolhem as 3 principais | Antipadrão Vasa (querer tudo) | "Menos é mais" vale para preocupações opcionais, não para o piso\[20\]\[21\] |
| AWS Well-Architected | Base fixa + lentes | A lente do Framework é aplicada automaticamente e não pode ser removida; lentes como SaaS, Generative AI (17/04/2025) e Agentic AI são somadas por workload | Revisões viram questionário longo | Baseline não removível + lentes por tipo de workload é o desenho mais próximo do recomendado\[22\]\[23\]\[24\] |
| Google SRE: PRR e checklist de launch | Checklist adaptado por serviço | O checklist do PRR é específico do serviço; o de launch usa pares pergunta e ação ("guarda dados persistentes?" leva a "implemente backup"); cada pergunta precisa ser justificada, de preferência por um desastre de launch anterior (SRE Book, cap. 27) | Custo alto (onboarding de 2 a 3 SREs por 2 a 3 trimestres antes de frameworks)\[25\] | Exigência nasce de pergunta sobre atributo; classes de launch que seguem padrão comum (como lançar um produto em um novo país) ganham processo simplificado; a lista é curada com rigor (adicionar uma pergunta chegou a exigir aprovação de um vice-presidente) |
| OpsLevel e Cortex (scorecards) | Níveis por categoria + filtros | Bronze, Silver, Gold por categoria; um nível exige passar todos os checks dele e dos anteriores; checks filtrados por atributos (Tier 1, tipo, grupo)\[26\]\[27\]\[28\] | Falhas permanentes aceitas viram ruído\[29\] | Filtros por atributo e exceções explícitas, em vez de aceitar falhas eternas; começar com cerca de 5 regras consensuais\[29\] |
| Factory Agent Readiness | Pilares x níveis | 5 níveis; 8 pilares no anúncio e 9 na documentação atual (inconsistência da própria fonte) | Ferramenta comercial, sem validação independente | Pontuação por pilar, não nota única\[30\]\[31\]\[32\] |
| LGPD e Resolução CD/ANPD nº 2/2022 | Gatilho por atributo | Obrigação nasce do tratamento de dado pessoal; agente de pequeno porte tem regime simplificado, que não vale para tratamento de alto risco (critério geral como larga escala, mais critério específico como dados sensíveis, de crianças ou idosos, ou decisão automatizada) | Simplificação mal lida como isenção | Exigência disparada por dado e por risco, com proporcionalidade por porte; nunca por maturidade do produto\[33\]\[34\]\[35\] |
| GitHub Spec Kit | Núcleo + presets + extensões | Presets mudam como o processo funciona (há um preset lean embutido); extensões somam capacidades; ordem de resolução: override local, presets, extensões, núcleo\[36\]\[37\]\[38\] | Catálogo comunitário grande (186 extensões e 42 presets no site) sem revisão de segurança\[39\]\[40\] | Separar "intensidade do processo" (preset) de "capacidades adicionais" (extensão) |
| BMAD v6 | Trilhas por escala | Quick Flow, BMad Method e Enterprise; Enterprise é acionado por sinais como multi-tenant, compliance, segurança e auditoria\[41\] | Heurística por número de histórias falha (relato de praticante)\[42\] | Roteamento por atributo de risco funciona melhor que por tamanho |

Nota de fonte: OpenSpec (perfis core e expanded), Kiro, superpowers, Compound Engineering e Agent OS não foram reverificados nesta rodada; ficam as conclusões da pesquisa de 27/11 (convergência para cerimônia proporcional). Nenhum dos frameworks de agentes verificados deixa o usuário montar o processo controle a controle; todos oferecem trilha ou preset mais extensões.

**Síntese do mercado.** Três padrões se repetem. Primeiro, existe sempre um piso não removível (Security no SOC 2, lente do Framework na AWS, IG1 no CIS). Segundo, o que está acima do piso é ligado por atributo ou compromisso (FIPS 199, SAQ do PCI, categorias do SOC 2, filtros por tier nos scorecards, overlays). Terceiro, todo desvio fica registrado (tailoring documentado, Statement of Applicability, documented security decisions no ASVS 5.0). Níveis cumulativos puros sobrevivem onde o domínio é homogêneo (CIS para higiene de TI), e mesmo ali o nível de entrada foi encolhido quando pesou demais (ASVS 5.0).

## 3. Avaliação do modelo atual

### 3.1 O eixo único é coerente?

Não. Os cinco nomes respondem a perguntas diferentes: "protótipo descartável" responde quanto tempo vive; "uso interno" e "beta público" respondem quem usa; "mvp" e "produção real" respondem quão maduro está. Um projeto real tem um valor em cada eixo, e o tier obriga a escolher um só. O resultado é a lista de controles "movidos para baixo" da pesquisa de 02/12, que é o modelo pedindo outro eixo.

### 3.2 Cenários de teste

| Cenário | Tier provável | O que o tier exige | O que o risco real exige | Veredito |
|---|---|---|---|---|
| 1. Ferramenta interna crítica que processa dados pessoais de clientes e roda 24/7 | uso_interno | D-ui1 (logs básicos estruturados) e D-ui2 (README operacional mínimo); nada de backup, LGPD ou rastreio de erros | C-mvp4 (LGPD operacional), C-mvp2 (backup e recuperação testados), C-mvp1 (erros rastreados), C-ui1 (logs sem PII) | Erra para menos |
| 2. Calculadora pública sem login e sem dados | mvp ou beta_publico | No beta: D-bp3 (audit logs imutáveis), D-mvp2 (backup automático com restore testado), LGPD obrigatória, D-bp2 (SemVer e CHANGELOG) | Baseline, rate limiting básico, UX e acessibilidade | Erra para mais |
| 3. Protótipo descartável alimentado com planilha real de clientes | prototipo_descartavel | Nenhuma disciplina; segurança "não roda" | LGPD desde o primeiro dado, C-b1 (segredos e scan), C-ui3 (privacidade básica), descarte dos dados ao fim | Erra para menos (o mais grave) |
| 4. Plugin do Claude Code distribuído em marketplace | beta_publico | Backup, LGPD, responsividade, audit log (parcialmente substituídos pelo validador de plugin) | SemVer e CHANGELOG, permissões mínimas, proveniência do pacote, validador | Erra para os dois lados |
| 5. Extensão HubSpot com acesso ao CRM inteiro, poucos clientes | mvp | Segurança elevada (acerto), C-mvp4 (LGPD operacional) | Escopos mínimos de OAuth, isolamento por portal (multi-cliente), LGPD como operador | Acerta segurança, erra tenancy |
| 6. SaaS B2B Next.js e Supabase, multi-cliente, com cobrança, destino produção | producao_real | Tudo desde o dia 1, incluindo D-pr2 (DR testado trimestralmente) e D-pr3 (compliance: LGPD, PCI, SOC 2, HIPAA) | Tenancy, auth, LGPD e checkout hospedado no dia 1; SLO e DR quando houver clientes | Acerta o conjunto, erra o momento e inclui compliance sem obrigação |
| 7. API interna sem interface | mvp | Responsividade e UX/Layout obrigatórios | Contratos de API, testes de fronteira, autenticação entre serviços | Erra para mais |
| 8. Assistente com LLM para a equipe que lê e-mails de terceiros | uso_interno | Defesa contra prompt injection não roda | C-mvp5 (abuso, custo e LLM): conteúdo externo é entrada não confiável (injeção indireta) | Erra para menos |

Placar: acerta bem 1 cenário (6, e mesmo assim no momento errado), acerta parcialmente 1 (5), erra para menos em 3 (1, 3, 8), erra para mais em 2 (2, 7) e erra para os dois lados em 1 (4). Os erros para menos são todos sobre dados pessoais, exposição ou LLM, ou seja, atributos.

### 3.3 A tese "rigor pelo destino desde o dia 1"

A tese acerta no diagnóstico (protótipos viram produção e retrofit de certas decisões é caro) e erra na aplicação uniforme. A distinção de Bezos na carta aos acionistas de 2015 é a ferramenta certa: decisões Tipo 1 (portas de mão única, irreversíveis) pedem deliberação; decisões Tipo 2 (reversíveis) pedem velocidade, e aplicar o processo pesado a decisões Tipo 2 gera lentidão e aversão a experimentar.\[43\]\[44\]\[45\] O checklist de launch do Google aponta na mesma direção: a pergunta é sobre o atributo ("guarda dados persistentes?"), e a ação vem quando o atributo existe.\[46\]

Classificação proposta (julgamento, não evidência medida):

| Decisão ou controle | Porta | Por quê |
|---|---|---|
| Modelo de dados e tenancy (RLS por cliente) | Mão única | Migrar dados de single para multi-tenant reescreve esquema, políticas e testes |
| Modelo de autenticação e autorização | Mão única | Troca de provedor ou de modelo de papéis afeta todas as rotas |
| Tratamento de dado pessoal (minimização, base legal, onde fica) | Mão única | Dado coletado errado não "descoleta"; incidente não se desfaz |
| Escopo de pagamento (checkout hospedado versus API própria) | Mão única | Define o escopo PCI |
| Segredos fora do código, harness de testes, CI mínimo | Mão única na prática | Barato no dia 1, caro e arriscado depois (segredo já vazou no histórico) |
| Backup | Intermediária | Ligar é barato; o dado perdido antes de ligar não volta |
| SLO, painéis, métricas p50 e p95 | Mão dupla | Adicionáveis a qualquer momento |
| SemVer e CHANGELOG | Mão dupla (exceto se distribuído) | Barato; obrigatório só com consumidores externos |
| Rate limiting geral, DR trimestral, plano de incidente | Mão dupla | Entram quando há exposição ou clientes |

### 3.4 Cumulatividade, "perguntar" e promote-tier

- **Cumulatividade estrita** gera exigências irrelevantes (cenários 2 e 7) e não protege onde precisa (cenário 3). Scorecards maduros mantêm níveis cumulativos, mas aplicam cada check só a quem tem o atributo (filtros por tier ou tipo no OpsLevel e no Cortex).\[26\]\[27\]\[28\]
- **O valor "perguntar"** é uma seleção disfarçada e no momento errado: a decisão acontece no início da auditoria, depois do código escrito.
- **Os sinais de subdeclaração** (receita, dado pessoal, 24/7, usuário externo) são exatamente os atributos certos, usados para a coisa errada (questionar o tier em vez de derivar controles).
- **Os 11 passos de promote-tier** são desproporcionais para a maioria das mudanças reais, que costumam ser "ganhei um usuário externo" ou "passei a guardar e-mail". Isso é mudar um atributo e ligar um componente, não mudar de categoria de produto.

## 4. As opções

| Opção | Prós | Contras | Risco para o autor |
|---|---|---|---|
| A. Tiers fixos corrigidos | Simples; uma pergunta; já documentado | Continua errando os cenários 1, 3, 4 e 8; correções viram exceções sem fim | Controles relevantes ausentes em projetos "pequenos" com dados reais |
| B. À la carte puro | Máxima aderência; zero cerimônia irrelevante | Exige saber o que não se sabe; sobrecarga de escolha em lista técnica; nada impede desligar segurança | Alto: os itens que você não conhece são justamente os que ficariam de fora |
| C. Baseline + presets + componentes com gatilhos | Piso garantido; ajuste por projeto; presets protegem o início | Mais artefatos que A; regras de gatilho precisam ser mantidas | Médio a baixo, se gatilhos forem automáticos |
| D. Perfil de risco por atributos, tier desaparece | Coerente com NIST, LGPD e checklist do Google; deriva controles do que é verdade sobre o projeto | Sem presets, perde o atalho mental e a noção de destino | Médio: respostas erradas na entrevista propagam |

**Recomendação: C com motor da D.** Os atributos (D) decidem o que é obrigatório; os presets (C) dão o ponto de partida e carregam o destino; a escolha manual existe só acima do piso e é registrada. Rejeito B por ser o pior cenário para quem não domina engenharia e rejeito A porque os erros são estruturais.

## 5. Desenho recomendado

### 5.1 Nomenclatura

- **Perfil**: o arquivo que descreve o projeto (atributos, destino, estágio, componentes ativos, exceções).
- **Atributo**: fato de negócio respondido na entrevista (audiência, dados pessoais etc.).
- **Componente** (família de controles, código F-xxx): unidade de decisão, por exemplo F-priv.
- **Controle** (C-xxx): unidade de verificação dentro de um componente, mantendo os códigos já recomendados e prefixando a família quando migrar.
- **Gatilho**: regra "atributo leva a componente obrigatório".
- **Preset**: atalho nomeado com os 5 nomes dos tiers atuais, que pré-liga componentes opcionais e define o destino.
- **Baseline**: componente F-base, sempre ativo.
- **Lente**: reservado para "Padrões por tipo (P)" (Next.js e Supabase, plugin, HubSpot), no sentido das lentes AWS.
- Coerência: R (regras de trabalho) governa o agente; P (padrões por tipo) é a lente; F e C governam o produto.

### 5.2 Baseline inegociável (F-base)

Vale para todo projeto, inclusive protótipo descartável, porque o custo no dia 1 é mínimo e o retrofit é caro ou impossível:

- C-b1 (segredos e scan): segredos fora do código, scan de segredos em hook e CI.
- C-b2 (CI mínimo): lint, build e testes no PR (mantém a conclusão de 27/11 de CI em todos os tiers).
- C-b3 (RLS e acesso a dados): sempre que houver banco acessível pela aplicação.
- C-ui2 (README operacional): como rodar, onde está, como desligar.
- Lógica de negócio validada contra dados reais (dimensão hoje obrigatória em todos os tiers).
- O próprio perfil e o registro de exceções (ADR).

### 5.3 Catálogo de componentes

| Componente | Cobre (origem atual) | Ligado por | Verificação | Porta | Custo agora versus depois |
|---|---|---|---|---|---|
| F-priv Dados pessoais e LGPD | C-ui3 (privacidade básica), C-mvp4 (LGPD operacional), C-ui1 (logs sem PII), parte de D-pr3 (compliance); dimensão Conformidade legal | Gatilho: trata dado pessoal de terceiros | Check em CI (heurística de colunas como email, cpf, telefone sem classificação), revisor, prompt | Mão única | Baixo agora (minimizar, mapear, política); alto depois (limpar dados, incidente) |
| F-auth Usuários externos | Modelo de auth, rate limit de login (parte de D-bp5, rate limiting); dimensões Segurança e Isolamento | Gatilho: usuário externo ao seu círculo | Check (rotas sem auth), revisor | Mão única | Médio agora; alto depois |
| F-tenant Multi-cliente | RLS por tenant, testes de isolamento; dimensão Isolamento de dados | Gatilho: mais de um cliente na mesma instalação | Check em CI (teste de vazamento entre tenants) | Mão única | Médio agora; muito alto depois |
| F-dados Dados que não podem ser perdidos | C-mvp2 (backup e recuperação testados), D-mvp3 (documentação de recovery e rollback), C-pr2 (DR trimestral); dimensão Integridade | Gatilho: estado persistente não recriável | Check agendado (restore de teste), revisor | Intermediária | Baixo agora em banco gerenciado; perda irrecuperável depois |
| F-oper Ficar no ar e saber quando quebra | C-mvp1 (erros rastreados), C-bp3 (métricas e baseline), C-bp4 (CI ampliado e smoke), C-pr1 (SLO), C-pr4 (plano de incidente); dimensão Observabilidade | Gatilho: indisponibilidade custa dinheiro ou cliente | Check (smoke pós-deploy), prompt | Mão dupla | Baixo a médio em qualquer momento |
| F-money Dinheiro e cobrança | C-bp2 (audit log imutável), escopo PCI, idempotência | Gatilho: movimenta ou calcula dinheiro | Revisor, check (sem dados de cartão no banco) | Mão única no escopo PCI | Baixo agora com checkout hospedado; alto depois |
| F-llm IA exposta | C-mvp5 (abuso, custo e LLM), D-pr5 (defesa contra prompt injection); dimensão Prompt injection | Gatilho: LLM recebe conteúdo não confiável ou pode agir | Check (teto de custo, rate limit), revisor, prompt | Intermediária | Médio agora; incidente de custo ou vazamento depois |
| F-dist Distribuído a terceiros | C-bp1 (release versionado), D-bp2 (SemVer e CHANGELOG), permissões mínimas, validador de plugin | Gatilho: instalado por terceiros (marketplace, extensão) | Check (validador, versão, escopos) | Mão única nos escopos | Baixo agora; quebra de usuários depois |
| F-ux Interface para humanos | Dimensões Responsividade, UX/Layout, Acessibilidade | Gatilho: existe UI; acessibilidade reforçada com público amplo | Check (lint de acessibilidade), revisor visual | Mão dupla | Baixo a médio |
| F-perf Carga e desempenho | D-bp4 (baseline de performance), rate limiting geral; dimensão Performance | Preset ou manual; gatilho se público aberto | Check (orçamento de performance) | Mão dupla | Médio em qualquer momento |
| F-reg Compliance setorial | C-pr3 (compliance setorial), C-pr5 (release gates e auditoria) | Gatilho: contrato ou lei setorial exige | Revisor externo, checks específicos | Mão única parcial | Alto em qualquer momento; mais alto se tardio |
| F-long Vida longa e manutenção | C-mvp3 (CI bloqueante com fronteiras), D-bp1 (testes de integração em fronteiras críticas no CI), cobertura mínima; dimensões Código, Manutenibilidade, Documentação operacional | Destino com vida útil acima de alguns meses ou receita | Check em CI | Intermediária | Baixo se crescer junto; alto se adicionado ao final |

Dependências: F-tenant exige F-auth; F-money exige F-auth e F-dados; F-llm com ações exige F-auth; F-reg exige F-oper e F-dados. Custos são estimativas qualitativas de julgamento; para custo recorrente, cada componente deve registrar no perfil a ferramenta escolhida e o plano (gratuito ou pago), e a verificação do preço vigente fica com você.

**Como mostrar custo a um decisor de custos.** Cada componente ganha quatro campos no catálogo: horas de sessão do agente para adotar agora, horas estimadas de retrofit, custo recorrente mensal (ferramenta e cloud) e carga de manutenção mensal. A tela de aprovação do perfil mostra o total por estágio, para você decidir com a mesma lógica de custo de oportunidade que usa em cloud.

### 5.4 Gatilhos automáticos

| Atributo | Componente obrigatório | Fundamento |
|---|---|---|
| Trata dado pessoal de terceiros | F-priv | LGPD: obrigação nasce do tratamento; NIST 800-53B aplica a baseline de privacidade independentemente do nível de impacto\[8\]\[47\] |
| Dado sensível, de crianças, adolescentes ou idosos, larga escala ou decisão automatizada | F-priv com relatório de impacto | Critérios de alto risco da Resolução CD/ANPD nº 2/2022\[34\]\[35\] |
| Usuário externo | F-auth | Exposição; ASVS L1 como defesas de primeira camada\[48\] |
| Mais de um cliente na mesma instalação | F-tenant | Lente SaaS da AWS centrada em isolamento multi-tenant; BMAD roteia multi-tenant para a trilha Enterprise\[22\]\[41\] |
| Dinheiro | F-money | Escopo PCI depende do modo de tratar cartão (SAQ) |
| LLM com entrada não confiável ou ações | F-llm | Lente Generative AI da AWS; julgamento sobre injeção indireta\[49\] |
| Estado persistente não recriável | F-dados | Checklist de launch do Google ("dados persistentes" leva a backup)\[46\] |
| Indisponibilidade custa dinheiro ou cliente | F-oper | Categoria Availability do SOC 2 ligada a compromissos de SLA\[50\]\[51\] |
| Distribuído a terceiros | F-dist | Julgamento; consumidores externos dependem de versão e escopo |
| Contrato ou lei setorial | F-reg | SOC 2, PCI, setoriais |

Regra de composição: gatilhos só somam, nunca removem (princípio do high-water mark do FIPS 199).

### 5.5 Presets, destino e estágio

- **Presets** com os nomes atuais: descartavel, interno, mvp, beta, producao. Cada preset pré-liga componentes opcionais típicos (por exemplo, producao liga F-oper, F-perf e F-long) e define o destino. Preset nunca desliga gatilho nem baseline.
- **Destino** (tier_alvo) preserva a tese: diz quais portas de mão única devem ser decididas já. Se o destino é producao e há clientes múltiplos, F-tenant entra no dia 1 mesmo no estágio de rascunho.
- **Estágio** (rascunho, piloto, lancado, operado) define quando cada controle passa de aviso a bloqueio. Exemplo: C-pr1 (SLO) avisa em piloto e bloqueia em operado. Exceção importante: controles de F-priv bloqueiam a partir do primeiro dado pessoal real, em qualquer estágio.
- **TinySpec** deixa de ser exceção à tese: vira o preset descartavel com baseline e gatilhos, resolvendo a dúvida aberta no backlog.

### 5.6 Regras de opt-out

- **Nunca desligável**: F-base; componentes ligados por gatilho legal (F-priv, F-reg quando houver contrato ou lei).
- **Adiável com ADR com validade** (máximo de 90 dias, sugestão de julgamento): controles individuais de componentes por gatilho não legal (F-auth, F-tenant, F-money, F-llm, F-dados, F-oper, F-dist) enquanto o estágio for rascunho ou piloto. Exceção vencida vira achado crítico, preservando a regra atual.
- **Desligável com ADR simples**: componentes vindos de preset ou escolha manual (F-ux, F-perf, F-long).
- O registro segue o espírito do Statement of Applicability da ISO 27001 e das decisões de segurança documentadas do ASVS 5.0: tudo considerado, toda exclusão justificada.

### 5.7 Questionário de entrada

1. **Quem vai usar isto?** (a) só eu; (b) eu e minha equipe; (c) clientes, parceiros ou público.
2. **Vai guardar ou processar dados de pessoas, como nome, e-mail, telefone, CPF ou registros do CRM de clientes?** Se sim: inclui saúde, dados financeiros, crianças ou idosos, ou decisão automática sobre pessoas?
3. **Mais de uma empresa cliente vai usar a mesma instalação, cada uma vendo só os seus dados?**
4. **Envolve dinheiro: cobrança, pagamento, preço, comissão ou crédito?**
5. **Tem IA generativa no caminho?** Ela lê texto que vem de fora (usuários, e-mails, páginas, CRM)? Ela pode executar ações (enviar, gravar, apagar)?
6. **Continuidade:** se ficar fora do ar 4 horas num dia útil, o que acontece (nada, incômodo, perda de dinheiro ou cliente)? Se você perder os dados de ontem, consegue recriar?
7. **Vai ser instalado ou distribuído para terceiros (marketplace, plugin, extensão HubSpot)?**
8. **Horizonte e obrigações:** por quanto tempo isto deve viver (semanas, meses, anos com receita)? Algum contrato, cliente ou lei exige certificação ou auditoria (SOC 2, PCI, setor regulado)?

| Resposta | Atributo | Efeito no perfil |
|---|---|---|
| Q1 = c | audiencia: externa | F-auth; F-ux se houver UI; F-perf sugerido |
| Q2 = sim | dados_pessoais: sim | F-priv obrigatório |
| Q2 sensível ou automática | alto_risco_lgpd: sim | F-priv com relatório de impacto |
| Q3 = sim | multi_cliente: sim | F-tenant obrigatório (e F-auth) |
| Q4 = sim | dinheiro: sim | F-money obrigatório |
| Q5 lê conteúdo externo ou age | llm: exposto | F-llm obrigatório |
| Q6 perda de dinheiro ou cliente | disponibilidade: critica | F-oper obrigatório |
| Q6 dados não recriáveis | estado_persistente: sim | F-dados obrigatório |
| Q7 = sim | distribuido: sim | F-dist obrigatório |
| Q8 anos com receita | destino: producao | preset producao (F-oper, F-perf, F-long) |
| Q8 exige certificação | regulado: sim | F-reg obrigatório |

O agente propõe o perfil, mostra o custo por componente e por estágio, e você aprova. Isso usa o canal de "endosso" que a meta-análise de defaults identificou: o default funciona em parte porque é lido como recomendação.\[52\]\[53\]

### 5.8 Formato legível por máquina

```yaml
# docs/profile.yaml (ou frontmatter de docs/constitution.md)
perfil_versao: 1
tipo_projeto: web_saas        # lente P aplicada
preset: mvp
tier_alvo: producao           # destino
estagio: piloto               # rascunho | piloto | lancado | operado
decidido_em: 2026-12-02
confianca: media
atributos:
  audiencia: externa
  dados_pessoais: sim
  alto_risco_lgpd: nao
  multi_cliente: sim
  dinheiro: nao
  llm: exposto
  disponibilidade: incomodo
  estado_persistente: sim
  distribuido: nao
  regulado: nao
componentes:
  F-base:   {ativo: true, origem: baseline}
  F-priv:   {ativo: true, origem: gatilho, bloqueia_em: primeiro_dado_real}
  F-auth:   {ativo: true, origem: gatilho, bloqueia_em: piloto}
  F-tenant: {ativo: true, origem: gatilho, bloqueia_em: rascunho}
  F-llm:    {ativo: true, origem: gatilho, bloqueia_em: piloto}
  F-dados:  {ativo: true, origem: gatilho, bloqueia_em: lancado}
  F-ux:     {ativo: true, origem: preset}
  F-oper:   {ativo: false, origem: preset, motivo: "liga em lancado"}
excecoes:
  - controle: C-mvp2
    adr: docs/adr/0007-backup-adiado.md
    vence_em: 2027-02-28
revisar_quando: [novo_usuario_externo, nova_tabela_com_pii, novo_sdk_llm, novo_sdk_pagamento]
```

Hooks e CI leem `componentes` e `estagio` para ligar checks e decidir entre aviso e bloqueio; o agente carrega só as regras dos componentes ativos, o que reduz contexto. É o mesmo mecanismo dos filtros por atributo nos scorecards do OpsLevel e do Cortex.\[26\]\[28\]

### 5.9 Evolução e detecção de desatualização

**Mudança de atributo (substitui os 11 passos):**

1. Atualizar a resposta.
2. Gerar o diff de componentes.
3. Criar um plano só para os controles novos e reauditar só as dimensões correspondentes.
4. Registrar um ADR curto.

A mudança de destino (preset) segue o mesmo fluxo, e justificativa extra só é exigida quando um componente for desligado.

**Detectores de desatualização** (checks em CI ou hook, julgamento de desenho):

- migration com colunas típicas de PII sem F-priv ativo;
- signup público configurado sem F-auth;
- import de SDK de LLM sem F-llm;
- SDK de pagamento sem F-money;
- manifesto de publicação (marketplace, app HubSpot) sem F-dist;
- coluna tenant_id ou organização sem F-tenant.

Qualquer sinal abre o aviso "perfil desatualizado" e bloqueia a partir de piloto.

### 5.10 A matriz de auditoria 14 x 5

A matriz deixa de cruzar dimensão com tier e passa a cruzar dimensão com componente: cada uma das 14 dimensões pertence a um componente (tabela 5.3), roda se o componente estiver ativo e tem severidade dada pelo estágio. O valor "perguntar" desaparece, porque a pergunta foi feita na entrevista. As substituições por tipo de projeto (validador de plugin, segurança máxima em HubSpot) viram regras da lente P.

## 6. Plano de migração e validação

**Migração (sem quebrar o que existe):**

1. Escrever a tabela de mapeamento de cada D-xx, C-xx e dimensão para um componente F-xxx (a tabela 5.3 é o rascunho).
2. Transformar os 5 tiers em presets e documentar o que cada um pré-liga.
3. Compatibilidade: constitution que só tem `tier` é lida como preset e dispara as 8 perguntas uma única vez para gerar o perfil.
4. Criar o skill de entrevista e o schema do profile.yaml; os checks passam a ler componentes e estágio.
5. Trocar promote-tier por "atualizar perfil" e manter promote-tier como alias por uma versão.
6. Adicionar os detectores de desatualização.
7. Remover "perguntar" da matriz e publicar a matriz por componente.

**Validação em 3 projetos pequenos (2 a 3 semanas, em modo sombra):** para cada projeto, gerar o perfil novo e calcular também o que o tier antigo exigiria; registrar as diferenças e quem acertou.

- Projeto 1: ferramenta interna que lê dados reais de clientes (testa F-priv no estágio rascunho).
- Projeto 2: extensão HubSpot ou plugin distribuído (testa F-dist, F-tenant e a lente P).
- Projeto 3: pequeno SaaS Next.js e Supabase com login (testa F-auth, F-dados e a passagem de piloto para lancado).

**Métricas:**

- tempo de setup, da entrevista ao primeiro CI verde (alvo de julgamento: menos de 30 minutos);
- controles ignorados, ou seja, achados repetidos sem ação;
- exceções abertas e vencidas;
- controles desligados por irrelevância, que medem cerimônia;
- retrabalho por controle adicionado tarde, em horas, especialmente em portas de mão única;
- detecções de perfil desatualizado.

Se as exceções por irrelevância caírem e nenhum gatilho legal for perdido em relação ao tier antigo, consolide.

## 7. Melhor contra-argumento e riscos

**O melhor argumento a favor de manter o tier:** uma pergunta é mais fácil que oito, e o tier funciona como compromisso declarado ("quem não concorda está no plugin errado"). A literatura de CMMI dá base a isso, porque a representação staged foi pensada para quem não sabe por onde começar.\[18\] A resposta é que o desenho recomendado mantém essa virtude nos presets e só tira do tier a responsabilidade de decidir sozinho o que depende de fatos (dados, exposição, dinheiro, IA). Além disso, as 8 perguntas são de negócio, terreno em que você é mais confiável que em escolhas de engenharia.

**Riscos:**

- **Resposta errada na entrevista**, que propaga para o perfil. Mitigação: detectores de desatualização e `confianca` no perfil.
- **Proliferação de componentes e gatilhos.** Mitigação: limite de cerca de 12 componentes; cada novo gatilho precisa ser justificado por um incidente ou exigência real, como na curadoria do checklist de launch do Google, em que adicionar uma pergunta chegou a exigir aprovação de um vice-presidente.
- **Uso do opt-out para fugir de trabalho.** Mitigação: gatilhos legais não desligáveis e ADR com validade.
- **Complexidade de implementação para um autor solo.** Mitigação: começar com o YAML e 3 ou 4 checks, sem automação completa.
- **Viés de confirmação desta pesquisa.** Os cenários foram construídos por mim, e o teste real é a validação em modo sombra.

## 8. Premissas, fatos verificados e inferências

**Premissas:** o modelo de tiers transcrito no pedido é fiel ao repositório; os projetos típicos continuam sendo web SaaS, plugins do Claude Code e extensões HubSpot; você opera sozinho.

**Fatos verificados nesta rodada (fonte, data):**

- CIS Controls v8.1 (junho de 2024): 18 controles, 153 safeguards; IG1 com 56, IG2 com 130 no total, IG3 com 153; grupos cumulativos (fontes secundárias consistentes entre si).\[4\]\[5\]\[54\]
- OWASP ASVS 5.0.0, lançado em 30/05/2025: 345 requisitos (70 em L1, segundo o próprio texto da 5.0.0), 17 capítulos; L1 redefinido como primeira camada de defesa; a 4.x descrevia L1, L2 e L3 como Minimum, Standard e Advanced (repositório oficial e prefácio).
- NIST SP 800-53B: FIPS 199 mais high-water mark escolhe a baseline; tailoring na seção 2.4; overlays no apêndice C; baseline de privacidade aplicada independentemente do nível de impacto (texto da publicação); contagens de 149, 287 e 370 controles e 96 de privacidade (fonte secundária).\[7\]\[8\]\[55\]
- NIST CSF 2.0: Tiers não são níveis de maturidade; Current Profile e Target Profile (fontes secundárias citando a NIST).\[12\]\[13\]
- SOC 2: Security obrigatório, outras quatro categorias opcionais; TSC 2017 com pontos de foco revisados em 2022 (Cloud Security Alliance, 05/10/2023, e outras).\[2\]\[56\]
- CMMI: staged versus continuous na V1.3; V2.0 em março de 2018; V3.0 em abril de 2023 (fontes secundárias).\[16\]\[57\]
- OWASP SAMM v2: 15 práticas, 5 funções, 3 níveis, alvo por prática (owaspsamm.org).\[1\]\[58\]\[59\]
- arc42: 3 objetivos de qualidade, no máximo 5 (docs.arc42.org). Richards e Ford: escolher o menor número de características e as 3 principais (resumos secundários do livro).\[3\]\[60\]\[61\]
- AWS Well-Architected: lentes por workload, lente Generative AI lançada em 17/04/2025; lente do Framework não removível (documentação AWS e fonte secundária).\[23\]\[24\]
- Google SRE Book (2017), capítulos 27 e 32: PRR com checklist específico do serviço; checklist de launch com pares pergunta e ação; cada pergunta justificada, idealmente, por um desastre de launch anterior; adicionar perguntas chegou a exigir aprovação de um vice-presidente; o Google chega a fazer até 70 launches por semana.
- OpsLevel (página de checks e filtros modificada em 11/12/2025) e Cortex: níveis Bronze, Silver e Gold cumulativos, filtros por tier, tipo ou grupo, exceções por entidade.\[27\]\[28\]\[29\]\[62\]
- Factory Agent Readiness: 5 níveis; 8 pilares no anúncio e 9 na documentação (inconsistência da fonte).\[31\]\[63\]
- Resolução CD/ANPD nº 2, de 27/01/2022: regime simplificado para pequeno porte, excluído no tratamento de alto risco e acima do limite de receita da LC 123/2006.\[64\]
- Spec Kit: presets (lean embutido) e extensões, com ordem de resolução documentada; BMAD v6: três trilhas.\[38\]\[65\]
- Jachimowicz, Duncan, Weber e Johnson (Behavioural Public Policy, 2019): d = 0,68 (IC 95% de 0,53 a 0,83), 58 estudos e 73.675 participantes, alta heterogeneidade, canais de endosso e dotação. Scheibehenne e colegas (2010): efeito médio de sobrecarga de escolha não significativo; Chernev, Böckenholt e Goodman (2015): sobrecarga depende de dificuldade, complexidade e incerteza de preferência.
- Bezos, carta aos acionistas da Amazon de 2015: decisões Tipo 1 e Tipo 2.\[66\]
- Spotify (agosto de 2020): golden path como caminho opinativo e suportado, não mandato (fontes secundárias).\[67\]\[68\]

**Inferências e julgamentos meus:** a classificação de portas de mão única; os 12 componentes e seus gatilhos (exceto onde há norma citada); custos qualitativos; o placar dos cenários; prazos de validade de ADR; metas de métricas.

**Não verificado nesta rodada:** detalhes atuais de OpenSpec, Kiro, superpowers, Compound Engineering e Agent OS (vale a pesquisa de 27/11); SLSA em fonte primária; texto atual do Anexo A da ISO 27001:2022 e dos SAQs do PCI DSS v4.0.1; preços vigentes de Sentry, Supabase e Vercel; evidência quantitativa sobre custo de retrofit versus antecipação em projetos solo, que até onde encontrei não existe em forma robusta.

## Fontes

1. [Measuring How Grown-Up Your Process Is: CMMI, IDEAL, and SAMM - Scott's Lab](https://scottslab.io/posts/software-maturity-models-cmmi-samm)
2. [The 5 SOC 2 Trust Services Criteria Explained](https://cloudsecurityalliance.org/blog/2023/10/05/the-5-soc-2-trust-services-criteria-explained)
3. [1 - Introduction and Goals](https://docs.arc42.org/section-1/)
4. [CIS Controls v8.1: Complete Guide \[2026\]](https://www.saltycloud.com/blog/cis-controls-v8-1/)
5. [CIS Controls v8: IG1, IG2, IG3 & Safeguards](https://ammune.ai/blog/cis-controls-v8-implementation-groups-safeguards-checklist-guide)
6. [CIS Controls v8.1: controls, IGs, Benchmarks](https://4crypto.eu/en/cis-controls/)
7. [NIST SP 800-53B Control Baselines Guide](https://www.smartsuite.com/frameworks/nist-800-53-rev-5-control-baselines)
8. [Draft NIST Special Publication 800-53B Control Baselines for Information](https://www.passfisma.com/wp-content/uploads/2020/10/NIST.SP_.800-53B-draft.pdf)
9. [NIST SP 800-53B Baselines and Tailoring Guide](https://nhimg.org/nist-sp-800-53b-baselines-and-tailoring-guide)
10. [SOC 2 Trust Services Criteria: The Complete 2026 Reference (Security, Availability, Confidentiality, Processing Integrity, Privacy)](https://www.strac.io/blog/soc-2-trust-services-criteria)
11. [SOC 2 Trust Services Criteria Explained](https://www.uprootsecurity.com/blog/trust-service-criteria)
12. [Breaking Down NIST CSF 2.0 Structure: Core, Tiers, Profiles, and Real-World Application](https://blog.gradum.io/blog/breaking-down-nist-csf-20-structure-core-tiers-profiles-and-real-world-application)
13. [NIST CSF 2.0 Tiers and Maturity Levels Explained · PlayCISO](https://playciso.com/blog/nist-csf-2-0-maturity-tiers-explained)
14. [NIST CSF Maturity Levels: The 4 Tiers Explained](https://www.ztekcyber.com/resources/nist-csf-maturity-tiers-explained)
15. [NIST CSF 2.0 Profiles and Tiers: Current and Target](https://nhimg.org/nist-csf-profiles-and-tiers-guide)
16. [CMMI Maturity Model and the 5 Capability Maturity Levels](https://assessmentcloud.com/blog/cmmi-maturity-model)
17. [What Is CMMI in Software Development? - TMS](https://tms-outsource.com/blog/posts/what-is-cmmi-in-software-development/)
18. [Towards a new approach of continuous process improvement based on CMMI and PMBOK](https://arxiv.org/pdf/2109.07251)
19. [What is OWASP SAMM?](https://fluidattacks.com/cybersecurity-essentials/what-is-owasp-samm)
20. [Architectural characteristics](https://brainfck.org/t/architectural-characteristics/)
21. [Fundamentals of Software Architecture: A Modern Engineering Approach 2 - DOKUMEN.PUB](https://dokumen.pub/fundamentals-of-software-architecture-a-modern-engineering-approach-2.html)
22. [AWS Well-Architected Documentation](https://docs.aws.amazon.com/wellarchitected/)
23. [How to Use the AWS Well-Architected Tool (All 8 Steps)](https://towardsthecloud.com/blog/aws-well-architected-tool)
24. [Introducing the Well-Architected Generative AI Lens](https://aws.amazon.com/about-aws/whats-new/2025/04/well-architected-generative-ai-lens)
25. [Google SRE - Production Readiness Review: Engagement Insight](https://sre.google/sre-book/evolving-sre-engagement-model/)
26. [Scorecard rule filters](https://docs.cortex.io/standardize/scorecards/scorecard-filters)
27. [Maturity Report](https://docs.opslevel.com/docs/maturity-report)
28. [Checks and Filters](https://docs.opslevel.com/docs/checks-and-filters)
29. <https://docs.cortex.io/standardize/scorecards>
30. [Introducing Agent Readiness](https://factory.ai/news/agent-readiness)
31. [Agent Readiness](https://docs.factory.ai/agent-readiness/overview)
32. [Agent Readiness - Preparing a Repository for AI Agents](https://infragap.com/agent-readiness/)
33. [Resolução CD/ANPD nº 2 DE 27/01/2022](https://www.normasbrasil.com.br/norma/resolucao-2-2022_426801.html)
34. [Res. CD/ANPD nº 2/2022 — Agentes de Pequeno Porte — texto da norma](https://higa.me/notas/normas/resolucao-anpd-2)
35. [https://mbarros.adv.br/ Agentes de Tratamento de Dados de Pequeno Porte](https://mbarros.adv.br/wp-content/uploads/2022/07/Agentes-de-Tratamento-de-Pequeno-Porte-Resolucao-022022.pdf)
36. [GitHub Spec Kit (Sep 2026): A Practitioner's Guide to Spec Kit 1.0](https://felipefontoura.com/articles/github-spec-kit/)
37. [spec-kit/docs/guides/customization.md at main · github/spec-kit · GitHub](https://github.com/github/spec-kit/blob/main/docs/guides/customization.md)
38. [Spec Kit, Part 3: Presets — Customizing the Process Without Touching the Tooling](https://www.manorrock.com/blog/2026/06/30/spec_kit_presets.html)
39. [spec-kit/presets at main · github/spec-kit · GitHub](https://github.com/github/spec-kit/tree/main/presets)
40. [GitHub Spec Kit](https://github.github.com/spec-kit/)
41. [BMM Module (BMad Method)](https://deepwiki.com/bmadcode/BMAD-METHOD/4-development-workflow)
42. [From Token Hell to 90% Savings: How BMAD v6 Revolutionized AI-Assisted Development](https://medium.com/@hieutrantrung.it/from-token-hell-to-90-savings-how-bmad-v6-revolutionized-ai-assisted-development-09c175013085)
43. [10 Passages from Jeff Bezos's Shareholder Letters](https://founderstribune.org/p/10-passages-from-jeff-bezos-s-shareholder-letters)
44. [Two-Way Door Decisions: Bezos's Type 1 vs Type 2 Framework](https://www.ruzora.com/blog/two-way-door-decisions)
45. [Reversible vs Irreversible Decisions: Type 1 and Type 2](https://bizgrowthaxel.com/blog/growth-reversible-vs-irreversible-decisions/)
46. [Google SRE - Deployment Strategies for Product Launches](https://sre.google/sre-book/reliable-product-launches/)
47. [NIST SP 800-53 Rev. 5 Baseline Selection Guide](https://www.sorena.io/artifacts/global/nist-sp-800-53-rev-5/baseline-selection)
48. [Preface - OWASP Application Security Verification Standard (ASVS)](https://asvs.dev/v5.0.0/Preface/)
49. [AWS Architecture Blog](https://aws.amazon.com/blogs/architecture/announcing-the-updated-aws-well-architected-generative-ai-lens)
50. [SOC 2 Trust Services Criteria: A Complete Guide](https://bastion.tech/learn/soc2/trust-services-criteria)
51. [SOC 2 Trust Services Criteria Explained: What You'll Be Evaluated Against](https://www.glocertinternational.com/resources/articles/soc-2-trust-services-criteria-explained/)
52. [Default effect — Grokipedia](https://grokipedia.com/page/Default_effect)
53. [When and why defaults influence decisions: a meta-analysis of default effects](https://www.cambridge.org/core/journals/behavioural-public-policy/article/when-and-why-defaults-influence-decisions-a-metaanalysis-of-default-effects/67AF6972CFB52698A60B6BD94B70C2C0)
54. [CIS Controls v8: Everything You Need to Know - Cynomi](https://cynomi.com/blog/cis-controls-v8-everything-you-need-to-know/)
55. [NIST SP 800-53 Rev. 5 guide: baselines, controls, ATO](https://support.icompaas.com/compliance/nist-sp-800-53-rev-5)
56. [What are the SOC 2 Trust Services Criteria? A practical guide](https://www.scrut.io/hub/soc-2/soc-2-trust-service-criteria)
57. [Capability Maturity Model Integration](https://en.wikipedia.org/wiki/Capability_Maturity_Model_Integration)
58. [SAMM V2 community release](https://owaspsamm.org/blog/version2-community-release/)
59. [Secure SDLC with OWASP SAMM: a practical start — SecHB](https://www.sechb.com/secure-sdlc-with-owasp-samm.html)
60. [Notes on Fundamentals of Software Architecture by Mark Richards & Neal Ford](https://bagerbach.com/books/fundamentals-of-software-architecture/)
61. [Fundamentals of Software Architecture: An Engineering Approach \[1 ed.\] 1492043451, 9781492043454 - DOKUMEN.PUB](https://dokumen.pub/fundamentals-of-software-architecture-an-engineering-approach-1nbsped-1492043451-9781492043454.html)
62. [Bird's eye report - Cortex documentation](https://docs.cortex.io/improve/reports/birds-eye)
63. [Agent Readiness](https://factory.com/product/agent-readiness)
64. [DOU 28/01/2022 - Pg. 6 - Seção 1](https://www.jusbrasil.com.br/diarios/documentos/1362670682/resolucao-n-2-28-01-2022-ato-publicado-no-dou)
65. [What Is the BMAD Method? A Complete Guide to AI-Driven ...](https://www.nitorinfotech.com/blog/what-is-the-bmad-method-a-complete-guide-to-ai-driven-software-development-in-2026/)
66. [Bezos One-Way vs Two-Way Doors: Type 1 and Type 2 Decisions](https://rcmlabs.io/blog/one-way-door-two-way-door-type-1-type-2-decisions/)
67. [Golden paths for ML — paved-road templates that survive contact with users](https://asleekgeek.com/articles/golden-paths-for-ml)
68. [Platform Engineering Golden Paths: Internal Developer Portals in 2026](https://www.ainformat.com/detail/2698)
