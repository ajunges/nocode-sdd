# ADR 0008: em quais planos do GitHub a branch principal pode ser protegida

Data: 2026-12-03. Estado: aceito como restrição de design, com base em leitura de documentação.

## Resumo de negócio

Quem usa o GitHub gratuito só consegue a trava "mudança só por pull request, com as verificações verdes" se o repositório for público. Em repositório privado, a trava exige plano pago (Pro, para conta pessoal; Team ou Enterprise, para organização). Sem ela, o pull request e o CI continuam existindo, mas nada impede um envio direto à branch principal: a proteção deixa de ser uma barreira e passa a depender dos guards na máquina da pessoa.

## Contexto

O design (seção 05) configura na branch principal: mudança só por pull request, CI verde obrigatório, sem exigir revisor humano. Previa também avisar e registrar no perfil quando o plano do GitHub não permitisse, sem saber em quais planos isso acontece. O GitHub tem dois mecanismos para essa proteção: as regras de proteção de branch (o mais antigo) e os rulesets (o mais novo).

## O que a documentação do GitHub diz

Consultada em 2026-12-03, no texto-fonte da documentação oficial (repositório `github/docs`, avisos de disponibilidade exibidos no topo das páginas "About rulesets", "Creating rulesets for a repository", "About protected branches", "Managing a branch protection rule" e "About code owners", e a página "GitHub's plans").

| Recurso | Repositório público | Repositório privado |
|---|---|---|
| Rulesets de branch | Todos os planos, inclusive Free pessoal e Free de organização | Só Pro, Team e Enterprise Cloud |
| Regras de proteção de branch (clássicas) | Todos os planos, inclusive Free pessoal e Free de organização | Só Pro, Team, Enterprise Cloud e Enterprise Server |
| Donos de código (CODEOWNERS) | Todos os planos | Só Pro, Team, Enterprise Cloud e Enterprise Server |
| Varredura de segredos e proteção de push | Automática e gratuita | De organização: só com o produto pago Secret Protection, em Team ou Enterprise. De conta pessoal: não disponível fora de contas gerenciadas por empresa |

Outros pontos lidos na mesma consulta:

- Os dois mecanismos têm a mesma disponibilidade por plano. Trocar um pelo outro não contorna a limitação.
- A página de planos lista "Protected branches" e "Code owners" entre as ferramentas que o Pro acrescenta para repositórios privados, e descreve o Free como "conjunto limitado de recursos" em repositório privado. É coerente com a tabela.
- Nos rulesets, a regra "exigir pull request antes do merge" não obriga aprovação: o pull request precisa existir, não precisa ser aprovado. A regra "exigir verificações de status" existe nos dois mecanismos. Nenhuma das duas aparece restrita a um plano além do que a tabela mostra.
- Nas regras clássicas, por padrão as restrições não valem para quem tem permissão de administrador no repositório; é preciso ligar a opção que proíbe o contorno. Nos rulesets, quem pode contornar é uma lista que se define ao criar a regra.
- "Push rulesets" (regras sobre o conteúdo de cada envio) são outro recurso, restrito a Team e Enterprise em repositórios privados e internos. O design não depende deles.
- O Free inclui uma cota mensal de uso do GitHub Actions. O CI de um repositório privado consome essa cota.

## Consequências para o design

- A indicação registrada na seção 05 se confirma e fica precisa: a proteção falta em repositório privado de conta Free, pessoal ou de organização. Em repositório público ela existe em qualquer plano.
- A pergunta do setup "público ou privado", combinada com o plano da conta, decide se a proteção pode ser configurada. O setup precisa descobrir o plano, ou tentar configurar e interpretar a recusa.
- No caso sem proteção (privado em Free), o que resta é: pull request e CI funcionando, sem obrigatoriedade; os guards da sessão; e o hook de transação de referências do modo local, se o design decidir ligá-lo também no modo com GitHub. Essa decisão é da fase 5 e não é tomada aqui.
- A revisão por dono dos arquivos sensíveis (CODEOWNERS), prevista para projetos com mais de uma pessoa, tem a mesma restrição: não existe em repositório privado de conta Free.
- A proteção de push do GitHub contra segredos, citada no plano de trabalho como "onde disponível", não está disponível em repositório privado de conta pessoal, em nenhum plano individual. Nesses projetos a varredura de segredos depende só do kit e do CI.
- A escolha entre rulesets e regras clássicas continua em aberto para a fase 5. A disponibilidade por plano não diferencia os dois; o que diferencia é o comportamento com administradores, que precisa de teste real.

## Não verificado

- Nenhum teste real. Tudo acima é leitura de documentação.
- O que a API do GitHub responde ao tentar criar a proteção num repositório privado de conta Free: se recusa com erro, ou se aceita a regra sem aplicá-la. O setup depende dessa resposta para avisar a pessoa.
- Se o dono do repositório, numa conta pessoal, fica sujeito a um ruleset criado sem lista de contorno. Se não ficar, o agente, que usa as credenciais do dono, também não fica.
- O plano da conta do autor: a credencial do `gh` nesta máquina não tem a permissão que expõe esse dado.
- GitHub Enterprise Server e contas gerenciadas por empresa.
