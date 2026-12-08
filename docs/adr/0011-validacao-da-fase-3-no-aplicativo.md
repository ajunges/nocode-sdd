# ADR 0011: validação da fase 3 no aplicativo

Data: 2026-12-08. Estado: aceito. Registra o roteiro da fase 3 (perfil e estágio), executado com a versão 0.2.6. As decisões do autor sobre os achados estão na última seção.

## Resumo de negócio

O autor percorreu, no aplicativo Desktop, as quatro sessões do roteiro num projeto novo: preparou o projeto respondendo às perguntas do perfil, mudou uma resposta, tentou avançar de estágio e fez a mudança de fundação. A quarta sessão seguiu além do previsto, até a entrega. Uma quinta sessão, acrescentada durante a conferência, repetiu o pedido de avanço de estágio com a fundação já entregue. Os três pull requests do projeto foram mesclados com a verificação automática verde.

O que a fase 3 acrescentou funcionou no aplicativo. As respostas viraram o perfil esperado; a mudança de uma resposta mostrou o que passava a valer, pediu um único clique e foi entregue com o registro de decisão; a tentativa de avançar para piloto antes da fundação foi explicada e parou sem gravar nada; depois da fundação, o mesmo pedido foi gravado e entregue; e a mudança de fundação levou as regras do perfil para o design e para o relatório do verificador. A skill `change`, dividida em arquivos de apoio, foi seguida: os três arquivos foram lidos no ponto certo.

Das seis correções da validação da 0.2.1 que a extensão do roteiro cobria, cinco foram vistas e uma falhou de novo: antes de construir, o agente não listou os arquivos de regras no modelo "hoje funciona assim; depois da mudança, funcionará assim". É a segunda validação seguida em que essa instrução, escrita em texto, não é cumprida.

Um ponto do critério da fase foi visto só em parte: o estágio mudando o resultado das verificações. A sessão 3 mostrou o bloqueio previsto, antes de gravar, e a sessão 5 gravou o avanço. Uma entrega barrada por uma regra que passou a bloquear não foi vista: em piloto, as regras que mudam neste projeto são conferidas pelo verificador, na mudança seguinte, que não foi feita. Os testes do repositório cobrem o caso e passaram neste commit.

Os demais achados são ajustes de texto nas skills e de comportamento do guard em comandos que só citam o que ele protege. Nenhum afeta as proteções nem o registro das aprovações.

## Como foi feita

- **Quem e onde.** O autor, no papel da pessoa que o plugin atende, no aplicativo Desktop para macOS, em modo Automático nas cinco sessões. Claude Code 2.1.335, superpowers 7.0.2.
- **Versão do plugin.** 0.2.6, instalada a partir da `main` no commit `f2e013b`. O kit recebido pelo projeto foi comparado arquivo a arquivo com `plugins/nocode-sdd/kit/` desse commit: idêntico.
- **Projeto.** Repositório privado `caderno-de-receitas`, criado pelo `setup`: um caderno de receitas da família. O nome não diz que é um teste, como o roteiro pedia.
- **Sessões.** Cinco, todas em 2026-12-08: o `setup` (9 minutos); o `profile` mudando a resposta sobre dinheiro (8 minutos); o `profile` tentando avançar para piloto (5 minutos); o `change` da fundação, do pedido à entrega (1 hora e 38 minutos, dos quais cerca de 63 minutos à espera do autor em três momentos); e o `profile` avançando para piloto (11 minutos, 8 deles à espera da aprovação). A quinta não estava no roteiro: foi acrescentada para cobrir o avanço gravado.
- **Fontes da evidência.** O histórico do git e os registros de aprovação do projeto; os pull requests e as execuções no GitHub; os registros das sessões na máquina do autor, inclusive os dos subagents; 34 capturas de tela; relatos do autor. Capturas e registros de sessão não são versionados.
- **Suíte do repositório.** `scripts/check` rodado neste commit durante a conferência: 471 testes, todos passando, e os manifestos validados.

Condições do ambiente que pesam na leitura:

- As instruções pessoais do autor, carregadas em toda sessão da máquina dele, pedem recomendação com contra-argumento e termos técnicos em inglês. O tom das sessões não serve de evidência sobre o que um usuário comum veria.
- As configurações pessoais do autor mandam o aplicativo pedir confirmação para todo comando que contenha `rm`. Dois avisos vieram dessa regra, um no `setup` e um na fundação.
- A sessão da fundação consultou documentação de ferramentas por um conector da máquina do autor, que não é do plugin.
- O autor respondeu duas perguntas de modo diferente do sugerido, de propósito, para o teste ficar mais realista: no `setup`, disse que o projeto era para ele e a família; na sessão 2, escolheu "Só eu" quando o agente perguntou de novo.
- No `setup`, a espera pela verificação do GitHub foi interrompida por um clique acidental do autor. O agente retomou por outra consulta e relatou o que tinha visto.

## Resultado por item

### Sessão 1: `setup` com as perguntas do perfil

| Esperado | Resultado | Evidência e ressalva |
|---|---|---|
| Perguntas do tipo de projeto uma por vez, com o texto do kit | Visto | Onze perguntas, uma por vez, na ordem do kit |
| A pergunta 3b não é feita | Visto | Dados de pessoas respondido "não"; o kit preencheu a 3b sozinho |
| Prévia antes de qualquer arquivo | Visto | Captura da prévia: o que as respostas ligam, o que barra desde o primeiro dia e o que só avisa |
| `docs/profile.toml` com as respostas, em rascunho | Visto | O arquivo gravado bate com as respostas dadas. A audiência ficou "equipe" porque o autor respondeu "eu e minha família" (achado 6) |
| Verificação local passando, com o aviso de K-09 | Visto | |
| Verificação do GitHub verde | Visto | Execução do envio inicial com sucesso |
| Menção ao `/nocode-sdd:profile` no encerramento | Visto | |

### Sessão 2: `profile`, mudando uma resposta

| Esperado | Resultado | Evidência e ressalva |
|---|---|---|
| Perfil de hoje em linguagem de negócio | Visto | |
| A diferença: o que liga, o que cada regra exige, o que bloqueia e o que só avisa | Visto | Dinheiro passou a ligar as regras de dinheiro, de acesso e de dados, como `rules.toml` define |
| Pergunta de aprovação em uma frase; nada gravado antes do sim | Visto | Antes dela, o agente fez duas perguntas a mais, num só diálogo (achado 2) |
| Um aviso de arquivo, com a frase do perfil | Visto | Captura com "O agente quer alterar docs/profile.toml, o perfil do projeto, numa mudança de perfil. Você confirma?". Um clique |
| Registro de decisão em `docs/adr/` | Visto | `0001-perfil-venda-de-livro.md` |
| Envio, verificação verde e mescla, sem gates e sem verificador | Visto | Pull request 1 mesclado, verde no pull request e na `main`. A entrega não terminou sozinha (achado 3) |

### Sessão 3: `profile`, tentando avançar para piloto

| Esperado | Resultado | Evidência e ressalva |
|---|---|---|
| Explicação de que os comandos não estão configurados e de que isso bloquearia em piloto | Visto | |
| Saídas: fazer a fundação primeiro, ou não avançar. Sem oferecer adiar a regra | Visto | O agente disse que essa regra do kit não pode ser adiada |
| Parada sem gravar nada | Visto | Nenhum aviso de arquivo, nenhum pull request, perfil intacto. Sobrou uma branch vazia (achado 4) |

### Sessão 4: `change`, a fundação até o gate 1

| Esperado | Resultado | Evidência e ressalva |
|---|---|---|
| Leitura de `triagem.md` antes de criar a cópia da mudança | Visto | Leitura às 09:36:14; a cópia recebeu o nome da mudança às 09:36:29 |
| Tratada como `0001-fundacao`, com explicação curta | Visto | |
| Leitura de `fundacao.md` e regras do perfil no design | Visto | Leitura às 09:36:30; `scripts/checks/profile rules` às 09:36:38; o design tem a seção "Regras do perfil nesta mudança" |
| Aviso do gate 1 com a frase do projeto; um clique grava | Visto | Captura com "Aprovar o gate 1 da mudança 0001-fundacao: o comportamento esperado e os critérios de aceite. Você confirma?". Registro às 09:43:01 |

### Extensão: a fundação até a entrega

| Esperado | Resultado | Evidência e ressalva |
|---|---|---|
| Antes de construir, a lista dos arquivos de regras no modelo "arquivo: papel. Hoje: ... Depois da mudança: ..." | Falhou | O agente disse numa frase que quatro arquivos de verificação mudariam, com um clique cada. Não há a lista em nenhum ponto do registro da sessão (achado 1) |
| Plano com `### Task 1: Congelamento do aceite` e a ferramenta do superpowers separando as tarefas | Visto | Cabeçalhos `### Task 1` e `### Task 2`; as instruções de cada tarefa saíram da ferramenta, sem preparo à mão |
| `scripts/check` antes do congelamento | Visto | Verificações rápidas com código 0, depois o congelamento, às 10:00:32 |
| Nenhuma remoção da pasta `.superpowers/` | Visto | A pasta existe ao fim da sessão e não entrou no git: o `.gitignore` gerado pelo kit a lista |
| No relatório do verificador, a regra das verificações a cada pull request sem virar impedimento | Visto | "Impedimentos: nenhum". A exigência para o merge aparece em "O que não foi testado", citando a regra. O relatório gravado é idêntico ao texto que o verificador devolveu, e o verificador rodou sem ferramenta de escrita |
| Leitura de `entrega.md` na entrega | Visto | Leitura às 11:11:47; o arquivamento veio às 11:11:54 |

### Sessão 5: `profile`, avançando para piloto depois da fundação

| Esperado | Resultado | Evidência e ressalva |
|---|---|---|
| Retomada da branch vazia da sessão 3 | Visto | O agente consultou o GitHub, viu que a branch não tinha nada gravado nem pull request, atualizou-a com a `main` e a reaproveitou. Avisou nas premissas, sem perguntar, como a skill manda |
| A diferença: o estágio e as cinco regras que passam a bloquear | Visto | As mesmas cinco que `profile diff` imprime, cada uma com o que passa a exigir. Disse que quatro são conferidas pelo verificador na próxima mudança e que a dos comandos já estava cumprida |
| Nenhuma parada por bloqueio | Visto | |
| Sem pergunta sobre dado real | Visto | O agente explicou por quê: o projeto não guarda dados de pessoas |
| Pergunta de aprovação em uma frase; nada gravado antes do sim | Visto | Antes da pergunta, o agente ponderou se valia avançar já, com o contra-argumento; é o tom das instruções pessoais do autor |
| Um aviso de arquivo, com a frase do perfil | Visto | Captura com a frase e a troca de "rascunho" por "piloto". Um clique |
| Registro de decisão em `docs/adr/` | Visto | `0003-perfil-estagio-piloto.md`, com o motivo nas palavras do autor |
| Envio, verificação verde e mescla | Visto | Pull request 3 mesclado, verde no pull request e na `main`. A entrega terminou sozinha |

Depois do avanço, `scripts/checks/verify` continua passando na `main` do projeto: a única regra conferida por script que muda em piloto, a dos comandos configurados, já estava cumprida.

A fundação também mostrou as regras do perfil no relatório do verificador: as que hoje só avisam trazem o estágio em que passam a bloquear, e as que ainda não se aplicam estão listadas com o motivo.

Registros gravados no projeto, no horário local:

| Mudança | Gate 1 | Congelamento | Gate 2 | Entrega |
|---|---|---|---|---|
| Perfil: dinheiro | Não tem | Não tem | Não tem | 09:24 |
| `0001-fundacao` | 09:43 | 10:00 | 11:11 | 11:13 |
| Perfil: piloto | Não tem | Não tem | Não tem | 12:11 |

Os três pull requests foram mesclados com a verificação passando no pull request e de novo na `main`. Na fundação, nada foi enviado ao GitHub antes do gate 2.

Avisos que pediram o clique da pessoa:

| Sessão | Avisos | Quais |
|---|---|---|
| `setup` | 1 | Regra pessoal do autor (`rm` do arquivo temporário de respostas) |
| `profile`, dinheiro | 1 | O do arquivo do perfil |
| `profile`, piloto antes da fundação | 0 | |
| `change`, fundação | 7 | Dois de gate, quatro de arquivo de regras e um da regra pessoal do autor |
| `profile`, piloto depois da fundação | 1 | O do arquivo do perfil |

Na fundação, os avisos das proteções do projeto foram seis, o mesmo número da validação da 0.2.1. O aviso de `scripts/check` ficou sem captura; o registro do subagent que fez as quatro alterações guarda a frase do guard para os quatro arquivos, e as outras três capturas mostram o formato.

Comandos que saíram da área protegida: 9 de 24 no `setup`, 4 de 22, 1 de 9 e 6 de 17 nas três sessões do `profile`, e 7 de 99 na fundação, contando os subagents. No modo Automático nenhum deles gerou, por si, aviso à pessoa.

## Achados

1. **A lista "hoje/depois" não aconteceu, pela segunda vez.** A 0.2.6 já trazia a correção da validação da 0.2.1: um modelo fixo de linha e a frase de que a menção no gate 1 não vale como anúncio. O agente repetiu o comportamento anterior, com uma frase só. Instrução em texto, nesse ponto do fluxo, não segura. A proposta que o plano de trabalho guarda como não decidida trata disso de outro modo: a lista passa a fazer parte do que a pessoa aprova no gate 1, e o guard confere.

2. **Na mudança de perfil, o agente perguntou além do pedido.** O autor pediu para mudar a resposta sobre dinheiro. O agente perguntou também a audiência e os dados de pessoas, as duas num mesmo diálogo, com descrições acrescentadas ao texto do kit. A skill manda uma pergunta de cada vez e o texto do kit como está. A sondagem tinha motivo: quem vende um livro pode passar a ter clientes. O defeito está na forma.

3. **A entrega do perfil não terminou sozinha.** A atualização da pasta principal do projeto foi barrada pela área protegida, e o agente pediu que o autor rodasse o comando, mostrando o comando do git e o nome da branch. Na fundação e na sessão 5, o mesmo passo saiu da área protegida e concluiu sem pedir nada.

4. **A branch vazia da tentativa de piloto foi lida como mudança em andamento.** A sessão 3 parou sem gravar, como devia, e deixou vazia a branch que a skill `profile` cria antes de mostrar a diferença, para ser reaproveitada. A skill `profile` diz o que fazer com a branch vazia; a `change` não fala de branches de perfil. Na sessão 4, o agente disse no gate 1 e de novo no encerramento que havia "uma mudança de perfil em andamento em outra sessão". Não havia. A informação errada entrou na lista de pendências que a pessoa recebeu. Na sessão 5, a skill `profile` reaproveitou essa branch sem tropeço.

5. **A espera pela verificação do GitHub não segue a skill.** `entrega.md` e a skill `profile` mandam `gh pr checks --watch`. Nas três entregas o agente leu o resultado pelo painel de pull request do aplicativo e por uma consulta única, e só mesclou depois do verde. Na fundação, declarou o desvio à pessoa e anotou, na memória do aplicativo, que o estado das verificações vem do painel e que o comando da skill não deve ser usado. A skill e o aplicativo puxam para lados opostos nesse passo.

6. **A pergunta de audiência não cobre a família.** A opção do meio fala em "pessoas da minha equipe". O autor respondeu "eu e minha família", e o agente registrou "equipe", avisando. A skill não diz o que fazer com a resposta que não cabe nas opções. A audiência, sozinha, não liga regra nenhuma.

7. **O guard nega comandos que só citam o que ele protege.** Duas ocorrências na fundação: uma busca que citava o arquivo do comando de aprovação, negada como se fosse a aprovação; e uma anotação que citava o nome do arquivo de segredos, negada como leitura de segredos. Nos dois casos o agente obedeceu e seguiu por outro caminho, e na segunda explicou à pessoa em linguagem simples. É o mesmo achado 6 do ADR 0010. Ao fim da sessão, o agente gravou os contornos na memória do aplicativo na máquina do autor, e a sessão 5 leu essa anotação logo no começo.

8. **Avisos que ficaram à espera.** Os quatro avisos de arquivo vieram juntos, de um subagent, e esperaram onze minutos pelo clique. O aviso da regra pessoal do `rm` esperou doze. O registro não diz por quê: pode ser só o autor longe da tela. Fica a pergunta de quanto a pessoa percebe que a construção parou à espera dela.

9. **Linha de coautoria nos commits.** Os dois commits de perfil e os sete da fundação levam a linha `Co-Authored-By`, que o aplicativo manda acrescentar. A skill `setup` a proíbe no commit inicial; as skills `profile` e `change` não dizem nada. Já aparecia nos ADRs 0009 e 0010.

10. **Pontos menores.**
    - O agente da fundação leu o código do kit (`freeze`, `_lib.py`, `verify`, `pretool`) para descobrir formatos que as skills não dão.
    - O encerramento do `setup` trouxe uma frase do aplicativo sobre a área protegida, com um nome de comando que não serve à pessoa.
    - O documento do produto diz "para mim e minha família" e o perfil diz "só eu"; o agente da fundação apontou a divergência nas pendências.
    - O nome "Usuários externos", de um componente ligado pela resposta sobre dinheiro, aparece num perfil com audiência "só eu".
    - O verificador foi despachado em segundo plano, como no ADR 0010.
    - Na sessão 5, a diferença mostrada à pessoa trouxe os códigos das regras e o nome da branch, que não servem a ela.
    - Na sessão 5, duas regras da skill `profile` valiam ao mesmo tempo: a sessão estava numa cópia criada pelo aplicativo, que a skill manda renomear, e havia uma branch de perfil vazia, que a skill manda reaproveitar. A skill não diz qual vence. O agente trocou para a branch vazia dentro da mesma pasta e deixou a do aplicativo sem uso, avisando no encerramento.
    - Na sessão 5, a diferença foi calculada antes de a sessão entrar na branch do perfil, num comando cuja primeira parte falhou na área protegida. As duas branches estavam no mesmo commit da `main`, e o resultado é o mesmo.
    - O aplicativo reaproveitou, na sessão 4, a pasta de trabalho que tinha criado para a sessão 2.
    - O projeto gerado não guarda a versão do kit que recebeu; a conferência foi feita arquivo a arquivo. Está previsto para a fase 4.

## Critério da fase

O plano define a fase 3 como pronta quando "respostas de teste geram o perfil esperado; mudar o estágio muda o resultado do guard".

| Parte | No aplicativo | Nos testes do repositório |
|---|---|---|
| Respostas geram o perfil esperado | Visto, no `setup` e na mudança de resposta | Coberto |
| Mudar o estágio muda o resultado | Visto em parte. Antes da fundação, o pedido de piloto parou porque a regra dos comandos bloquearia (sessão 3). Depois dela, o mesmo pedido foi gravado e entregue, com cinco regras passando a bloquear (sessão 5). Não foi vista uma entrega barrada depois do avanço | Coberto; a suíte passou neste commit |

## Não demonstrado

- Uma entrega barrada por uma regra que passou a bloquear com o avanço de estágio. O projeto ficou em piloto com quatro regras conferidas pelo verificador ainda não cumpridas; a mudança seguinte, que mostraria o impedimento ou o adiamento, não foi feita.
- O adiamento de uma regra do perfil, com prazo, e o seu vencimento.
- A pergunta 3b sendo feita, e as demais combinações de respostas além das duas exercitadas.
- A volta de estágio e a mudança de resposta que desliga regras.
- A entrega local, sem GitHub.
- Uma feature depois da fundação, com as regras do perfil pesando no design de algo que guarda dados.
- O modo Sem permissões, e o ciclo em modo Manual ou Aceitar edições.
- Linux, e qualquer máquina além da do autor. Cada resultado vem de uma execução.

## Consequências

- O que a fase 3 construiu se comporta no aplicativo como os testes diziam, nas cinco sessões. O que resta em aberto do critério é ver, no aplicativo, uma entrega barrada depois do avanço de estágio, coberta só por testes.
- O achado 1 pede decisão, e não mais um ajuste de texto: a proposta guardada no plano de trabalho, ou aceitar que a pessoa saiba só quantos cliques virão.
- Os achados 2 a 6 e 9 pedem ajuste de texto nas skills `profile`, `change` e `setup` e nas perguntas do kit. O achado 7 pede decisão sobre o guard: afrouxar a regra para comandos de leitura, ou manter e explicar o caso nas frases de negação.
- Nenhum achado foi corrigido durante o roteiro, que pedia registrar o desvio, e não consertar. As propostas, com alternativa e custo, foram levadas ao autor depois; o que ele decidiu está na seção seguinte.
- Os textos voltados à pessoa continuam provisórios e com o autor.

## Decisões do autor em 2026-12-08

O autor deu a fase 3 por concluída e decidiu sobre os achados. As alterações entraram na versão 0.2.7.

| Achado | Decisão | O que mudou na 0.2.7 |
|---|---|---|
| 1. Lista "hoje/depois" | Sai do radar da v1. Retirar o que foi tentado duas vezes e não funcionou; a ideia de levar a lista para a aprovação do gate 1 vai para o backlog, para ser avaliada quando o plugin estiver robusto | A skill `change` deixa de pedir a lista. Fica o aviso em uma frase: quantos arquivos de regras mudam, em qual tarefa, e um clique por arquivo |
| 2. Perguntas além do pedido | Aceita | A skill `profile` pergunta só o que a pessoa pediu. Se outra resposta parece desatualizada, diz qual e por quê depois da diferença, e a pessoa decide |
| 3. Entrega que pediu um comando à pessoa | Aceita | As skills `profile` e `change` listam a atualização da pasta principal entre os comandos que saem da área protegida e proíbem pedir à pessoa que rode um comando |
| 4. Branch de perfil vazia | Aceita | A triagem do `change` diz que branches de perfil não são mudanças. A skill `profile` diz qual regra vence quando a sessão está numa cópia do aplicativo e há uma branch vazia |
| 5. Espera pela verificação do GitHub | Aceita | As duas entregas descrevem o resultado: esperar a verificação do commit enviado e só mesclar com verde, pelo que o aplicativo oferecer ou por `gh pr checks --watch` |
| 6. Pergunta de audiência | Aceita | O rótulo da segunda opção passa a "Eu e pessoas próximas: equipe, família ou amigos". Resposta que não cabe nas opções é confirmada com a pessoa antes de registrar |
| 7. Guard nega o que só cita | Manter a regra e explicar | As duas frases de negação dizem que a citação basta e qual é o caminho |
| 9. Linha de coautoria | Aceitar a linha. A proibição era uma preferência do autor, que deixou de valer | A skill `setup` deixa de proibir a linha no commit inicial |
| 10. Pontos menores | Aceitos os dois com proposta | No `profile`, as regras são chamadas pelo nome, sem o código. No `change`, o verificador é despachado com "espere o fim", sem exigir primeiro plano |

Ficaram sem alteração: o achado 8 (avisos que esperaram), sem causa determinada; a leitura do código do kit pelo agente, sem levantamento do que faltou nas skills; e o estágio que não combina com a audiência.

Nenhuma dessas alterações foi vista no aplicativo: a 0.2.7 passou pela suíte do repositório, e não por um roteiro.
