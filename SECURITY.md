# Política de segurança

O NoCode SDD instala proteções em projetos de pessoas que não leem código. Uma falha nessas proteções pode passar despercebida por quem usa, por isso relatos de segurança têm prioridade.

## Como relatar

Não abra uma issue pública. Use o relato privado do GitHub: aba **Security**, botão **Report a vulnerability** ([link direto](https://github.com/ajunges/nocode-sdd/security/advisories/new)).

Inclua, se puder: a versão do plugin (em `plugins/nocode-sdd/.claude-plugin/plugin.json` ou no carimbo do kit do projeto), o comando ou a sequência que contorna a proteção e o efeito.

## O que conta como falha de segurança

- Um guard que deixa o agente ler arquivo de segredos, alterar um teste de aceite congelado ou gravar uma aprovação sem a confirmação da pessoa, pelo caminho normal das ferramentas.
- Uma verificação do CI gerado que pode ser desligada por um pull request.
- Um script do kit que executa conteúdo vindo de fora sem conferência.

Limites já conhecidos e documentados, como o fato de a aprovação registrada ser detectiva e não preventiva, estão no [README](README.md#limites-que-voc%C3%AA-precisa-conhecer) e no [plano de trabalho](docs/design/plano-de-trabalho.md). Formas novas de contorná-los ainda são bem-vindas.

## Versões cobertas

Só a versão mais recente publicada na branch `main` recebe correções.
