# 05. Setup

## O que o comando faz

`/nocode-sdd:setup` leva uma pasta vazia até um repositório pronto para a primeira mudança: árvore mínima, perfil, guards ligados e, se houver GitHub, CI rodando e proteção da branch principal. Em pasta que já tem conteúdo, na v1, ele só diagnostica.

Tem efeito colateral (cria arquivos, cria repositório, altera configuração no GitHub), então só roda quando a pessoa invoca; o agente nunca o inicia por conta própria.

## Passos

| Passo | O que acontece | Se falhar |
|---|---|---|
| 1. Pré-checagens | Confere `git`, `uv`, a versão do Claude Code e a do superpowers | Diz o que falta e como instalar; não segue |
| 2. Pasta | Vazia: segue. Com conteúdo: entrega o diagnóstico e para | (não se aplica) |
| 3. Entrevista | Nome, propósito, público e o que o produto nunca faz; se haverá GitHub (pergunta que só entra com o modo local, na fase 5) e se o repositório será público ou privado; e as perguntas do perfil, que a skill lê do kit (`profile questions`) e repete sem reescrever, uma por vez, a 3b só para quem respondeu "sim" à 3. A stack não é perguntada: é da mudança de fundação | (não se aplica) |
| 4. GitHub, se escolhido | Confere o `gh` autenticado. Até o modo local existir (fase 5), o GitHub não é escolha: a skill exige o `gh` já no passo 1 | Diz como autenticar. Com o modo local, a pessoa pode seguir nele; até lá, a skill para |
| 5. Prévia e geração | Antes de criar qualquer arquivo, a skill roda `profile diff --novo` com as respostas e mostra o que elas ligam e o que cada componente vai exigir, inclusive a baseline e as regras que já bloqueiam no primeiro dia; a pessoa confirma, ou corrige uma resposta e vê de novo. Só então um script cria a árvore mínima numa pasta temporária, grava o perfil completo (todo projeto nasce em rascunho, sem pergunta) e move ao final | Arquivo de respostas inválido é recusado com uma frase, e a skill corrige e roda de novo. Nada fica pela metade |
| 6. Git | Inicia o repositório, liga os git hooks (`git config core.hooksPath .githooks`) antes do primeiro commit e faz o commit inicial na branch principal, que já passa pelo hook de commit | Mostra o erro do git |
| 7. Repositório remoto, se escolhido | Cria o repositório, envia e configura a proteção da branch principal | Ver "GitHub e modo local" |
| 8. Verificação | `scripts/check` passa e, com GitHub, o CI do envio inicial fica verde | Mostra o que falhou; o setup não é dado como concluído |
| 9. Encerramento | Pede que a pessoa abra uma sessão nova no projeto, rode lá o comando `status` para confirmar que as proteções estão ligadas e inicie a mudança de fundação | (não se aplica) |

Sobre o passo 1: as versões mínimas são as que têm os comportamentos de que o design depende, entre eles o pedido de confirmação por guard e o evento de carga de instruções. Os números exatos são fixados na implementação. A versão mínima do superpowers é a 7.0.2, a testada.

Sobre o passo 5: a árvore é gerada por script, e não escrita pelo agente, para que duas execuções com as mesmas respostas produzam o mesmo resultado e para que haja teste comparando com um resultado esperado. A prévia e o gerador montam o perfil pelo mesmo caminho e recusam os mesmos arquivos de respostas: o que a pessoa confirma é o que é gravado. Depois de gerado, mudar uma resposta exige a skill `profile` (seção 01).

Sobre o passo 6: o commit inicial é o único feito direto na branch principal. O hook que protege essa branch reconhece o repositório ainda sem commits.

Sobre o passo 9: guards e instruções só passam a valer numa sessão iniciada depois de os arquivos existirem. Na sessão nova, o comando `status` confirma que o protocolo carregou (K-01), que os hooks estão ligados (K-10) e que o kit, as ligações dos guards e a linha que importa o protocolo estão no lugar (K-05). O `setup` só indica o comando; não o roda na própria sessão.

## A mudança de fundação

É a primeira mudança de todo projeto, conduzida pelo comando `change` como qualquer outra. Ela:

- define a stack, com registro de decisão;
- preenche `scripts/check`, `test`, `accept` e `build`;
- configura o relatório de testes em JUnit XML;
- ajusta o que o CI instala;
- recomenda, sem exigir, o plugin oficial de LSP da linguagem.

O critério de aceite da fundação é um teste de exemplo que falha e depois passa, de ponta a ponta: comando local, relatório lido pelo kit e CI. É a prova de que a cadeia de verificação funciona antes de existir funcionalidade.

Todos os arquivos que ela altera são sensíveis, então cada alteração pede a confirmação da pessoa. Enquanto a fundação não for feita, os comandos seguem marcados como não configurados (K-09).

## GitHub e modo local

O GitHub é opcional. O setup pergunta, e o projeto nasce num de dois modos, registrado no perfil.

**Com GitHub.** A entrega de cada mudança é um pull request com CI. O CI roda em todo pull request e em todo envio à branch principal. Proteção configurada na branch principal: mudança só por pull request, CI verde obrigatório, sem exigir revisor humano. Com mais de uma pessoa, liga também a revisão por dono dos arquivos sensíveis.

Onde o plano do GitHub não permitir a proteção, o setup avisa e registra a limitação no perfil. Pela documentação do GitHub (ADR 0008), isso ocorre em repositório privado de conta gratuita, pessoal ou de organização; em repositório público a proteção existe em qualquer plano. Falta testar o que o GitHub responde quando a proteção é pedida num plano que não a permite.

**Modo local.** Sem repositório remoto, não há pull request nem CI. O que os substitui:

- cada mudança continua em branch e cópia isolada próprias;
- a entrega é feita pelo comando `land` do kit, que roda antes as mesmas verificações que o CI rodaria (`check`, `test`, `accept`, `build` e os sensores de integridade) e só então atualiza a branch principal;
- o hook de transação de referências nega qualquer outra alteração da branch principal.

O modo local é mais fraco, e o plugin diz isso: nenhuma máquina independente roda as verificações, tudo depende de hooks na mesma máquina em que o agente trabalha, e quem controla a máquina consegue desligá-los. O comando `status` mostra o modo. Passar ao modo com GitHub depois é uma mudança de perfil.

Custo desta decisão: são dois caminhos de entrega para construir, testar e documentar.

## Diagnóstico de pasta existente

Só leitura. Entrega um relatório com três listas: o que já existe e seria aproveitado, o que seria criado, e o que conflita (por exemplo um `CLAUDE.md` com conteúdo próprio, hooks já configurados, CI existente). Não altera nada. A aplicação em repositório existente fica para a trilha brownfield.

## Superpowers de outra origem

Testado no ambiente real do autor em 2026-12-03 (ADR 0001): quem já tem o superpowers pela sincronização da conta não fica com duas cópias. O Claude Code mantém uma por nome; a instalada como dependência tem precedência e a sincronizada deixa de ser carregada.

Consequência: se a conta sincronizar uma versão mais nova, a pessoa continua usando a instalada. O comando `status` mostra qual origem está ativa e em que versão.

## O que o setup não faz na v1

- Não aplica a estrutura em repositório existente.
- Não gera adaptadores para outras ferramentas.
- Não escolhe a stack nem preenche os comandos do projeto; isso é da mudança de fundação.
- Não publica nem configura hospedagem.

## Pendências desta seção

Nenhuma.
