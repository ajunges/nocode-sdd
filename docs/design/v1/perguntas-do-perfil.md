# Perguntas do perfil: folha de redação

Arquivo de trabalho da fase 3. O plano de trabalho reserva ao autor a redação das onze perguntas ("Onde você escreve"). Aqui estão o contexto, o que é fixo e um **texto provisório** para cada pergunta. O autor escreve a redação final no campo "Sua redação" de cada bloco; o que ficar em branco segue com o provisório, marcado como tal no kit.

Depois que a redação entrar no kit (`plugins/nocode-sdd/kit/checks/questions.toml`), esta folha é removida. A seção 01 já aponta para aquele arquivo, que é a fonte única.

## Quem lê e quando

- **Quem responde:** uma pessoa que não programa, no `/nocode-sdd:setup` (todas as perguntas, uma vez) e no `/nocode-sdd:profile` (só a que ela quer mudar).
- **Quem pergunta:** o agente, que lê o texto do kit e o repete sem reescrever, uma pergunta por vez, com as opções.
- **Critério da seção 01:** alguém que não programa responde sem pedir ajuda.
- **Princípio 1 da seção 01:** as perguntas falam do que o projeto vai ser, não do que ele é hoje. Quem pretende ter clientes responde "sim" mesmo sem nenhum cliente ainda.

## O que é fixo e o que é seu

| Fixo (design) | Seu |
|---|---|
| O assunto de cada pergunta e a ordem | O texto da pergunta |
| O atributo que ela preenche e os valores possíveis | O rótulo de cada opção |
| Quantas opções existem e o que cada uma liga | Um exemplo ou uma frase de ajuda, se quiser |

O valor depois da seta, em cada opção, é o que fica gravado no perfil (`true` é sim, `false` é não); ele não aparece para a pessoa.

Formato: cada pergunta tem um texto e de duas a três opções. A pessoa escolhe uma opção; não há resposta livre. Uma opção não pode juntar dois casos que ligam coisas diferentes.

Duas escolhas de forma que o plano propõe (decisão D4) e que você pode trocar:

- a pergunta 3 tem uma segunda parte (3b), feita só a quem respondeu "sim";
- a pergunta 6, que no design tem duas subperguntas, vira uma pergunta com três opções, porque as duas subperguntas preenchem o mesmo atributo.

## As perguntas

### 1. Quem usa

- **Decide:** `audiencia`. A opção "de fora" liga **F-auth** (usuários externos) e, junto com a pergunta 7 em "perda", **F-perf** (desempenho).
- **Provisório:** Quem vai usar isto quando estiver pronto?
  - Só eu → `eu`
  - Eu e pessoas próximas: equipe, família ou amigos → `equipe`
  - Clientes, parceiros ou o público → `externa`
- **Sua redação:**

### 2. Tela

- **Decide:** `interface`. "Sim" liga **F-ux** (interface).
- **Provisório:** As pessoas vão usar por uma tela, como um site, um aplicativo ou um painel?
  - Sim, por uma tela → `true`
  - Não, roda sem tela (automação, integração, robô) → `false`
- **Sua redação:**

### 3. Dados de pessoas

- **Decide:** `dados_pessoais`. "Sim" liga **F-priv** (dados pessoais).
- **Provisório:** Vai guardar ou usar dados de pessoas, como nome, e-mail, telefone, CPF ou registros de clientes?
  - Sim → `true`
  - Não → `false`
- **Sua redação:**

### 3b. Dados sensíveis ou decisão automática (só para quem respondeu "sim" na 3)

- **Decide:** `alto_risco`. "Sim" acrescenta a F-priv a exigência do relatório de impacto.
- **Provisório:** Esses dados incluem saúde, finanças, crianças ou idosos, ou o sistema decide algo sobre uma pessoa de forma automática?
  - Sim → `true`
  - Não → `false`
- **Sua redação:**

### 4. Vários clientes

- **Decide:** `multi_cliente`. "Sim" liga **F-tenant** (vários clientes) e **F-auth**.
- **Provisório:** Mais de uma empresa cliente vai usar a mesma instalação, cada uma vendo só os próprios dados?
  - Sim → `true`
  - Não → `false`
- **Sua redação:**

### 5. Dinheiro

- **Decide:** `dinheiro`. "Sim" liga **F-money** (dinheiro), **F-auth** e **F-dados**.
- **Provisório:** Envolve dinheiro: cobrança, pagamento, preço, comissão ou crédito?
  - Sim → `true`
  - Não → `false`
- **Sua redação:**

### 6. Inteligência artificial

- **Decide:** `ia`. A terceira opção liga **F-llm** (IA exposta).
- **Provisório:** Tem inteligência artificial generativa no caminho, como um assistente que escreve, responde ou decide?
  - Não → `nao`
  - Sim, mas ela só trabalha com conteúdo nosso e não executa nada sozinha → `interna`
  - Sim, e ela lê texto que vem de fora (usuários, e-mails, páginas, registros) ou pode executar ações (enviar, gravar, apagar) → `exposta`
- **Sua redação:**

### 7. Ficar fora do ar

- **Decide:** `disponibilidade`. "Perda" liga **F-oper** (ficar no ar) e, junto com a pergunta 1 em "de fora", **F-perf**.
- **Provisório:** Se isto ficar fora do ar por quatro horas num dia útil, o que acontece?
  - Nada → `nada`
  - Incômodo → `incomodo`
  - Perda de dinheiro ou de cliente → `critica`
- **Sua redação:**

### 8. Perda de dados

- **Decide:** `dados_insubstituiveis`. "Não dá para recriar" liga **F-dados** (dados insubstituíveis).
- **Provisório:** Se os dados de ontem forem perdidos, dá para recriar?
  - Sim, dá para recriar → `false`
  - Não dá para recriar → `true`
- **Sua redação:**

### 9. Distribuição

- **Decide:** `distribuido`. "Sim" liga **F-dist** (distribuído).
- **Provisório:** Vai ser instalado ou distribuído para outras pessoas, por loja de aplicativos, plugin ou extensão?
  - Sim → `true`
  - Não → `false`
- **Sua redação:**

### 10. Tempo de vida

- **Decide:** `horizonte`. "Meses" ou "anos" liga **F-long** (vida longa).
- **Provisório:** Por quanto tempo isto deve existir?
  - Semanas → `semanas`
  - Meses → `meses`
  - Anos → `anos`
- **Sua redação:**

### 11. Exigência de contrato ou de lei

- **Decide:** `regulado`. "Sim" liga **F-reg** (regulado), **F-oper** e **F-dados**.
- **Provisório:** Algum contrato, cliente ou lei exige certificação ou auditoria?
  - Sim → `true`
  - Não → `false`
- **Sua redação:**

## O que não é uma das onze perguntas

- **O estágio** (rascunho, piloto, lançado, operado) fala de hoje. Todo projeto nasce em rascunho; a pessoa avança pelo `/nocode-sdd:profile`.
- **"Já existe dado real no projeto?"** também fala de hoje. É a proposta A3 do plano da fase 3, e só existe se você a aprovar.

As frases dessas duas conversas também são texto seu, e seguem provisórias na skill `profile` até você redigir.
