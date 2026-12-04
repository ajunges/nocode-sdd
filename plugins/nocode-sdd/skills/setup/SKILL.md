---
name: setup
description: Prepara uma pasta vazia como projeto NoCode SDD, com instruções, guards e CI. Só roda quando a pessoa invoca.
disable-model-invocation: true
---

# Preparar um projeto novo

Este comando transforma uma pasta vazia em um projeto pronto para a primeira mudança: instruções para o agente, proteções, verificações automáticas e um repositório no GitHub. É para quem aprova comportamento e evidência, não código.

Regras que valem do início ao fim:

- Fale com a pessoa em linguagem simples, sem termos técnicos.
- Faça uma pergunta de cada vez e espere a resposta.
- Se um passo falhar, pare. Nunca avance sobre um passo que falhou.
- Não crie nem altere nada fora da pasta atual, exceto o repositório do GitHub do passo 6.

## 1. Conferir o que a máquina precisa

Rode, um por vez: `git --version`, `uv --version`, `gh auth status`, `claude --version` e `claude plugin list`. Exigências: Claude Code 2.1.334 ou mais novo; superpowers 7.0.2 ou mais novo (leia a versão na lista de plugins); `gh` com sessão ativa.

- Não conseguiu ler uma versão: diga isso em uma frase e continue.
- Falta algo ou está velho: diga o que falta e como resolver, e pare. Para `uv`: https://docs.astral.sh/uv/ (no macOS, `brew install uv`). Para `gh`: https://cli.github.com/ e depois `gh auth login`. Para as versões do Claude Code e do superpowers: atualizá-los.

## 2. Conferir que a pasta está vazia

Rode `ls -A`. Sem nada, ou só com `.DS_Store`, a pasta está vazia. Qualquer outra coisa: explique que esta versão só prepara pasta vazia, diga com palavras simples o que encontrou e pare.

## 3. Conhecer o projeto

Faça cinco perguntas, uma de cada vez, nesta ordem:

1. Qual é o nome do projeto?
2. Para que ele serve?
3. Para quem ele é?
4. O que ele nunca deve fazer?
5. O repositório no GitHub será público (qualquer pessoa vê) ou privado (só quem você convidar)?

Se a pessoa escolher privado, avise: numa conta gratuita do GitHub, um repositório privado não pode ter a versão principal trancada; então nada do lado do GitHub impede uma alteração direta nela, até a conta ser melhorada ou o repositório se tornar público. Pergunte se ela mantém a escolha.

Derive o nome do repositório do nome do projeto: minúsculas, sem acentos, palavras unidas por hífen.

## 4. Gerar os arquivos

Grave as respostas em JSON num arquivo na pasta temporária do sistema, fora do projeto (a pasta tem de continuar vazia até o script rodar), com as chaves `nome`, `proposito`, `publico`, `nunca_faz` e `entrega` (sempre `"github"`). Depois rode:

`"${CLAUDE_PLUGIN_ROOT}/scripts/scaffold" --dest . --answers <arquivo-temporário>`

Saída 0: siga. Qualquer outra: conte à pessoa, em palavras simples, a mensagem do script e pare. Não crie os arquivos à mão.

## 5. Guardar o ponto de partida

Rode `git init -b main`, `git add -A` e `git commit -m "Inicia o projeto com o NoCode SDD"`. Sem linha `Co-Authored-By`.

## 6. Publicar no GitHub

Mostre à pessoa o nome do repositório e se será público ou privado, e peça que confirme. Só depois da confirmação rode:

`gh repo create <nome> --<public|private> --source . --push`

Se ela não confirmar, pare e diga que o projeto está pronto no computador, mas que esta versão ainda não publica depois: para publicar, será preciso rodar este passo de novo.

## 7. Verificar

Rode `scripts/check` e mostre que passou. Ele avisa que as verificações próprias do projeto ainda não estão configuradas: explique que isso é esperado antes da primeira mudança.

Depois espere a verificação automática do primeiro envio: `gh run list --limit 1 --json databaseId --jq '.[0].databaseId'` para achar a execução, e `gh run watch <id> --exit-status` para aguardar. Se qualquer uma falhar, mostre o que falhou em palavras simples e não dê a preparação como concluída.

## 8. Encerrar

Diga que o projeto está pronto. Explique que as proteções e as instruções só passam a valer numa sessão aberta depois que os arquivos existem; por isso a pessoa deve abrir uma sessão NOVA na pasta deste projeto. Lá, ela pede a primeira mudança digitando `/nocode-sdd:change`, que começa preparando com ela a base técnica do projeto. Não inicie essa mudança nesta sessão.
