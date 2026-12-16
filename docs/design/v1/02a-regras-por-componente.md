# 02a. Regras por componente (anexo da seção 02)

Anexo aprovado pelo autor ao aprovar o plano da fase 3 ([ADR 0014](../../adr/0014-perfil-e-estagio.md)). Cada linha traz a regra, o que ela exige, o estágio a partir do qual passa a bloquear e o porquê desse estágio.

**O que o kit lê.** A fonte que os scripts, o verificador e o `profile rules` leem é `plugins/nocode-sdd/kit/checks/rules.toml`, não este anexo. Um teste confere que os dois têm as mesmas regras, com o mesmo nome e estágio. O texto da coluna "O que exige" ele não confere: é mantido igual à mão, e o do `rules.toml` é o que chega à pessoa. Mudar um estágio é mudar uma palavra nos dois.

## Como ler

- **Identificador:** `F-<componente>-n (nome)`, como na seção 02.
- **Bloqueia a partir de:** antes desse estágio a regra avisa; a partir dele, impede a entrega. A ordem é rascunho, piloto, lançado, operado.
- **Sensor:** uma regra só é tratada como conferida por script quando o script existe. Ao fim da fase 3 eram duas: F-base-5 e K-09. Ao fim da fase 4 são quatro: F-base-1 em parte (os formatos conhecidos de segredo), F-base-4, F-base-5 e K-09. Todas as outras, inclusive F-base-2, que ganha script na fase 5, são conferidas pelo verificador (sensor inferencial) até lá; ele classifica o achado como aviso ou impedimento conforme a coluna do estágio.
- **Origem:** os itens da coluna "O que cobre" da seção 01 e a tabela 5.3 da pesquisa `perfil-derivado-de-riscos-2026-12.md`. A pesquisa dá, num exemplo, um estágio por componente: F-auth em piloto, F-tenant em rascunho, F-llm em piloto, F-dados em lançado, e as metas de disponibilidade em operado. A primeira regra de F-auth, de F-tenant e de F-llm e as duas últimas de F-oper seguem esse exemplo. F-dados diverge dele: a cópia de segurança bloqueia já no piloto e só a restauração testada fica em lançado. Os demais estágios foram propostos nesta seção e aprovados com ela.
- **Dois itens de F-base na seção 01 sem regra própria aqui:** "lógica validada com dados reais" é a regra de trabalho R-01, e "o próprio perfil" é F-base-5.

## Critério usado para escolher o estágio

1. **Decisão cara de desfazer bloqueia desde o rascunho.** Separar os dados por cliente ou tirar o cartão de dentro do sistema depois de pronto custa refazer o produto.
2. **O que protege as primeiras pessoas reais bloqueia no piloto.** No piloto já há gente usando e dado que não é de teste.
3. **O que protege o público bloqueia no lançado.**
4. **O que é compromisso de continuidade bloqueia no operado.**

A melhor alternativa a este critério é um estágio único por componente (como no exemplo da pesquisa). Custo dela: o componente inteiro bloqueia cedo demais (plano de incidente exigido de um piloto) ou tarde demais (separação por cliente só exigida no lançamento). Custo do critério proposto: uma tabela maior para manter.

## F-base (Baseline)

Vale sempre. Já está na seção 02; repetida aqui só com o estágio.

| Regra | O que exige | Bloqueia a partir de | Sensor |
|---|---|---|---|
| F-base-1 (segredos fora do código) | Segredos em variáveis de ambiente ou cofre | rascunho | Inferencial; computacional desde a fase 4 para os padrões conhecidos: a varredura própria do kit no commit, no `scripts/check` e no CI, e o gitleaks no commit (quando instalado) e no CI |
| F-base-2 (CI em todo pull request) | Verificações rodam a cada pull request e são exigidas para o merge | rascunho | Inferencial; a exigência para o merge vira computacional na fase 5 |
| F-base-3 (acesso a dados negado por padrão) | Havendo banco acessível pela aplicação, o acesso é negado por padrão e liberado por regra explícita | rascunho | Inferencial |
| F-base-4 (como rodar e como desligar) | O README diz como rodar, onde está publicado e como desligar | rascunho | Computacional (as três seções do README existem e não estão vazias); se elas dizem a verdade é inferencial |
| F-base-5 (perfil válido) | O perfil existe, é válido e não tem exceção vencida | rascunho | Computacional |

## F-priv (Dados pessoais)

Exceção fixa da seção 01: bloqueia a partir do primeiro dado pessoal real, em qualquer estágio. Na tabela isso aparece como "dado real".

| Regra | O que exige | Bloqueia a partir de | Porquê do estágio |
|---|---|---|---|
| F-priv-1 (só o necessário) | Cada dado pessoal guardado tem uma finalidade escrita; o que não tem finalidade não é guardado | dado real | Obrigação legal nasce quando o dado real entra |
| F-priv-2 (base legal) | A base legal de cada uso de dado pessoal está registrada | dado real | Idem |
| F-priv-3 (canal para o titular) | Existe um caminho para a pessoa pedir acesso, correção ou exclusão dos próprios dados | dado real | Idem |
| F-priv-4 (registros sem dado pessoal) | Registros de execução e mensagens de erro não trazem dado pessoal | dado real | Idem |
| F-priv-5 (relatório de impacto) | Só quando os dados são sensíveis ou o sistema decide algo sobre uma pessoa de forma automática: relatório de impacto escrito antes de tratar o dado | dado real | Exigência para tratamento de alto risco |

## F-auth (Usuários externos)

| Regra | O que exige | Bloqueia a partir de | Porquê do estágio |
|---|---|---|---|
| F-auth-1 (modelo de acesso) | Está escrito quem pode ver e fazer o quê, e tudo o que não é público exige identificação | piloto | No piloto já entram pessoas de fora; antes disso só o construtor usa |
| F-auth-2 (limite de tentativas de login) | O login limita tentativas repetidas | lançado | Ataque por repetição vem com a exposição ao público; num piloto com pessoas conhecidas, avisa |

## F-tenant (Vários clientes)

| Regra | O que exige | Bloqueia a partir de | Porquê do estágio |
|---|---|---|---|
| F-tenant-1 (dados separados por cliente) | Todo dado de cliente diz a que cliente pertence, e todo acesso filtra por ele | rascunho | Decisão cara de desfazer: incluir depois obriga a rever todo o modelo de dados |
| F-tenant-2 (teste de vazamento) | Um teste automatizado tenta ler dado de um cliente como se fosse outro, e falha | piloto | Com o primeiro cliente real, a separação precisa de prova, não de intenção |

## F-dados (Dados insubstituíveis)

| Regra | O que exige | Bloqueia a partir de | Porquê do estágio |
|---|---|---|---|
| F-dados-1 (cópia de segurança) | Cópia automática dos dados, guardada fora de onde eles vivem | piloto | No piloto já existe dado que não dá para recriar |
| F-dados-2 (restauração testada) | A restauração foi feita de verdade ao menos uma vez, e o passo a passo está em `docs/runbooks/restore.md` | lançado | Cópia nunca restaurada não é garantia; o custo do ensaio se justifica antes de abrir ao público |

## F-oper (Ficar no ar)

| Regra | O que exige | Bloqueia a partir de | Porquê do estágio |
|---|---|---|---|
| F-oper-1 (erros rastreados) | Erros em uso real chegam a alguém, com o contexto para investigar | lançado | Com público, erro que ninguém vê vira perda de cliente |
| F-oper-2 (verificação após publicar) | Depois de cada publicação, uma verificação automática confirma que o essencial funciona | lançado | Idem |
| F-oper-3 (metas de disponibilidade) | Há metas escritas de quanto tempo o serviço pode ficar fora do ar, e elas são medidas | operado | A seção 01 reserva isso para quando há compromisso de continuidade |
| F-oper-4 (plano de incidente) | `docs/runbooks/incident.md` diz quem age, como e em que ordem quando o serviço cai | operado | Idem |

## F-money (Dinheiro)

| Regra | O que exige | Bloqueia a partir de | Porquê do estágio |
|---|---|---|---|
| F-money-1 (pagamento por serviço terceirizado) | Dado de cartão nunca passa pelo sistema nem é guardado nele; a cobrança é feita por um serviço de pagamento | rascunho | Decisão cara de desfazer: guardar cartão muda as obrigações do projeto inteiro |
| F-money-2 (registro que não pode ser alterado) | Toda operação com dinheiro deixa um registro que não se edita nem se apaga | piloto | No piloto já há dinheiro de verdade |

## F-llm (IA exposta)

| Regra | O que exige | Bloqueia a partir de | Porquê do estágio |
|---|---|---|---|
| F-llm-1 (teto de custo) | O gasto com o serviço de IA tem um teto configurado, que interrompe o uso ao ser atingido | piloto | Basta uma pessoa de fora para o custo sair do controle |
| F-llm-2 (entrada de fora não é instrução) | Texto vindo de fora nunca é tratado como ordem, e nenhuma ação é executada só porque esse texto pediu | piloto | Idem: o risco existe com o primeiro texto de fora |
| F-llm-3 (limite de uso) | Cada pessoa ou cliente tem um limite de uso da IA por período | lançado | Abuso em volume vem com a exposição ao público |

## F-dist (Distribuído)

| Regra | O que exige | Bloqueia a partir de | Porquê do estágio |
|---|---|---|---|
| F-dist-1 (permissões mínimas) | O que é instalado pede só as permissões que usa | piloto | Quem instalou já concedeu a permissão; reduzir depois não desfaz o que foi concedido |
| F-dist-2 (versão e histórico de mudanças) | Cada publicação tem número de versão e uma entrada em `CHANGELOG.md` | lançado | Quem instala de fora depende do número e do histórico para decidir se atualiza |

## F-ux (Interface)

| Regra | O que exige | Bloqueia a partir de | Porquê do estágio |
|---|---|---|---|
| F-ux-1 (telas diferentes) | As telas funcionam em celular e em computador | lançado | No piloto as pessoas sabem que é teste; o público não |
| F-ux-2 (acessibilidade) | Navegação por teclado, contraste legível e textos alternativos nas telas principais | lançado | Idem |

## F-perf (Desempenho)

| Regra | O que exige | Bloqueia a partir de | Porquê do estágio |
|---|---|---|---|
| F-perf-1 (tempo de resposta) | Há um tempo máximo de resposta definido para as ações principais, e ele é medido | lançado | Só faz sentido medir com uso real de público |
| F-perf-2 (limite de uso geral) | O sistema limita o volume de pedidos por origem | lançado | Idem |

## F-reg (Regulado)

| Regra | O que exige | Bloqueia a partir de | Porquê do estágio |
|---|---|---|---|
| F-reg-1 (exigências registradas) | Há uma lista do que o contrato ou a lei exige, e para cada item, onde ele é atendido | piloto | Com a primeira pessoa real a obrigação já vale; em rascunho, a lista ainda pode estar em construção |
| F-reg-2 (verificação externa) | A verificação por terceiro que o contrato ou a lei exige foi feita, ou tem data marcada | lançado | Auditoria se faz sobre o que será aberto ao público |

## F-long (Vida longa)

| Regra | O que exige | Bloqueia a partir de | Porquê do estágio |
|---|---|---|---|
| F-long-1 (testes nas fronteiras críticas) | Os pontos em que o sistema conversa com outros (banco, serviços externos, pagamento) têm teste automatizado | piloto | A pesquisa mostra custo baixo quando os testes crescem junto e alto quando chegam no fim |
| F-long-2 (cobertura como alerta) | A parcela do código coberta por testes é medida e mostrada; queda aparece como alerta, não como bloqueio | lançado | O que bloqueia é não medir; a queda em si só alerta |
| F-long-3 (documentação de operação) | `ARCHITECTURE.md` descreve as partes do sistema e como elas se ligam | operado | Serve a quem mantém por anos; antes disso, o custo de manter o documento supera o uso |

## Regra de integridade que depende do estágio

O estágio é o que a seção 02 já fixa. Conferida por script.

| Regra | O que confere | Bloqueia a partir de |
|---|---|---|
| K-09 (comandos configurados) | Os comandos do projeto deixaram de ser esqueleto | piloto |

## O que pode ser adiado

Só regras `F-<componente>-n` de componentes fora da baseline, pela tabela de exceções do perfil, com motivo e validade. F-base e K não se adiam. Regras de F-priv e de F-reg só podem ser adiadas enquanto não existir dado real (seção 01).

## Pendências deste anexo

1. Texto da coluna "O que exige" no anexo e no `rules.toml`: a redação é a proposta inicial, e o autor pode trocá-la (é o que a pessoa lê na diferença de perfil).
