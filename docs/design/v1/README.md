# Design da v1

Documento de design do NoCode SDD, dividido em seções. Cada seção é discutida e aprovada pelo autor do projeto antes de virar plano de implementação. As decisões de origem estão em [plano-de-trabalho.md](../plano-de-trabalho.md) e nos [ADRs](../../adr/).

| Seção | Assunto | Estado |
|---|---|---|
| [01](01-perfil.md) | Perfil do projeto: perguntas, componentes, gatilhos e estágios | Decidido e implementado na fase 3: onze perguntas (mais a 3b), quatro estágios, TOML, campo `dados_reais`. Pendente: redação final das perguntas |
| [02](02-guias-e-sensores.md) | Catálogo de guias e sensores | Decidido: doze regras de trabalho, acesso a dados na baseline, guard que não inicia bloqueia. Pendente: porquê de cada regra |
| [02a](02a-regras-por-componente.md) | Anexo da seção 02: regras de cada componente e o estágio em que cada uma bloqueia | Decidido e implementado na fase 3: 37 regras, lidas pelo kit de `rules.toml`. Pendente: redação do que cada regra exige |
| [03](03-ciclo-por-mudanca.md) | Ciclo por mudança e formato de `changes/<id>/` | Decidido: superpowers conduz a descoberta, aprovação confirmada por clique, várias mudanças em paralelo, trilha leve (0.3.1); o revisor confere as regras do perfil (fase 3). Pendente: o que ver em cada gate |
| [04](04-arvore-e-kit.md) | Árvore do projeto gerado e kit de verificação | Decidido: documento de produto no lugar da constitution, comandos preenchidos na mudança de fundação, relatório de aceite em JUnit XML; comando `profile` no kit |
| [05](05-setup.md) | Setup | Decidido: GitHub opcional, com modo local; mudança de fundação depois do setup; perguntas do perfil e prévia no `setup` |

Revisão independente em 2026-12-03: apontou oito contradições e cinco lacunas, todas tratadas nesta versão. As verificações pedidas antes da implementação da fase 2 foram feitas em 2026-12-03 e estão nos ADRs 0006, 0007 e 0008. O roteiro manual do ADR 0006 foi executado em 2026-12-04 e confirmou o aviso nos modos Manual, Aceitar edições e Automático; o modo Sem permissões não foi testado no aplicativo. Ficou também uma pergunta nova para o design: o que a triagem faz quando o aplicativo já abriu a sessão numa cópia isolada (ADR 0007).

Plano de implementação da fase 2: [plano-fase-2.md](plano-fase-2.md). Traz as escolhas que o design não cobre, cada uma com a alternativa e o custo. Foi aprovado pelo autor em 2026-12-04 e executado. A demonstração da fase 2, de 2026-12-06, está no [ADR 0009](../../adr/0009-demonstracao-da-fase-2.md), que também responde a parte do que o ADR 0006 deixou em aberto e lista o que o design precisa rever: a tela de aprovação dos gates, a gravação do relatório pelo verificador e o texto dos avisos.

Plano de implementação da fase 3: [plano-fase-3.md](plano-fase-3.md), com as decisões que pede ao autor e as escolhas que o design não cobre. Foi aprovado pelo autor em 2026-12-06 e executado nas versões 0.2.2 a 0.2.6. As decisões da fase e o que divergiu do design estão no [ADR 0014](../../adr/0014-perfil-e-estagio.md); a validação no aplicativo e os ajustes da 0.2.7, no [ADR 0011](../../adr/0011-validacao-da-fase-3-no-aplicativo.md). A redação das onze perguntas é pedida em [perguntas-do-perfil.md](perguntas-do-perfil.md), folha de trabalho que sai do repositório quando o texto provisório do kit for substituído; por enquanto ela fica.

Plano do guard de início de sessão: [plano-inicio-de-sessao.md](plano-inicio-de-sessao.md), que implementa o [ADR 0012](../../adr/0012-main-local-em-dia-por-hook-de-inicio-de-sessao.md). Design aprovado pelo autor e plano executado em 2026-12-08, na versão 0.2.8.

Plano de implementação da fase 4: [plano-fase-4.md](plano-fase-4.md), com as decisões do autor, fechadas em 2026-12-09, e as escolhas que o design não cobre. Aprovado pelo autor em 2026-12-09 e executado nas versões 0.2.9 a 0.2.19, com o roteiro no aplicativo feito entre 2026-12-10 e 2026-12-15; a fase fecha na 0.3.0. O resultado, o que divergiu do plano e o que não foi verificado estão no [ADR 0013](../../adr/0013-kit-completo.md). As seções 02, 02a, 04 e 05 foram atualizadas com o que a fase entregou.

Convenção: o que foi decidido pelo autor aparece como texto normal. O que é proposta ainda não confirmada vem marcado com **Proposta**. O que depende de decisão vem marcado com **Pendente**.
