# nocode-sdd

Repositório do plugin NoCode Spec Driven Development para Claude Code. É também o marketplace que o distribui.

Estado: fases 0 a 4 concluídas; a fase 2 foi demonstrada em 2026-12-06 (ADR 0009), a versão 0.2.1 foi validada no aplicativo no mesmo dia (ADR 0010), a fase 3 foi validada no aplicativo em 2026-12-08, com a versão 0.2.6 (ADR 0011), e a fase 4 foi validada pelo roteiro no aplicativo entre 2026-12-10 e 2026-12-15 (ADR 0013, que diz também o que ficou sem verificar). A última versão validada é a 0.2.19, pela suíte e pelas revisões; a última vista no aplicativo é a 0.2.16. A fase fecha na 0.3.0. A 0.3.1 adianta da fase 6 a trilha leve, para ajustes e correções (ADR 0015). A próxima é a fase 5. O plano aprovado e as decisões estão em `docs/design/plano-de-trabalho.md`. Leia antes de propor mudança de rumo.

## Comandos

- `scripts/check`: roda os testes e valida os manifestos. Tem de estar verde antes de qualquer commit. Exige `uv` e `claude` instalados.

## Mapa

- `plugins/nocode-sdd/`: o plugin. Só o que está aqui dentro é instalado na máquina de quem usa.
- `plugins/nocode-sdd/kit/`: scripts e modelos que o setup copia para os projetos gerados. `kit/githooks/` traz o hook de commit e `kit/workflows/` o CI de segredos, ambos cópias puras do kit.
- `plugins/nocode-sdd/hooks/`: o hook do próprio plugin, que pede o clique da atualização do kit (`hooks.json` e o filtro `pre-bash`).
- `plugins/nocode-sdd/scripts/_install.py`: a lista dos arquivos do kit (`KIT_FILES`), o carimbo esperado e a atualização de projetos; usado pelo `scaffold` e pelo `kit-update`.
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
- Arquivo novo do kit só chega aos projetos depois de entrar em `KIT_FILES`, em `scripts/_install.py`; um teste confere que nenhum ficou de fora. Quando a versão muda o que a pessoa percebe, ela ganha uma frase de negócio em `kit/novidades.toml`, que a atualização mostra antes da aprovação. Motivo: gerador e atualizador leem a mesma lista, e a pessoa aprova uma atualização pelo que ela traz, não pela lista de arquivos.
- Texto do protocolo que vale em todo projeto vai em `kit/checks/protocol.md`, não no modelo `AGENTS.md`, que é do projeto. O protocolo cabe em 10.000 bytes, conferido por teste. Motivo: o limite K-03 do projeto é a soma do `AGENTS.md` com o protocolo, e o teto garante espaço para as regras do projeto (ADR 0013).
- Material de desenvolvimento fica fora de `plugins/nocode-sdd/`. Motivo: agentes leem como instrução o que encontram dentro de um plugin.
- Mensagens de commit em pt-BR. Não faça commit nem push sem pedido explícito.
- Repositório público: nada de dados pessoais ou profissionais, caminhos absolutos ou segredos.
