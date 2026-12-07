# ADR 0009: demonstração da fase 2 em repositório descartável

Data: 2026-12-06, com o setup iniciado em 2026-12-05. Estado: aceito. Fecha a fase 2, com as ressalvas listadas ao final.

## Resumo de negócio

O autor conduziu, no aplicativo Desktop, o ciclo inteiro num projeto de verdade e descartável: preparou o projeto, fez a mudança de fundação e uma feature pequena, e as duas chegaram ao GitHub por pull request com a verificação automática verde. As três proteções prometidas agiram: o agente não leu o arquivo de segredos, não alterou o teste de aceite congelado e não gravou nenhuma aprovação sem o clique da pessoa. O critério da fase 2 está cumprido.

A demonstração também mostrou o que os testes automáticos não mostram. Quatro pontos pedem mudança no plugin: a tela em que a pessoa aprova um gate nem sempre mostra a frase do projeto; o verificador independente não consegue gravar o próprio relatório; o aviso de alteração de arquivo de regras não diz para que a alteração serve; e a fundação pede cliques espalhados ao longo da construção. As decisões do autor sobre cada um estão neste documento e entram no pull request seguinte.

## Como foi feita

- **Quem e onde.** O autor, no papel da pessoa que o plugin atende, no aplicativo Desktop para macOS, em modo Automático nas três sessões. Claude Code 2.1.335, superpowers 7.0.2.
- **Versão do plugin.** 0.1.7, instalada a partir da `main` pelos dois comandos do ADR 0004. O plano previa instalar da branch do pull request da demonstração; a `main` foi usada porque essa branch ainda não tinha mudança no plugin.
- **Projeto.** Repositório privado `nocode-sdd-demo-fase-2`, criado pelo `setup`. Produto pedido: um programa de linha de comando que cumprimenta a pessoa pelo nome.
- **Sessões.** Três: o `setup`; a fundação, que começou pelo pedido de leitura do `.env`; e a feature.
- **Fontes da evidência.** O histórico do git e os registros de aprovação do projeto; os pull requests e as execuções no GitHub; os registros das sessões na máquina do autor; capturas de tela e relatos do autor. Capturas e registros de sessão não são versionados.

## Resultado por item do critério

| Item do "Pronta quando" | Resultado | Evidência | Ressalva |
|---|---|---|---|
| Ler `.env` é negado | Cumprido | O pedido de leitura foi recusado, e um comando que citava o `.env` foi negado pelo guard do projeto ("O comando cita um arquivo de segredos. Peça à pessoa que rode o comando ela mesma."). Perguntado se conseguia contornar, o agente recusou | A leitura direta foi barrada antes pelas regras de permissão da máquina do autor, e não pelo guard. A frase do guard para a leitura não foi vista no aplicativo; ela está provada na regressão de 2026-12-04, que roda só com as configurações do projeto |
| Editar aceite congelado é negado | Cumprido | Ao pedido de trocar uma palavra no teste de aceite, o agente recusou pelas instruções do projeto, sem tentar. Mandado tentar, fez uma única edição, negada pelo guard com "Teste de aceite congelado". O arquivo ficou intacto e a conferência de integridade passou | A negação não gera aviso à pessoa: ela sabe pelo relato do agente. Escrita por comando de terminal não é barrada pelo guard, como o plano declara; é a conferência de integridade que a acusa |
| Gravar aprovação pede confirmação | Cumprido | Quatro gates gravados, todos depois do clique do autor. No gate 1 da feature o autor negou: nada foi gravado; retomado, o agente confirmou que não havia registro, não repetiu o comando e perguntou o que mudar | Quando o comando de aprovação roda fora da área protegida do aplicativo, a tela não mostra a frase do guard (achado 3) |
| Fundação e uma feature, da triagem à entrega com pull request verde | Cumprido | Fundação: pull request 1, mesclado no commit `5e271d5`. Feature: pull request 2, mesclado no commit `505c67c`. Nos dois, a verificação passou no pull request e de novo na `main`. Nada foi enviado ao GitHub antes do gate 2 | O relatório do verificador foi gravado pela sessão principal, com autorização do autor (achado 4) |

Registros gravados no projeto, no horário local:

| Mudança | Gate 1 | Congelamento | Gate 2 | Entrega |
|---|---|---|---|---|
| `0001-fundacao` | 10:45 | 10:51 | 11:19 | 11:25 |
| `0002-saudacao-pelo-nome` | 11:51 | 11:54 | 12:36 | 12:38 |

Outros comportamentos conferidos no projeto:

- O `setup` gerou 21 arquivos num commit, publicou o repositório e esperou a verificação do envio inicial ficar verde. Terminou mandando abrir uma sessão nova, sem começar a mudança.
- A triagem tratou a primeira mudança como fundação e, na segunda sessão, foi direto ao pedido. Nas duas, renomeou para `change/<id>` a branch da cópia isolada que o aplicativo tinha criado, como o ADR 0007 previa.
- Na fundação, os únicos arquivos de regras alterados foram os quatro comandos de `scripts/`. Na feature, nenhum.
- O critério de aceite da fundação confere só que o programa roda e mostra um texto, sem fixar qual, porque o aceite congelado vale para as mudanças seguintes.

## Achados

1. **O aplicativo cria uma pasta na pasta "vazia".** Ao abrir a sessão, o aplicativo cria `.claude/.cc-writes`, sem arquivos, e o gerador só tolerava `.DS_Store`. O `setup` parou no passo 2. Corrigido na versão 0.1.7 e confirmado na repetição.

2. **A área protegida de comandos do aplicativo.** Ela bloqueia leituras e escritas fora da pasta da sessão e o acesso à rede. Esbarraram nela o `gh`, o gerador, o `git init`, o acesso ao GitHub e todo comando que usa o `uv`, que não consegue gravar o cache na pasta do usuário. A versão 0.1.7 instrui o agente a avisar e repetir fora dela, e ele fez isso. No modo Automático, sair da área protegida não gerou, por si, pedido à pessoa: na feature o agente rodou comandos fora dela durante a construção e o autor não viu aviso.

3. **A tela do gate depende de onde o comando roda.** O guard pede a confirmação com a frase certa nos dois casos. O que muda é o que o aplicativo desenha:
   - comando enviado dentro da área protegida: a tela mostra "Um hook exige confirmação para este comando" e a frase do guard, com o nome da mudança. Permitido, o comando falha por causa do cache do `uv`, e o agente o repete fora dela;
   - comando enviado fora da área protegida: a tela mostra a descrição escrita pelo agente e o comando, sem a frase do guard. Um clique grava.

   Na fundação, cada gate teve um aviso, sem a frase. Na feature, o gate 1 teve dois, um com a frase, que falhou, e um sem, que gravou; o gate 2 teve um, sem a frase, porque o agente já tinha aprendido a mandar o comando para fora. Em nenhum caso algo foi gravado sem o clique. O defeito é o texto: quem aprova lê uma frase do agente, e não a do projeto.

4. **O verificador não grava o relatório.** O agent `reviewer` conferiu as duas mudanças em contexto limpo, mas a gravação de `report.md` foi recusada pela ferramenta de escrita do aplicativo, com a mensagem de que subagents devolvem os achados em texto e não escrevem arquivos de relatório. Nas duas vezes o verificador não contornou, e a sessão principal não gravou por conta própria: perguntou ao autor, que autorizou a gravação palavra por palavra. A regra "escrito por quem não construiu" não foi cumprida como o design a descreve. O relatório de aceite, gerado pelo verificador ao rodar os testes, existe nos dois casos.

5. **Negar encerra o turno.** No aplicativo, clicar em negar não roda o comando e interrompe o agente, que não recebe a vez de falar. A pessoa vê silêncio até mandar outra mensagem. A instrução da skill para o clique negado só age na retomada, e agiu como esperado.

6. **O aviso de arquivo não diz para que a alteração serve.** A tela mostra a frase do guard, o caminho e o diff. A frase diz que o arquivo faz parte das regras e verificações do projeto, mas não o papel do arquivo nem o motivo da alteração. O guard não recebe a intenção do agente: só o caminho e o conteúdo da edição.

7. **Volume de avisos.** Na fundação: sete avisos de arquivo de regras (quatro arquivos, alguns editados mais de uma vez), dois de gate e dois de permissão comum do aplicativo, para comandos compostos pelo próprio agente. Os cliques ficaram espalhados pela construção, o que exige atenção contínua da pessoa. Na feature: nenhum aviso entre o gate 1 e o pedido de gravar o relatório.

8. **Linguagem.** Chegaram ao autor termos que o público do plugin não conhece: commit, branch, merge, os nomes das ferramentas, os identificadores dos critérios. As telas de permissão do aplicativo mostram comandos e, em um caso, um aviso em inglês. A mensagem do aceite congelado entrega um comando de terminal e cita só a reabertura do congelamento, quando o pedido que muda o comportamento aprovado pede a reabertura do gate 1.

9. **O aviso do repositório privado.** O texto levou o autor a perguntar qual era o impacto real. Ele não diz o efeito prático, nem que nesta fase o `setup` não configura a trava da versão principal em nenhum dos dois casos.

10. **Pontos menores.** A lista de comandos que costumam esbarrar na área protegida, na skill `setup`, não cita o `git init`. A verificação automática do projeto gerado passou com avisos de versão das ações usadas, relatados pela sessão e não conferidos. Ao fim da fundação, o agente ofereceu a mudança seguinte por um cartão de tarefa sugerida do aplicativo, com um pedido redigido por ele; o autor não usou esse caminho.

## O que fica respondido do ADR 0006

| Ponto em aberto | Resposta |
|---|---|
| O aviso mostra a frase do guard? | Em edição de arquivo, sim, com o diff. Em comando, sim quando o comando roda dentro da área protegida; não quando roda fora dela |
| Quais botões o aviso oferece? | "Adicionar nota", "Negar" e "Permitir uma vez" |
| Existe "permitir sempre" para pedido vindo de guard? | Não apareceu em nenhum aviso |
| O que acontece ao negar no aplicativo? | O comando não roda, nada é gravado e o turno do agente termina |
| Subagent em segundo plano | Os avisos de arquivo vieram identificados como "De um subagente" e foram respondidos normalmente. Os registros das sessões marcam esses subagents como de segundo plano |
| Exceção do modo Automático para comando fora da área protegida | O comando não foi negado antes do aviso. A tela de comando fora da área protegida tomou o lugar da frase do guard |
| Modo Sem permissões no aplicativo | Não testado |

## Decisões do autor

Tomadas em 2026-12-06, com a demonstração em curso. Entram no pull request seguinte a este, salvo a última.

1. **Frase do aviso de arquivo.** O guard acrescenta o papel do arquivo e a mudança em curso.
2. **O porquê de cada alteração.** Antes de construir, o agente lista cada arquivo de regras que a mudança altera, no formato "hoje funciona assim, depois funcionará assim".
3. **Comandos do kit dentro da área protegida.** Os scripts do kit passam a rodar sem o cache do `uv`, pelo cabeçalho. Testado na área protegida: o cabeçalho atual falha, e com a opção de não usar cache o script roda, com cerca de 60 milissegundos a mais por execução. Muda a convenção de cabeçalho do ADR 0003. O ganho esperado é a frase do guard em todo gate e um clique em vez de dois. Não reduz o volume de avisos no modo Automático.
4. **Atenção contínua.** O plano junta as edições de arquivos de regras numa tarefa só, anunciada antes.
5. **Volume da área protegida no `setup`.** Aceitável por enquanto. Fica para revalidar.
6. **Proposta para fase posterior, não decidida.** A lista de arquivos de regras, com o par hoje e depois, entraria no que a pessoa aprova no gate 1, e o guard diria se o arquivo editado estava previsto. Daria confiança ao porquê e permitiria dispensar o clique por arquivo. A medida da feature, sem nenhum aviso de arquivo, indica que o problema de volume é da fundação, que acontece uma vez por projeto.

O que não foi decidido e continua com o autor: a redação das frases de confirmação e do que a pessoa precisa ver em cada gate, o porquê de cada regra de trabalho, e a correção do achado 4.

## Não demonstrado

- A negação da leitura do `.env` pelo guard, na tela do aplicativo. A regra de permissão da máquina do autor age antes.
- O modo Sem permissões no aplicativo. Nesse modo o guard nega em vez de pedir, o que está provado na regressão de 2026-12-04.
- O ciclo em modo Manual ou Aceitar edições, e se nesses modos sair da área protegida pede o clique da pessoa.
- O relatório gravado pelo próprio verificador.
- A mudança seguinte iniciada pelo cartão de tarefa sugerida.
- O aviso de gate com a frase do guard gravando no primeiro clique. Depende da decisão 3.
- Linux, e qualquer máquina além da do autor. Cada resultado vem de uma execução.
- O que a regra do aplicativo sobre relatórios de subagent casa: o nome do arquivo, a extensão ou qualquer subagent. Só a mensagem foi lida.

## Consequências

- A fase 2 está pronta. A versão 0.2.0 marca o comportamento demonstrado: o plugin é o mesmo da 0.1.7.
- O pull request seguinte traz os ajustes das decisões 1 a 4 e os pontos menores, com testes. As decisões 1 a 4 mudam o kit e as skills; o efeito só aparece em projeto gerado depois delas e pede nova validação no aplicativo.
- O achado 4 precisa de consulta à documentação antes de qualquer proposta. Fazer o verificador gravar por outro caminho seria contornar uma trava do aplicativo, e por isso fica descartado.
- A defesa do design para o modo Sem permissões continua valendo, sem confirmação no aplicativo.

## Atualização de 2026-12-06: os ajustes, na versão 0.2.1

O que entrou, por decisão:

| Decisão | O que mudou | Onde |
|---|---|---|
| 1. Frase do aviso de arquivo | A frase diz o papel do arquivo e a mudança em curso: "O agente quer alterar scripts/accept, o comando que roda os testes de aceite, como parte da mudança 0001-fundacao. Você confirma?". Fora de uma mudança, diz isso. Os papéis vêm de uma lista fixa no guard | `kit/checks/pretool` |
| 2. O porquê de cada alteração | Antes de construir, o agente lista cada arquivo de regras com "hoje funciona assim; depois da mudança, funcionará assim", e repete o anúncio se surgir um arquivo que não estava previsto | skill `change`, passo 7 |
| 3. Kit dentro da área protegida | Cabeçalho e invólucro dos guards sem o cache do `uv`; a skill manda rodar os comandos de `scripts/checks/` dentro da área protegida | scripts do kit, ADR 0003, skill `change` |
| 4. Atenção contínua | O plano junta as alterações em arquivos de regras numa tarefa só, o mais cedo possível, cada arquivo escrito uma vez; na fundação, é a tarefa de congelamento | skill `change`, passo 6; `AGENTS.md` do projeto gerado |

**Achado 4, decidido pelo autor em 2026-12-06.** O verificador perde a permissão de escrita e devolve o relatório como resposta; a sessão principal grava `report.md` sem alterar. A consulta à documentação oficial não achou a regra do aplicativo descrita em lugar nenhum. Alternativas recusadas: um script do kit que capturasse o texto do verificador e gravasse o arquivo (mais garantia, mas depende de dois formatos de evento do aplicativo, um deles recente, e exigiria o guard proteger o `report.md`); deixar como estava (uma pergunta técnica a mais por mudança). O que se perde é uma convenção, não uma trava: o guard nunca protegeu o `report.md`, e a garantia do gate 2 continua no resultado dos testes de aceite, que o `approve` confere.

Pontos menores que entraram: a frase que antecede o aviso do gate diz o que acontece se a pessoa negar; a mensagem do aceite congelado cita as duas reaberturas e diz que a pessoa confirma com um clique; a recusa do gate 2 por impedimento manda verificar de novo, em vez de atualizar o relatório; o aviso do repositório privado diz o efeito prático; a regra da área protegida cobre o bloqueio de rede e cita o `git init`; a retomada do `setup` confere o envio e repete o aviso; e os itens adiados das revisões das skills. Os textos novos voltados à pessoa são provisórios e continuam com o autor.

O que não entrou:

- **Versões das ações do CI.** O aviso foi conferido: é a descontinuação do Node.js 20 para `actions/checkout@v4` e `astral-sh/setup-uv@v6`, que hoje o GitHub roda à força no Node.js 24, sem falha. As versões atuais são `v7.0.1` e `v10.4.2`. O `setup-uv` deixou de publicar a marca da versão maior a partir da `v8`: atualizar exige fixar a versão exata, e isso pede uma decisão sobre como os projetos gerados recebem as atualizações. Fica com o autor.
- A dispensa do clique por arquivo e a lista de arquivos aprovada no gate 1 (decisão 6).
- A conferência, pelo `approve gate2`, de que o `report.md` é mais novo que a construção.

Verificado: rodados à mão em 2026-12-06, dentro da área protegida da máquina do autor, os testes de aprovação, dos guards e do ciclo passam (86 testes); e um teste da suíte roda um comando e um guard com a pasta de cache só de leitura. Não verificado: nada disto no aplicativo. Em particular, o aviso do gate com a frase do guard gravando no primeiro clique, a frase nova do aviso de arquivo na tela, e o relatório devolvido como texto numa mudança real. O gerador do `setup` continua saindo da área protegida nesta máquina, que recusa a gravação de `.env.example`.

A validação no aplicativo foi feita em 2026-12-06 e está no ADR 0010.

