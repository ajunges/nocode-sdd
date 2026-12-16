# NoCode SDD

**Desenvolvimento orientado a especificação para quem não programa.** Um plugin para o [Claude Code](https://code.claude.com) que deixa você construir software com agentes de IA decidindo só o que importa para o negócio: o que o sistema deve fazer e se o resultado ficou como esperado. A correção técnica fica a cargo de verificações automáticas, não da sua leitura de código.

[![CI](https://github.com/ajunges/nocode-sdd/actions/workflows/ci.yml/badge.svg)](https://github.com/ajunges/nocode-sdd/actions/workflows/ci.yml)
[![Licença: MIT](https://img.shields.io/badge/licen%C3%A7a-MIT-blue.svg)](LICENSE)
![Estado: em construção](https://img.shields.io/badge/estado-em%20constru%C3%A7%C3%A3o-orange.svg)
![Sistemas: macOS e Linux](https://img.shields.io/badge/sistemas-macOS%20%7C%20Linux-lightgrey.svg)

> **Em construção.** As fases 0 a 4 estão concluídas e validadas no aplicativo; a próxima é a fase 5 (proteção da versão principal e modo local). Ainda não use em projeto real. Veja o [roadmap](#roadmap).

## Por que existe

Agentes de IA já escrevem software funcional, mas quem não programa não tem como saber se o que foi entregue está certo, seguro e de acordo com o que pediu. Na prática, o controle vira uma conversa longa em que a pessoa confia no que o agente diz.

O NoCode SDD troca essa confiança por evidência:

- **Você aprova comportamento, não código.** Cada mudança começa com critérios de aceite escritos nas suas palavras e termina com uma demonstração.
- **Regras que não dependem de o agente obedecer.** Proteções rodam como scripts a cada ação do agente e a cada envio ao GitHub. O que está escrito em texto é orientação; o que protege é executável.
- **Rigor proporcional ao risco.** Um caderno de receitas da família não precisa do mesmo rigor de um sistema que guarda dados de clientes ou movimenta dinheiro. O projeto pergunta e ajusta.

## Para quem é

<!-- Rascunho para o autor revisar: a seção "Para quem é" está entre os textos que o plano reserva ao autor. -->

- Pessoas de negócio, empreendedores, analistas e gestores que querem construir uma ferramenta própria com IA e não leem código.
- Quem já tentou "programar conversando" com a IA e se perdeu em versões quebradas, segredos expostos ou um resultado diferente do combinado.
- Equipes pequenas que querem um processo leve, com registro de quem aprovou o quê.

Não é para quem quer escrever código à mão, nem um substituto de revisão profissional em sistemas críticos.

## Como funciona

```mermaid
flowchart LR
    A[Setup<br/>perguntas sobre o negócio] --> B[Perfil do projeto<br/>define o rigor]
    B --> C[Pedido de mudança]
    C --> D{Gate 1<br/>comportamento esperado}
    D -->|aprovado| E[Construção pelo agente<br/>com testes congelados]
    E --> F[Verificador independente<br/>relatório em linguagem de negócio]
    F --> G{Gate 2<br/>demonstração}
    G -->|aprovado| H[Entrega no GitHub<br/>com verificação automática]
    G -->|ajuste| E
```

1. **Setup** (`/nocode-sdd:setup`). Numa pasta vazia, o plugin faz perguntas simples sobre o projeto (quem usa, que dados guarda, se envolve dinheiro ou IA) e monta um repositório git preparado para agentes: instruções, proteções, verificações e um repositório no GitHub.
2. **Perfil** (`/nocode-sdd:profile`). As respostas ligam componentes de regras sobre uma base comum. Cada regra começa avisando e passa a bloquear conforme o projeto amadurece (rascunho, piloto, lançado, operado). O perfil muda quando o negócio muda, sempre com a sua confirmação.
3. **Mudança** (`/nocode-sdd:change`). Cada pedido que cria ou muda o que o sistema faz passa por dois pontos de aprovação:
   - **Gate 1, antes de construir:** você lê o que vai mudar, o que fica de fora, os riscos e cada critério de aceite, e aprova com um clique.
   - **Gate 2, depois de construir:** você vê funcionando e lê o relatório de um verificador que não participou da construção. Aprova com outro clique, e a entrega segue para o GitHub.

   Ajuste de texto ou aparência e correção de algo que já foi aprovado seguem um caminho curto: o agente faz, mostra funcionando e entrega depois do seu ok, sem os dois gates.

A primeira mudança de todo projeto é a **fundação**: o agente escolhe a tecnologia, configura os comandos de teste e de construção e prova o ciclo com um critério de exemplo.

## O que protege o seu projeto

| Proteção | O que faz |
|---|---|
| Arquivos de segredos | O agente não lê `.env` nem arquivos de chave; segredos são procurados a cada commit e em todo pull request (gitleaks). |
| Aceite congelado | Depois de aprovados, os testes de aceite não mudam sem uma reabertura confirmada por você. |
| Aprovação por clique | Os gates só são gravados depois da sua confirmação no aplicativo. |
| Arquivos de regras | Alterar instruções, verificações ou o perfil pede a sua confirmação. |
| Pacotes novos | Instalar um pacote que o projeto não tem pede confirmação; pacote que não existe no registro oficial é negado (defesa contra nomes inventados pela IA). |
| Encerramento de turno | O agente não encerra com as verificações do projeto falhando. |
| Verificação na entrega | O GitHub confere testes, aceite, construção e a integridade das aprovações em todo pull request. |

### Limites que você precisa conhecer

- **A aprovação registrada é detectiva, não uma trava.** O agente trabalha com as suas credenciais. As proteções barram o caminho normal e deixam rastro no histórico; uma barreira real contra alteração indevida só existe com uma segunda pessoa revisando.
- **Rigor depende das respostas.** Um perfil desatualizado gera regras erradas. O verificador aponta sinais disso, mas a decisão é sua.
- **Comandos de terminal muito indiretos** podem escapar dos guards locais. A verificação no GitHub é a segunda linha.

## Requisitos

- macOS ou Linux. Windows está no roadmap.
- [Claude Code](https://code.claude.com) 2.1.334 ou mais novo, no terminal ou no aplicativo Desktop.
- [git](https://git-scm.com/), [uv](https://docs.astral.sh/uv/) e o [GitHub CLI](https://cli.github.com/) com sessão ativa (`gh auth login`).
- Uma conta no GitHub.

O único plugin exigido é o [superpowers](https://github.com/obra/superpowers), instalado automaticamente junto com o NoCode SDD. O setup confere tudo isso antes de começar e diz o que falta.

## Instalação

As instruções para uso geral serão publicadas com a primeira versão beta. Para testar a versão em construção, num projeto descartável, digite numa sessão do Claude Code:

```text
/plugin marketplace add ajunges/nocode-sdd
/plugin install nocode-sdd@nocode-sdd
```

Depois, numa pasta vazia, abra uma sessão nova e digite `/nocode-sdd:setup`.

### Como atualizar

Numa sessão aberta na pasta do projeto, digite `/nocode-sdd:update`. O comando atualiza o plugin primeiro; se ele mudou, pede que você abra uma sessão nova e digite o comando de novo. Com o plugin em dia, mostra em linguagem de negócio o que a versão nova traz para as proteções do projeto, pede a sua aprovação e a confirmação no aplicativo, e entrega a atualização por pull request, que só entra com as verificações do GitHub verdes. `/nocode-sdd:status` diz se há versão nova do plugin ou atualização das proteções esperando.

## Comandos

| Comando | Para que serve |
|---|---|
| `/nocode-sdd:setup` | Prepara uma pasta vazia como projeto, com instruções, proteções, CI e repositório no GitHub. |
| `/nocode-sdd:change` | Conduz uma mudança do pedido à entrega, com os dois gates, ou um ajuste ou correção pelo caminho curto. |
| `/nocode-sdd:profile` | Mostra e altera o perfil: respostas, estágio, dado real e adiamentos de regras. |
| `/nocode-sdd:status` | Situação do projeto e próximo passo: proteções ligadas, mudanças em andamento, versão do plugin e se há atualização. |
| `/nocode-sdd:update` | Atualiza o plugin e leva as proteções novas a um projeto já criado, com a sua aprovação e entrega pelo GitHub. |

## Roadmap

| Fase | Entrega | Estado |
|---|---|---|
| 0. Bootstrap | Esqueleto do plugin, marketplace, CI e testes de viabilidade | Concluída |
| 1. Design da v1 | Catálogo de regras, perfil, ciclo por mudança, árvore do projeto | Concluída |
| 2. Fatia fina | Setup, guards de segredos, aceite e aprovação, ciclo feature com dois gates, verificador | Concluída e demonstrada ([ADR 0009](docs/adr/0009-demonstracao-da-fase-2.md)) |
| 3. Perfil e estágio | Perguntas, componentes, aviso ou bloqueio por estágio, comando `profile` | Concluída e validada ([ADR 0011](docs/adr/0011-validacao-da-fase-3-no-aplicativo.md)) |
| 4. Kit completo | Verificações de pacote, texto oculto, segredos, runtime e documentação; hooks de commit; carimbo de versão; `status` e atualização do kit | Concluída e validada ([ADR 0013](docs/adr/0013-kit-completo.md)) |
| 5. Proteção e modo local | Trava da versão principal no GitHub, entrega sem GitHub, revisão por segunda pessoa | Planejada |
| 6. Specs vivas e trilhas | Especificação viva do sistema, caminho curto para correção e ajuste pequeno | Caminho curto adiantado na 0.3.1 ([ADR 0015](docs/adr/0015-trilha-leve.md)); o resto, planejado |
| 7. Versão 1.0 | Documentação completa, avaliação das skills, projeto de exemplo | Planejada |

Depois da 1.0, no backlog: Windows nativo, projetos já existentes, padrões por tipo de projeto e outras ferramentas além do Claude Code. O plano completo está em [docs/design/plano-de-trabalho.md](docs/design/plano-de-trabalho.md).

## Princípios

- **Verificação executável acima de prosa.** Toda regra tem um sensor: um script, o CI ou o verificador independente.
- **Linguagem de negócio.** A pessoa nunca recebe uma pergunta técnica; o que é técnico é decisão do agente, registrada.
- **Uma única dependência.** O superpowers conduz a conversa de design, o plano e a construção. O resto usa recursos nativos do Claude Code.
- **Tudo da mudança no mesmo lugar.** Design, critérios, plano, aprovações e relatório ficam em `changes/<id>/`, junto do código.
- **Decisões registradas.** Cada escolha relevante vira um [ADR](docs/adr/).

## Estrutura do repositório

```text
plugins/nocode-sdd/   o plugin: skills, agent verificador e o kit copiado para os projetos
tests/                testes do kit, dos manifestos e das skills
docs/design/          plano de trabalho e design da v1
docs/adr/             decisões de arquitetura e registros de validação
docs/research/        pesquisas que originaram os requisitos
```

## Contribuir

Relatos de uso, dúvidas e sugestões são bem-vindos nas [issues](https://github.com/ajunges/nocode-sdd/issues) e nas [discussões](https://github.com/ajunges/nocode-sdd/discussions). Para código, leia o [guia de contribuição](CONTRIBUTING.md). Falhas de segurança seguem a [política de segurança](SECURITY.md).

## Licença

MIT. Veja [LICENSE](LICENSE). Os arquivos que o kit copia para os projetos gerados levam o aviso de licença, para que cada projeto cumpra a licença sem esforço.
