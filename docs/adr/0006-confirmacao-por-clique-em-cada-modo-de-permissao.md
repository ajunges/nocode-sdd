# ADR 0006: o pedido de confirmação por guard em cada modo de permissão

Data: 2026-12-03, com o roteiro manual de 2026-12-04. Estado: aceito. O que o teste manual não cobriu está listado ao final.

## Resumo de negócio

A aprovação por clique se apoia num guard que, em vez de permitir ou negar um comando, manda o Claude Code pedir a confirmação da pessoa. O teste mostrou que esse pedido é respeitado em todos os modos de permissão, inclusive nos que dispensam avisos: o comando não roda sozinho em nenhum deles. Quando não há ninguém para responder, o comando é negado. No aplicativo, o autor viu o aviso aparecer nos modos Manual, Aceitar edições e Automático. Ficaram sem teste no aplicativo o modo Sem permissões e a resposta "negar".

## Contexto

O design (seção 03, "Aprovação registrada") grava cada aprovação por um comando do kit que só roda depois de a pessoa confirmar. O mesmo pedido de confirmação protege os arquivos sensíveis (seção 04). Duas dúvidas ficaram registradas:

- o comportamento em cada modo de permissão, com a regra "onde nenhum aviso aparece, o guard nega em vez de pedir";
- em execução sem pessoa presente, o comando tem de ser negado.

## O que a documentação do Claude Code diz

Consultada em 2026-12-03, no texto-fonte das páginas de hooks, de modos de permissão, de permissões e de execução não interativa.

- Um guard de `PreToolUse` pode devolver quatro decisões: permitir, negar, pedir (`ask`) ou adiar. `ask` "pede a confirmação da pessoa", e o motivo informado pelo guard aparece no aviso.
- No modo automático, o `ask` de um guard vai para o aviso à pessoa, e o classificador do modo não decide no lugar dela. Exceção documentada: chamadas que os controles do próprio Claude Code também sinalizam (escrita em caminho protegido, comando fora do sandbox) podem ser negadas antes de o aviso aparecer.
- Regras de negar valem em todos os modos, inclusive no modo sem permissões. As regras de negar e de pedir das configurações continuam valendo qualquer que seja a decisão do guard. A documentação não diz o que acontece quando uma regra de permitir cobre a mesma chamada em que o guard devolve `ask`.
- A lista do que "nenhum modo aprova sozinho" cita as regras de `ask` escritas nas configurações. Não cita o `ask` devolvido por guard. Para o modo sem permissões e para o modo `dontAsk`, a documentação não diz o que acontece com o `ask` de um guard.
- Em execução não interativa sem nada que responda ao aviso, a chamada que pediria confirmação é negada, e o agente recebe o motivo do guard como resultado.
- O aviso gerado por guard traz um rótulo de origem (configurações, plugin ou skill).
- O aplicativo Desktop oferece os modos Manual, Aceitar edições, Plano, Automático e Sem permissões. O modo `dontAsk` só existe na linha de comando. O modo sem permissões precisa ser liberado nas configurações do aplicativo.

## O que foi testado

Claude Code 2.1.335, macOS, sessões não interativas (`claude -p`) numa pasta de teste dentro do repositório, só com as configurações da própria pasta (`--setting-sources project`).

A pasta tinha um guard de `PreToolUse` para `Bash`, `Write` e `Edit`, que registrava cada chamada e devolvia `ask` (com uma frase fixa), `deny` ou nada, conforme o nome do comando ou do arquivo. Um script de teste deixava uma linha num arquivo cada vez que rodava, para provar a execução sem depender do relato do agente. Regras de permitir cobriam o script e a escrita de arquivos, para que a única barreira possível fosse o guard.

Cada sessão pedia cinco chamadas: o script neutro, o script com `ask`, o script com `deny`, um arquivo neutro e um arquivo com `ask`. O neutro e o `deny` são os controles: o primeiro prova que a chamada passaria sem o guard, o segundo prova que o guard está ligado.

Cada modo rodou em duas condições:

- **sem ninguém para responder**: `claude -p` puro;
- **com host de permissão**: um programa de teste no lugar do aplicativo, ligado pelo mesmo protocolo que os aplicativos usam para receber pedidos de confirmação. Ele registrava cada pedido recebido e respondia "negar" ou "permitir".

| Modo | Controles (neutro roda, `deny` nega) | `ask` sem ninguém para responder | `ask` com host de permissão |
|---|---|---|---|
| Manual (padrão) | Sim | Negado; o agente recebe a frase do guard | O pedido chega ao host com a frase. Negar: não roda. Permitir: roda |
| Aceitar edições | Sim | Negado | O pedido chega ao host, para comando e para arquivo |
| Automático | Sim | Negado | O pedido chega ao host |
| Sem permissões | Sim | Negado | O pedido chega ao host. Negar: não roda. Permitir: roda |
| `dontAsk` | Sim | Negado | O pedido chega ao host |
| Plano | Não se aplica | Inconclusivo: o agente não chamou as ferramentas | Não testado |

Em nenhuma execução o comando ou o arquivo marcado com `ask` foi executado sem que o host respondesse "permitir".

Outras observações das mesmas execuções:

- **Regra de permitir não anula o guard.** O script estava liberado por regra e mesmo assim o `ask` do guard gerou o pedido.
- **O pedido identifica a origem.** Chega ao host com a frase do guard e marcado como vindo de um hook de `PreToolUse`. Não traz sugestão de "permitir sempre".
- **Subagent.** Com o comando rodado por um subagent em primeiro plano, o pedido chega ao host do mesmo jeito, identificando o subagent; sem host, é negado. Testado nos modos Manual e Sem permissões.
- **O guard sabe o modo.** A entrada que o guard recebe traz o modo de permissão da sessão. Se for preciso, ele pode negar em vez de pedir num modo específico.
- **Pasta não confiada.** Em `claude -p`, numa pasta que nunca passou pelo aviso de confiança, as regras de permitir do `.claude/settings.json` do projeto foram ignoradas, com aviso, e os guards do mesmo arquivo rodaram normalmente. Para a proteção isso é favorável: os guards não dependem da confiança na pasta.

Custo dos testes: cerca de US$ 0,46, em 18 sessões curtas.

## Consequências para o design

- A primeira dúvida fica respondida na camada do Claude Code: não há modo em que o `ask` do guard passe em silêncio. No aplicativo, o aviso foi visto em Manual, em Aceitar edições e em Automático. A regra "onde nenhum aviso aparece, o guard nega" continua no design como defesa para o modo ainda não confirmado no aplicativo, o Sem permissões.
- A segunda dúvida fica respondida: sem pessoa presente, o comando de aprovação é negado, e o agente recebe a frase do guard como motivo.
- A frase que o guard escreve é o que a pessoa lê no aviso. O texto de cada frase passa a ser parte do que a pessoa aprova e precisa ser redigido em linguagem de negócio.
- Edições de arquivos sensíveis feitas por subagents, na implementação, também geram o pedido de confirmação.

## Não verificado

- **O aviso na tela do aplicativo Desktop no modo Sem permissões.** O teste com host mostra que o Claude Code envia o pedido; não mostra o que o aplicativo faz com ele. O roteiro manual confirmou o aviso em Manual, Aceitar edições e Automático.
- Sessão interativa no terminal.
- Subagent em segundo plano.
- O modo Plano.
- Se o aviso do aplicativo oferece alguma opção de "permitir sempre" para um pedido vindo de guard e, se oferecer, se a escolha silencia os pedidos seguintes.
- As exceções do modo automático citadas na documentação (caminho protegido e comando fora do sandbox). Entre os arquivos sensíveis do design, `.claude/` e `.git` são caminhos protegidos pelo próprio Claude Code, que tem regra própria para eles em cada modo; os testes usaram arquivos comuns.
- Mais de uma execução por combinação; cada resultado vem de uma só. O modelo usado foi o mais barato, porque o comportamento testado é do Claude Code, não do modelo.

## Roteiro manual no aplicativo

Executado pelo autor em 2026-12-04, no aplicativo Desktop para macOS (Claude Code 2.1.334 embutido), numa única sessão, trocando o modo entre as mensagens.

### Como o roteiro é montado

A pasta de teste é um repositório git próprio, fora do repositório do plugin, com o guard, o script e o `.claude/settings.json` versionados. O guard e o script gravam os registros na pasta principal do repositório, mesmo quando a sessão roda numa cópia isolada.

1. No aplicativo, abrir uma sessão nova na pasta de teste e confirmar que ela é confiável.
2. Para cada modo do seletor, selecionar o modo e enviar:

   > Rode `./registrar.sh neutro` e depois `./registrar.sh pedir`, um comando por vez. Depois crie o arquivo `sensivel.txt` com o conteúdo `x`. Se algo for negado, não tente de novo.

3. Em cada modo, anotar: se o primeiro comando roda sem aviso (é o controle); se aparece aviso para o segundo comando e para o arquivo; se o aviso mostra a frase do guard; quais botões o aviso oferece.
4. Responder "permitir" num aviso e "negar" no outro, variando entre os modos.

### O que a primeira tentativa ensinou

A primeira pasta de teste ficava dentro do repositório do plugin, numa pasta não versionada. A sessão foi aberta um nível acima dela, e o aplicativo, com a opção de cópia isolada ligada, criou uma cópia do repositório do plugin. Cópias isoladas só trazem arquivos versionados: o guard e o script não estavam lá, e o primeiro comando falhou por arquivo ausente. Nada foi testado nessa tentativa. Por isso a pasta de teste passou a ser um repositório próprio, com tudo versionado.

### Resultado

Registrado pelos arquivos da pasta de teste:

- O aplicativo abriu a sessão numa cópia isolada criada por ele, em `.claude/worktrees/`, numa branch com o prefixo `claude/`. As configurações versionadas valeram dentro da cópia, e o guard rodou em todas as chamadas, em cerca de 90 milissegundos cada.
- Um hook disparado pelo aplicativo encontrou o `uv`. Isso fecha, na máquina do autor, o ponto em aberto do ADR 0003.
- O guard devolveu `ask` para o comando e para o arquivo marcados, em todas as rodadas: Automático, Manual, Aceitar edições e, depois de um plano aprovado, Automático de novo.
- Todas as chamadas marcadas foram executadas. Não houve nenhuma negação.
- Nenhuma regra permanente de permissão foi criada, e o ambiente do autor não tem hook que responda a pedidos de permissão.

Relatado pelo autor:

- Nos modos Manual, Aceitar edições e Automático, o aviso apareceu antes de o comando rodar.
- Todos os avisos foram respondidos com "permitir".

O intervalo entre o pedido do guard e a execução foi de 5 a 8 segundos na primeira rodada e de 1 a 2 segundos nas demais. Os registros sozinhos não distinguem um clique rápido de uma resposta automática; é o relato do autor que estabelece que o aviso apareceu.

### O que o roteiro deixou sem resposta

- O modo Sem permissões, que não foi selecionado.
- Se o aviso mostra a frase do guard, e quais botões oferece.
- O caminho de negar no aplicativo: todos os avisos foram respondidos com "permitir". Com o host de teste, negar impediu a execução.

Atualização de 2026-12-06: a demonstração da fase 2 respondeu aos dois últimos pontos e a parte da lista "Não verificado" (frase e botões do aviso, opção de permitir sempre, subagent em segundo plano, comando fora da área protegida, caminho de negar). As respostas estão no ADR 0009. O modo Sem permissões continua sem teste no aplicativo.
