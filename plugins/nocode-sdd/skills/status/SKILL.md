---
name: status
description: Mostra a situação do projeto no fluxo NoCode SDD. Use quando a pessoa perguntar em que ponto o projeto está, o que falta ou qual é o próximo passo.
---

# Situação do projeto

Este comando conta à pessoa em que ponto o projeto está: o estágio, as mudanças em andamento, o que pede atenção e o próximo passo. Quem lê é alguém que aprova comportamento e evidência, não código. O cálculo é do script do projeto; você só o roda e traduz o relato para linguagem de negócio. Não refaça as contas dele.

Regras que valem do início ao fim:

- Fale em linguagem simples. Identificadores de regra (como K-05 ou K-10), nomes de branch e termos de git (commit, branch, merge, fetch) não vão para a pessoa: diga o que aquilo significa para ela.
- Este comando só lê. Não corrija nada nem inicie nenhuma mudança por conta própria; o que for preciso fazer, diga à pessoa qual comando digitar.
- O aplicativo pode rodar os comandos numa área protegida, que bloqueia algumas leituras e escritas e o acesso à rede (a mensagem costuma dizer que a operação não é permitida, ou que o endereço não pôde ser alcançado). Isso não é falha do passo: avise a pessoa, em uma frase, de que o aplicativo pode pedir a confirmação dela, e rode o mesmo comando de novo fora da área protegida. Costuma acontecer com a consulta ao GitHub do script do projeto e com a consulta à versão publicada do passo 2. Nunca peça à pessoa que rode um comando no lugar disso.

## 1. Projeto

Rode `scripts/status --sessao ${CLAUDE_SESSION_ID}` na pasta da sessão. Ele imprime blocos de título fixo, separados por linha em branco: Projeto, Pasta principal, Proteções nesta cópia, Mudanças em andamento, Verificações agora, Adiamentos e Próximo passo.

- O script não existe nesta pasta: se há `AGENTS.md` e `scripts/checks/guard`, o projeto é anterior a esta versão do NoCode SDD. Diga isso e sugira `/nocode-sdd:update`. Se não há nada disso, a pasta não é um projeto NoCode SDD: sugira `/nocode-sdd:setup`, numa pasta vazia. No projeto anterior a esta versão, siga para o passo 2 (a versão do plugin interessa justamente a quem vai atualizar) e depois relate, sugerindo `/nocode-sdd:update`. Só na pasta que não é projeto, pare aqui.
- O script saiu com saída 1 e a frase de que não achou o perfil nem os checks (a pasta não é um projeto NoCode SDD): é o caso "não é um projeto NoCode SDD" acima; sugira `/nocode-sdd:setup`, numa pasta vazia, e pare aqui.
- O script saiu com erro de uso (saída 2), o que acontece quando o identificador da sessão não está disponível: rode de novo sem `--sessao` e diga, no relato, que não deu para conferir se o protocolo foi carregado nesta sessão.
- O bloco Pasta principal diz que não consultou o GitHub por causa da área protegida (a frase começa por "não consultei o GitHub agora" e cita a falha ou o limite de tempo): rode de novo fora da área protegida, com o mesmo comando. Se a segunda tentativa também não consultar, siga e diga à pessoa que a comparação com o GitHub não foi feita.

## 2. Plugin

Rode `claude plugin list --json` e leia a versão instalada do `nocode-sdd` e a versão e a origem do superpowers em uso. Se não conseguir ler algum dado, diga qual.

Depois rode `"${CLAUDE_PLUGIN_ROOT}/scripts/published-version"`. Se a versão publicada for mais nova que a instalada, diga isso e sugira `/nocode-sdd:update`. Compare número a número, da esquerda para a direita (0.2.12 é mais nova que 0.2.9), não como texto. Se o comando sair sem versão, rode-o uma vez de novo fora da área protegida (o script não diz a causa da falha, então a área protegida pode ser ela); se ainda sair sem versão, diga que não comparou com a versão publicada, sem apontar causa.

Depois rode `"${CLAUDE_PLUGIN_ROOT}/scripts/kit-update" plan --dest <pasta principal do projeto>` (a primeira linha de `git worktree list`, escrita por extenso no lugar do marcador, sem `~` nem variável, e entre aspas simples se tiver algo além de letras, dígitos e `/ . _ -`; é só leitura, não grava nada). Rode-o sozinho na linha, sem nada antes nem depois (nem `;`, `&&`, `|`, `2>&1` ou `echo $?`): o plugin recusa o comando acompanhado, e o código de saída já vem no resultado. Se a saída não começar por `Nada muda.`, há atualização das proteções para este projeto: diga isso e sugira `/nocode-sdd:update`. Se começar por `Nada muda.`, não há; os blocos que vierem depois ("Arquivos que não são do kit" ou "Entradas do carimbo ignoradas") conte à pessoa em uma frase. Se o comando sair com saída 1, isso não é falha do status: relate a frase que ele imprimiu (a pasta não é um projeto NoCode SDD, um arquivo é link simbólico, ou o projeto está num kit mais novo que o plugin instalado, e então a frase pede a atualização do plugin).

## 3. Relato

Conte à pessoa, nesta ordem:

1. O que pede a atenção dela: proteção desligada, sessão sem o protocolo do projeto, verificação que reprova, pasta principal atrás do GitHub, versão nova do plugin, atualização das proteções. Para cada item, diga o que significa para ela e o que fazer, usando o que o script e o passo 2 trouxeram.
2. O gitleaks ausente da máquina entra na situação, como recomendação, e não como alerta: diga que a varredura de segredos antes de gravar fica mais limitada sem ele e como instalar, nas palavras do próprio script.
3. A situação: o estágio do projeto, as mudanças em andamento (cada uma com o ponto em que está) e os adiamentos, com as datas em que vencem.
4. O próximo passo, que é o do script.

Sobre as verificações: o bloco Verificações agora cobre só as verificações que não rodam os comandos do projeto (os testes não foram rodados pelo status, então "tudo confere" não quer dizer que os testes passam). As linhas que começam por `AVISO:` são avisos que não reprovam; as outras reprovam.

Não invente o que o script não disse: um bloco que ele não conseguiu montar vira "não consegui ler esta parte", e o que nenhum comando informou fica de fora. Se nada pede atenção, diga isso logo no começo. Na fala, identificadores de regra e nomes de branch ficam de fora: conte o efeito, não o código.
