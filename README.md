# NoCode SDD

NoCode Spec Driven Development é um plugin para o Claude Code que conduz a construção de software com agentes de IA para quem não programa. Você aprova o comportamento esperado e a evidência de que ele foi entregue; a correção técnica fica a cargo de verificações executáveis.

**Estado: em construção.** O plugin ainda não tem o fluxo implementado. Não use em projeto real.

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
