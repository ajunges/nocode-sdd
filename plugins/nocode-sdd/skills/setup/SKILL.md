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
- O aplicativo pode rodar os comandos numa área protegida, que bloqueia algumas leituras e escritas e o acesso à rede (a mensagem costuma dizer que a operação não é permitida, ou que o endereço não pôde ser alcançado). Isso não é falha do passo: avise a pessoa, em uma frase, de que o aplicativo pode pedir a confirmação dela, e rode o mesmo comando de novo fora da área protegida. Costuma acontecer com o `gh`, com o `git init` e com o script do passo 4.
- Não crie nem altere nada fora da pasta atual, exceto o repositório do GitHub do passo 6.

## 1. Conferir o que a máquina precisa

Rode, um por vez: `git --version`, `uv --version`, `gh auth status`, `claude --version` e `claude plugin list`. Exigências: Claude Code 2.1.334 ou mais novo; superpowers 7.0.2 ou mais novo (leia a versão na lista de plugins); `gh` com sessão ativa.

- Não conseguiu ler uma versão: diga isso em uma frase e continue.
- Falta algo ou está velho: diga o que falta e como resolver, e pare. Para `git`: https://git-scm.com/ (no macOS, `xcode-select --install`). Para `uv`: https://docs.astral.sh/uv/ (no macOS, `brew install uv`). Para `gh`: https://cli.github.com/ e depois `gh auth login`. Para as versões do Claude Code e do superpowers: atualizá-los.

## 2. Conferir a pasta

Rode `ls -A` e decida:

- Nada, ou só `.DS_Store`, ou só uma pasta `.claude` sem nenhum arquivo dentro (o aplicativo a cria ao abrir a sessão; confira com `find .claude -type f`, que não pode listar nada): a pasta está vazia. Não remova a `.claude`. Vá ao passo 3.
- Já é um projeto preparado por este comando (existem `AGENTS.md`, `scripts/checks/guard` e `docs/profile.toml`): é uma preparação retomada. Rode `git remote`. Sem repositório remoto: diga em uma frase que o projeto já foi preparado neste computador e só falta publicá-lo; pergunte só o necessário, o nome e a visibilidade do repositório (se a pessoa escolher privado, dê o aviso do passo 3); e vá ao passo 6 (se `git log -1` mostrar que ainda não há commit, faça antes o passo 5). Com remoto: confira se o envio aconteceu (`git ls-remote --heads origin main` tem de listar a `main`; se não listar, rode `git push -u origin main`), diga que já foi publicado e vá ao passo 7.
- Qualquer outra coisa: explique que esta versão só prepara pasta vazia, diga com palavras simples o que encontrou e pare.

## 3. Conhecer o projeto

Faça cinco perguntas, uma de cada vez, nesta ordem:

1. Qual é o nome do projeto?
2. Para que ele serve?
3. Para quem ele é?
4. O que ele nunca deve fazer?
5. O repositório no GitHub será público (qualquer pessoa vê) ou privado (só quem você convidar)?

<!-- texto provisório: o aviso do repositório privado -->
Se a pessoa escolher privado, avise, em palavras simples: hoje a escolha não muda o funcionamento, porque esta versão ainda não configura no GitHub a trava da versão principal, nem em repositório público nem em privado. A diferença aparece quando essa trava existir: numa conta gratuita do GitHub, ela só pode ser ligada em repositório público. Sem a trava, o que impede uma alteração direta na versão principal são as proteções deste projeto no computador dela, não o GitHub. Pergunte se ela mantém a escolha.

Depois, faça as perguntas que descrevem o tipo de projeto. Elas ficam no kit, não aqui: rode `"${CLAUDE_PLUGIN_ROOT}/kit/checks/profile" questions` e faça cada pergunta exatamente como está impressa, com as opções que ela lista, uma de cada vez, sem reescrever. Uma pergunta que o comando marca com "Só se pergunta quando..." só se faz quando essa condição vale, e os números dali são os que o comando imprime, não os da lista acima; quando a condição não vale, não a faça e deixe a resposta dela fora do arquivo, porque o kit a preenche. Guarde cada resposta pelo nome entre parênteses e, nas perguntas de opções, pelo valor entre colchetes. Não pergunte nada além do que o comando imprime. Se a resposta da pessoa não couber em nenhuma opção, diga qual opção você entendeu e por quê, e só guarde com a confirmação dela.

Derive o nome do repositório do nome do projeto: só letras minúsculas sem acento, números e hífens, palavras unidas por hífen. Exemplo: "Agenda da Clínica São João" vira `agenda-da-clinica-sao-joao`. Se não sobrar nada, peça à pessoa um nome curto.

## 4. Gerar os arquivos

Obtenha o caminho de um arquivo temporário, fora do projeto (a pasta tem de continuar vazia até o script rodar), com `mktemp "${TMPDIR:-/tmp}/nocode-sdd-respostas.XXXXXX"` (sem argumentos ele falha na área protegida). Grave nele as respostas em JSON usando a ferramenta de escrever arquivos, nunca montando o texto num comando de terminal (assim aspas, acentos e quebras de linha saem certos), com as chaves `nome`, `proposito`, `publico`, `nunca_faz` e `entrega` (sempre `"github"`) e a chave `atributos`, que reúne as respostas do perfil do passo 3, cada uma pelo nome entre parênteses e com o valor entre colchetes (as de sim ou não como `true` ou `false`, sem aspas).

Antes de gerar qualquer coisa, mostre o perfil à pessoa. Rode `"${CLAUDE_PLUGIN_ROOT}/kit/checks/profile" diff --novo --answers <arquivo-temporário>` e repasse a saída em linguagem de negócio: o que as respostas dela ligam e o que cada parte vai exigir do projeto. No bloco "Regras que passam a bloquear", conte quais regras já barram a entrega desde o primeiro dia, uma a uma, pelos nomes que o comando imprime. Diga que todas as outras só avisam por enquanto e passam a barrar aos poucos, conforme o projeto amadurece. Peça que ela confirme. Se alguma resposta estiver trocada, corrija o arquivo temporário e mostre de novo. Se o comando recusar o arquivo, conte a mensagem em palavras simples, corrija o arquivo e rode de novo.

Só depois da confirmação rode:

`"${CLAUDE_PLUGIN_ROOT}/scripts/scaffold" --dest . --answers <arquivo-temporário>`

Saída 0: apague o arquivo temporário num comando só para isso, sem juntar com outro comando, e siga. Qualquer outra: conte à pessoa, em palavras simples, a mensagem do script e pare. Não crie os arquivos à mão.

## 5. Guardar o ponto de partida

Rode `git init -b main`, `git config core.hooksPath .githooks` (liga as verificações que rodam a cada commit; rode-o num comando só para isso, sem juntar com outro), `git add -A` e `git commit -m "Inicia o projeto com o NoCode SDD"`.

- O commit falhou porque o git não sabe quem é a pessoa (a mensagem pede `user.name` e `user.email`): pergunte o nome e o e-mail dela, configure só neste projeto com `git config user.name "<nome>"` e `git config user.email "<e-mail>"`, e repita o commit.
- Qualquer outra falha: explique em palavras simples e pare, dizendo que digitar `/nocode-sdd:setup` de novo nesta pasta retoma daqui.

## 6. Publicar no GitHub

Mostre à pessoa o nome do repositório e se será público ou privado, e peça que confirme. Se ela quiser outro nome ou a outra visibilidade, aceite a nova escolha e mostre de novo para confirmar. Só depois da confirmação rode:

`gh repo create <nome> --<public|private> --source . --push`

- A pessoa não quer publicar agora: diga que o projeto está pronto neste computador, que esta versão do NoCode SDD precisa do projeto no GitHub para entregar as mudanças, e que digitar `/nocode-sdd:setup` de novo nesta pasta retoma a publicação. Pare.
- Falhou porque o nome já existe: diga isso, sugira uma variação do nome e confirme de novo antes de tentar.
- Qualquer outra falha: explique a mensagem em palavras simples e pare, dizendo que `/nocode-sdd:setup` de novo retoma deste passo.

## 7. Verificar

Rode `scripts/check` e mostre que passou. Ele avisa que as verificações próprias do projeto ainda não estão configuradas: explique que isso é esperado antes da primeira mudança.

Depois espere as verificações automáticas do primeiro envio, que são duas (a do projeto e a de segredos): `git rev-parse HEAD` para saber o commit enviado e `gh run list --commit <commit> --json databaseId --jq '.[].databaseId'` para achar as execuções dele, e `gh run watch <id> --exit-status` para aguardar cada uma. Logo após o envio a lista pode vir vazia ou com uma só: espere cerca de dez segundos e tente de novo, até seis vezes, até aparecerem as duas.

Se a lista continuar vazia ou incompleta, ou se `scripts/check` ou a execução falhar: diga à pessoa, em palavras simples, o que já existe (o projeto neste computador e o repositório no GitHub), o que falhou ou não pôde ser confirmado, e que a preparação não terminou. Não dê a preparação como concluída.

- A lista continuou vazia ou incompleta, ou `scripts/check` falhou: digitar `/nocode-sdd:setup` de novo nesta pasta repete esta verificação.
- Alguma das execuções no GitHub falhou: repetir o comando não corrige a causa. Leia o que falhou com `gh run view <id> --log-failed` e conte à pessoa em palavras simples. A falha não vem de nada que ela tenha feito; se a mesma falha se repetir numa nova tentativa, o problema está no NoCode SDD ou no GitHub.

## 8. Encerrar

Diga que o projeto está pronto. Explique que as proteções e as instruções só passam a valer numa sessão aberta depois que os arquivos existem; por isso a pessoa deve abrir uma sessão NOVA na pasta deste projeto. Lá, ela pode digitar `/nocode-sdd:status` para confirmar que as proteções estão ligadas, e pede a primeira mudança digitando `/nocode-sdd:change`, que começa preparando com ela a base técnica do projeto. Não inicie essa mudança nesta sessão. Diga também que as respostas do perfil podem mudar depois, quando o projeto mudar, pelo comando `/nocode-sdd:profile`.
