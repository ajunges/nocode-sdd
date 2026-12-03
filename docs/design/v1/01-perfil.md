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

São onze perguntas, cada uma sobre um assunto só. A redação abaixo é inicial e será reescrita pelo autor do projeto (**Pendente**). O critério é que alguém que não programa responda sem pedir ajuda.

1. **Quem vai usar isto?** Só eu; eu e pessoas da minha equipe; clientes, parceiros ou o público.
2. **As pessoas vão usar por uma tela (site, aplicativo, painel), ou é algo que roda sem tela (automação, integração, robô)?**
3. **Vai guardar ou processar dados de pessoas, como nome, e-mail, telefone, CPF ou registros de clientes?** Se sim: inclui saúde, finanças, crianças ou idosos, ou decide algo sobre uma pessoa de forma automática?
4. **Mais de uma empresa cliente vai usar a mesma instalação, cada uma vendo só os próprios dados?**
5. **Envolve dinheiro: cobrança, pagamento, preço, comissão ou crédito?**
6. **Tem inteligência artificial generativa no caminho?** Se sim: ela lê texto que vem de fora (usuários, e-mails, páginas, registros)? Ela pode executar ações, como enviar, gravar ou apagar?
7. **Se isto ficar fora do ar por quatro horas num dia útil, o que acontece?** Nada; incômodo; perda de dinheiro ou de cliente.
8. **Se os dados de ontem forem perdidos, dá para recriar?**
9. **Vai ser instalado ou distribuído para outras pessoas (loja de aplicativos, plugin, extensão)?**
10. **Por quanto tempo isto deve existir?** Semanas; meses; anos.
11. **Algum contrato, cliente ou lei exige certificação ou auditoria?**

A pesquisa de origem tinha oito perguntas. Duas eram duplas e foram separadas (fora do ar e perda de dados; tempo de vida e exigência legal), porque cada metade liga um componente diferente. A pergunta 2 é nova: sem os presets, o componente de interface ficou sem nada que o ligasse.

## Das respostas aos componentes

| Resposta | Atributo | Componente ligado |
|---|---|---|
| 1: clientes, parceiros ou público | `audiencia = externa` | F-auth |
| 2: por uma tela | `interface = sim` | F-ux |
| 3: sim | `dados_pessoais = sim` | F-priv |
| 3: sensível ou decisão automática | `alto_risco = sim` | F-priv, com relatório de impacto |
| 4: sim | `multi_cliente = sim` | F-tenant (e F-auth) |
| 5: sim | `dinheiro = sim` | F-money (e F-auth, F-dados) |
| 6: lê texto de fora ou executa ações | `ia = exposta` | F-llm |
| 7: perda de dinheiro ou de cliente | `disponibilidade = critica` | F-oper |
| 8: não dá para recriar | `dados_insubstituiveis = sim` | F-dados |
| 9: sim | `distribuido = sim` | F-dist |
| 10: meses ou anos | `horizonte = meses` ou `anos` | F-long |
| 1 externa **e** 7 crítica | (derivado) | F-perf |
| 11: sim | `regulado = sim` | F-reg (e F-oper, F-dados) |

**Proposta.** As três últimas linhas de interface, vida longa e desempenho são a resposta ao ponto em aberto sobre os componentes órfãos. O "destino" da pesquisa de origem deixa de ser um campo: ele fica implícito no princípio 1 e na pergunta 10.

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

Na v1, só F-base tem sensores computacionais prontos. Os demais componentes entram como guias e como verificação pelo revisor; os sensores computacionais de cada um chegam em versões seguintes. O catálogo completo fica na seção 02.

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
- Exceção fixa: os sensores de F-priv bloqueiam a partir do primeiro dado pessoal real, em qualquer estágio.
- Quem avança o estágio é a pessoa, pelo comando `profile`. O agente pode sugerir, nunca avançar sozinho.

## Formato do arquivo

O perfil fica em TOML. Motivo: aceita comentários, então cada linha diz de qual pergunta veio. Os scripts do kit só leem o arquivo; quem escreve é o agente, com aprovação registrada. Exemplo:

```toml
# docs/profile.toml
versao_do_perfil = 1
estagio = "piloto"            # rascunho | piloto | lancado | operado
entrega = "github"            # github | local
decidido_em = 2026-12-02

[atributos]
audiencia = "externa"         # pergunta 1
interface = true              # pergunta 2
dados_pessoais = true         # pergunta 3
alto_risco = false
multi_cliente = true          # pergunta 4
dinheiro = false              # pergunta 5
ia = "exposta"                # pergunta 6
disponibilidade = "incomodo"  # pergunta 7
dados_insubstituiveis = true  # pergunta 8
distribuido = false           # pergunta 9
horizonte = "anos"            # pergunta 10
regulado = false              # pergunta 11

[[excecoes]]                  # adiamento de uma regra, sempre com validade
regra = "F-dados-1"
motivo = "docs/adr/0007-restauracao-adiada.md"
vence_em = 2027-02-28

[[limitacoes]]                # o que o ambiente não permite; não vence
descricao = "O plano do GitHub não permite proteger a branch principal"
desde = 2026-12-02
```

Os componentes ligados não ficam gravados no arquivo: são calculados a partir dos atributos, sempre do mesmo jeito. Motivo: gravar os dois abriria espaço para o arquivo dizer uma coisa nos atributos e outra nos componentes.

## Mudança de perfil

1. A pessoa muda uma resposta pelo comando `profile`.
2. O plugin mostra a diferença: quais componentes ligam e o que cada um passa a exigir.
3. A pessoa aprova. O perfil é arquivo sensível: só muda com aprovação registrada.
4. A mudança vira um registro de decisão curto.

Um componente não é desligado diretamente: ele decorre das respostas. Enquanto a resposta valer, o que se pode fazer é adiar uma regra específica, com justificativa e validade, pela tabela de exceções. Regra de componente ligado por lei (F-priv, F-reg) só pode ser adiada antes de existir dado real; depois, não.

## Perfil desatualizado

Sinais de que as respostas não valem mais: uma coluna com cara de dado pessoal sem F-priv ligado, cadastro público sem F-auth, biblioteca de IA sem F-llm, biblioteca de pagamento sem F-money.

Na v1 esses sinais são conferidos pelo revisor a cada mudança, não por script: detectá-los por programa depende da stack, e a v1 é agnóstica. O revisor avisa; a pessoa decide se atualiza o perfil.

## Pendências desta seção

1. Redação final das perguntas, pelo autor do projeto.
2. Confirmação da tabela de gatilhos, em especial as três linhas marcadas como proposta.
