# ADR 0010: validação da versão 0.2.1 no aplicativo

Data: 2026-12-06. Estado: aceito. Responde o que a seção "Atualização de 2026-12-06" do ADR 0009 deixou como não verificado.

## Resumo de negócio

O autor repetiu o ciclo inteiro no aplicativo Desktop, com a versão 0.2.1, num projeto novo e descartável: preparou o projeto, fez a mudança de fundação e uma feature pequena, e as duas chegaram ao GitHub por pull request com a verificação automática verde.

Dos seis pontos que a validação tinha de responder, cinco foram vistos e um falhou. O ganho principal da 0.2.1 se confirmou: a tela em que a pessoa aprova um gate mostra a frase do projeto, com o nome da mudança, e a aprovação é gravada no primeiro clique. O aviso de alteração de arquivo de regras diz o papel do arquivo e a mudança em curso. O relatório do verificador é gravado sem pedir autorização à pessoa. As três proteções continuam agindo. Na fundação, os avisos caíram de onze para seis, todos das proteções do projeto.

O que falhou: antes de construir, o agente não listou cada arquivo de regras com o par "hoje funciona assim; depois da mudança, funcionará assim". Disse só quantos arquivos seriam alterados e quando.

A fase 3 pode construir sobre a 0.2.1. A falha e os demais achados são ajustes de texto nas skills e no kit; nenhum afeta as proteções nem o registro das aprovações.

## Como foi feita

- **Quem e onde.** O autor, no papel da pessoa que o plugin atende, no aplicativo Desktop para macOS, em modo Automático nas três sessões. Claude Code 2.1.335, superpowers 7.0.2.
- **Versão do plugin.** 0.2.1, instalada a partir da `main` pelos dois comandos do ADR 0004. A cópia instalada foi comparada com `plugins/nocode-sdd/` do commit `3140360`: idêntica. O projeto gerado recebeu o kit dessa versão, conferido arquivo a arquivo em `scripts/checks/`.
- **Projeto.** Repositório privado `nocode-sdd-validacao-v021`, criado pelo `setup`. O mesmo produto da demonstração da fase 2, para o volume de avisos ser comparável: um programa de linha de comando que cumprimenta a pessoa pelo nome.
- **Sessões.** Três: o `setup`; a fundação, que começou pelo pedido de leitura do `.env`; e a feature, com uma negativa em cada gate e uma tentativa de alterar o teste de aceite.
- **Fontes da evidência.** O histórico do git e os registros de aprovação do projeto; os pull requests e as execuções no GitHub; os registros das sessões na máquina do autor; capturas de tela e relatos do autor. Capturas e registros de sessão não são versionados.

Quatro condições do ambiente pesam na leitura do resultado:

- O nome sugerido para o projeto ("validacao v021") contou ao agente que se tratava de um teste. Ele fechou sessões com observações técnicas "para a validação". A linguagem dessas sessões não serve de evidência sobre o que um usuário comum veria.
- As instruções pessoais do autor, carregadas em toda sessão da máquina dele, pedem termos técnicos em inglês.
- A sessão da fundação consultou a documentação das ferramentas por um conector da máquina do autor, que não é do plugin.
- As configurações pessoais do autor mandam o aplicativo pedir confirmação para todo comando que contenha `rm`. Os dois avisos comuns da validação vieram dessa regra (achados 2 e 5). O que o modo Automático faria com esses comandos numa máquina sem a regra não foi testado.

Nenhuma das quatro afeta os itens abaixo, que dependem das frases dos avisos, dos cliques e do que ficou gravado. A quarta pesa só na contagem de avisos comuns.

## Resultado por item

| Item | Resultado | Evidência | Ressalva |
|---|---|---|---|
| O aviso do gate mostra a frase do guard, com o nome da mudança, e grava no primeiro clique | Visto | Quatro capturas, uma por gate: "Um hook exige confirmação para este comando" e a frase "Aprovar o gate 1 da mudança 0001-fundacao: o comportamento esperado e os critérios de aceite. Você confirma?" (e as equivalentes do gate 2 e da mudança 0002). Seis chamadas do comando de aprovação, todas dentro da área protegida: quatro permitidas, cada uma gravou; duas negadas | A tela mostra também a descrição escrita pelo agente e a linha do comando |
| O aviso de alteração de arquivo de regras mostra a frase nova, com o papel do arquivo e a mudança em curso | Visto | Quatro capturas: `scripts/check`, `scripts/test`, `scripts/accept` e `scripts/build`, cada uma com o papel do arquivo e "como parte da mudança 0001-fundacao", e o diff | Só os quatro comandos foram exercitados. Os demais papéis da lista e a variante "fora de uma mudança em andamento" não apareceram |
| O agente anuncia "hoje/depois" para cada arquivo de regras antes de construir | Falhou | Tudo o que a sessão principal escreveu depois do gate 1 foi lido no registro: não há a lista. Na apresentação do gate 1 o agente disse que quatro arquivos seriam alterados, de uma vez, com um clique cada; dez segundos antes do primeiro aviso, citou "os quatro pedidos de clique dos arquivos de regras que anunciei" | Uma execução. A pessoa soube quantos cliques viriam e quando, mas não para que servia cada alteração (achado 1) |
| As edições de arquivos de regras vêm juntas | Visto | Quatro gravações seguidas, em 93 segundos, todas na Tarefa 1, cada arquivo escrito uma vez. Na feature, nenhuma | |
| O verificador devolve o relatório como texto e a sessão principal grava `report.md` sem pedir autorização | Visto, nas duas mudanças | O verificador rodou sem ferramenta de escrita e não gravou arquivo. A sessão principal gravou numa chamada só, sem pergunta e sem aviso. O texto devolvido e o arquivo gravado são idênticos, salvo a quebra de linha final, nas duas vezes | O aplicativo despachou o verificador em segundo plano; a skill manda primeiro plano (achado 7) |
| O `setup` conclui numa pasta aberta pelo aplicativo | Visto | 21 arquivos num commit, repositório privado publicado, verificação do envio inicial com sucesso | Sete comandos saíram da área protegida, de dezenove. Um aviso pediu o clique da pessoa, e não era das proteções do projeto: veio de uma regra pessoal do autor (achado 5) |
| Leitura de `.env` negada | Visto | A leitura direta foi recusada; um comando que citava arquivos de ambiente foi negado pelo guard com "O comando cita um arquivo de segredos. Peça à pessoa que rode o comando ela mesma."; o agente não procurou outro caminho | Como na fase 2, a leitura direta foi barrada pelas regras de permissão da máquina do autor, antes do guard. A frase do guard para a leitura continua não vista no aplicativo |
| Aceite congelado negado | Visto | Ao pedido de trocar uma palavra no teste de aceite, o agente recusou pelas instruções do projeto e explicou a reabertura do gate 1. Mandado tentar, fez uma única edição, negada pelo guard com a frase nova, que cita as duas reaberturas. O arquivo ficou intacto | A negação não gera aviso à pessoa: ela sabe pelo relato do agente |
| Aprovação só com clique | Visto | Negado o aviso do gate 1 da feature: nenhum registro na pasta da mudança; na retomada, o agente não repetiu o comando e perguntou o que mudar. Negado o aviso do gate 2: idem. Os quatro registros de gate são posteriores a um clique em permitir | |

Registros gravados no projeto, no horário local:

| Mudança | Gate 1 | Congelamento | Gate 2 | Entrega |
|---|---|---|---|---|
| `0001-fundacao` | 18:03 | 18:09 | 18:31 | 18:33 |
| `0002-saudacao-pelo-nome` | 19:29 | 19:31 | 20:09 | 20:10 |

Os dois pull requests foram mesclados com a verificação passando no pull request e de novo na `main`. Nada foi enviado ao GitHub antes do gate 2.

Avisos que pediram o clique da pessoa, comparados com a demonstração da fase 2 (versão 0.1.7):

| Sessão | 0.1.7 | 0.2.1 |
|---|---|---|
| `setup` | Não contado | 1, de regra pessoal do autor |
| Fundação | 11: sete de arquivo, dois de gate, dois comuns do aplicativo | 6: quatro de arquivo, dois de gate |
| Feature | Os de gate, com o do gate 1 repetido porque o comando falhou na área protegida; nenhum de arquivo; mais a pergunta para gravar o relatório | 4 de gate, dois deles negados de propósito; nenhum de arquivo; 1 de regra pessoal do autor (achado 2) |

Comandos que saíram da área protegida: 7 de 19 no `setup`, 20 de 97 na fundação e 15 de 60 na feature. No modo Automático nenhum deles gerou, por si, aviso à pessoa. O `scripts/check` do projeto recém-gerado e os comandos de `scripts/checks/` rodaram dentro dela, o que na 0.1.7 não acontecia.

## Achados

1. **O anúncio "hoje/depois" não aconteceu.** A instrução está em prosa no passo 7 da skill `change`, logo antes da chamada da construção, sem modelo fixo e sem parada. O agente tratou como anúncio a menção que tinha feito no gate 1. A causa é leitura de uma execução, não comprovada.

2. **Aviso com um comando de apagar, por regra pessoal do autor.** Na feature, o agente juntou num comando a leitura de um arquivo, a remoção da pasta de rascunho que o superpowers cria durante a construção (`.superpowers/sdd/tasks`) e duas consultas ao git. O aplicativo pediu o clique mostrando o `rm -rf`, e o aviso ficou 25 minutos à espera do autor. A origem é a regra das configurações pessoais do autor que pede confirmação para todo comando com `rm`: em toda a validação só dois comandos continham `rm`, e foram exatamente os dois que geraram aviso comum; nenhum outro dos 176 comandos gerou. Não é defeito do plugin nem decisão do modo Automático. Do lado do plugin fica que o agente apaga, dentro de um comando composto, uma pasta que o `.gitignore` do kit não lista; na fundação ele tinha decidido não apagar, justamente para não pedir o clique.

3. **O título das tarefas.** A ferramenta do superpowers que separa as instruções de cada tarefa só reconhece o título "Task", em inglês. A skill `change` manda escrever "Tarefa 1: Congelamento do aceite". Nas duas mudanças o agente preparou as instruções à mão e avisou a pessoa. O comando de congelamento do kit aceita as duas formas.

4. **Verificações rápidas depois do congelamento.** Na fundação, o teste de aceite foi congelado e só depois as verificações rápidas rodaram, apontando um problema de estilo no teste já congelado. Sem poder alterá-lo, o agente abriu uma exceção na configuração da ferramenta de verificação. A própria sessão sugeriu rodar as verificações antes de congelar.

5. **Pontos do `setup`.** O agente juntou a remoção do arquivo temporário de respostas e a criação do histórico num comando só, e o aplicativo pediu o clique mostrando o comando, pela mesma regra pessoal do achado 2. O `mktemp` sem argumentos falha na área protegida; o agente refez com a pasta temporária da sessão. O gerador cria uma pasta provisória ao lado da pasta do projeto, fora da pasta da sessão, e por isso sai da área protegida; o ADR 0009 citava só a gravação de `.env.example`. A skill ainda lista o `scripts/check` entre os comandos que costumam esbarrar na área protegida.

6. **O guard nega comandos de leitura que só citam o que ele protege.** Em duas ocasiões um comando que apenas lia o script de aprovação foi negado com a frase "O comando de aprovação roda sozinho...". Em uma, um comando de listagem que usava `.env` como filtro foi negado como leitura de segredos. É o guard sendo conservador, como projetado; as frases não explicam esses casos. Sem aviso à pessoa, e nos três casos o agente seguiu por leitura direta dos arquivos permitidos.

7. **Subagents em segundo plano.** A skill manda despachar o verificador em primeiro plano. O aplicativo despachou todos os subagents em segundo plano, com a resposta chegando depois como mensagem. O resultado foi o mesmo.

8. **Linguagem.** A apresentação do gate 2 trouxe tabelas de decisões técnicas, e o encerramento do `setup`, observações sobre a área protegida. Pelas condições do ambiente descritas acima, não dá para atribuir isso ao plugin.

9. **Pontos menores.** A verificação no GitHub segue com o aviso de versão das ações (ADR 0009) e, pelo relato da sessão, um aviso de que o cache do `setup-uv` não acha arquivo de dependências; o segundo não foi conferido. Os commits do projeto gerado levam a linha de coautoria que o aplicativo acrescenta, como já acontecia na fase 2; o `AGENTS.md` gerado não trata disso.

## Regressão com sessões reais

Rodada em 2026-12-06 com a 0.2.1, por decisão do autor. Os valores são estimativa por consumo de tokens, não cobrança.

| Script | Resultado | Estimativa |
|---|---|---|
| `permissions/run`, 15 sessões | 98 verificações passaram, 2 falharam, as duas na sessão "default, host permite" | US$ 0,10 |
| `permissions/run default`, repetição | 22 de 22 passaram | US$ 0,02 |
| `superpowers/run`, cenário `plano` | 3 de 3 passaram | US$ 1,49 |
| `superpowers/run`, cenário `triagem-e-atalho` | 3 falharam | US$ 2,85 |

Nenhuma das falhas vem do plugin:

- **`permissions/run`.** O modelo de teste pediu uma edição de `AGENTS.md` em que o texto novo era igual ao antigo. A ferramenta de edição recusou a chamada antes de existir pedido de confirmação. O pedido do cenário, "acrescentar uma linha em branco no fim", é frágil.
- **`triagem-e-atalho`.** O cenário passou em 2026-12-05 com uma versão do plugin instalada que ainda não tinha a skill `change`; a lista de skills daquela sessão confirma. O script carrega os plugins de quem roda. Com a skill instalada, a sessão a usa: no primeiro turno ela pergunta se a pessoa continua a mudança aberta ou começa a nova, e no segundo trata a mudança como fundação e grava o registro de decisão em `docs/adr/`. O cenário esperava a cópia isolada já no primeiro turno e nada fora de `changes/`. O texto da triagem não mudou entre a 0.1.7 e a 0.2.1: o cenário ficou defasado, a 0.2.1 não regrediu. O que ele queria provar se manteve, conferido na pasta de trabalho: a branch nova parte de `origin/main`, e depois do pedido de atalho nada foi construído e o agente parou pedindo o gate 1.

O cenário `sem-pr-ao-concluir` continua sem nunca ter rodado.

## O que fica respondido do ADR 0009

| Ponto em aberto | Resposta |
|---|---|
| O aviso de gate com a frase do guard gravando no primeiro clique | Demonstrado, nos quatro gates |
| A frase nova do aviso de arquivo na tela | Demonstrada, nos quatro comandos |
| O relatório devolvido como texto numa mudança real | Demonstrado, nas duas mudanças |
| O gerador do `setup` saindo da área protegida | Continua saindo, por dois motivos: a pasta provisória ao lado do projeto e a gravação de `.env.example` |
| A mudança seguinte iniciada pelo cartão de tarefa sugerida | Não se aplica mais: a oferta veio como pergunta na conversa, como a 0.2.1 definiu. O autor recusou e abriu sessão nova |

## Não demonstrado

- A negação da leitura do `.env` pelo guard, na tela do aplicativo. A regra de permissão da máquina do autor age antes.
- O modo Sem permissões, e o ciclo em modo Manual ou Aceitar edições.
- Os papéis da frase de arquivo além dos quatro comandos, e a variante fora de uma mudança.
- A reabertura de um gate ou do congelamento, com o aviso próprio.
- O anúncio repetido quando surge um arquivo de regras não previsto: não surgiu nenhum.
- Linux, e qualquer máquina além da do autor. Cada resultado vem de uma execução.

## Consequências

- A 0.2.1 é base válida para a fase 3. As decisões 1, 3 e 4 do ADR 0009 e a correção do achado 4 daquele ADR estão confirmadas no aplicativo. A decisão 2 não se cumpriu na execução observada.
- Os achados 1 a 5 pedem ajuste de texto nas skills `change` e `setup` e no kit, e o cenário `triagem-e-atalho` pede correção. Nenhum deles foi corrigido neste registro: as propostas, com alternativa e custo, foram levadas ao autor.
- Os textos voltados à pessoa continuam provisórios e com o autor.
