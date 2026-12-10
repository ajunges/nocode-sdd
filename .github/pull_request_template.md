<!--
Este texto vira a mensagem do commit na main (squash com título e descrição do PR) e é lido
depois por pessoas e agentes no `git log`. Seja curto, aponte para onde a informação já está
(ADR, issue, arquivo) e não copie conteúdo. Apague a seção que não se aplica.
-->

## Resumo de negócio

<!-- O que muda para quem usa o plugin, em 1 ou 2 frases, sem jargão. -->

## Motivo

<!-- O problema que isto resolve. Link para a issue, o ADR ou o achado de validação. -->

## Decisões

<!-- Uma linha por decisão: o que foi decidido, a alternativa descartada e o motivo.
Decisão relevante ganha ADR em docs/adr/ e aqui fica só o link. Sem decisão: "nenhuma". -->

## Contexto para agentes

<!-- Para a próxima sessão que mexer nisto: arquivos centrais tocados, o que não pode quebrar
(invariantes, testes que protegem o comportamento) e armadilhas descobertas no caminho. -->

## Impacto em quem já instalou

<!-- Versão nova do plugin, se o kit muda e se projetos já gerados precisam de atualização. -->

## Verificação

- [ ] `scripts/check` verde
- [ ] Mudança em `plugins/nocode-sdd/` sobe a versão em `plugin.json`
- [ ] Testado no aplicativo (diga o modo de permissão), se muda o que a pessoa vê

<!-- Evidência além da lista: comando rodado e resultado. -->

## Fora do escopo e pendências
