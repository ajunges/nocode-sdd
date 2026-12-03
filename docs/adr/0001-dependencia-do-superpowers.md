# ADR 0001: como o plugin declara a dependência do superpowers

Data: 2026-12-02. Estado: aceito.

## Resumo de negócio

Quem instala o NoCode SDD recebe o superpowers junto, sem passo manual. Para isso o manifesto precisa apontar para o diretório de plugins que já vem no Claude Code, e não para o marketplace que usávamos como referência.

## Contexto

O superpowers é a única dependência de plugin. O Claude Code aceita dependência declarada em `plugin.json`, mas só a instala de outro marketplace se o nosso `marketplace.json` autorizar esse marketplace. Sem a autorização correta, a instalação conclui e o plugin falha ao carregar.

## O que foi testado

Instalação em ambiente de configuração isolado (`CLAUDE_CONFIG_DIR` apontando para uma pasta vazia), Claude Code 2.1.334, macOS, marketplace adicionado por caminho local.

| Dependência declarada | Resultado |
|---|---|
| `superpowers` em `claude-plugins-official` | Falhou. Numa instalação nova esse marketplace não existe; o plugin instala, mas não carrega: "dependency was not installed (no marketplace you have added lists it)" |
| `superpowers` em `anthropic-plugin-directory` | Funcionou. O superpowers 7.0.2 foi instalado automaticamente e os dois plugins ficaram habilitados |

Observações do mesmo teste:

- O único marketplace presente numa instalação nova é o `anthropic-plugin-directory` (embutido).
- Com o marketplace adicionado por caminho local, o plugin é lido direto da pasta, sem cópia em cache.

Teste complementar, depois de o repositório ficar público: marketplace adicionado como `ajunges/nocode-sdd`, no mesmo tipo de ambiente isolado. O plugin instalou na versão 0.1.0, o superpowers 7.0.2 veio junto e os dois ficaram habilitados.

Teste no ambiente real do autor, em 2026-12-03, onde o superpowers vinha da sincronização da conta (`superpowers@synced`): a instalação trouxe `superpowers@anthropic-plugin-directory` e o Claude Code passou a ignorar a cópia sincronizada, avisando que a instalada "tem o mesmo nome e tem precedência". Não houve duas cópias ativas.

## Decisão

- Dependência declarada como `{"name": "superpowers", "marketplace": "anthropic-plugin-directory"}`, sem faixa de versão.
- `allowCrossMarketplaceDependenciesOn` lista `anthropic-plugin-directory`.
- Sem faixa de versão porque as tags do superpowers (`vX.Y.Z`) não seguem o formato que o Claude Code exige para resolver faixas (`superpowers--vX.Y.Z`). A versão mínima será conferida pela skill ao iniciar.

## Não verificado

- Comportamento quando a pessoa já tem o superpowers instalado de outro marketplace (`claude-plugins-official` ou `superpowers-marketplace`).
- O mesmo fluxo pela interface do aplicativo Desktop.
