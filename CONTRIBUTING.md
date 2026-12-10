# Como contribuir

Obrigado pelo interesse. O NoCode SDD está em construção e é mantido por uma pessoa, então o caminho mais útil hoje é contar como foi usar o plugin.

## Relatos de uso

O que mais ajuda é um relato de uma sessão real, num projeto descartável: o que você pediu, onde o agente se perdeu, quantas vezes o aplicativo pediu a sua confirmação e o que ficou confuso. Abra uma issue com o modelo "Relato de uso". Não inclua segredos, dados pessoais nem conteúdo de projetos de clientes.

## Antes de propor uma mudança de código

1. Leia o [plano de trabalho](docs/design/plano-de-trabalho.md) e os [ADRs](docs/adr/). Mudança de rumo começa por uma issue ou discussão, não por um pull request.
2. Leia o [AGENTS.md](AGENTS.md): as convenções valem para pessoas e para agentes.

## Ambiente

- macOS ou Linux, com [uv](https://docs.astral.sh/uv/) e [Claude Code](https://code.claude.com) instalados.
- `scripts/check` roda os testes e valida os manifestos. Tem de estar verde antes de qualquer commit.

## Convenções

- Conteúdo em português do Brasil; nomes de arquivos, pastas e comandos em inglês.
- Scripts em Python rodam pelo `uv`, só com biblioteca padrão, na versão fixada em `.python-version`.
- Toda mudança dentro de `plugins/nocode-sdd/` sobe a versão em `plugins/nocode-sdd/.claude-plugin/plugin.json` no mesmo pull request. O CI reprova quem esquecer.
- Arquivos de `plugins/nocode-sdd/kit/` copiados para projetos gerados começam com a linha `SPDX-License-Identifier: MIT` e o aviso de copyright.
- Material de desenvolvimento fica fora de `plugins/nocode-sdd/`, porque agentes leem como instrução o que encontram dentro de um plugin.
- Mensagens de commit em português, descrevendo o que muda.
- Nada de dados pessoais, caminhos absolutos ou segredos: o repositório é público.

## Pull requests

- Um assunto por pull request, com o motivo da mudança e como foi verificada.
- Mudança de comportamento de skill ou guard vem com teste.
- Mudança que a pessoa vê no aplicativo diz se foi testada no aplicativo e em qual modo de permissão.

## Licença

Ao contribuir, você concorda que a sua contribuição é licenciada sob a [licença MIT](LICENSE) do projeto.
