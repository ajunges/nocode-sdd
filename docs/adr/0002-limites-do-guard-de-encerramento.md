# ADR 0002: o que o guard de encerramento consegue garantir

Data: 2026-12-02. Estado: aceito como restrição de design.

## Resumo de negócio

O guard que impede o agente de dizer "pronto" com verificações falhando funciona como um empurrão forte, não como uma trava. Depois de um número limitado de tentativas o Claude Code encerra o turno mesmo assim. Quem barra de fato uma entrega com defeito é o CI no pull request.

## O que a documentação do Claude Code diz

Consultada em 2026-12-02 (páginas de hooks e de variáveis de ambiente):

- Um hook de `Stop` impede o encerramento devolvendo `decision: "block"` com `reason`, ou saindo com código 2 (a mensagem de erro vira o motivo).
- O Claude Code ignora o hook depois de oito bloqueios seguidos sem chamada de ferramenta entre eles e encerra o turno com um aviso. O limite é ajustável por `CLAUDE_CODE_STOP_HOOK_BLOCK_CAP`.
- A entrada do hook traz `stop_hook_active`, verdadeiro quando o turno já foi prolongado por um hook. O padrão recomendado é sair sem bloquear nesse caso.
- `hookSpecificOutput.additionalContext` devolve orientação sem contar como erro de hook.

## Consequências para o design

- O guard de "checks verdes" é um sensor de sessão: avisa cedo e força ao menos uma nova tentativa. Não deve ser descrito a quem usa como barreira.
- A barreira é o pull request com CI obrigatório.
- O guard precisa tratar `stop_hook_active` para não prender a sessão.
- Os testes de aceite da mudança ativa ficam vermelhos durante a implementação. O guard precisa distinguir "aceite pendente" de "regressão", senão bloquearia toda sessão. A forma dessa distinção é definida no documento de design.

## Não verificado

- Comportamento medido numa sessão real; isto é leitura de documentação.
