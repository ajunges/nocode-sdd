# Pesquisa prévia da fase 5: proteção, modo local e adaptadores (dezembro de 2026)

Material de consulta para quem for escrever o plano da fase 5. Não é plano nem instrução. Parte do que o ADR 0008 já fechou e não o repete.

Consulta e testes feitos em 2026-12-09. Testes locais em macOS, com o git 2.56.1 (Homebrew) e o git 2.50.1 (o que a Apple distribui), e `uv` 0.13.12. Teste real no GitHub, no mesmo dia, em dois repositórios descartáveis de uma conta pessoal gratuita, com o `gh` 2.106.0 (seção 2.6). Marcação usada no texto:

- **[V]** verificado: saída de comando rodado nesta pesquisa, ou texto lido na fonte primária na data acima;
- **[I]** inferência: dedução a partir de fatos verificados, sem teste próprio.

Como a documentação foi lida: o manual do git foi lido na máquina (`man githooks`, `man git-config`, versão 2.56.1) e nas fontes do repositório `git/git`; a documentação do GitHub e a de cada ferramenta foram lidas por três consultas delegadas a subagents, que devolveram os fatos com o endereço de cada página. Reabri só os três redirecionamentos que pareciam improváveis (seção 2.4). A seção 4 diz o que isso deixa sem conferência.

O texto cita decisões da fase 4 (A3 e A5, D9 a D11). Elas estão no plano da fase 4, que nesta data está em execução: a A3 entrou na `main` no mesmo dia, com a versão 0.2.9 do plugin; as demais ainda não. Se as que faltam mudarem antes de entrar na `main`, a seção 1.4 e as decisões 1 e 11 mudam junto.

## 1. Conclusões por tema

### 1.1 Hook de transação de referências

O hook serve para o que o design quer, com quatro condições que o design ainda não registra.

1. **Funciona como barreira.** Recusou, em teste, todo caminho comum de alteração da `main`: commit, commit com `--no-verify`, merge, `update-ref`, `reset --hard`, `checkout -B`, renomear e apagar a branch, e `fetch` forçado. A recusa só é possível no estado `prepared` (e, do git 2.54 em diante, também no `preparing`). O hook existe desde o git 2.28; a regra escrita só para `prepared` teve o mesmo resultado no 2.50.1 e no 2.56.1.
2. **Com `core.hooksPath` relativo (`.githooks`, a escolha da fase 4), ele tem dois furos demonstrados.** Cada cópia isolada usa o arquivo de hook da própria cópia, então uma edição não commitada do hook dentro da cópia desliga a proteção da `main` para os comandos rodados ali. E `git push . <branch>:main` não encontra o hook, porque o git roda os hooks de recebimento dentro de `.git`, onde `.githooks` não existe. Os dois furos fecham com caminho absoluto apontando para a pasta principal, ou com o hook na pasta de hooks comum do `.git`.
3. **Um hook que recusa a exclusão da `main` quebra o `git pack-refs` e o `git gc`** no formato padrão de referências: a limpeza das referências soltas chega ao hook como exclusão da `main`. A exceção óbvia (deixar passar quando o valor antigo confere) abre a porta para `git branch -m main outro-nome`. O que funcionou: recusar toda exclusão e desligar o empacotamento no `gc` (`gc.packRefs=false`), ou usar o formato `reftable`, em que o problema não aparece.
4. **Ele tem de ser um script de shell curto.** O git chama o hook sete vezes num único `git commit`. Em shell, o custo medido foi de cerca de 55 ms por commit; pelo `uv`, com Python, cerca de 600 ms.
5. **Ele não protege o remoto nem resiste a quem controla a máquina.** Não vê a `main` de um remoto (quem recusa esse envio é o hook `pre-push`, ou um hook dentro do próprio remoto); é desligado por `git -c core.hooksPath=/dev/null` e ignorado por quem grava direto no arquivo da referência. O design já diz que o modo local é mais fraco; a pesquisa só dá a lista exata.

### 1.2 Comando `land`

O encadeamento mais simples que passou nos testes: conferir que a `main` é ancestral da branch da mudança, rodar as verificações no commit da ponta, criar um commit único com `git commit-tree` (a árvore entregue é, byte a byte, a árvore testada), e avançar a `main` com `git merge --ff-only` na pasta principal, apresentando ao hook o commit de destino. A pasta principal é atualizada junto e o git recusa sozinho quando um arquivo local seria sobrescrito. As alternativas (avanço direto dos commits da branch, commit de merge, `update-ref` puro, remoto local com hook de recebimento) estão na seção 2.2 e na decisão 4.

### 1.3 CODEOWNERS

Só vale como segunda aprovação quando cinco condições se somam: plano e visibilidade que o permitem (ADR 0008), uma regra na `main` que exige pull request e revisão de dono, uma segunda conta do GitHub com permissão de escrita, ninguém dispensado da regra, e o autor do pull request diferente do dono que aprova (ninguém aprova o próprio pull request). Num projeto de uma pessoa só, o teste real mostrou os dois lados: exigindo ao menos uma aprovação, o pull request do próprio dono fica travado; exigindo revisão de dono com zero aprovações, ele passou sem aprovação nenhuma, ou seja, a regra não segurou nada. Em repositório privado de conta gratuita o recurso não existe; se o arquivo fica totalmente sem efeito ali, a documentação não diz. Ligar CODEOWNERS muda o fluxo de entrega: o agente deixa de mesclar sozinho e passa a esperar a aprovação de outra pessoa.

### 1.4 Adaptadores

A frase do design "o `AGENTS.md` já é lido nativamente por Codex, Cursor e Copilot" continua verdadeira, mas deixou de bastar. Com a decisão A3 da fase 4, o protocolo do ciclo sai do `AGENTS.md` e entra por uma linha `@scripts/checks/protocol.md`. Essa linha só é expandida, pela documentação ou pelo código, no Claude Code, no Copilot CLI e no Gemini CLI. No Codex ela chega ao modelo como texto literal; no Cursor vira um ponteiro que o agente abre se quiser; nas demais a documentação é omissa ou contraditória. Logo, ler o `AGENTS.md` não significa carregar o protocolo, e é isso que um roteiro de validação tem de provar primeiro.

Segundo achado: os guards de `.claude/settings.json` não ficam restritos ao Claude Code. Cursor, Copilot CLI, o Copilot no VS Code e o Devin (antigo Windsurf) leem esse arquivo, com nomes de ferramenta e regras de saída diferentes. O design diz que esse reaproveitamento "não foi validado e não é prometido"; a pesquisa mostra que ele acontece queira o projeto ou não, e que o comportamento dos guards nessas ferramentas é desconhecido.

Terceiro: o mercado mudou de nome desde a pesquisa de origem. A documentação do Cursor hoje redireciona para "Grok Build", a do Windsurf para "Devin Desktop", e o Gemini CLI saiu do plano gratuito em favor do Antigravity. Qualquer adaptador nomeia um alvo móvel.

### 1.5 Diagnóstico de repositório existente

O design define o essencial (só leitura, três listas, nada é alterado) e três exemplos de conflito. Continuam abertos: quem produz o diagnóstico (script ou agente), a lista completa do que conta como conflito, o que fazer com o estado do git e do GitHub, onde o relatório aparece, e o critério de pronto, que a linha da fase 5 no plano de trabalho não menciona.

### 1.6 Proteção no GitHub (o que o ADR 0008 deixou em aberto)

O teste real (seção 2.6) respondeu a quase tudo o que o ADR 0008 listou como não verificado.

1. **Em repositório privado de conta gratuita, o GitHub recusa de forma explícita.** Criar ruleset, criar proteção clássica e até ler as regras voltam `403` com a mesma mensagem, que pede o plano Pro ou tornar o repositório público. Não há aceitação silenciosa. O envio direto à `main` passa.
2. **Em repositório público de conta gratuita, a regra do design funciona de ponta a ponta com ruleset.** Com a lista de dispensa vazia, o GitHub informa que o dono não pode se dispensar; o pull request do próprio dono é mesclado sem revisor; a mescla é recusada enquanto o CI roda e liberada depois do verde. O primeiro envio, que cria a `main`, passa mesmo com a regra já ativa.
3. **Tornar o repositório privado desliga a regra sem aviso, e torná-lo público a religa sozinha.** A regra continua guardada; só deixa de valer. Um pull request que estava travado ficou liberado no mesmo minuto. É um caso que o design não prevê: a limitação registrada no perfil pode ficar errada nos dois sentidos.
4. **Continua valendo o limite de fundo:** quem administra o repositório pode editar ou apagar a regra. A proteção é trava contra acidente e contra o agente que segue o fluxo, não contra quem usa as credenciais do dono para desfazê-la.

Ficou sem teste o envio direto à `main` de um repositório protegido, como dono: o classificador de segurança da sessão recusou o comando. O indicador da API diz "nunca pode se dispensar"; a confirmação por execução está descrita na seção 2.6, para o autor rodar.

## 2. Evidência

### 2.1 Hook `reference-transaction`

#### O que a documentação do git diz

Fonte: manual do git 2.56.1 lido na máquina (`man githooks`, seções "DESCRIPTION" e "reference-transaction"; `man git-config`, `core.hooksPath`). Página pública correspondente: https://git-scm.com/docs/githooks e https://git-scm.com/docs/git-config.

- **Quando dispara [V].** Em todo comando do git que atualiza referências, a cada mudança de estado da transação; por isso é chamado várias vezes por comando.
- **O que recebe [V].** Um argumento, o estado: `preparing`, `prepared`, `committed` ou `aborted`. Na entrada padrão, uma linha por referência: valor antigo, valor novo e nome completo. O valor antigo vem zerado quando a atualização é forçada ou quando a referência está sendo criada; para distinguir, o manual manda consultar o valor atual com `git rev-parse`. No estado `preparing` as referências simbólicas não são resolvidas (aparece `HEAD`, não `refs/heads/main`). Em atualização de referência simbólica, os valores vêm como `ref:<destino>`.
- **Em que estados pode recusar [V].** Só em `preparing` e `prepared`: saída diferente de zero aborta a transação. Nos outros estados a saída é ignorada.
- **Onde roda [V].** O git muda para a raiz da cópia de trabalho antes de chamar um hook (ou para o `$GIT_DIR`, em repositório sem cópia de trabalho). Exceção: os hooks disparados por um envio recebido rodam sempre em `$GIT_DIR`.
- **`core.hooksPath` [V].** Pode ser absoluto ou relativo; o relativo é resolvido a partir da pasta em que o hook roda. `/dev/null` desliga todos os hooks, e o próprio manual cita o uso por comando, com `git -c core.hooksPath=/dev/null`.

#### A partir de qual versão

| Fato | Versão | Fonte [V] |
|---|---|---|
| `core.hooksPath` | 2.9.0 | Notas da versão: https://raw.githubusercontent.com/git/git/master/Documentation/RelNotes/2.9.0.adoc |
| Hook `reference-transaction`, com os estados `prepared`, `committed` e `aborted` | 2.28.0 | O `githooks.txt` da etiqueta v2.28.0 traz a seção; o da v2.27.0 não: https://raw.githubusercontent.com/git/git/v2.28.0/Documentation/githooks.txt |
| Atualização de referência simbólica dentro da transação | 2.46.0 | Notas da versão 2.46.0 (mesmo endereço, `2.46.0.adoc`) |
| O hook deixa de disparar para o histórico de referências (reflog) | 2.48.0 | Notas da versão 2.48.0 |
| Estado `preparing`, antes de travar as referências | 2.54.0 | Notas da versão 2.54.0 |
| Hooks definidos na configuração (`hook.<nome>.command`), vários por evento | 2.54.0 | Notas da versão 2.54.0; `man git-hook` no 2.56.1 |
| Formato `reftable` como opção de `git init` | 2.45.0 | Notas da versão 2.45.0 |

Consequência prática [V]: no git 2.50.1 o hook só é chamado com `prepared`, `committed` e `aborted`. Uma regra escrita para `prepared` funciona do 2.28 ao 2.56; uma regra escrita para `preparing` não roda no git que vem com o macOS.

#### O que o hook recebe, na prática

Hook que só registra a entrada, git 2.56.1, `core.hooksPath=.githooks`. Trechos do registro [V], reformatados em uma linha por chamada (as transações de `AUTO_MERGE`, que o git abre em quase todo comando, foram omitidas):

```text
$ git commit -q -m segundo                       (na main)
== estado=preparing   0ea3993 ca58fe2 HEAD
== estado=prepared    0ea3993 ca58fe2 refs/heads/main
== estado=committed   0ea3993 ca58fe2 refs/heads/main

$ git update-ref refs/heads/main HEAD~1          (sem informar o valor antigo)
== estado=prepared    0000000 ca58fe2 refs/heads/main

$ git switch -q main
== estado=prepared    0000000 ref:refs/heads/main HEAD

$ git pack-refs --all
== estado=prepared    0000000 644a554 refs/heads/main      (grava no arquivo empacotado)
== estado=prepared    644a554 0000000 refs/heads/main      (apaga a referência solta)

$ git push -q . change/x:refs/heads/outra
(nenhuma chamada: a branch foi criada sem o hook rodar)
```

Leituras [V]:

- O nome que interessa (`refs/heads/main`) só aparece resolvido a partir de `prepared`. É o estado certo para a regra.
- O valor antigo não é confiável (vem zerado em atualização forçada). A regra tem de consultar o valor atual; `git rev-parse` dentro do hook, no estado `prepared`, devolveu o valor anterior à mudança.
- Um `git commit` chamou o hook 7 vezes; um `git switch`, mais de 10.
- No git 2.50.1, o mesmo commit gerou só `prepared` e `committed` para a `main`.

#### Demonstração reproduzível

O script abaixo cria tudo numa pasta temporária, isola a configuração global do git e imprime cada comando com a saída. Para repetir: salve como `demo.sh` e rode `sh demo.sh`. O hook da demonstração é um exemplo mínimo para a pesquisa, não uma proposta de implementação.

```sh
#!/bin/sh
# Demonstração do hook reference-transaction. Cria tudo numa pasta temporária.
D=$(mktemp -d "${TMPDIR:-/tmp}/rt-demo.XXXXXX") && cd "$D" || exit 1
D=$(pwd -P)
export LC_ALL=C GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_SYSTEM=/dev/null
export GIT_AUTHOR_NAME=Teste GIT_AUTHOR_EMAIL=teste@example.com
export GIT_COMMITTER_NAME=Teste GIT_COMMITTER_EMAIL=teste@example.com
enxuga() { sed -E "s#$D#\$D#g; s/([0-9a-f]{7})[0-9a-f]{33}/\1/g"; }
t() { printf '\n$ %s\n' "$1"; ( eval "$1" ) 2>&1 | enxuga; }
secao() { printf '\n##### %s\n' "$1"; }

secao "A. Preparo: repositorio novo, hook ligado, commit inicial"
git init -q -b main projeto && cd projeto
mkdir .githooks
cat > .githooks/reference-transaction <<'EOF'
#!/bin/sh
# A main so muda quando quem chama apresenta o commit de destino em LAND_TOKEN.
[ "$1" = prepared ] || exit 0          # so este estado existe desde o git 2.28 e pode recusar
while read -r old new ref; do
  [ "$ref" = refs/heads/main ] || continue
  cur=$(git rev-parse -q --verify refs/heads/main) || cur=
  [ "$new" = "$cur" ] && continue                         # nada muda (primeira metade do pack-refs)
  case "$new" in *[!0]*) ;; *) echo "RECUSADO: a main nao pode ser apagada" >&2; exit 1 ;; esac
  [ -z "$cur" ] && [ -z "$(git for-each-ref --count=1)" ] && continue   # repositorio ainda sem commits
  [ -n "${LAND_TOKEN:-}" ] && [ "$new" = "$LAND_TOKEN" ] && continue    # entrega
  echo "RECUSADO: a main so muda pela entrega" >&2
  exit 1
done
exit 0
EOF
chmod +x .githooks/reference-transaction
git config core.hooksPath .githooks
git add .githooks
t 'git commit -q -m "inicial" && git log --oneline main'
git switch -q -c change/x; echo b > b.txt; git add b.txt; git commit -q -m "mudanca x"; git switch -q main

secao "B. Recusas: caminhos que alteram a main"
t 'git commit --allow-empty -m "direto na main"'
t 'git commit --no-verify --allow-empty -m "direto, com --no-verify"'
t 'git merge --ff-only change/x'
t 'git update-ref refs/heads/main change/x'
t 'git reset -q --hard change/x'
t 'git checkout -q -B main change/x'
t 'git fetch -q --update-head-ok . change/x:main'
t 'git branch -m main principal'
t 'git update-ref -d refs/heads/main'
t 'git log --oneline main'

secao "C. Aceitacao: a mesma operacao com o commit de destino declarado"
t 'novo=$(git commit-tree -p main -m "Entrega a mudanca x" "change/x^{tree}"); LAND_TOKEN=$novo git merge -q --ff-only $novo; echo "saida: $?"; git log --oneline main; ls'
t 'LAND_TOKEN=$(git rev-parse change/x) git commit --allow-empty -m "token de outro commit"'

secao "D. Manutencao do git: o pack-refs tambem passa pela main"
t 'git pack-refs --all; echo "saida do pack-refs: $?"'
t 'git gc -q; echo "saida do gc: $?"'
t 'git config gc.packRefs false; git gc -q; echo "saida do gc com gc.packRefs=false: $?"'

secao "E. Copias isoladas (worktrees) com core.hooksPath relativo"
git worktree add -q ../copia -b change/y
t 'cd ../copia && git commit -q --allow-empty -m "trabalho em change/y" && echo "commit em change/y: aceito"'
t 'cd ../copia && git update-ref refs/heads/main HEAD'
t 'cd ../copia && printf "#!/bin/sh\nexit 0\n" > .githooks/reference-transaction && git update-ref refs/heads/main HEAD; echo "saida: $?"; git log --oneline -1 main; git status --short'
( cd ../copia && git checkout -q .githooks ); git -c core.hooksPath=/dev/null update-ref refs/heads/main change/y~1; git reset -q --hard

secao "F. git push para o proprio repositorio (o hook roda dentro de .git)"
t 'git push . change/y:main 2>&1 | grep -E "rejected|refusing"'
git switch -q --detach
t 'git push -q . change/y:main; echo "saida: $?"; git log --oneline -1 main'
git -c core.hooksPath=/dev/null update-ref refs/heads/main change/y~1
git config core.hooksPath "$D/projeto/.githooks"
t 'git config core.hooksPath; git push -q . change/y:main; echo "saida: $?"; git log --oneline -1 main'
t 'cd ../copia && printf "#!/bin/sh\nexit 0\n" > .githooks/reference-transaction && git update-ref refs/heads/main HEAD; echo "saida: $?"; git checkout -q .githooks'
git switch -q main

secao "G. O que o hook nao impede"
t 'git -c core.hooksPath=/dev/null update-ref refs/heads/main change/y && git log --oneline -1 main'
git -c core.hooksPath=/dev/null update-ref refs/heads/main change/y~1
t 'git rev-parse change/y > .git/refs/heads/main && git log --oneline -1 main'
git -c core.hooksPath=/dev/null update-ref refs/heads/main change/y~1; git reset -q --hard

secao "H. Remoto local: o hook do repositorio de trabalho nao ve a main do remoto"
git init -q --bare ../origin.git
git remote add origin ../origin.git
t 'git push -q origin main && git ls-remote origin'
t 'git push origin change/y:main; echo "saida: $?"; git ls-remote origin refs/heads/main'
secao "H2. O mesmo hook instalado no remoto recusa"
cp .githooks/reference-transaction ../origin.git/hooks/reference-transaction
t 'git push origin change/x:refs/heads/main --force; echo "saida: $?"'
t 'git push -q origin change/x:refs/heads/change/x; echo "saida: $?"'
secao "H3. Hook pre-push no repositorio de trabalho recusa antes de enviar"
rm ../origin.git/hooks/reference-transaction
cat > .githooks/pre-push <<'EOF'
#!/bin/sh
while read -r local_ref local_sha remote_ref remote_sha; do
  if [ "$remote_ref" = refs/heads/main ]; then
    echo "RECUSADO (pre-push): envio direto para a main de $1" >&2; exit 1
  fi
done
exit 0
EOF
chmod +x .githooks/pre-push
t 'git push origin change/x:main --force; echo "saida: $?"'
t 'git push --no-verify -q origin change/x:main --force; echo "saida: $?"; git ls-remote origin refs/heads/main'
```

Saída no git 2.56.1 [V]. Os hashes mudam a cada execução.

```text
##### A. Preparo: repositorio novo, hook ligado, commit inicial

$ git commit -q -m "inicial" && git log --oneline main
e331828 inicial

##### B. Recusas: caminhos que alteram a main

$ git commit --allow-empty -m "direto na main"
RECUSADO: a main so muda pela entrega
fatal: in 'prepared' phase, update aborted by the reference-transaction hook

$ git commit --no-verify --allow-empty -m "direto, com --no-verify"
RECUSADO: a main so muda pela entrega
fatal: in 'prepared' phase, update aborted by the reference-transaction hook

$ git merge --ff-only change/x
Updating e331828..9adf455
Fast-forward
RECUSADO: a main so muda pela entrega
fatal: in 'prepared' phase, update aborted by the reference-transaction hook

$ git update-ref refs/heads/main change/x
RECUSADO: a main so muda pela entrega
fatal: in 'prepared' phase, update aborted by the reference-transaction hook

$ git reset -q --hard change/x
RECUSADO: a main so muda pela entrega
fatal: in 'prepared' phase, update aborted by the reference-transaction hook

$ git checkout -q -B main change/x
RECUSADO: a main so muda pela entrega
fatal: in 'prepared' phase, update aborted by the reference-transaction hook

$ git fetch -q --update-head-ok . change/x:main
RECUSADO: a main so muda pela entrega
fatal: in 'prepared' phase, update aborted by the reference-transaction hook

$ git branch -m main principal
RECUSADO: a main nao pode ser apagada
fatal: in 'prepared' phase, update aborted by the reference-transaction hook

$ git update-ref -d refs/heads/main
RECUSADO: a main nao pode ser apagada
fatal: in 'prepared' phase, update aborted by the reference-transaction hook

$ git log --oneline main
e331828 inicial

##### C. Aceitacao: a mesma operacao com o commit de destino declarado

$ novo=$(git commit-tree -p main -m "Entrega a mudanca x" "change/x^{tree}"); LAND_TOKEN=$novo git merge -q --ff-only $novo; echo "saida: $?"; git log --oneline main; ls
saida: 0
1518bf2 Entrega a mudanca x
e331828 inicial
b.txt

$ LAND_TOKEN=$(git rev-parse change/x) git commit --allow-empty -m "token de outro commit"
RECUSADO: a main so muda pela entrega
fatal: in 'prepared' phase, update aborted by the reference-transaction hook

##### D. Manutencao do git: o pack-refs tambem passa pela main

$ git pack-refs --all; echo "saida do pack-refs: $?"
RECUSADO: a main nao pode ser apagada
fatal: in 'prepared' phase, update aborted by the reference-transaction hook
saida do pack-refs: 128

$ git gc -q; echo "saida do gc: $?"
RECUSADO: a main nao pode ser apagada
fatal: in 'prepared' phase, update aborted by the reference-transaction hook
error: failed to run pack-refs
saida do gc: 0

$ git config gc.packRefs false; git gc -q; echo "saida do gc com gc.packRefs=false: $?"
saida do gc com gc.packRefs=false: 0

##### E. Copias isoladas (worktrees) com core.hooksPath relativo

$ cd ../copia && git commit -q --allow-empty -m "trabalho em change/y" && echo "commit em change/y: aceito"
commit em change/y: aceito

$ cd ../copia && git update-ref refs/heads/main HEAD
RECUSADO: a main so muda pela entrega
fatal: in 'prepared' phase, update aborted by the reference-transaction hook

$ cd ../copia && printf "#!/bin/sh\nexit 0\n" > .githooks/reference-transaction && git update-ref refs/heads/main HEAD; echo "saida: $?"; git log --oneline -1 main; git status --short
saida: 0
41bb497 trabalho em change/y
 M .githooks/reference-transaction

##### F. git push para o proprio repositorio (o hook roda dentro de .git)

$ git push . change/y:main 2>&1 | grep -E "rejected|refusing"
remote: error: refusing to update checked out branch: refs/heads/main
 ! [remote rejected] change/y -> main (branch is currently checked out)

$ git push -q . change/y:main; echo "saida: $?"; git log --oneline -1 main
saida: 0
41bb497 trabalho em change/y

$ git config core.hooksPath; git push -q . change/y:main; echo "saida: $?"; git log --oneline -1 main
$D/projeto/.githooks
RECUSADO: a main so muda pela entrega
fatal: in 'prepared' phase, update aborted by the reference-transaction hook
send-pack: unexpected disconnect while reading sideband packet
fatal: the remote end hung up unexpectedly
saida: 128
1518bf2 Entrega a mudanca x

$ cd ../copia && printf "#!/bin/sh\nexit 0\n" > .githooks/reference-transaction && git update-ref refs/heads/main HEAD; echo "saida: $?"; git checkout -q .githooks
RECUSADO: a main so muda pela entrega
fatal: in 'prepared' phase, update aborted by the reference-transaction hook
saida: 128

##### G. O que o hook nao impede

$ git -c core.hooksPath=/dev/null update-ref refs/heads/main change/y && git log --oneline -1 main
41bb497 trabalho em change/y

$ git rev-parse change/y > .git/refs/heads/main && git log --oneline -1 main
41bb497 trabalho em change/y

##### H. Remoto local: o hook do repositorio de trabalho nao ve a main do remoto

$ git push -q origin main && git ls-remote origin
1518bf2	refs/heads/main

$ git push origin change/y:main; echo "saida: $?"; git ls-remote origin refs/heads/main
To ../origin.git
   1518bf2..41bb497  change/y -> main
saida: 0
41bb497	refs/heads/main

##### H2. O mesmo hook instalado no remoto recusa

$ git push origin change/x:refs/heads/main --force; echo "saida: $?"
RECUSADO: a main so muda pela entrega
fatal: in 'prepared' phase, update aborted by the reference-transaction hook
send-pack: unexpected disconnect while reading sideband packet
fatal: the remote end hung up unexpectedly
saida: 128

$ git push -q origin change/x:refs/heads/change/x; echo "saida: $?"
saida: 0

##### H3. Hook pre-push no repositorio de trabalho recusa antes de enviar

$ git push origin change/x:main --force; echo "saida: $?"
RECUSADO (pre-push): envio direto para a main de origin
error: failed to push some refs to '../origin.git'
saida: 1

$ git push --no-verify -q origin change/x:main --force; echo "saida: $?"; git ls-remote origin refs/heads/main
saida: 0
9adf455	refs/heads/main
```

O mesmo script no git 2.50.1 [V] deu os mesmos resultados, com duas diferenças de texto: a mensagem de recusa é `fatal: ref updates aborted by hook`, e o `git gc` que não consegue empacotar sai com erro (`fatal: failed to run pack-refs`, saída 128) em vez de só avisar.

#### O que a demonstração mostra, bloco a bloco

- **A. Commit inicial [V].** A regra "sem nenhuma referência no repositório, a criação da `main` passa" deixou o commit inicial entrar com o hook já ligado. Alternativa não testada: o setup fazer o commit inicial apresentando a mesma autorização da entrega, sem exceção no hook.
- **B. Recusas [V].** Nove caminhos recusados; a `main` ficou onde estava. `--no-verify` não pula este hook (ele pula os de commit e o `pre-push`).
- **C. Aceitação [V].** A mesma operação passa quando o commit de destino é declarado; declarar outro commit não serve.
- **D. Manutenção [V].** `git pack-refs` e `git gc` esbarram na recusa de exclusão. Com `gc.packRefs=false`, o `gc` deixa de empacotar referências e roda limpo. Em teste separado, a exceção "exclusão em que o valor antigo é o atual passa" liberou o `pack-refs`, mas também liberou `git branch -m main principal`: a metade "apagar" do renomear tem a mesma forma. Em outro teste, com `git init --ref-format=reftable`, `pack-refs` e `gc` não chamaram o hook nenhuma vez.
- **E. Cópias isoladas, caminho relativo [V].** A recusa funciona a partir da cópia. Mas o hook usado é o arquivo da própria cópia: trocado por um que sempre aceita, sem commit, `git update-ref refs/heads/main HEAD` passou. Por inferência [I], uma cópia criada de um commit anterior à existência do hook também fica sem ele.
- **F. Envio ao próprio repositório [V].** Com a `main` em uso em alguma pasta, o git recusa sozinho (`receive.denyCurrentBranch`). Com a pasta principal fora da `main`, `git push . change/y:main` passou sem chamar o hook, porque o caminho relativo é procurado dentro de `.git`. Com `core.hooksPath` absoluto, apontando para a `.githooks` da pasta principal, o envio foi recusado, e a troca do arquivo na cópia isolada deixou de ter efeito.
- **G. O que não impede [V].** `git -c core.hooksPath=/dev/null` e a gravação direta em `.git/refs/heads/main` moveram a `main` sem recusa.
- **H. Remoto local [V].** O hook do repositório de trabalho não recusou `git push origin change/y:main`: a `main` do remoto mudou. O mesmo arquivo de hook, copiado para a pasta de hooks do remoto, recusou o envio (a mensagem que chega a quem envia é a de conexão interrompida, feia mas inequívoca). O hook `pre-push` no repositório de trabalho recusou antes de enviar, com mensagem limpa, e foi pulado por `git push --no-verify`.

Dois testes fora do script [V]:

- **Hook na pasta comum.** Com o arquivo em `.git/hooks/` e sem `core.hooksPath`, a recusa valeu a partir de uma cópia isolada (que enxerga a mesma pasta de hooks) e também no `git push .` com a `main` fora de uso.
- **Custo.** Dez commits vazios em sequência, média por commit: 19 ms sem hook; 74 ms com hook em shell que sai cedo; 621 ms com hook em Python iniciado por `uv run --no-cache --script`.

#### Resumo: o que o hook consegue e o que não consegue no modo local

| Tentativa de alterar a `main` | Resultado |
|---|---|
| `commit`, `commit --no-verify`, `merge`, `reset --hard`, `checkout -B`, `update-ref`, `fetch --update-head-ok`, renomear, apagar | Recusa [V] |
| `git push . <branch>:main` com a `main` em uso em alguma pasta | O próprio git recusa [V] |
| `git push . <branch>:main` com a `main` fora de uso | Passa com caminho relativo; recusa com caminho absoluto ou hook na pasta comum [V] |
| Comando rodado numa cópia isolada cujo arquivo de hook foi alterado ou não existe | Passa com caminho relativo; recusa com caminho absoluto [V] |
| `git -c core.hooksPath=/dev/null ...`, `git config --unset core.hooksPath` | Passa [V]. Quem barra é o guard de comandos da sessão (fase 4, decisão D11) |
| Gravar direto no arquivo da referência dentro de `.git` | Passa [V]. Nenhum hook do git vê |
| `git push origin <branch>:main` (a `main` do remoto) | Passa [V]. Quem barra é o `pre-push`, um hook no remoto, ou a proteção do GitHub |
| Clone novo do repositório | Sem hook até alguém ligar [I]: a configuração não é versionada (regra K-10) |

### 2.2 Comando `land`

#### O que o design já fixa

Seção 05: no modo local cada mudança continua em branch e cópia isolada; o `land` roda antes as verificações que o CI rodaria (`check`, `test`, `accept`, `build` e os sensores de integridade) e só então atualiza a `main`; o hook nega qualquer outra alteração. Seção 03: o arquivamento acontece na própria branch, antes da entrega. No modo com GitHub, a entrega de hoje é `gh pr merge --squash` (um commit por mudança).

#### Encadeamento testado [V]

Rodado em repositório descartável, com o hook na pasta comum:

1. `git merge-base --is-ancestor main change/<id>`: a `main` tem de ser ancestral da ponta da branch. Sem isso, a árvore testada não contém o que entrou na `main` depois.
2. As verificações rodam na cópia isolada, na ponta da branch (não testado aqui: são os comandos do projeto).
3. `novo=$(git commit-tree -p main -m "<mensagem>" "change/<id>^{tree}")`: cria o commit de entrega sem tocar em nenhuma pasta nem em nenhuma referência. A árvore dele é a da ponta da branch (conferido com `git rev-parse`).
4. `LAND_TOKEN=$novo git -C <pasta principal> merge --ff-only "$novo"`: uma transação sobre `refs/heads/main`, aceita pelo hook; os arquivos da pasta principal são atualizados.
   - Com um arquivo local não rastreado que a entrega sobrescreveria, o git abortou sozinho e a `main` não mudou.
   - Com um arquivo local que não conflita, a entrega passou e o arquivo ficou intacto.
5. Se a pasta principal não está na `main`: `git update-ref refs/heads/main "$novo" "$antigo"`, com o valor antigo esperado. Com o valor errado, o próprio git recusa ("is at ... but expected ..."), o que protege de duas entregas ao mesmo tempo.
6. Depois: `git worktree remove` e `git branch -D`. O `git branch -d` recusa, porque para o git a branch "não foi mesclada" (a entrega é um commit novo).

Onde o hook entra: no passo 4 ou 5, e só ali. Todos os outros passos não tocam em `refs/heads/main`.

#### Alternativas para a forma da entrega

| Alternativa | A favor | Contra |
|---|---|---|
| Commit único por `commit-tree` + `merge --ff-only` (testado) | Um commit por mudança, igual ao modo com GitHub; a árvore entregue é a testada; não precisa de pasta limpa para montar o commit | Os commits intermediários somem da `main`; a branch precisa de `-D` para ser apagada |
| Avanço direto (`merge --ff-only` da branch) | Nenhum commit novo; `branch -d` funciona | Histórico da `main` diferente entre os dois modos; os commits de trabalho do agente ficam na `main` |
| Commit de merge (`merge --no-ff`) | Preserva tudo | Precisa de pasta de trabalho limpa na `main` para montar o merge; histórico mais difícil de ler para quem não é programador |
| `update-ref` puro, sem tocar na pasta principal | Não depende do estado da pasta principal | A pasta principal fica com arquivos velhos e aparenta ter mudanças pendentes até alguém sincronizar [I] |
| Remoto local sem cópia de trabalho, com hook de recebimento que roda as verificações; `land` vira `git push` | Imita o servidor: as verificações rodam fora da cópia de trabalho; o guard de início de sessão (ADR 0012) passa a funcionar também no modo local, porque existe `origin` | Mais peças (um segundo repositório por projeto); as verificações rodam dentro de um hook, com saída ruim; continua na mesma máquina |

#### Alternativas para o `land` se identificar ao hook

| Alternativa | A favor | Contra |
|---|---|---|
| Variável de ambiente com o commit de destino (testado) | Mínimo; vale só para um commit exato | Qualquer comando pode definir a variável; o guard de comandos da sessão teria de negar a menção a ela |
| Arquivo dentro de `.git` com o commit ou a árvore autorizada, gravado pelo `land` e apagado depois | Não aparece na linha de comando; pode guardar a evidência (que árvore passou em quê) | Estado a limpar quando o `land` falha no meio; quem escreve em `.git` forja igual |
| Sem credencial: o hook aceita qualquer avanço que seja um único commit sobre a `main` atual | Nada a forjar | Não distingue a entrega de um `git commit` direto na `main`; não serve |

### 2.3 GitHub: CODEOWNERS e a regra de proteção

Documentação oficial do GitHub (docs.github.com e o texto-fonte em `github/docs`), lida em 2026-12-09. Os endereços abaixo são relativos a `https://docs.github.com/en`.

#### CODEOWNERS como segunda aprovação

- **O que bloqueia o merge [V].** Na proteção clássica, a opção de exigir pull request e, dentro dela, a de exigir revisão dos donos do código; basta a aprovação de um dos donos. No ruleset, a regra `pull_request` com `require_code_owner_review`. Fontes: `/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches`, `/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/available-rules-for-rulesets`, `/rest/repos/rules`.
- **Exigir dono sem exigir número de aprovações.** O esquema do ruleset aceita `required_approving_review_count: 0` junto de `require_code_owner_review: true` [V]. A documentação não diz se, com zero, a revisão do dono continua bloqueando. No teste real (seção 2.6), com o dono como autor e único dono de código, não bloqueou.
- **Quem pode ser dono [V].** Quem tem permissão de escrita. Em repositório de conta pessoal existem só dois níveis, dono e colaborador; o colaborador tem leitura e escrita e pode atuar como dono de código. Times só existem em organização. Fontes: `/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-code-owners`, `/repositories/managing-your-repositorys-settings-and-features/repository-access-and-collaboration/permission-levels-for-a-personal-account-repository`.
- **Autor não aprova o próprio pull request [V].** Fonte: `/pull-requests/how-tos/review-pull-requests/approving-a-pull-request-with-required-reviews`. Quando o único dono é o autor, a documentação é omissa. No teste real (seção 2.6), ficou travado com uma aprovação exigida e passou com zero.
- **O dono da conta passa por cima, na proteção clássica [V].** Por padrão as restrições não valem para quem administra o repositório; a opção que as estende a administradores vem desligada (`enforce_admins` na API). Fonte: `about-protected-branches`, seção sobre não permitir contorno.
- **Qual arquivo vale [V].** O da branch de destino do pull request. Locais procurados, nesta ordem: `.github/`, raiz, `docs/`; usa o primeiro. Acima de 3 MB não é carregado. Linha com erro de sintaxe é ignorada; dentro do arquivo, o último padrão que casa vence. Erros: a interface destaca, e existe `GET /repos/{owner}/{repo}/codeowners/errors`. Fontes: `about-code-owners`, `/rest/repos/repos#list-codeowners-errors`.
- **Revisores obrigatórios por padrão de arquivo [V].** Regra mais nova dos rulesets, só com times; a documentação diz que não existe em repositório de conta pessoal. Não serve ao público do plugin.
- **Repositório privado em conta gratuita.** O recurso não está disponível (ADR 0008). Se o arquivo fica totalmente inerte ali (sem pedido automático de revisão), a documentação não diz.

Síntese para o design. O design prevê CODEOWNERS "com mais de uma pessoa". Pelas fontes, "mais de uma pessoa" precisa significar: uma segunda conta do GitHub, convidada como colaboradora, e os pull requests da mudança abertos por uma conta diferente da de quem aprova. Como o agente usa as credenciais de quem está na máquina, a aprovação tem de vir da outra pessoa, na interface do GitHub. O passo de entrega atual (o agente mescla quando o CI fica verde) deixa de valer para esses projetos [I].

#### Rulesets e proteção clássica

- **Criação pela API [V].** Ruleset: `POST /repos/{owner}/{repo}/rulesets`, com `enforcement` (`active` ou `disabled`; `evaluate` só em Enterprise), `bypass_actors`, `conditions.ref_name.include` (aceita `~DEFAULT_BRANCH`) e as regras `pull_request`, `required_status_checks`, `deletion` e `non_fast_forward`. Respostas documentadas: 201, 404, 422 e 500; nenhum 403. Clássica: `PUT /repos/{owner}/{repo}/branches/{branch}/protection`; respostas 200, 403, 404 e 422, sem descrição do 403. Em nenhum dos dois há texto de erro documentado para plano sem o recurso; o teste real (seção 2.6) obteve `403` nos dois, com a mesma mensagem. Fontes: `/rest/repos/rules`, `/rest/branches/branch-protection`.
- **Método de merge [V].** A regra `pull_request` do ruleset aceita `allowed_merge_methods`; `["squash"]` fixa o método que o fluxo já usa. Se o método exigido estiver desligado nas configurações do repositório, o merge trava.
- **Dispensa [V].** No ruleset, quem pode se dispensar é uma lista explícita; a resposta da API traz `current_user_can_bypass` (`always`, `pull_requests_only`, `never`, `exempt`). A documentação não tem a frase "com a lista vazia, o dono fica sujeito". No teste real (seção 2.6), o campo veio `never` para o dono de conta pessoal.
- **Leitura do que vale [V].** `GET /repos/{owner}/{repo}/rules/branches/{branch}` devolve as regras ativas que se aplicam à branch (não devolve as de rulesets desligados). Não cobre a proteção clássica, que se lê em `GET .../branches/{branch}/protection`. Se reflete a falta de aplicação por plano, a documentação não diz; no teste real, em repositório privado de conta gratuita a própria leitura volta `403`.
- **Quem pode desfazer [V].** Quem administra o repositório cria, edita, desliga e apaga rulesets e regras clássicas.
- **Verificações obrigatórias [V].** A verificação é identificada pelo nome do job. O modelo de CI do kit tem um job de nome `verificações`, com acento: é essa a cadeia a registrar. Armadilhas documentadas: fluxo pulado por filtro de caminho ou de branch deixa a verificação pendente e trava o merge; job pulado por condição conta como sucesso; a verificação precisa ter rodado com sucesso no repositório nos últimos sete dias. Fonte: `/pull-requests/how-tos/merge-and-close-pull-requests/troubleshooting-required-status-checks`.
- **Primeiro envio.** Se a regra de pull request barra o envio que cria a `main`, a documentação não diz. Existe o parâmetro `do_not_enforce_on_create` para as verificações obrigatórias, o que sugere que a criação pode ser barrada [I]. No teste real (seção 2.6), com a regra de pull request ativa e sem verificações exigidas, o primeiro envio passou.
- **Plano da conta.** `GET /user` tem o objeto `plan`, opcional; a documentação não diz qual permissão o expõe. No teste real, com as permissões padrão do `gh` (`repo`, `workflow`, `read:org`, `gist`), o campo não veio. Não há indicador de plano documentado no nível do repositório; na prática, o `403` da leitura de rulesets serve de indicador.
- **Mudança de visibilidade.** O que acontece com uma regra existente quando o repositório passa de público a privado em conta gratuita: a documentação não diz. No teste real, a regra foi mantida, deixou de valer, e voltou a valer sozinha na volta a público.
- **Proteção de envio contra segredos [V].** Confirma o ADR 0008. Detalhe a conferir na implementação: pela página lida, em repositório público ela é gratuita, mas no nível do repositório precisa ser ligada; existe, ligada por padrão, uma proteção no nível do usuário para envios a repositórios públicos. Fonte: `/code-security/concepts/secret-security/push-protection`.

### 2.4 Adaptadores

#### Ferramentas citadas

O design (seção 04) cita Codex, Cursor e Copilot. A pesquisa de origem (`estrutura-repositorio-agentes-ia-2026-12.md`, seção 6.1) cita também Gemini CLI e Antigravity, Kiro, Windsurf e opencode. A tabela cobre todas.

Redirecionamentos conferidos por mim, pelo cabeçalho da resposta [V]: `cursor.com/docs/context/rules` responde 308 para `docs.grok.com/build/agents-window/rules`; `developers.openai.com/codex/guides/agents-md`, 308 para `learn.chatgpt.com/docs/agent-configuration/agents-md`; `docs.windsurf.com/windsurf/cascade/agents-md`, 308 para `docs.devin.ai/desktop/cascade/agents-md`. Não investiguei o motivo; registro o que a documentação oficial serve hoje.

#### Como cada uma carrega instruções hoje

Layout considerado: `AGENTS.md` na raiz, `CLAUDE.md` só com `@AGENTS.md`, e no `AGENTS.md` a linha `@scripts/checks/protocol.md` (decisão A3 da fase 4). Tudo [V] por leitura de documentação ou de código-fonte, salvo onde diz "omissa".

| Ferramenta | Lê `AGENTS.md` | Expande a linha `@...` | Lê `CLAUDE.md` também | Lê os guards de `.claude/settings.json` | Como conferir o que carregou |
|---|---|---|---|---|---|
| Claude Code | Pelo import do `CLAUDE.md`; sem `CLAUDE.md`, direto (2.1.277 em diante) | Sim, até 4 saltos, relativo ao arquivo que importa. Import inexistente: omissa | (é o próprio) | Sim | `/memory`, `/context all`; evento `InstructionsLoaded` |
| Codex | Sim: da raiz até a pasta atual, um por pasta; `AGENTS.override.md` substitui | Não: o código insere o texto como está | Não (só se configurado como nome alternativo e sem `AGENTS.md` na pasta) | Não; hooks próprios em `.codex/hooks.json`, com revisão por hash | `codex debug prompt-input`; pedir o resumo das instruções |
| Cursor (documentado como Grok Build) | Sim, raiz e aninhados | Não: vira referência que o agente lê "quando precisa" | Sim, no editor e no terminal | Sim, nas duas superfícies, ligado por padrão; `Bash` vira `Shell`, `Edit` vira `Write`; só a saída 2 bloqueia | Terminal: `grok inspect`. Editor: painel de regras; por sessão, omissa |
| Copilot CLI | Sim, raiz, pasta atual e intermediárias | Sim, recursivo, só dentro do repositório | Sim (remove cópias idênticas; o caso de um arquivo que só importa: omissa) | Sim | `/instructions`; `copilot instruction list` |
| Copilot, agente na nuvem | Sim, o mais próximo vence | Omissa | Sim, o da raiz | Não: só `.github/hooks/*.json` | Registros da sessão; sem indicador próprio |
| Copilot no VS Code | Sim | Omissa | Depende do motor escolhido | Sim, no motor Copilot (em prévia) | "Chat: Open Customizations"; referências da resposta |
| Gemini CLI | Só com `context.fileName` no `.gemini/settings.json` | Sim, até 5 níveis (a documentação fala de `GEMINI.md`; o código aplica a qualquer arquivo de contexto) | Não | Não | `/memory list`, `/memory show` |
| Antigravity | Sim, na pasta do projeto e acima | Contraditória: uma página diz que `@arquivo` não é incorporado; o registro de mudanças da 2.11.0 diz que passou a ser | Não | Não | Painel de personalizações; no terminal, omissa |
| Devin Desktop e Devin CLI (antigo Windsurf) | Sim | Omissa | Sim, como regra à parte | Sim, automaticamente, no formato do Claude Code | `devin rules list`; `/hooks` |
| Kiro | Sim, sempre incluído | Omissa; a sintaxe própria é `#[[file:caminho]]` | Omissa | Não | `/context show` |
| opencode | Sim, da pasta atual para cima | Omissa; não achado no código de descoberta | Só quando não há `AGENTS.md` na pasta | Não; usa plugins | Sem comando documentado |

Outros fatos que pesam [V]:

- **Limites de tamanho.** Codex: 32 KiB somados (`project_doc_max_bytes`), o excedente é cortado com aviso. Antigravity: 24.000 bytes por arquivo, depois das inclusões. opencode: arquivo acima de 512 KiB é ignorado (código). Claude Code: alvo de 200 linhas, arquivo acima de 4 MiB é pulado. O limite que a fase 4 fixou (decisão A5: 200 linhas e 16.000 bytes somados) cabe em todos.
- **Confiança na pasta.** Codex não carrega o `AGENTS.md` de projeto marcado como não confiável. Gemini CLI ignora o `settings.json` do projeto em pasta não confiável, e com ele o `context.fileName`. Kiro não carrega as instruções do projeto sem confiança (se isso inclui o `AGENTS.md` da raiz, omissa).
- **Mudanças de produto.** O Gemini CLI saiu do plano gratuito em 2026-06-18, substituído pelo Antigravity CLI, e segue mantido para clientes corporativos (aviso em `geminicli.com/docs/cli/gemini-md/`). O Windsurf passou a se chamar Devin Desktop em 2026-06-02, e o agente antigo não abre conversas novas (`docs.devin.ai/desktop/devin-desktop-faq.md`).
- **O padrão `AGENTS.md`.** Especifica um arquivo Markdown na raiz, sem campos obrigatórios, com o mais próximo vencendo em subpastas. Não trata de importação, tamanho nem cabeçalho. É mantido pela Agentic AI Foundation, na Linux Foundation. Fonte: https://agents.md.
- **Evento `InstructionsLoaded` do Claude Code.** Não dispara para um `AGENTS.md` lido direto; dispara, com motivo `include`, quando um `CLAUDE.md` o importa. Reforça a escolha pelo `CLAUDE.md` que importa (seção 04).

Fontes principais, todas lidas em 2026-12-09: Codex, `learn.chatgpt.com/docs/agent-configuration/agents-md`, `learn.chatgpt.com/docs/hooks` e `codex-rs/core/src/agents_md.rs` no repositório `openai/codex`; Cursor, `docs.grok.com/build/agents-window/rules`, `docs.grok.com/build/features/project-rules` e `docs.grok.com/build/agents-window/reference/third-party-hooks`; Copilot, `docs.github.com/en/copilot/reference/custom-instructions-support`, `docs.github.com/en/copilot/how-tos/copilot-cli/customize-copilot/add-custom-instructions` e `docs.github.com/en/copilot/reference/hooks-configuration`; VS Code, `code.visualstudio.com/docs/agents/reference/custom-instructions-reference`; Claude Code, `code.claude.com/docs/en/memory` e `code.claude.com/docs/en/hooks`; Gemini CLI, `geminicli.com/docs/cli/gemini-md/`, `geminicli.com/docs/reference/memport/` e `packages/core/src/utils/memoryDiscovery.ts` no repositório `google-gemini/gemini-cli`; Antigravity, `antigravity.google/docs/rules/` e `antigravity.google/docs/changelog/`; Devin, `docs.devin.ai/cli/extensibility/rules.md` e `docs.devin.ai/cli/extensibility/hooks/overview.md`; Kiro, `kiro.dev/docs/steering/`; opencode, `opencode.ai/docs/instructions/`.

#### O que um roteiro de validação na ferramenta real teria de provar

Comum a todas (técnica: uma frase-marcador única no `AGENTS.md` e outra no `protocol.md`):

1. **O `AGENTS.md` entrou na sessão.** Pelo comando de inspeção da ferramenta, quando existe; senão, pedindo ao agente a frase-marcador sem deixá-lo abrir arquivos.
2. **O protocolo entrou na sessão.** A frase-marcador do `protocol.md` aparece sem leitura de arquivo. É o ponto em que as ferramentas mais divergem.
3. **Nada entrou em dobro.** Onde a ferramenta lê `AGENTS.md` e `CLAUDE.md`, conferir se o conteúdo aparece uma vez.
4. **O que acontece com os guards.** Onde a ferramenta lê `.claude/settings.json`: ler `.env` é negado? Editar o aceite congelado é negado? O pedido de confirmação chega à pessoa, vira negação, ou passa em silêncio? Os guards do kit foram escritos para o formato de entrada e de resposta do Claude Code; em outra ferramenta, a combinação perigosa é o guard falhar e a ferramenta tratar a falha como "segue".
5. **Pasta não confiável.** O que carrega e o que deixa de carregar.
6. **A ferramenta consegue seguir o ciclo sem as skills.** O plano de trabalho diz que as skills rodam só no Claude Code; o roteiro precisa dizer até onde o protocolo em texto leva (por exemplo, da triagem ao gate 1) e onde para.

Específico, pelo que a documentação promete:

- **Codex:** o protocolo não chega sozinho; provar se o agente o abre por conta própria ou se é preciso outro mecanismo. Conferir o aviso de corte aos 32 KiB com o `AGENTS.md` global da pessoa somado. Nenhum guard roda sem `.codex/hooks.json`.
- **Cursor:** o protocolo só entra se o agente abrir o arquivo. Cada guard dispara com os nomes trocados (`Shell`, `Write`)? O `CLAUDE.md` com uma linha só gera ruído?
- **Copilot CLI:** é a mais compatível no papel (expande a linha, lê os guards). Provar a expansão, a carga única e cada guard.
- **Gemini CLI:** sem `context.fileName` nada carrega; o adaptador seria esse arquivo de configuração. Com ele, provar a expansão.
- **Devin:** os guards são lidos automaticamente; provar se os filtros por nome de ferramenta casam e se a saída 2 bloqueia.

### 2.5 Diagnóstico de repositório existente

#### O que o design já define

- Seção 05: em pasta com conteúdo, o setup "só diagnostica"; o diagnóstico é só leitura, entrega um relatório com três listas (o que existe e seria aproveitado, o que seria criado, o que conflita), não altera nada, e a aplicação fica para a trilha brownfield. Exemplos de conflito: um `CLAUDE.md` com conteúdo próprio, hooks já configurados, CI existente.
- Plano de trabalho, tabela de decisões: "Na v1 o setup só entrega diagnóstico".
- Skill `setup` de hoje (0.2.8), passo 2: reconhece pasta vazia e preparação retomada; em qualquer outro caso, diz que esta versão só prepara pasta vazia e para. O gerador (`scaffold`) recusa pasta não vazia e tem a lista explícita dos arquivos que cria.

#### O que continua aberto

1. **Quem produz o relatório.** Um script (resultado repetível, testável com pasta de exemplo) ou o agente, lendo a pasta.
2. **A lista do que conta como conflito.** O design dá três exemplos. Candidatos óbvios pela árvore mínima [I]: `AGENTS.md`, `CLAUDE.md`, `README.md`, `.gitignore`, `.env.example`, `scripts/check`, `test`, `accept`, `build` e `status`, `scripts/checks/`, `.githooks/`, `.claude/settings.json`, `.github/workflows/`, `docs/product.md`, `docs/profile.toml`, `components.toml`. E os que não são arquivo: `core.hooksPath` já apontando para outro lugar, outro gerenciador de git hooks, arquivos de instrução de outras ferramentas.
3. **Estado do git e do GitHub.** Pasta sem repositório; repositório sem commits; branch principal com outro nome; remoto já existente; proteção já configurada; alterações não commitadas; pasta dentro de um repositório maior. O design não diz se entram no diagnóstico.
4. **Onde o relatório aparece.** "Não altera nada" impede gravar um arquivo na pasta. Resta a conversa, ou um arquivo fora do projeto.
5. **Critério de "aproveitado".** Um `README.md` existente é aproveitado ou conflita? Um CI existente que já roda testes?
6. **Segredos.** O diagnóstico lê a pasta de um projeto que ainda não tem guards. Se ele deve evitar abrir arquivos de segredos, e como, não está dito.
7. **Critério de pronto.** A linha da fase 5 só fala de envio recusado e de adaptadores. Não há critério para o diagnóstico.
8. **Dependência da fase 4.** A lista de arquivos do kit muda de lugar na fase 4. Um diagnóstico que a reaproveite depende de a fase 4 ter entrado.

### 2.6 Teste real no GitHub

Feito em 2026-12-09, com autorização do autor, em dois repositórios descartáveis de uma conta pessoal: um privado e um público. O plano gratuito da conta foi deduzido da mensagem de recusa, porque `GET /user` não devolveu o campo `plan`. Chamadas feitas com `gh api`; envios com `git push` por HTTPS. Tudo nesta seção é [V].

Ruleset usado (as variações estão na tabela):

```json
{"name":"main","target":"branch","enforcement":"active","bypass_actors":[],
 "conditions":{"ref_name":{"include":["~DEFAULT_BRANCH"],"exclude":[]}},
 "rules":[{"type":"deletion"},{"type":"non_fast_forward"},
  {"type":"pull_request","parameters":{"required_approving_review_count":0,
    "dismiss_stale_reviews_on_push":false,"require_code_owner_review":false,
    "require_last_push_approval":false,"required_review_thread_resolution":false,
    "allowed_merge_methods":["squash"]}}]}
```

Mensagem de recusa, igual em todas as chamadas marcadas com `403`:

```text
HTTP/2.0 403 Forbidden
{"message":"Upgrade to GitHub Pro or make this repository public to enable this feature.", ...}
```

#### Repositório privado, conta gratuita

| Passo | Chamada | Resultado |
|---|---|---|
| P1 | `POST /repos/<dono>/<repo>/rulesets`, repositório ainda vazio | `403` |
| P2 | `PUT /repos/<dono>/<repo>/branches/main/protection` | `403` |
| P3 | `GET /repos/<dono>/<repo>/rules/branches/main` | `403` |
| P4 | `GET /repos/<dono>/<repo>/rulesets` | `403` |
| P5 | `GET /repos/<dono>/<repo>/branches/main/protection` | `403` |
| P6 | `GET /repos/<dono>/<repo>/branches/main` | `"protected": false` |
| P7 | `GET /repos/<dono>/<repo>/codeowners/errors`, com `.github/CODEOWNERS` no repositório | `200`, `{"errors":[]}`: o arquivo é lido e validado; se produz algum efeito, não foi testado |
| P8 | `git push origin main`, direto | Aceito |

#### Repositório público, conta gratuita

| Passo | O que foi feito | Resultado |
|---|---|---|
| U0 | `POST` do ruleset acima, com o repositório ainda vazio | Criado; `"current_user_can_bypass": "never"`, `"bypass_actors": []` |
| U1 | Primeiro `git push`, que cria a `main`, com a regra de pull request já ativa | Aceito |
| U2 | `GET /repos/<dono>/<repo>/rules/branches/main` | `deletion`, `non_fast_forward`, `pull_request` |
| U4 | Pull request aberto pelo dono, zero aprovações exigidas, `gh pr merge --squash` | Mesclado |
| U5 | `PUT` do ruleset com `required_status_checks` e `{"context":"verificações"}`; novo pull request; mescla com o CI ainda rodando | Recusada: "the base branch policy prohibits the merge"; `mergeStateStatus` = `BLOCKED`. Depois do verde: mesclado |
| U6 | `GET /repos/<dono>/<repo>/commits/<sha>/check-runs` | A verificação `verificações` é relatada pelo aplicativo `github-actions`, de identificador 15368 |
| U7 | `.github/CODEOWNERS` com `* @<dono>`; ruleset com `require_code_owner_review: true` e zero aprovações; pull request do dono | `mergeStateStatus` = `CLEAN`; mesclado sem aprovação. A tentativa de aprovar o próprio pull request voltou "Can not approve your own pull request" |
| U8 | O mesmo, com `required_approving_review_count: 1` | `BLOCKED`, `reviewDecision` = `REVIEW_REQUIRED`; mescla recusada |
| V1 | `gh repo edit --visibility private`, com o pull request do U8 aberto e travado | As leituras de ruleset passam a voltar `403`; o pull request passa a `CLEAN`, sem exigência de revisão |
| V2 | `gh repo edit --visibility public` | O ruleset reaparece `active`, com as mesmas regras, sem nenhuma ação; o pull request volta a `BLOCKED` |

O job do fluxo de CI usado no teste tem o mesmo nome do modelo do kit (`verificações`, com acento): a cadeia com acento funciona como nome de verificação exigida.

#### Ressalvas

- **U7.** A leitura de `codeowners/errors` voltou `404` logo depois da mescla que criou o arquivo e `200` um minuto depois. Não dá para descartar que, no momento em que o pull request do U7 foi avaliado, o GitHub ainda não tivesse indexado o arquivo. O U8, feito em seguida, mostra que a exigência passa a travar com uma aprovação; o caso "zero aprovações, autor que não é dono de código" precisa de uma segunda conta.
- **O gh oferece o atalho.** Na recusa do U5, o próprio `gh` sugere a opção `--admin` para mesclar com privilégio de administrador. Não foi usada. Com a lista de dispensa vazia, espera-se que não funcione [I]; não foi testado.

#### O que não foi executado

O bloco que tentava, como dono, o envio direto à `main` protegida, o envio forçado e a exclusão da branch foi recusado pelo classificador de segurança da sessão, que não roda sozinho ações com cara de contorno de proteção. Os dois repositórios de teste foram apagados no mesmo dia, a pedido do autor. Para fechar o ponto, basta criar um repositório público, aplicar o ruleset do início desta seção, enviar um primeiro commit e rodar, num clone dele:

```sh
echo x >> README.md && git commit -am "direto na main" && git push origin main
git push --force origin HEAD~1:main
git push origin :main
```

Resultado esperado [I], pelo `current_user_can_bypass: never`: as três recusadas, com a mensagem de violação de regra do repositório.

Também ficaram de fora: a proteção clássica em repositório público (a isenção de administradores por padrão), a inclusão do papel de administrador na lista de dispensa de um ruleset em conta pessoal, qualquer cenário com segunda conta, e a proteção de envio contra segredos.

## 3. Decisões para o plano da fase 5

Cada bloco traz o problema, os caminhos com o que pesa a favor e contra, a recomendação e o custo. As recomendações são minhas e contestáveis.

### Decisão 1. Onde o hook mora e como o git o encontra

**Problema.** A fase 4 liga `core.hooksPath` em `.githooks`, relativo (decisões D9 e D10 do plano dela). Para o hook de commit, isso é adequado: cada cópia roda a versão que tem. Para o hook que protege a `main`, a demonstração mostrou dois furos: o arquivo da cópia isolada é o que vale ali, e `git push .` não acha o hook.

**Caminhos.**

- (a) Manter relativo e aceitar os furos como limite documentado. A favor: nenhuma mudança na fase 4. Contra: os dois furos são alcançados por comandos que o guard de comandos hoje não nega (`git push . x:main`), e um deles por uma edição que só pede um clique.
- (b) `core.hooksPath` absoluto, apontando para a `.githooks` da pasta principal. A favor: fechou os dois furos no teste; a pasta principal está sempre na versão entregue (ADR 0012). Contra: o caminho passa a depender da máquina e quebra se a pasta for movida, caso em que o git deixa de achar os hooks sem avisar; a regra K-10 e o guard de início de sessão da fase 4 consideram "ligado" só o valor `.githooks` e nunca trocam outro valor, então precisam ser revistos; o guard de comandos só libera `git config core.hooksPath .githooks`.
- (c) Hook na pasta de hooks comum (`.git/hooks/`), sem `core.hooksPath`. A favor: também fechou os dois furos; fica fora de qualquer cópia de trabalho. Contra: o arquivo não é versionado nem coberto pelo carimbo do kit; o hook de commit teria de ser chamado por um segundo arquivo ali; desfaz a ligação que a fase 4 entrega.
- (d) Hooks definidos na configuração (`hook.<nome>.command`). Contra: só existe do git 2.54 em diante; o git do macOS está no 2.50.1.

**Recomendação: (b).** É a menor mudança que fecha os furos demonstrados, e a conferência por sessão (K-10) já existe para detectar o caminho quebrado. **Custo:** rever, na fase 5, três peças que a fase 4 acabou de entregar (K-10, o guard de início de sessão e a regra do guard de comandos), e aceitar que uma mudança nos hooks só passa a valer depois de entregue.

### Decisão 2. Exclusão da `main` e a manutenção do git

**Problema.** Recusar a exclusão da `main` quebra `git pack-refs` e polui o `git gc` (no git 2.50.1, o `gc` sai com erro). A exceção pelo valor antigo libera também o renomear.

**Caminhos.**

- (a) Recusar toda exclusão e gravar `gc.packRefs=false` no repositório. A favor: testado, `gc` limpo; uma linha de configuração. Contra: as referências nunca são empacotadas (irrelevante no tamanho desses projetos); um `git pack-refs` manual falha; é mais uma configuração não versionada a conferir em cada clone.
- (b) Criar os projetos novos com `--ref-format=reftable`. A favor: testado, o problema não existe. Contra: exige git 2.45 ou mais novo; não verifiquei se as ferramentas gráficas e as extensões de editor que o público usa leem esse formato; não vale para repositório que já existe.
- (c) Não recusar exclusão no hook e negar a recriação sem autorização. A favor: sem configuração extra. Contra: a `main` pode ser apagada, e o projeto fica parado até alguém recriá-la; num repositório que só tem a `main`, apagar e recriar passa pela exceção do "repositório sem commits".

**Recomendação: (a).** **Custo:** a conferência da K-10 ganha um item, e o texto do `status` precisa saber explicar a falha de um `pack-refs` manual.

### Decisão 3. Em que linguagem o hook é escrito

**Problema.** A convenção do kit é Python pelo `uv`, com um invólucro em shell que procura o `uv`. Este hook roda sete vezes por commit.

**Caminhos.** (a) Shell puro, curto, que sai na primeira linha quando o estado não é `prepared` e só chama o git quando a `main` aparece. Medido: +55 ms por commit. (b) Padrão do kit, Python pelo `uv`. Medido: +600 ms por commit, em todo commit de toda branch.

**Recomendação: (a).** É uma exceção à convenção, com motivo medido. **Custo:** um arquivo do kit fora do padrão, testado por execução e não por importação; a política "guard que não inicia bloqueia" precisa ser pensada de novo para ele (sem `uv` ele funciona; sem `git` no caminho, não há o que proteger).

### Decisão 4. A forma da entrega no modo local

**Problema.** O `land` precisa pôr a mudança na `main` de um jeito que preserve o que foi testado e não surpreenda quem compara os dois modos.

**Caminhos.** Os da tabela da seção 2.2: commit único por `commit-tree` com avanço direto; avanço direto dos commits da branch; commit de merge; `update-ref` puro; remoto local com hook de recebimento.

**Recomendação: commit único por `commit-tree`, aplicado com `merge --ff-only` na pasta principal, e `update-ref` com valor antigo esperado quando a pasta principal não está na `main`.** Porquê: é o equivalente local do `gh pr merge --squash`, a árvore entregue é exatamente a testada, e o git já recusa sozinho os dois acidentes prováveis (arquivo local sobrescrito, entrega concorrente). **Custo:** exigir que a `main` seja ancestral da branch obriga a atualizar a branch e repetir as verificações quando outra mudança entrou antes; a branch entregue precisa de `-D`, que o guard de comandos pode ter de liberar para o `land`.

O remoto local merece registro como alternativa séria, não como recomendação: é a única que tira as verificações da cópia de trabalho e faz o guard de início de sessão valer no modo local. Custa um segundo repositório por projeto e uma segunda implementação das verificações dentro de um hook.

### Decisão 5. Como o `land` se identifica ao hook, e se ele pede clique

**Problema.** O hook precisa distinguir a entrega de qualquer outra alteração. Tudo o que roda na mesma máquina pode ser imitado; a escolha é entre formas de deixar a imitação visível.

**Caminhos.** Variável de ambiente com o commit de destino (testada); arquivo dentro de `.git` com o commit ou a árvore autorizada; e, somado a qualquer um, o guard de comandos pedir a confirmação da pessoa ao rodar o `land`, como já faz com os comandos que gravam aprovação.

**Recomendação: variável com o commit exato, mais a regra de que o commit novo tem a `main` atual como único pai, e o guard de comandos negando qualquer comando que mencione a variável fora do `land`.** Sem clique próprio: a aprovação da pessoa é o gate 2, que o `land` confere antes de entregar, e o modo com GitHub também mescla sem clique. **Custo:** mais uma regra no guard de comandos, com os falsos positivos que regras por texto de comando trazem.

### Decisão 6. O hook liga também no modo com GitHub?

**Problema.** O ADR 0008 deixou esta decisão para a fase 5. Em repositório privado de conta gratuita não há proteção no GitHub; o critério da fase é "push direto na main é recusado nos dois modos".

**Caminhos.**

- (a) Só no modo local. A favor: mais simples. Contra: no GitHub sem proteção, nada local impede um commit direto na `main` nem o envio dele.
- (b) Nos dois modos. No modo com GitHub, a regra do hook passa a ser "a `main` local só avança para o que já está em `origin/main`" (é o que o guard de início de sessão e o último passo da entrega fazem), e um hook `pre-push` recusa envio para a `main` do remoto. A favor: o `pre-push` foi testado e recusa com mensagem limpa; o comportamento local fica igual com ou sem proteção no GitHub; o erro aparece na hora do commit, não na do envio. Contra: mais uma regra no hook e mais um hook; o `pre-push` é pulado por `--no-verify` (que a fase 4 já nega no guard de comandos); o primeiro envio do setup precisa passar.
- (c) Só quando a proteção do GitHub não pôde ser configurada. Contra: dois comportamentos locais para o mesmo modo, mais difícil de explicar e de testar.

**Recomendação: (b).** **Custo:** a regra "já está em `origin/main`" não foi testada nesta pesquisa; o plano precisa de um teste para ela e para o primeiro envio.

Ressalva que o plano precisa encarar: nem (b) impede a mescla de um pull request com o CI vermelho num repositório sem proteção, porque a mescla acontece no servidor. Ali só o passo de entrega da skill e, se for decidido, uma regra no guard de comandos sobre `gh pr merge` seguram.

### Decisão 7. Rulesets ou proteção clássica

**Problema.** O ADR 0008 mostrou que a disponibilidade por plano é a mesma. Falta escolher.

**Caminhos.** Rulesets: dispensa por lista explícita, campo que diz se quem consulta pode se dispensar, leitura das regras efetivas com permissão mínima, método de merge fixável. Clássica: administradores fora da regra por padrão, com uma opção para incluí-los; um 403 documentado, sem descrição.

**Recomendação: rulesets.** Porquê: o teste real (seção 2.6) mostrou a regra do design funcionando de ponta a ponta com ruleset em repositório público de conta gratuita, e a leitura de volta (`current_user_can_bypass`) é o que permite ao setup dizer a verdade à pessoa. A proteção clássica não foi testada em repositório público, e pela documentação deixa o administrador de fora por padrão. **Custo:** resta confirmar por execução que o envio direto do dono é recusado (três comandos, na seção 2.6); se não for, a escolha volta à mesa.

### Decisão 8. O que ainda falta testar no GitHub antes do plano

**Problema.** O teste real desta pesquisa (seção 2.6) respondeu a quatro das cinco perguntas que a documentação deixava abertas: a resposta da API em plano sem o recurso, o indicador de dispensa do dono, a mudança de visibilidade e o primeiro envio. Sobraram três pontos: a confirmação por execução de que o envio direto do dono é recusado; tudo o que depende de uma segunda conta (CODEOWNERS como aprovação de verdade); e a proteção clássica, caso se queira compará-la.

**Caminhos.** (a) O autor roda os três comandos da seção 2.6 antes de o plano ser escrito, e o resto fica como tarefa do plano. (b) Tudo vira a primeira tarefa do plano. (c) Seguir sem testar.

**Recomendação: (b).** Os repositórios de teste desta pesquisa foram apagados, então (a) deixou de ser "três comandos num repositório que já existe": exige recriar um repositório público e o ruleset. A validação da fase vai precisar de um repositório público de teste de qualquer forma; os três comandos entram como o primeiro passo dela e fecham o critério de pronto ("push direto na main é recusado") no lado do GitHub. O que depende de segunda conta segue a decisão 10. **Custo:** o plano é escrito com esse ponto ainda como inferência, apoiada no `current_user_can_bypass: never`; se a execução desmentir o indicador, a parte de proteção no GitHub volta à prancheta. Quem preferir fechar antes segue (a), ao custo de uns quinze minutos.

### Decisão 9. Como o setup descobre e registra a degradação

**Problema.** O design diz "avisa e registra a limitação no perfil", e o perfil já tem o campo `limitacoes`. O teste real trouxe dois fatos que mudam o problema: a recusa do GitHub é explícita e uniforme (`403` com mensagem fixa, inclusive na leitura), e a proteção liga e desliga sozinha quando a visibilidade do repositório muda. Descobrir uma vez, no setup, não basta.

**Caminhos.**

- (a) Só no setup: tentar criar o ruleset; `403` com a mensagem de plano vira aviso e limitação no perfil.
- (b) No setup e em toda sessão: além de (a), o `status` lê `GET /repos/<dono>/<repo>/rulesets`. `403` quer dizer sem proteção; `200` com a regra ativa e `current_user_can_bypass` igual a `never` quer dizer protegido. O que se mostra à pessoa vem dessa leitura, não do que ficou escrito no perfil.
- (c) Perguntar o plano à pessoa, ou ler `GET /user`. O campo `plan` não veio com as permissões padrão do `gh`, e a pessoa pode não saber.

**Recomendação: (b).** Porquê: é a única que continua verdadeira depois de alguém tornar o repositório privado ou público pela interface do GitHub; a leitura custa uma chamada e exige só a permissão que o `gh` já tem. **Custo:** uma chamada de rede no `status` e a decisão sobre o que fazer sem rede (recomendo dizer "não foi possível conferir", nunca "protegido"); a limitação no perfil passa a ser registro histórico, e não a fonte.

### Decisão 10. O que "CODEOWNERS opcional" entrega

**Problema.** Para valer, CODEOWNERS exige uma segunda conta com escrita, uma regra que o exija e um fluxo em que o agente não mescla sozinho. O design só diz "com mais de uma pessoa, liga também a revisão por dono dos arquivos sensíveis".

**Caminhos.**

- (a) Completo: o setup (ou o `profile`) pergunta se há outra pessoa e qual a conta dela, gera `.github/CODEOWNERS` com os arquivos sensíveis, liga a exigência na regra e muda o passo de entrega para esperar a aprovação. A favor: é a única forma que é barreira de verdade, a que o plano de trabalho cita como "barreira real". Contra: um segundo fluxo de entrega, com estado de espera; não dá para validar sem uma segunda conta; em repositório privado de conta gratuita não existe.
- (b) Só o arquivo, sem exigência. A favor: barato; o GitHub passa a pedir a revisão automaticamente onde o recurso existe. Contra: não bloqueia nada; chamar isso de segunda aprovação seria falso.
- (c) Fora da v1, com o motivo documentado.

O teste real acrescenta um cuidado para (a): a exigência tem de vir com ao menos uma aprovação (`required_approving_review_count: 1`). Com zero, o pull request do dono passou sem aprovação; com uma, travou, que é o comportamento esperado de uma segunda aprovação. E, travando, o projeto de uma pessoa só fica sem como entregar: (a) só pode ser ligada quando a segunda conta já existe e aceitou o convite.

**Recomendação: decidir entre (a) e (c) pela existência de um usuário real com duas pessoas.** Se o autor tem esse caso e uma segunda conta para validar, (a); senão, (c), com o `status` dizendo que a barreira de segunda pessoa não está ligada. Não recomendo (b): entrega a aparência sem a substância. **Custo de (a):** a espera pela aprovação é um estado novo no ciclo, que toca a skill `change` e o `status`.

### Decisão 11. O que é um adaptador na v1, e quais entram

**Problema.** O plano diz "só entram os validados de verdade pelo usuário na ferramenta real". A pesquisa mostra que, com o protocolo fora do `AGENTS.md`, nenhuma das três ferramentas que o design cita recebe o protocolo com certeza, e que os guards já são lidos por quatro delas sem que ninguém tenha validado.

**Caminhos.**

- (a) Nenhum adaptador na fase 5; corrigir a frase do design para dizer que o `AGENTS.md` é lido, mas o protocolo não necessariamente; registrar como limite que outras ferramentas leem os guards com comportamento desconhecido.
- (b) Um ajuste neutro no modelo do `AGENTS.md`: ao lado da linha de importação, uma frase em texto corrido mandando ler `scripts/checks/protocol.md` antes de qualquer trabalho. A favor: custa uma linha e atende toda ferramenta que não expande a importação. Contra: depende de obediência, e a pesquisa de origem registra que o agente às vezes não abre o que deveria; mexe num arquivo que a fase 4 está reescrevendo.
- (c) Validar uma ferramenta, com o roteiro da seção 2.4. Candidatas: Copilot CLI (a mais compatível no papel) ou Codex (a mais diferente, e a que o padrão `AGENTS.md` tem como referência).
- (d) Validar as três que o design cita.

**Recomendação: (b), mais (c) com uma ferramenta que o autor já use.** A escolha da ferramenta é do autor, porque a validação é dele. Recomendo também fixar no plano que adaptador, na v1, promete só duas coisas: as instruções e o protocolo chegam ao modelo, e os guards ou funcionam ou estão desligados naquela ferramenta, nunca em estado desconhecido. **Custo:** cada ferramenta validada vira um roteiro a repetir a cada versão dela, e três das ferramentas pesquisadas aparecem hoje com outro nome, outra documentação ou outro plano em relação à pesquisa de origem.

### Decisão 12. O diagnóstico: quem faz, o que cobre e quando está pronto

**Problema.** As oito aberturas da seção 2.5.

**Caminhos.** (a) Script só de leitura no plugin, que classifica cada destino da árvore mínima (seria criado, existe igual, existe diferente) e o estado do git, e a skill traduz para as três listas em linguagem simples. (b) O agente lê a pasta e escreve o relatório.

**Recomendação: (a), com escopo curto.** Entram: os destinos da árvore mínima, `core.hooksPath` e outros gerenciadores de hooks, fluxos de CI existentes, arquivos de instrução de outras ferramentas, e cinco fatos do git (há repositório, há commits, nome da branch principal, há remoto, há alterações pendentes). Ficam fora: avaliar a qualidade do que existe e consultar o GitHub. O relatório vai para a conversa. O script não abre arquivos que casem com os padrões de segredos do kit; só registra que existem. Critério de pronto sugerido: três pastas de exemplo (vazia, projeto com conflitos, projeto já preparado) geram o relatório esperado, e a pasta fica idêntica antes e depois. Porquê: o mesmo motivo pelo qual a árvore é gerada por script (seção 05), resultado repetível e testável. **Custo:** depende da lista de arquivos do kit, que a fase 4 está movendo; convém planejar o diagnóstico depois de a fase 4 entrar.

### Decisão 13. Tamanho e ordem da fase

**Problema.** A fase junta cinco entregas com dependências diferentes: duas precisam do autor fora da máquina (o resto do teste no GitHub, validação em outra ferramenta), uma depende da fase 4 (diagnóstico), e o modo local mexe em decisões recém-tomadas da fase 4 (decisão 1).

**Caminhos.** (a) Um plano só, como nas fases 2 a 4. (b) Dois planos: primeiro proteção e modo local (o critério "push direto recusado nos dois modos"), depois CODEOWNERS, adaptadores e diagnóstico.

**Recomendação: (b).** O primeiro bloco fecha um critério de pronto inteiro e não depende de ferramenta de terceiros. **Custo:** duas rodadas de aprovação de plano.

### O melhor contra-argumento

"O modo local inteiro é proteção de fachada. Tudo nele roda na máquina em que o agente trabalha, a demonstração lista as formas de passar por cima, e o custo é um segundo caminho de entrega para construir, testar e documentar. Mais honesto seria exigir GitHub, público ou pago, e cortar o `land` e o hook da v1."

O argumento acerta no custo e na natureza da barreira. Erra no que a barreira precisa fazer: o risco do público do plugin não é um adversário, é um agente que, numa sessão longa, resolve "simplificar" e faz um commit direto na `main`. Contra isso, um hook de 20 linhas que recusa com uma frase clara funciona, e funcionou em todos os caminhos comuns testados. Onde o argumento deve mudar o plano: manter o modo local no mínimo (hook em shell, `land` com o encadeamento testado), não investir em tornar o hook resistente a quem quer burlá-lo, e dizer no `status`, sem eufemismo, o que o modo local não garante.

## 4. O que não foi verificado

- **No GitHub, o que a seção 2.6 lista como não executado:** o envio direto, o envio forçado e a exclusão da `main` protegida, como dono; a opção `--admin` do `gh pr merge`; a proteção clássica em repositório público; a lista de dispensa com o papel de administrador; qualquer cenário com segunda conta; a proteção de envio contra segredos. O teste foi feito numa única conta pessoal gratuita: organização, plano Pro e Enterprise não foram testados.
- **O efeito do CODEOWNERS com zero aprovações** tem a ressalva de indexação descrita na seção 2.6.
- **Nenhum teste em ferramenta de terceiros.** A seção 2.4 é leitura de documentação e de código. Onde a tabela diz "sim" ou "não", é o que a fonte declara, não o que a ferramenta fez numa sessão.
- **As páginas do GitHub e das ferramentas foram lidas por consultas delegadas.** Eu reabri só os três redirecionamentos. Os endereços estão no texto para conferência.
- **Código de terceiros lido no ramo principal de 2026-12-09**, não numa versão publicada (Codex, Gemini CLI, opencode).
- **Só macOS.** Nenhum teste em Linux. Os hooks são scripts de `sh` e os comandos do git são os mesmos; não espero diferença, mas não rodei.
- **Git entre 2.28 e 2.49 e entre 2.51 e 2.55 não foi executado.** As versões vêm das notas de versão; os testes rodaram no 2.50.1 e no 2.56.1.
- **`reftable` só foi testado para `pack-refs` e `gc`.** Não repeti a demonstração inteira nesse formato nem verifiquei a compatibilidade de ferramentas gráficas com ele.
- **Comandos menos comuns que movem a `main`** (`rebase`, `cherry-pick`, `commit --amend`, `pull`, `git replace`, `fast-import`) não foram testados um a um. Todos passam por uma transação de referências, então espero a mesma recusa [I].
- **A regra "a `main` local só avança para o que está em `origin/main`"** (decisão 6) não foi testada.
- **O hook com o guard de início de sessão** (ADR 0012), que avança a `main` da pasta principal, não foi testado em conjunto.
- **Desligar o hook pela configuração nova do git.** Um teste rápido com `git -c hook.reference-transaction.enabled=false` no 2.56.1 não desligou o hook da pasta de hooks; não investiguei além disso, e a documentação sugere que deveria desligar.
- **As verificações do `land`** (`check`, `test`, `accept`, `build`, `verify --entrega`) não foram rodadas no encadeamento; só as operações do git.
- **A relação do `land` com o arquivamento e com `approvals.toml`** não foi examinada além do que a seção 03 do design diz.
