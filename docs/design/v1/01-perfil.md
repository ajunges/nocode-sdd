# 01. Perfil do projeto

## Para que serve

O perfil diz quanto rigor um projeto exige. Ele substitui o tier único do plugin anterior. Em vez de escolher um rótulo (protótipo, mvp, produção), a pessoa responde a perguntas de negócio, e as respostas ligam os componentes de verificação que o projeto precisa.

O perfil é lido por três públicos: a pessoa, que o aprova; o agente, que carrega só as regras dos componentes ligados; e os scripts do kit, que decidem entre avisar e bloquear.

## Princípios

1. **As perguntas falam do que o projeto vai ser, não do que ele é hoje.** Quem pretende ter clientes responde "sim" mesmo sem nenhum cliente ainda. Motivo: as decisões caras de desfazer (como separar os dados de cada cliente) precisam ser tomadas antes de existir o que proteger.
2. **O estágio fala de hoje.** Ele define quando cada verificação passa de aviso a bloqueio.
3. **Gatilhos só somam.** Uma resposta pode ligar um componente; nenhuma resposta desliga outro.
4. **A baseline vale sempre**, inclusive em rascunho descartável.
5. **Toda exceção fica registrada, com validade.**

## Perguntas

São onze perguntas, cada uma sobre um assunto só, mais uma parte 3b. O texto de cada pergunta e os rótulos das opções vivem em `plugins/nocode-sdd/kit/checks/questions.toml`, que é o que o `setup` e a skill `profile` leem; esta seção não os repete, para não haver duas versões. O critério é que alguém que não programa responda sem pedir ajuda. A redação final é do autor do projeto e ainda é provisória no kit (**Pendente**); a folha de trabalho é [perguntas-do-perfil.md](perguntas-do-perfil.md).

| Pergunta | Assunto | Atributo | Valores |
|---|---|---|---|
| 1 | Quem vai usar | `audiencia` | `eu`, `equipe`, `externa` |
| 2 | Por uma tela ou sem tela | `interface` | `true`, `false` |
| 3 | Dados de pessoas | `dados_pessoais` | `true`, `false` |
| 3b | Dados sensíveis ou decisão automática; só se pergunta a quem respondeu "sim" à 3 | `alto_risco` | `true`, `false` |
| 4 | Várias empresas clientes na mesma instalação | `multi_cliente` | `true`, `false` |
| 5 | Dinheiro | `dinheiro` | `true`, `false` |
| 6 | Inteligência artificial generativa | `ia` | `nao`, `interna`, `exposta` |
| 7 | O que acontece com quatro horas fora do ar | `disponibilidade` | `nada`, `incomodo`, `critica` |
| 8 | Os dados de ontem dá para recriar | `dados_insubstituiveis` | `false`, `true` |
| 9 | Instalado ou distribuído para outras pessoas | `distribuido` | `true`, `false` |
| 10 | Por quanto tempo deve existir | `horizonte` | `semanas`, `meses`, `anos` |
| 11 | Contrato, cliente ou lei exige certificação ou auditoria | `regulado` | `true`, `false` |

Cada pergunta preenche um atributo, com duas ou três opções, e o valor de cada opção é o que fica gravado e não aparece para a pessoa. Duas formas divergem da redação inicial do design:

- **3b.** A parte sobre saúde, finanças, crianças e idosos, ou decisão automática, é uma pergunta própria (`alto_risco`), feita só a quem disse "sim" à 3. Quando a 3 não vale, o kit preenche `false`.
- **6.** As duas subperguntas ("lê texto de fora?" e "executa ações?") viraram uma pergunta com três opções: sem IA, IA que só trabalha com conteúdo nosso e não executa nada sozinha, e IA que lê texto de fora ou executa ações. Só a terceira liga F-llm.

A pesquisa de origem tinha oito perguntas. Duas eram duplas e foram separadas (fora do ar e perda de dados; tempo de vida e exigência legal), porque cada metade liga um componente diferente. A pergunta 2 é nova: sem os presets, o componente de interface ficou sem nada que o ligasse.

## Das respostas aos componentes

| Resposta | Atributo | Componente ligado |
|---|---|---|
| 1: clientes, parceiros ou público | `audiencia = "externa"` | F-auth |
| 2: por uma tela | `interface = true` | F-ux |
| 3: sim | `dados_pessoais = true` | F-priv |
| 3: sensível ou decisão automática | `alto_risco = true` | F-priv, com relatório de impacto |
| 4: sim | `multi_cliente = true` | F-tenant (e F-auth) |
| 5: sim | `dinheiro = true` | F-money (e F-auth, F-dados) |
| 6: IA que lê texto de fora ou executa ações | `ia = "exposta"` | F-llm |
| 7: perda de dinheiro ou de cliente | `disponibilidade = "critica"` | F-oper |
| 8: não dá para recriar | `dados_insubstituiveis = true` | F-dados |
| 9: sim | `distribuido = true` | F-dist |
| 10: meses ou anos | `horizonte = "meses"` ou `"anos"` | F-long |
| 1 externa **e** 7 crítica | (derivado) | F-perf |
| 11: sim | `regulado = true` | F-reg (e F-oper, F-dados) |

As linhas de interface, vida longa e desempenho, confirmadas pelo autor ao aprovar o plano da fase 3, são a resposta ao ponto em aberto sobre os componentes órfãos. O "destino" da pesquisa de origem deixa de ser um campo: ele fica implícito no princípio 1 e na pergunta 10.

## Componentes

| Código | Nome | O que cobre |
|---|---|---|
| F-base | Baseline | Segredos fora do código, CI mínimo, acesso a dados com o menor privilégio, instruções de como rodar e desligar, lógica validada com dados reais, o próprio perfil |
| F-priv | Dados pessoais | Minimização, base legal, canal para o titular, registros sem dado pessoal |
| F-auth | Usuários externos | Modelo de acesso, limite de tentativas de login |
| F-tenant | Vários clientes | Separação dos dados por cliente, com teste de vazamento |
| F-dados | Dados insubstituíveis | Cópia de segurança e restauração testada |
| F-oper | Ficar no ar | Erros rastreados, verificação após publicar, metas de disponibilidade, plano de incidente |
| F-money | Dinheiro | Pagamento por serviço terceirizado, registro que não pode ser alterado |
| F-llm | IA exposta | Teto de custo, limite de uso, entrada de fora tratada como não confiável |
| F-dist | Distribuído | Versão e histórico de mudanças, permissões mínimas |
| F-ux | Interface | Funciona em telas diferentes, acessibilidade |
| F-perf | Desempenho | Orçamento de tempo de resposta, limite de uso geral |
| F-reg | Regulado | Exigências do contrato ou da lei, com verificação externa |
| F-long | Vida longa | Testes nas fronteiras críticas, cobertura como alerta, documentação de operação |

Na v1, só regras da baseline e de integridade do kit são conferidas por script, pelo `verify`. Do catálogo do perfil são F-base-4 (o README diz como rodar e como desligar), F-base-5 (perfil válido) e K-09 (comandos configurados), mais F-base-1 em parte: os formatos conhecidos de segredo (anexo [02a](02a-regras-por-componente.md)). Os demais componentes entram como guias e como verificação pelo revisor; os sensores computacionais de cada um chegam em versões seguintes. O catálogo completo fica na seção 02.

## Estágios

São quatro estágios. O quarto existe para separar "aberto ao público" de "alguém depende disto": metas de disponibilidade e plano de incidente só bloqueiam quando há compromisso de continuidade.

| Estágio | Como reconhecer |
|---|---|
| Rascunho | Ninguém usa além de quem está construindo |
| Piloto | Poucas pessoas conhecidas usam, sabendo que é teste |
| Lançado | Aberto ao público a que se destina |
| Operado | Alguém depende disto no dia a dia e há compromisso de continuidade |

Regras:

- Cada sensor declara o estágio a partir do qual bloqueia. Antes disso, avisa.
- Exceção fixa: os sensores de F-priv bloqueiam a partir do primeiro dado pessoal real, em qualquer estágio. "Dado real" é um campo do perfil (`dados_reais`), que fala de hoje, como o estágio, e que a pessoa também muda pelo comando `profile`.
- Quem avança o estágio é a pessoa, pelo comando `profile`. O agente pode sugerir, nunca avançar sozinho.

## Formato do arquivo

O perfil fica em TOML. Motivo: aceita comentários, então cada linha diz de qual pergunta veio. O comando `scripts/checks/profile` só lê e imprime; quem grava o arquivo é o agente, com o conteúdo que `profile render` imprime (na criação, o gerador do `setup`, depois da confirmação da prévia), e o clique da pessoa na gravação é a aprovação. Exemplo:

```toml
# Perfil do projeto. Este arquivo muda pelo /nocode-sdd:profile; não edite à mão.
versao_do_perfil = 1  # sempre 1
estagio = "piloto"  # rascunho, piloto, lancado ou operado
entrega = "github"  # github ou local
dados_reais = false  # true ou false
decidido_em = 2026-12-02  # AAAA-MM-DD

[atributos]
audiencia = "externa"  # pergunta 1: eu, equipe ou externa
interface = true  # pergunta 2: true ou false
dados_pessoais = true  # pergunta 3: true ou false
alto_risco = false  # pergunta 3b: true ou false
multi_cliente = true  # pergunta 4: true ou false
dinheiro = false  # pergunta 5: true ou false
ia = "exposta"  # pergunta 6: nao, interna ou exposta
disponibilidade = "incomodo"  # pergunta 7: nada, incomodo ou critica
dados_insubstituiveis = true  # pergunta 8: false ou true
distribuido = false  # pergunta 9: true ou false
horizonte = "anos"  # pergunta 10: semanas, meses ou anos
regulado = false  # pergunta 11: true ou false

[[excecoes]]
regra = "F-dados-1"
motivo = "docs/adr/0007-restauracao-adiada.md"
vence_em = 2027-02-28

[[limitacoes]]
descricao = "O plano do GitHub não permite proteger a branch principal"
desde = 2026-12-02
```

O `profile render` imprime o arquivo sempre na mesma forma, com a pergunta de origem em cada linha de atributo, e as exceções e limitações são impressas junto. Comentário escrito à mão no arquivo não sobrevive a uma regravação. Os componentes ligados não ficam gravados no arquivo: são calculados a partir dos atributos, sempre do mesmo jeito. Motivo: gravar os dois abriria espaço para o arquivo dizer uma coisa nos atributos e outra nos componentes.

## Mudança de perfil

1. A pessoa invoca a skill `profile` (só ela a inicia) e diz o que quer mudar: uma resposta, o estágio, o dado real, ou adiar ou retirar o adiamento de uma regra.
2. A skill mostra a diferença: quais componentes ligam, o que cada um passa a exigir e o que passa a bloquear ou deixa de bloquear. Se o resultado já violaria um sensor que um script confere, a skill para sem gravar.
3. A pessoa aprova. O perfil é arquivo sensível: só muda com o clique dela na gravação.
4. A mudança vira um registro de decisão curto, em `docs/adr/`.
5. A entrega é um caminho próprio, sem gate 1, gate 2 nem verificador (nada a congelar): branch `profile/<data>-<nome>`, pull request com as verificações e merge. O guard diz "numa mudança de perfil" no aviso de gravação dessa branch.

O `verify` confere o perfil a todo `scripts/check` (F-base-5). O verificador de uma mudança comum trata como impedimento o perfil alterado dentro dela. Uma conferência no CI de que o perfil só muda em branch `profile/...` não existe, e não está marcada para nenhuma fase ([ADR 0014](../../adr/0014-perfil-e-estagio.md)).

Um componente não é desligado diretamente: ele decorre das respostas. Enquanto a resposta valer, o que se pode fazer é adiar uma regra específica, com justificativa e validade, pela tabela de exceções. Só se adia regra de componente fora da baseline: F-base e K não se adiam. Regra de componente ligado por lei (F-priv, F-reg) só pode ser adiada enquanto `dados_reais` é falso; depois, não: ao declarar dado real, a skill retira junto o adiamento desses componentes que já existia. O adiamento não tem prazo máximo, mas tem validade, e vencido torna o perfil inválido.

## Perfil desatualizado

Sinais de que as respostas não valem mais: uma coluna com cara de dado pessoal sem F-priv ligado, cadastro público sem F-auth, biblioteca de IA sem F-llm, biblioteca de pagamento sem F-money.

Na v1 esses sinais, e o de dado real guardado com `dados_reais = false`, são conferidos pelo revisor a cada mudança da trilha feature, não por script: detectá-los por programa depende da stack, e a v1 é agnóstica. O revisor avisa, em "Riscos"; a pessoa decide se atualiza o perfil.

## Pendências desta seção

1. Redação final das perguntas, pelo autor do projeto. O texto no kit é provisório e está marcado assim.
