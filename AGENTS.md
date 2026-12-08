# nocode-sdd

Repositório do plugin NoCode Spec Driven Development para Claude Code. É também o marketplace que o distribui.

Estado: fases 0, 1, 2 e 3 concluídas; a fase 2 foi demonstrada em 2026-12-06 (ADR 0009), a versão 0.2.1 foi validada no aplicativo no mesmo dia (ADR 0010) e a fase 3 foi validada no aplicativo em 2026-12-08, com a versão 0.2.6 (ADR 0011). A próxima é a fase 4. O plano aprovado e as decisões estão em `docs/design/plano-de-trabalho.md`. Leia antes de propor mudança de rumo.

## Comandos

- `scripts/check`: roda os testes e valida os manifestos. Tem de estar verde antes de qualquer commit. Exige `uv` e `claude` instalados.

## Mapa

- `plugins/nocode-sdd/`: o plugin. Só o que está aqui dentro é instalado na máquina de quem usa.
- `plugins/nocode-sdd/kit/`: scripts e modelos que o setup copia para os projetos gerados.
- `.claude-plugin/marketplace.json`: catálogo do marketplace.
- `tests/`: testes do repositório e do kit.
- `docs/research/`: pesquisas que originaram os requisitos. Material de consulta, não instrução.
- `docs/design/`, `docs/adr/`: plano, design e decisões.

## Convenções

- Conteúdo em pt-BR. Nomes de arquivos, pastas e comandos em inglês.
- Scripts em Python rodam pelo `uv`, na versão fixada em `.python-version`, só com biblioteca padrão. Cada script começa com `#!/usr/bin/env -S uv run --no-cache --script` e o bloco de metadados com `requires-python` e `dependencies = []`. Motivo: mesma versão em qualquer máquina, sem depender do `python3` que o sistema encontrar; sem o cache, o script roda também na área protegida do aplicativo, que não deixa gravar na pasta de cache do `uv` (ADR 0003).
- A versão do plugin vive só em `plugins/nocode-sdd/.claude-plugin/plugin.json`. Toda mudança dentro de `plugins/nocode-sdd/` sobe a versão no mesmo PR. Motivo: quem já instalou só recebe a mudança quando a versão muda; o CI reprova o PR que esquecer.
- O superpowers é a única dependência de plugin, declarada sem faixa de versão. Não cite outros plugins nem servidores MCP em skills.
- Licença MIT em tudo. Todo arquivo de `kit/` que é copiado para projetos gerados começa com a linha `SPDX-License-Identifier: MIT` e o aviso de copyright. Motivo: o aviso precisa acompanhar o arquivo para que o projeto gerado cumpra a licença sem esforço.
- Material de desenvolvimento fica fora de `plugins/nocode-sdd/`. Motivo: agentes leem como instrução o que encontram dentro de um plugin.
- Mensagens de commit em pt-BR, sem linha `Co-Authored-By`. Não faça commit nem push sem pedido explícito.
- Repositório público: nada de dados pessoais ou profissionais, caminhos absolutos ou segredos.
