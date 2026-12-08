# NoCode SDD

NoCode Spec Driven Development é um plugin para o Claude Code que conduz a construção de software com agentes de IA para quem não programa. Você aprova o comportamento esperado e a evidência de que ele foi entregue; a correção técnica fica a cargo de verificações executáveis.

**Estado: em construção.** O `setup` prepara um projeto novo com as perguntas do perfil, o `profile` muda uma resposta ou o estágio, e o `change` leva uma mudança do pedido à entrega, com as duas aprovações. A fatia fina foi demonstrada num projeto descartável ([ADR 0009](docs/adr/0009-demonstracao-da-fase-2.md)) e o perfil foi validado no aplicativo ([ADR 0011](docs/adr/0011-validacao-da-fase-3-no-aplicativo.md)). Faltam o kit completo e a proteção da versão principal. Não use em projeto real.

<!-- TODO: seção "Para quem é", a ser redigida pelo autor do projeto. -->

## O que ele vai fazer

- **Setup de repositório.** Monta um repositório git preparado para agentes de IA: instruções em um arquivo único lido por várias ferramentas, guards que bloqueiam ações arriscadas e CI desde o primeiro commit.
- **Perfil do projeto.** Perguntas de negócio (quem usa, que dados guarda, se há dinheiro ou IA envolvidos) definem quanto rigor o projeto exige.
- **Ciclo por mudança.** Cada mudança passa por dois pontos de aprovação em linguagem de negócio: o comportamento esperado, antes de construir, e a demonstração, depois.

## Dependência

O único plugin exigido é o [superpowers](https://github.com/obra/superpowers). Ele é instalado automaticamente junto com o NoCode SDD, a partir do diretório de plugins que já vem no Claude Code.

## Instalação

As instruções serão publicadas quando houver uma versão utilizável.

## Sistemas suportados

macOS e Linux. Windows está no backlog.

## Licença

MIT. Veja [LICENSE](LICENSE).
