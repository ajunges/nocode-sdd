# Kit completo (fase 4): plano de implementação

> **Para quem executa:** SUB-SKILL OBRIGATÓRIA: use superpowers:subagent-driven-development (recomendado) ou superpowers:executing-plans para implementar este plano tarefa a tarefa. Os passos usam caixas (`- [ ]`) para acompanhamento.

**Objetivo:** todo projeto passa a ter o conjunto completo de verificações do kit, os git hooks, o registro da versão do kit que recebeu, um comando que diz a situação do projeto e um comando que leva a um projeto já criado o que o kit ganhou depois.

**Arquitetura:** o kit ganha um carimbo (`scripts/checks/KIT.toml`) com o hash de cada arquivo que é cópia pura do plugin; a lista desses arquivos sai de dentro do gerador e vira fonte única do gerador e do atualizador. O protocolo do kit sai do `AGENTS.md` e vira um desses arquivos, importado por uma linha do `AGENTS.md`, que passa a ser só do projeto. As verificações novas são módulos chamados pelo `verify`, que todo `scripts/check` e o CI já rodam, então nenhum arquivo do projeto precisa de linha nova para recebê-las. O hook de commit e o guard de pacote reaproveitam o invólucro `guard` e o `pretool`. O `status` é um script que só lê; a skill soma o que só o plugin sabe. A atualização roda numa cópia isolada, por script do plugin, depois de um clique pedido por um hook do próprio plugin, e chega à versão principal por pull request, como a mudança de perfil.

**Tecnologia:** Python 3.14 pelo `uv`, só biblioteca padrão (`tomllib`, `hashlib`, `unicodedata`, `urllib`); `sh` no hook de commit e no filtro do hook do plugin; `unittest`; skills em Markdown; um arquivo de GitHub Actions.

**Spec:** [design da v1](README.md), seções [02](02-guias-e-sensores.md), [02a](02a-regras-por-componente.md), [04](04-arvore-e-kit.md) e [05](05-setup.md); os ADRs [0004](../../adr/0004-como-uma-atualizacao-chega-a-quem-instalou.md), [0011](../../adr/0011-validacao-da-fase-3-no-aplicativo.md) e [0012](../../adr/0012-main-local-em-dia-por-hook-de-inicio-de-sessao.md). Escopo: a linha "4. Kit completo" de [plano-de-trabalho.md](../plano-de-trabalho.md).

## O que já existe e o que falta

| Assunto | O que as fases anteriores deixaram | O que falta |
|---|---|---|
| Versão do kit no projeto | Nada: o projeto não guarda a versão que recebeu (ADR 0011, pontos menores) | O carimbo `KIT.toml` e a regra K-05 |
| Lista de arquivos do kit | `KIT_FILES`, dentro do `scaffold` | Uma lista só, usada pelo gerador e pelo atualizador |
| Protocolo do kit | Vive dentro do `AGENTS.md` do projeto, junto do nome e do propósito | Arquivo próprio do kit, importado por uma linha do `AGENTS.md` (A3) |
| `verify` | Aprovações, perfil (F-base-5) e K-09 | Chamar as verificações novas |
| Segredos | O `pretool` nega a leitura; o `.gitignore` gerado os exclui | A varredura antes do commit e no `verify` (F-base-1), e o gitleaks no CI (A4) |
| Texto oculto | Nada | K-04 |
| Fonte única e tamanho das instruções | O `CLAUDE.md` gerado só importa o `AGENTS.md`; nada confere | K-02 e K-03 |
| Documentação | O `README.md` gerado traz as seções; nada confere | K-08 e F-base-4 |
| Runtime | O invólucro `guard` acha o `uv` (K-06) | O sensor que compara a versão em uso com a fixada (K-11) |
| Pacotes | R-07 só como guia no `AGENTS.md` | O guard de instalação de pacote |
| Git hooks | Nada. `.githooks/` já é arquivo de regras no `pretool` | O hook de commit, a ligação, K-10 e a recusa do que pula os hooks |
| Instruções carregadas | Nada | O registro por sessão e K-01 |
| `status` | A skill é um marcador; `scripts/status` não existe | O script e a skill |
| `update` | Não existe. Projetos criados antes da 0.2.8 não têm o guard de início de sessão (ADR 0012) | O script do plugin, o clique da atualização e a skill |
| Guard `start` | Entregue na 0.2.8, com cinco achados menores da revisão em aberto | A decisão sobre cada um (A7) |

Nada do que existe é refeito. Três trechos mudam de lugar: a lista `KIT_FILES` sai do `scaffold` para um módulo do plugin; a função que reconhece nome de arquivo de segredos sai do `pretool` para o módulo de varredura, que o `pretool` passa a importar; e o texto do protocolo sai do modelo `AGENTS.md` para `scripts/checks/protocol.md`.

## Decisões do autor

Fechadas em 2026-12-09, repassadas uma a uma, e o plano aprovado pelo autor no mesmo dia. Quatro saíram diferentes da primeira versão deste plano (A2, A3, A4 e A5); as tarefas já estão escritas com o que ficou decidido.

Na aprovação, o autor autorizou para esta fase: commit por tarefa, envio e abertura de cada pull request, e o merge por squash depois da revisão independente e da verificação verde no GitHub.

### A1. Guard de instalação de pacote

**Decisão.** Pacote que o projeto ainda não tem pede o clique da pessoa, em qualquer gerenciador reconhecido. Em npm e PyPI o guard consulta o registro oficial: nome que não existe é negado; pacote publicado há menos de 90 dias leva um aviso de cuidado na frase do clique; os demais levam "existe desde <mês de ano>".

**Porquê.** O caso perigoso é o nome inventado pelo modelo que alguém registrou com código malicioso: o pacote existe e quase sempre é recente. A idade é o único sinal que sobra, e sem ela a pessoa confirma sem informação nenhuma.

**Alternativas descartadas.** Clique sempre, sem consulta (clique sem informação). Clique só quando há sinal (menos cliques, mas a pessoa deixa de saber o que entra no projeto, e o registro de componentes só chega na fase 6).

**Custo aceito.** Uma consulta à internet por instalação de pacote novo, com limite de 5 segundos; os 90 dias não têm base medida; projeto com registro privado teria pacotes internos negados (há variável de ambiente para apontar a consulta a outro registro); pacote antigo e malicioso não é pego; o guard só vê os comandos de instalação que reconhece.

### A2. Como a pessoa confirma uma atualização do kit

**Decisão.** O clique vem antes de qualquer gravação e é pedido por um hook do próprio plugin, que reconhece o comando de atualização pelo caminho de instalação. Com o clique, o script do plugin grava os arquivos e o carimbo na cópia isolada.

**Porquê.** A regra chega com o plugin, e não com o kit do projeto: funciona já na primeira atualização de um projeto antigo. O reconhecimento é exato, porque o hook sabe o próprio caminho. O agente não redigita nada.

**Alternativas descartadas.** Clique num carimbo gravado pelo agente (a primeira versão deste plano): os arquivos mudariam antes do clique, e o agente redigitaria cerca de vinte hashes. Regra de comando no `pretool` do projeto: a primeira atualização de um projeto antigo sairia sem clique, e o guard teria de reconhecer um comando do plugin pelo nome.

**Recuo combinado.** Se o hook do plugin não se comportar como a documentação diz (Tarefa 12, passo 1), a regra vai para o `pretool` do projeto, e a primeira atualização de projeto antigo sai sem clique, uma vez.

**Custo aceito.** É o primeiro hook do plugin; até aqui todo guard vive no projeto. A revisão de quais guards deveriam viver no plugin foi para o backlog.

**Ajuste descoberto depois do debate, confirmado pelo autor na aprovação (D26).** A área protegida do aplicativo não deixa um comando gravar o `.claude/settings.json`. Por isso o script nunca grava esse arquivo: quando a atualização muda as ligações dos guards, o agente o grava pela ferramenta de arquivos, com um segundo clique. A atualização desta fase muda as ligações.

### A3. O protocolo do kit e o `AGENTS.md`

**Decisão.** O `AGENTS.md` é do projeto: nome, propósito e regras próprias. O protocolo do kit (comandos, regras R-01 a R-12, perfil, "Como uma mudança anda") vai para `scripts/checks/protocol.md`, cópia pura, sobrescrita pela atualização e conferida pelo carimbo. Uma linha do `AGENTS.md` importa o protocolo, e o `verify` confere que ela está lá. O `CLAUDE.md` continua ponteiro único e exclusivo para o `AGENTS.md`.

**Porquê.** O padrão é o `AGENTS.md` descrever o projeto. Amarrá-lo ao kit seria o plugin impor um uso fora do padrão. No Claude Code, o arquivo importado é carregado junto com quem o importa, sem diferença de prioridade declarada: é o mecanismo que o projeto já usa do `CLAUDE.md` para o `AGENTS.md`.

**Alternativas descartadas.** Trecho marcado dentro do `AGENTS.md` (a primeira versão deste plano). `AGENTS.md` inteiro do kit, com as regras do projeto em outro arquivo. Importação feita pelo `CLAUDE.md`.

**Custo aceito.** Em ferramenta sem importação (o Codex, por exemplo), o protocolo não é carregado sozinho; a v1 é só Claude Code, e o porte para outras ferramentas está no backlog. A linha de importação pode ser derrubada numa edição do `AGENTS.md`; o `verify` pega, depois. Projeto antigo precisa de uma migração, uma vez (D18).

### A4. gitleaks no CI

**Decisão.** Entra nesta fase, como um segundo arquivo de CI inteiro do kit (`.github/workflows/secrets.yml`), cópia pura e carimbada, que baixa o gitleaks com versão e hash fixos e varre o que o pull request acrescenta. O `status` diz quando o gitleaks não está instalado na máquina.

**Porquê.** Para o público do produto as outras camadas quase não existem: quem não programa dificilmente tem o gitleaks instalado, e a varredura própria conhece oito formatos. Como arquivo próprio do kit, a atualização só o acrescenta, sem fusão com o `pr.yml` do projeto.

**Alternativas descartadas.** Não entrar (a primeira versão deste plano). Deixar para a fase 5.

**Custo aceito.** A detecção no CI é tardia: o segredo já está no GitHub, numa branch. Código de terceiro roda em todo pull request, com versão e hash fixos e só permissão de leitura. Haverá falsos positivos; a saída é o marcador `gitleaks:allow`, que o verificador lista em "Riscos". A versão do gitleaks precisa ser renovada por atualização do kit. A varredura do CI não obedece a `.gitleaks.toml` nem a `.gitleaksignore` do próprio projeto (senão um pull request desligaria a varredura que o confere), e os dois são arquivos de regras, que pedem confirmação para serem gravados: a única saída para um falso positivo é o marcador na linha. Segredo que só o gitleaks reconhece e que ficou num commit anterior da branch não tem marcador que resolva: o valor é trocado e a branch é refeita com um commit só (Tarefa 13).

### A5. Tamanho das instruções (K-03)

**Decisão.** A soma do `AGENTS.md` com o protocolo fica limitada a 200 linhas e 16.000 bytes, conferida no projeto. O protocolo do kit fica limitado a 10.000 bytes, por teste neste repositório.

**Porquê.** O único número com recomendação oficial é o da Anthropic, menos de 200 linhas por arquivo. Os 8 KB da pesquisa do projeto eram o tamanho a que a Vercel chegou num índice de documentação, não um teto. O limite em bytes existe porque linha longa burla o de linhas: 16.000 são 200 linhas de 80 caracteres, e metade do limite técnico do Codex. O teto do protocolo garante ao projeto ao menos 6.000 bytes e traz a decisão de volta quando as fases 5 e 6 crescerem o texto.

**Alternativa descartada.** 150 linhas e 8.192 bytes, com corte no protocolo.

**Custo aceito.** Os 16.000 bytes não têm base medida. O relato da OpenAI é contra arquivo grande; o nosso conteúdo é protocolo que tem de valer em toda sessão, e as validações mostraram que fora do contexto ele não era seguido.

### A6. O que o `verify` passa a reprovar

**Decisão, em três partes.**

1. K-05 confere que `.claude/settings.json` traz as ligações dos guards. Confere presença, e não igualdade: o projeto pode ter hooks e permissões próprias.
2. K-05 confere que o protocolo está intacto (é arquivo carimbado) e que o `AGENTS.md` traz a linha que o importa.
3. K-11, regra nova: a versão do runtime em uso bate com a fixada. Na máquina só avisa; no CI reprova.

**Porquê.** A ligação dos guards é a proteção mais fácil de desligar por acidente e hoje não tem sensor. O protocolo alterado hoje passa com um clique, ou com nenhum pelo shell. Na máquina, o agente não consegue trocar a versão instalada, e reprovar prenderia a sessão num problema que sobra para a pessoa; no CI a versão vem de um arquivo do projeto, que o agente corrige.

**Custo aceito.** Se a ligação do guard de encerramento cair, quem pega é o CI. O protocolo vira intocável no projeto; regra própria vai no `AGENTS.md`, e uma que contradiga o protocolo não é detectada. K-11 é a segunda exceção à regra "todo sensor por script bloqueia desde o rascunho" (a primeira é K-09).

### A7. Achados menores do guard `start`

**Decisão.** Quatro entram nesta fase e um vai para o backlog.

| # | Achado | Destino | Porquê |
|---|---|---|---|
| 1 | `GIT_DIR`, `GIT_WORK_TREE` e `GIT_INDEX_FILE` herdados do ambiente fazem o git agir em outro repositório (vale para `_lib.py`) | **Entra** (Tarefa 1) | O git define essas variáveis ao rodar um hook. Com o hook de commit desta fase, todo script do kit chamado a partir dele passaria a enxergar o repositório errado ao olhar outra cópia |
| 2 | Uma tag chamada `main` faz o `start` nunca avançar | **Entra** (Tarefa 1) | Duas linhas: usar o nome completo da referência. O mesmo defeito existe em `_lib.current_branch`, de que todos os guards dependem, e o `status` desta fase precisa acertar a branch |
| 3 | Pedido de credencial por janela (`GIT_ASKPASS`, `SSH_ASKPASS`) a cada sessão | **Entra** (Tarefa 1) | O `status` também consulta o remoto: sem isto, a janela apareceria nos dois. Ressalva: o teste prova que o programa de senha não é chamado; não prova a ausência de janela de um gerenciador de credenciais |
| 4 | A busca segue rodando se o aplicativo encerra o hook | **Backlog** | O processo órfão termina sozinho no limite de rede do sistema e não grava nada na pasta de trabalho. Encerrá-lo junto com o hook, em macOS e Linux, pede um vigia em outro processo: mais peças do que o defeito justifica. Fica como limite conhecido no ADR 0012 |
| 5 | Os testes do kit herdam a configuração global de git da máquina | **Entra** (Tarefa 1) | Os testes desta fase mexem em `core.hooksPath` e fazem commits de verdade: uma configuração global de hooks ou de assinatura na máquina de quem desenvolve quebraria a suíte, ou a faria passar por engano |

### A8. Roteiro no aplicativo

**Decisão.** Antes do fechamento, o autor faz o roteiro em duas partes: a atualização no `caderno-de-receitas` (criado na 0.2.6; autorizado em 2026-12-09), com uma tag marcando o estado atual antes de começar, e um `setup` novo numa pasta descartável.

**Porquê.** As skills só têm teste estático, e as três validações anteriores acharam o que os testes não mostravam. A atualização de um projeto antigo é o critério da fase, e o `caderno-de-receitas` é o único projeto antigo real, com fundação feita.

**Alternativa descartada.** Projeto descartável criado com o plugin na 0.2.6: mais tempo do autor, e a migração seria testada no caso mais fácil.

**Custo aceito.** Cerca de uma hora do autor. O acesso às evidências (capturas e registros das sessões) é pedido na hora. O hook do plugin (A2) só é visto no aplicativo no fim; por isso ele é provado pela linha de comando antes de se construir em cima dele.

## Escolhas deste plano

O design não desce a este nível. Cada linha é uma escolha minha para poder escrever o plano; todas podem ser trocadas antes da implementação. As linhas D25 a D28 e as mudanças em D2, D6, D13, D14, D16 e D18 são consequência das decisões acima.

| # | Escolha | Porquê | Melhor alternativa | Custo de cada lado |
|---|---|---|---|---|
| D1 | A versão gravada no carimbo é a do plugin (`plugin.json`). O carimbo só é regravado quando o conteúdo do kit muda: uma versão do plugin que não toca no kit não gera atualização | O `AGENTS.md` do repositório diz que a versão vive só em `plugin.json`; um segundo número pediria um segundo sensor de "esqueceu de subir" | Número próprio do kit | Proposta: a versão no carimbo é "a do plugin que gravou por último", e pode ficar atrás da instalada com o kit em dia; quem diz se há atualização é a comparação de conteúdo. Alternativa: número que só sobe quando o kit muda, e mais um lugar para esquecer |
| D2 | O carimbo cobre só as cópias puras: `scripts/checks/**` (onde passa a viver o protocolo), `.githooks/**`, `scripts/status` e `.github/workflows/secrets.yml`. O que nasce de modelo e passa a ser do projeto (`AGENTS.md`, `README.md`, `docs/product.md`, `pr.yml`, os quatro comandos, `.env.example`) fica fora e o `update` não toca, salvo a migração única do `AGENTS.md` (D18). Dois arquivos têm regra de fusão: `.claude/settings.json` (ligações dos guards) e `.gitignore` (linhas) | Cópia pura pode ser sobrescrita e conferida por hash; arquivo do projeto, não | Carimbar tudo o que o `setup` gera | Proposta: duas regras de fusão para manter. Alternativa: a fundação, que preenche os comandos e ajusta o CI, quebraria o carimbo no primeiro dia |
| D3 | A lista de arquivos do kit vai para um módulo do plugin, `scripts/_install.py`, usado pelo `scaffold`, pelo `kit-update` e pelo apoio de teste `make_project` | Gerador e atualizador não podem divergir sobre o que é o kit | Um arquivo de dados em `kit/` lido pelos dois | Proposta: um módulo importado por dois scripts. Alternativa: os dois ainda precisariam de código comum para o carimbo |
| D4 | As verificações novas são módulos (`_kit.py`, `_scan.py`, `_docs.py`, `_runtime.py`) chamados pelo `verify`. Nenhuma linha nova em `scripts/check` nem em `pr.yml` | O `verify` já é obrigatório em todo `scripts/check` e no CI (escolha D7 da fase 3). Projeto atualizado recebe as verificações sem editar arquivo que é dele | Um executável por verificação, cada um chamado pelo `scripts/check` | Proposta: o `verify` cresce e passa a ser "todos os sensores do kit"; uma verificação isolada se roda pelo `verify` inteiro. Alternativa: cinco linhas a mais em todo `scripts/check`, cinco arranques do `uv` a cada encerramento de turno e um sensor para conferir que as linhas existem |
| D5 | K-04 varre os arquivos de regras (a lista do `pretool`, que inclui o protocolo), os arquivos de instrução de outras ferramentas (`.cursor/`, `.codex/`, `.gemini/`, `.mcp.json`, `SKILL.md`, `AGENTS.md` e `CLAUDE.md` em qualquer pasta) e os `.md` da raiz, de `docs/` e das mudanças abertas. Aponta caracteres de formato, de uso privado, de controle e seletores de variação; aceita acentos, a marca de ordem de bytes no começo do arquivo e emoji | O design diz "arquivos de instrução e de configuração de agente". Fora deles, caractere invisível tem uso legítimo (texto em outros alfabetos) | Varrer todo arquivo de texto | Proposta: texto oculto em código não é apontado. Alternativa: falso positivo em conteúdo, sem saída além de reescrever o conteúdo |
| D6 | A varredura própria de segredos conhece oito formatos (Tarefa 3) e o nome do arquivo (`.env`, `*.pem`, `*.key` versionados). Roda sempre, no commit e no `verify`. O gitleaks soma no commit, quando instalado, e no CI (A4). Linha com `gitleaks:allow` passa em todos. F-base-1 continua também com o verificador | "Check próprio mínimo" (plano de trabalho). O marcador é o do gitleaks, para as varreduras concordarem. Senha escrita à mão não tem formato: só o gitleaks e o verificador pegam | Varredura própria só quando o gitleaks falta; sem marcador | Proposta: o agente consegue marcar uma linha e passar; o verificador passa a listar em "Riscos" todo marcador acrescentado na mudança (Tarefa 13). Alternativa: um falso positivo deixa o commit sem saída |
| D7 | K-08 confere os `.md` da raiz e de `docs/`: seções exigidas no `README.md` (é a F-base-4) e em `docs/product.md`, links internos que existem, e comandos `scripts/...` citados que existem. Fica fora `changes/` | Documento de mudança trava no gate 1; um link quebrado ali não teria conserto sem reabertura. Markdown de conteúdo do produto tem links que não são caminhos | Todo `.md` rastreado | Proposta: link quebrado dentro de uma mudança não é apontado. Alternativa: bloqueio sem saída, e falso positivo em conteúdo |
| D8 | K-11 cobre Node (`.nvmrc`, `.node-version`), Python (`.python-version`, só sem `uv.lock`) e Ruby (`.ruby-version`), e as linhas deles em `.tool-versions`. Sem arquivo reconhecido, não diz nada | "Conjunto limitado e declarado" (riscos do plano de trabalho). Com `uv.lock`, quem garante a versão é o `uv` | Cobrir Go e Rust | Proposta: três ferramentas. Alternativa: as duas escolhem a própria versão a partir dos arquivos do projeto, e o sensor seria redundante |
| D9 | O hook de commit é `.githooks/pre-commit`, de uma linha, que chama `scripts/checks/guard precommit` | Reaproveita a procura do `uv` e a política "guard que não inicia bloqueia" | Hook que chama o `uv` direto | Proposta: nenhum. Alternativa: sem `uv` no caminho, o hook falharia com mensagem do sistema, sem a instrução |
| D10 | Quem liga os hooks (`core.hooksPath`): o `setup`, na criação; o `update`, ao entregar; e o guard de início de sessão, sozinho, quando encontra desligado. O guard de encerramento confere (K-10) e bloqueia com a instrução; o `status` mostra. Valor diferente de `.githooks` nunca é trocado: é apontado | O design diz "confere e orienta". Orientar o agente a rodar `git config` é pedir um comando que a área protegida barra, e o ADR 0011 (achado 3) mostrou que isso sobra para a pessoa. Hook do aplicativo roda fora da área protegida | Só conferir e orientar, como no design | Proposta: o guard de início de sessão ganha uma segunda função e passa a escrever na configuração do git. Alternativa: fricção em toda cópia nova do repositório |
| D11 | O `pretool` nega comando que pula ou desliga os hooks: `--no-verify`, `git commit -n`, e qualquer menção a `core.hooksPath` fora de `git config core.hooksPath .githooks` e de `git config --get core.hooksPath` | Linha "opções que pulam os git hooks: nega" da seção 04 | Negar só `--no-verify` | Proposta: comando que só cita a opção é negado, como nos outros casos (ADR 0011, achado 7: manter e explicar). Alternativa: `git -c core.hooksPath=` passa |
| D12 | Pacote "que o projeto já tem": o nome aparece num arquivo de travamento do projeto, ou no manifesto ou no travamento do último commit. Instalação sem nome (`npm install`, `uv sync`) compara o manifesto com isso, em npm e PyPI. O registro de componentes (`components.toml`) é da fase 6 e entra na conta quando existir | Sem a segunda parte, editar o manifesto e instalar sem nome passaria sem clique | Só comandos que nomeiam o pacote | Proposta: leitura de `package.json`, `pyproject.toml` e `requirements*.txt`; nos demais ecossistemas, só comando com nome. Alternativa: um desvio óbvio |
| D13 | K-01: o evento de carga de instruções chama `guard loaded`, que anota o arquivo carregado num registro por sessão, dentro da pasta do git (fora dos arquivos versionados). O guard de encerramento avisa, sem bloquear, quando a sessão não carregou o protocolo (`scripts/checks/protocol.md`) de uma cópia do projeto; sem registro, não diz nada | É o mecanismo da seção 04, e com a A3 o que interessa saber é se o protocolo chegou ao contexto. Bloquear não resolve: o agente não tem como carregar as instruções | A skill `status` perguntar ao próprio agente se ele tem as instruções | Proposta: mais um evento ligado e um arquivo pequeno por sessão, apagado depois de 30 dias. Alternativa: sensor por obediência, o que o projeto evita |
| D14 | `scripts/status` só lê. A única escrita é a consulta ao remoto (`git fetch`), com limite de tempo e dispensável por `--sem-rede`. O que só o plugin sabe (versão instalada e publicada, origem do superpowers, atualização do kit disponível) fica na skill. O script diz também se o gitleaks está instalado na máquina (A4) | O script roda sem o plugin, em qualquer ferramenta; a skill roda onde o plugin está | Tudo na skill | Proposta: duas fontes para a mesma tela. Alternativa: a situação do projeto dependeria de o agente montar a resposta |
| D15 | "Mudanças em andamento" no `status`: toda cópia isolada, com a branch e o ponto em que está, e toda branch `change/*`, local ou remota, cujo identificador ainda não está no arquivo da versão principal. Branch de perfil ou de atualização sem cópia isolada não é listada | O merge por squash não deixa o git dizer se uma branch foi entregue; o arquivo de mudanças diz, para as mudanças | Listar toda branch | Proposta: uma mudança de perfil parada, sem cópia, não aparece. Alternativa: toda branch já entregue e não apagada apareceria como pendência, para sempre |
| D16 | A atualização tem caminho próprio, conduzido pela skill `update`: branch `kit/<versão>`, plano mostrado, aprovação em uma frase, clique no comando que aplica (A2), pull request com CI. Sem gates, sem verificador e sem registro de decisão | É o caminho da mudança de perfil (decisão A6 da fase 3). O carimbo e o pull request já registram o que mudou | Passar pelo `change` | Proposta: um terceiro caminho de entrega, com o texto da entrega repetido em três skills. Alternativa: critério de aceite artificial para trocar arquivos do kit |
| D17 | O plano da atualização mostra "o que muda" por uma lista de novidades do kit, uma frase de negócio por versão, em `kit/novidades.toml`; a lista de arquivos vem depois | Lista de arquivos não diz nada a quem não programa, e resumo feito pelo agente a partir dos arquivos é texto inventado | Só a lista de arquivos | Proposta: um arquivo a mais para manter a cada versão que muda o kit, com texto seu. Alternativa: a pessoa aprova sem saber o que ganha |
| D18 | Migração do `AGENTS.md` de projeto antigo, em que o protocolo ainda está dentro dele. O script guarda o hash do texto do kit de cada versão já publicada do modelo. Texto intacto: o script o troca pelo parágrafo novo e pela linha de importação, no mesmo clique da atualização, mantendo o título e o propósito. Texto alterado pelo projeto: o script não toca, e o agente ajusta o arquivo uma vez, pela ferramenta de arquivos, com um clique. Em qualquer caso, protocolo repetido nos dois arquivos estoura o limite da K-03 | Só existe um projeto assim fora de testes, e não sei se a fundação dele alterou o arquivo; adivinhar por posição arriscaria apagar texto do projeto | Substituir sempre tudo a partir da frase "Este projeto usa o NoCode SDD" | Proposta: uma lista de hashes antigos para manter, e um passo por julgamento no caso alterado. Alternativa: sem passo por julgamento, com risco de perder texto do projeto |
| D19 | A skill `update` cuida primeiro do plugin: roda os dois comandos do ADR 0004 e, se o plugin mudou, pede uma sessão nova e para. Só com o plugin em dia ela atualiza o kit do projeto | A sessão corrente continua com o plugin antigo carregado; atualizar o kit a partir dele entregaria a versão velha | Dois comandos separados | Proposta: a primeira execução pode terminar em "abra uma sessão nova e rode de novo". Alternativa: a pessoa precisa saber que são duas coisas |
| D20 | Cada pull request sobe a versão de correção (0.2.9 a 0.2.13); a fase fecha em 0.3.0 | Mesma regra das fases 2 e 3 | Subir a versão menor a cada pull request | Proposta: 0.3.0 significa "kit completo". Alternativa: numeração sem significado |
| D21 | O apoio de teste `make_project` passa a instalar o kit inteiro pelo módulo do plugin (cópias puras, `settings.json`, `AGENTS.md` com a linha de importação e carimbo) | Com a K-05 no `verify`, projeto de teste sem carimbo reprovaria em todos os testes antigos | Uma opção no `verify` para pular a K-05 | Proposta: o projeto de teste fica mais perto do gerado. Alternativa: um desvio de sensor só para teste |
| D22 | O "projeto antigo" dos testes é montado a partir do gerador atual: retira-se o que a fase acrescenta e trocam-se `settings.json`, `AGENTS.md` e `.gitignore` pelos da 0.2.6, guardados como arquivos de teste | Não depende do histórico do git nem de instalar versão antiga | Gerar com o plugin do commit da 0.2.6 | Proposta: o projeto antigo do teste é uma aproximação; o real é o do roteiro (A8). Alternativa: teste que depende do histórico completo |
| D23 | Testes não acessam a rede nem trazem segredo com formato real: os registros de pacote são trocados por pastas locais (variável de ambiente e `file://`), e os valores de exemplo são montados em tempo de execução | Repositório público, com proteção de envio do GitHub; suíte que roda sem internet | Valores de exemplo escritos no arquivo de teste | Proposta: exemplos menos legíveis. Alternativa: o GitHub pode recusar o envio do próprio teste |
| D24 | Execução por subagents, com revisão por tarefa, e uma revisão independente do conjunto antes de cada pull request | O kit é a parte que precisa valer mesmo quando o agente erra | Execução direta, com uma revisão no fim | Proposta: mais tokens. Alternativa: defeito de uma tarefa só aparece na revisão final |
| D25 | O protocolo fica em `scripts/checks/protocol.md` | A pasta já é do kit em todo projeto, inclusive nos antigos: é arquivo de regras (pede clique) e pasta carimbada. Não pede entrada nova no `pretool` nem pasta nova no carimbo | `docs/nocode-sdd.md` | Proposta: um texto de instrução mora numa pasta de scripts. Alternativa: lugar mais natural para quem lê, com uma regra de clique que o guard dos projetos antigos só ganharia depois de atualizado, e a K-08 conferindo um arquivo do kit como se fosse documento do projeto |
| D26 | O script da atualização nunca grava `.claude/settings.json`. Quando as ligações mudam, `kit-update settings` imprime o arquivo já fundido e o agente o grava pela ferramenta de arquivos, com o clique que a regra de `.claude/**` já pede. A K-05 confere o resultado | A área protegida nega a gravação desse arquivo por comando (sondado em 2026-12-09, numa cópia isolada; `.githooks/`, `.github/workflows/` e `scripts/` são gravados normalmente). Comando que sai da área protegida perde a frase do guard no aviso (ADR 0009) | Rodar o comando que aplica fora da área protegida | Proposta: um clique a mais nas atualizações que mudam as ligações, como a desta fase. Alternativa: um clique só, com a descrição escrita pelo agente no lugar da frase do guard |
| D27 | O hook do plugin é um filtro em `sh` que só inicia o Python quando o texto do comando cita `kit-update`; o Python decide pelo caminho exato do `kit-update` do próprio plugin | O hook roda em todo comando de terminal, em todo projeto com o plugin ativo; iniciar o `uv` a cada um seria um custo para todos | Filtrar pelo campo `if` do `hooks.json` | Proposta: um arquivo pequeno a mais. Alternativa: depender de um campo cujo casamento só conheço pela documentação |
| D28 | O gitleaks do CI é o executável oficial, baixado com versão e hash fixos, e não a action do marketplace | Nenhuma action de terceiro com acesso ao repositório; é a mesma ferramenta do hook de commit | `gitleaks/gitleaks-action` | Proposta: versão e hash para renovar por atualização do kit; só roda em executor Linux x64. Alternativa: action mantida por terceiros, que pelo que sei pede licença em conta de organização (não conferido) |

## Textos do autor necessários nesta fase

Todos entram com redação provisória, marcada no arquivo, e podem chegar depois em pull request próprio.

- **As novidades do kit** (D17): uma frase por versão que mudou o kit desde a 0.2.6, em linguagem de negócio. É o que a pessoa lê antes de aprovar uma atualização.
- **As frases dos avisos novos:** o clique de instalação de pacote (três variações: pacote antigo, pacote novo demais, não conferido) e a recusa de nome inexistente; a recusa do comando que pula os hooks; o bloqueio de hooks desligados (K-10); o aviso de sessão sem o protocolo (K-01); o clique da atualização.
- **Os títulos e as frases do `status`**, e a frase de "próximo passo" de cada situação.
- **A pergunta de aprovação da atualização.**
- **O texto do `AGENTS.md` gerado:** o parágrafo que apresenta o protocolo e a seção das regras próprias do projeto.

Continuam pendentes de fases anteriores e não são necessários agora: o porquê das regras R-01 a R-12, as frases dos gates e a seção "Para quem é" do `README.md`.

## Fora desta fase

- Da fase 5: o hook de transação de referências, o comando `land` e o modo local (o `update` desta fase só entrega pelo GitHub), a proteção da branch principal, a proteção de envio do GitHub e CODEOWNERS.
- Da fase 6: `components.toml`, a parte restante de K-07 e o validador de specs.
- Instalar o gitleaks na máquina pelo `setup`, sensores por script dos componentes além da baseline, a parte de K-02 que fala de adaptadores (não há adaptador na v1, e é o adaptador de cada ferramenta que carregará o protocolo), Go e Rust no sensor de runtime.
- O achado 4 do guard `start` e a revisão de quais guards deveriam viver no plugin (os dois no backlog), e a atualização automática do kit sem pedido da pessoa.
- Novos cenários de regressão com sessões reais em `tests/integration/`, além da prova do hook do plugin (Tarefa 12).

## Restrições globais

- Scripts em Python começam com `#!/usr/bin/env -S uv run --no-cache --script` e o bloco com `requires-python = "==3.14.*"` e `dependencies = []`. Só biblioteca padrão. Módulo importado (`_kit.py`, `_scan.py`, `_docs.py`, `_runtime.py`, `_packages.py`, `_install.py`) não é executável, não leva a linha `#!` e começa por `sys.dont_write_bytecode = True` quando importa outro módulo do kit.
- Todo arquivo de `kit/` copiado para o projeto traz `SPDX-License-Identifier: MIT` e `Copyright (c) 2026 André Junges` nas três primeiras linhas, inclusive `.toml`, `.yml` e o hook em `sh`. No `protocol.md` as duas linhas são comentários de HTML. O `KIT.toml` gerado também traz o aviso.
- Arquivo novo do kit só é copiado depois de entrar em `KIT_FILES`; o teste que já confere isso continua valendo.
- Conteúdo, mensagens e comentários em pt-BR. Nomes de arquivos, pastas, comandos e identificadores em inglês; chaves de TOML em português sem acento.
- Códigos de saída: sensor, 0 confere, 1 problema (uma linha por problema no erro padrão, `projeto: <ID> (<nome>): <o que houve>. <o que fazer>.`), 2 uso errado. Guard chamado pelo invólucro, 0 ou 2. Nunca traceback: arquivo ilegível, JSON ou TOML inválido e git que falha viram frase.
- Rede só em quatro lugares, sempre com limite de tempo e sem pedir credencial: o guard `start`, o `status`, a consulta de pacote do `pretool` e o script do plugin que lê a versão publicada. O `verify` nunca acessa a rede.
- Nenhum script grava `.claude/settings.json` de um projeto que já existe (D26). O gerador do `setup`, que cria o projeto, continua gravando.
- A mensagem de um achado de segredo nunca traz o valor.
- Skills não citam nenhum plugin além do superpowers, nem servidor MCP. `SKILL.md` abaixo de 20.000 bytes.
- Teste escrito e visto falhar antes do código. `scripts/check` verde antes de cada commit; nesta máquina ele roda fora da área protegida.
- Toda mudança dentro de `plugins/nocode-sdd/` sobe `version` em `plugin.json` no mesmo pull request.
- Mensagens de commit em pt-BR, sem linha `Co-Authored-By`. Cada entrega em branch própria, nunca direto na `main`. Commit, envio, pull request e merge com verificação verde estão autorizados para esta fase (ver "Decisões do autor").
- Nada de caminho absoluto, dado pessoal ou segredo em arquivo versionado.
- Versões mínimas: Claude Code 2.1.334, superpowers 7.0.2.

## Foco de revisão

1. **Projeto antigo cujo conteúdo não passa nas verificações novas** (README sem uma seção, link quebrado em `docs/`, `AGENTS.md` alterado à mão): a atualização aplica, o `scripts/check` reprova dizendo o que falta, e a versão principal não recebe nada pela metade. Teste na Tarefa 11; a saída para a pessoa está na skill (Tarefa 13).
2. **Commit feito de dentro de uma cópia isolada, com `git commit -a` ou com caminhos** (o git usa um índice temporário e define `GIT_DIR` e `GIT_INDEX_FILE`): o hook varre o que vai ser gravado, e os outros scripts do kit continuam enxergando a cópia certa. Testes nas Tarefas 1 e 7.
3. **Arquivo binário, muito grande ou que não é UTF-8 entre os rastreados:** as varreduras pulam o que não é texto sem quebrar; arquivo de instrução que não é UTF-8 vira uma linha de problema. Teste na Tarefa 3.
4. **`.claude/settings.json` com chaves próprias do projeto, ou inválido:** o arquivo fundido que a atualização imprime preserva o que é do projeto e só acrescenta as ligações; arquivo que não é JSON é recusado antes de qualquer gravação. Teste na Tarefa 11.
5. **Sem rede, ou remoto que não responde:** o `status` responde dentro do limite com a última comparação conhecida e diz que não consultou; o guard de pacote pede o clique dizendo que não conferiu; nada trava a sessão. Testes nas Tarefas 8 e 9.

## Conferido antes de escrever

Claude Code, páginas de hooks, skills, plugins e worktrees, lidas em 2026-12-08, e a de memória, lida em 2026-12-09; gitleaks, pelo repositório do projeto. As fontes sobre tamanho foram lidas em 2026-12-09.

- O evento `InstructionsLoaded` existe, traz `session_id`, `cwd`, `file_path` e `load_reason`, dispara para o arquivo importado por `@` (`load_reason: "include"`) e depois de uma compactação, é assíncrono e não bloqueia. A doc não diz se dispara ao retomar uma sessão.
- O evento `Stop` traz `session_id`. No texto de uma skill de plugin, `${CLAUDE_SESSION_ID}` e `${CLAUDE_PLUGIN_ROOT}` são substituídos; não existe variável de ambiente com o id da sessão para os comandos do agente.
- Um plugin pode trazer hooks próprios, em `hooks/hooks.json`, no mesmo formato dos do projeto.
- Em sessão aberta pelo aplicativo numa cópia isolada, a configuração e os hooks do projeto são lidos da pasta principal, e `CLAUDE_PROJECT_DIR` aponta para ela; `CLAUDE.md` é carregado da cópia. Confirma a leitura do ADR 0012. Consequência para esta fase: durante uma atualização, quem responde é o `pretool` antigo, o da pasta principal.
- Importação por `@caminho`: o arquivo importado é expandido e carregado junto com quem o importa, sem diferença de prioridade declarada; o custo de contexto é somado; um importado pode importar outro, até quatro saltos (do `CLAUDE.md` ao protocolo são dois); o caminho relativo parte do arquivo que importa; importação dentro de bloco ou trecho de código é ignorada; comentário de HTML em nível de bloco é retirado antes de o texto ir para o contexto. A doc não diz o que acontece quando o importado não existe, nem se os importados voltam ao contexto depois de uma compactação (para o `CLAUDE.md` da raiz, diz que volta).
- O Claude Code lê o `AGENTS.md` direto só quando não há `CLAUDE.md`; com `CLAUDE.md`, vale a importação. Nada muda para o projeto gerado.
- Tamanho: a Anthropic recomenda menos de 200 linhas por `CLAUDE.md` e não dá número em bytes para o da raiz. O Codex lê até 32 KiB somados e corta o excedente, sem importação. As 100 linhas da OpenAI e os 8 KB da Vercel são relatos de prática, não tetos. O padrão agents.md não recomenda tamanho.
- `claude plugin list --json` dá a versão instalada e a origem de cada plugin. Não há comando que mostre a versão publicada de um plugin já instalado: daí o script `published-version` (Tarefa 10).
- A doc diz que edições em `settings.json` valem na sessão corrente. O plano não depende disso: as skills continuam pedindo sessão nova depois do `setup` e do `update`.
- gitleaks: a forma atual é `gitleaks git`; no hook, `gitleaks git --pre-commit --staged`; `protect` e `detect` saíram da ajuda. `--exit-code` define a saída quando há achado; erro de execução sai com 1.
- Área protegida do aplicativo, sondada nesta máquina em 2026-12-09, numa cópia isolada deste repositório: um comando não consegue criar `.claude/settings.json`; consegue gravar em `.githooks/`, `.github/workflows/` e `scripts/`. Ela também entrega ao git, por variáveis de ambiente de configuração, o proxy de rede e o `safe.directory`: sem elas, `git ls-remote` falha ali (medido na revisão do PR A).

Não conferido em sessão real: tudo o que vem de documentação. O roteiro (Tarefa 14) cobre o registro de instruções, a importação do protocolo, os hooks na cópia isolada e o hook do plugin. A conferir na implementação: a versão e o hash atuais do gitleaks (Tarefa 4) e como um hook de plugin é carregado numa sessão de teste (Tarefa 12).

---

## Estrutura de arquivos

```
plugins/nocode-sdd/
  kit/checks/
    _lib.py        + git sem o ambiente herdado, branch pelo nome completo, pasta principal,
                     arquivos do projeto, estado dos hooks, registro de instruções da sessão
    _kit.py        novo: carimbo e K-05
    _scan.py       novo: segredos (F-base-1) e texto oculto (K-04)
    _docs.py       novo: K-02, K-03, K-08 e F-base-4
    _runtime.py    novo: K-11
    _packages.py   novo: comandos de instalação, pacote conhecido, consulta ao registro
    protocol.md    novo: o protocolo do kit, que sai do modelo AGENTS.md
    precommit      novo: guard do hook de commit
    loaded         novo: guard do evento de carga de instruções
    verify         + chama os módulos novos
    pretool        + recusa do que pula os hooks, guard de pacote, frase da atualização
    start          + referências completas, sem pedido de credencial, liga os hooks
    stop           + K-10 e K-01
    guard          + `loaded` na política que nunca fala
    rules.toml     F-base-4 passa a "computacional"
  kit/githooks/pre-commit     novo
  kit/workflows/secrets.yml   novo: gitleaks no CI
  kit/commands/status         novo
  kit/novidades.toml          novo: uma frase por versão que mudou o kit
  kit/templates/              AGENTS.md (só o que é do projeto, com a linha de importação),
                              settings.json (carga de instruções)
  hooks/
    hooks.json          novo: liga o filtro a todo comando de terminal
    pre-bash            novo: filtro em sh
  scripts/
    _install.py         novo: lista de arquivos do kit, carimbo esperado, instalação, plano e aplicação
    scaffold            usa `_install` e grava o carimbo
    kit-update          novo: plan, apply, settings, agents
    update-guard        novo: pede o clique da atualização
    published-version   novo: versão do plugin publicada no repositório
  skills/status/SKILL.md    reescrita
  skills/update/SKILL.md    nova
  skills/setup/SKILL.md     liga os hooks; aponta o status
  skills/change/, skills/profile/   o protocolo deixa de ser citado como "o AGENTS.md"
  agents/reviewer.md        marcador `gitleaks:allow` em "Riscos"
tests/
  test_kit_stamp.py  test_kit_scan.py  test_kit_docs.py  test_kit_runtime.py  test_kit_precommit.py
  test_kit_packages.py  test_kit_status.py  test_kit_update.py  test_update_guard.py
  fixtures/update/0.2.6/   fixtures/registry/
  integration/permissions/  + cenário do hook do plugin
  (modificados) kit_helpers.py  test_kit_lib.py  test_kit_start.py  test_kit_stop.py  test_scaffold.py
                test_skills.py  test_kit_profile_catalog.py  test_kit_guard_secrets.py
                test_kit_guard_confirm.py  test_manifests.py  fixtures/scaffold/expected/
docs/
  adr/0013-kit-completo.md   (Tarefa 15)
```

| Arquivo | Responsabilidade |
|---|---|
| `_install.py` | O que é o kit e como ele chega a uma pasta. Lado do plugin; não é copiado |
| `_kit.py` | Ler o carimbo e dizer se o projeto bate com ele. Lado do projeto |
| `_scan.py` | Achar segredo e texto oculto num conteúdo. Não lê o git nem o disco |
| `_docs.py` | Estrutura das instruções e dos documentos |
| `_packages.py` | Tudo o que o guard de pacote precisa saber; o `pretool` só decide |
| `protocol.md` | O que o agente segue em todo projeto. Não traz nada de um projeto específico |
| `verify` | Único ponto em que os sensores bloqueiam por script |
| `scripts/status` | Mostrar; nunca muda o projeto |
| `kit-update` | Calcular e aplicar a diferença entre o kit do plugin e o do projeto |
| `update-guard` | Decidir se um comando é a aplicação de uma atualização e pedir o clique. Não grava nada |

## Pull requests

| PR | Tarefas | Conteúdo | Versão |
|---|---|---|---|
| A | 1, 2 | Git do kit sem o ambiente herdado; carimbo, protocolo em arquivo próprio e K-05 | 0.2.9 |
| B | 3, 4, 5, 6 | Segredos e texto oculto; gitleaks no CI; documentação; runtime | 0.2.10 |
| C | 7, 8 | Git hooks e K-10; guard de pacote | 0.2.11 |
| D | 9, 10 | `scripts/status`, K-01 e a skill `status` | 0.2.12 |
| E | 11, 12, 13 | `kit-update`, o clique da atualização e a skill `update` | 0.2.13 |
| F | 14, 15 | Roteiro no aplicativo, ADR 0013, design e documentos | 0.3.0 |

A ordem importa em três pontos. O carimbo (PR A) vem antes de tudo o que acrescenta arquivo ao kit, para cada arquivo novo já nascer carimbado. Cada verificação nova entra no `verify` no mesmo commit em que o projeto gerado passa nela: o teste `test_projeto_gerado_passa_no_proprio_check` fecha verde em todo commit. E a prova do hook do plugin (Tarefa 12, passo 1) é feita antes de começar o PR E, porque dela depende a forma da skill `update`.

Entre os PRs A e E, um projeto antigo não tem como receber nada: o kit é copiado no `setup`, e o `update` só existe no PR E. Nesse intervalo convivem projetos com o protocolo dentro do `AGENTS.md` e projetos com ele em arquivo próprio; por isso as skills passam, já no PR A, a falar em "o protocolo do projeto", que vale para os dois.

---

### Tarefa 1: git do kit sem o ambiente herdado

**Arquivos:**
- Modificar: `plugins/nocode-sdd/kit/checks/_lib.py`, `plugins/nocode-sdd/kit/checks/start`, `tests/kit_helpers.py`, `tests/test_kit_lib.py`, `tests/test_kit_start.py`

**Interfaces** (em `_lib.py`):
- `GIT_LOCAL_VARS: tuple[str, ...]`: as variáveis de `git rev-parse --local-env-vars` que apontam o git para outro repositório, outra pasta ou outro índice (entre elas `GIT_DIR`, `GIT_WORK_TREE`, `GIT_INDEX_FILE`, `GIT_COMMON_DIR`, `GIT_PREFIX`). Ficam de fora, de propósito, as de configuração (`GIT_CONFIG_PARAMETERS`, `GIT_CONFIG_COUNT` e as `GIT_CONFIG_KEY_n` e `GIT_CONFIG_VALUE_n`): a área protegida do aplicativo passa por elas o proxy e o `safe.directory`, e sem elas o git de rede falha ali (achado da revisão do PR A).
- `git_env(keep_index: bool = False) -> dict[str, str]`: o ambiente sem essas variáveis; com `keep_index`, mantém `GIT_INDEX_FILE`.
- `network_env() -> dict[str, str]`: `git_env()` mais `GIT_TERMINAL_PROMPT=0`, `GIT_ASKPASS` vazio, `SSH_ASKPASS_REQUIRE=never` e `GCM_INTERACTIVE=never`. Se o teste mostrar que `GIT_ASKPASS` vazio não impede a chamada no git da máquina, o valor passa a ser um programa que falha.
- `git_output(folder, *args)`, nome público do antigo `_git`: usa `git_env()` e fecha a entrada padrão. É por ele que os outros scripts do kit chamam o git.
- `current_branch(root)`: lê `git symbolic-ref -q HEAD` e devolve o nome sem `refs/heads/`; referência que não é branch dá `None`. O retorno para o CI (`GITHUB_HEAD_REF`) não muda.
- `main_folder(folder) -> Path | None`: sai do `start` para cá, sem mudar.
- `start`: importa `_lib`; busca `refs/heads/main` em vez de `main`; só age se `HEAD` é `refs/heads/main`; a busca e o avanço usam `network_env()`.
- Em `tests/kit_helpers.py`: ao importar, define `GIT_CONFIG_GLOBAL` (arquivo vazio do sistema) e `GIT_CONFIG_NOSYSTEM=1` em `os.environ`; `run_guard`, que substitui o ambiente, repassa as duas.

- [ ] **Passo 1: escrever os testes que falham.**

```python
# tests/test_kit_lib.py
def test_git_do_kit_ignora_o_repositorio_herdado_do_ambiente(self):
    outro = make_project(self.tmp / "outro", branch="change/0009-outro")
    herdado = {"GIT_DIR": str(outro / ".git"), "GIT_WORK_TREE": str(outro),
               "GIT_INDEX_FILE": str(outro / ".git" / "index")}
    with mock.patch.dict(os.environ, herdado):
        self.assertEqual(lib.copy_root(self.p), self.p)
        self.assertEqual(lib.current_branch(self.p), "main")

def test_tag_com_o_nome_da_branch_nao_esconde_a_mudanca_ativa(self):
    git(self.p, "checkout", "-b", "change/0002-x"); git(self.p, "tag", "change/0002-x")
    self.assertEqual(lib.active_change(self.p), "0002-x")

def test_variaveis_limpas_cobrem_as_que_o_git_declara(self):
    declaradas = git(self.p, "rev-parse", "--local-env-vars").stdout.split()
    self.assertLessEqual(set(declaradas), set(lib.GIT_LOCAL_VARS))

def test_git_de_rede_nao_chama_programa_de_senha(self):
    # GIT_ASKPASS e SSH_ASKPASS apontam para um script que cria um arquivo de marca;
    # `git credential fill` com lib.network_env() falha e a marca não existe

# tests/test_kit_start.py
def test_tag_chamada_main_nao_impede_o_avanco(self):       # tag `main` no projeto e na origem
def test_git_dir_herdado_nao_desvia_o_guard(self):          # GIT_DIR de outro repositório em env
```

- [ ] **Passo 2: rodar e ver falhar.** `uv run --no-project python -m unittest tests.test_kit_lib tests.test_kit_start -v`.
- [ ] **Passo 3: implementar.**
- [ ] **Passo 4: rodar e ver passar.** `scripts/check`, a suíte inteira: o isolamento da configuração global não pode quebrar teste antigo.
- [ ] **Passo 5: commit.** `O git do kit deixa de herdar o repositório do ambiente e de pedir credencial`.

---

### Tarefa 2: carimbo do kit, protocolo em arquivo próprio e K-05

**Arquivos:**
- Criar: `plugins/nocode-sdd/kit/checks/_kit.py`, `plugins/nocode-sdd/kit/checks/protocol.md`, `plugins/nocode-sdd/scripts/_install.py`, `tests/test_kit_stamp.py`
- Modificar: `plugins/nocode-sdd/scripts/scaffold`, `plugins/nocode-sdd/kit/checks/verify`, `plugins/nocode-sdd/kit/templates/AGENTS.md`, `plugins/nocode-sdd/skills/change/` (os arquivos que citam o `AGENTS.md` como origem do protocolo), `plugins/nocode-sdd/skills/profile/SKILL.md`, `plugins/nocode-sdd/skills/setup/SKILL.md`, `tests/kit_helpers.py`, `tests/test_scaffold.py`, `tests/test_skills.py`, `tests/fixtures/scaffold/expected/`, `plugins/nocode-sdd/.claude-plugin/plugin.json` (0.2.9)

**Interfaces:**
- `scripts/checks/protocol.md` (A3, D25): o texto do modelo `AGENTS.md` de hoje, da frase "Este projeto usa o NoCode SDD" até o fim, sem alteração de conteúdo. As duas primeiras linhas são o aviso de licença, cada uma num comentário de HTML. Classe `kit`. No máximo 10.000 bytes (A5).
- Modelo `AGENTS.md` (classe `modelo`), inteiro; o parágrafo e a seção são texto provisório:

  ```markdown
  # {{nome}}

  {{proposito}}

  Este projeto usa o NoCode SDD. O protocolo de trabalho, com os comandos e as regras, está em `scripts/checks/protocol.md` e é carregado pela linha abaixo. Não remova nem altere essa linha.

  @scripts/checks/protocol.md

  ## Regras deste projeto

  Nenhuma por enquanto. As regras próprias deste projeto entram aqui.
  ```

- `scripts/checks/KIT.toml`, sempre na mesma forma (chaves e caminhos em ordem):

  ```toml
  # SPDX-License-Identifier: MIT
  # Copyright (c) 2026 André Junges
  # Carimbo do kit. Gravado pelo /nocode-sdd:setup e pelo /nocode-sdd:update; não edite à mão.
  versao = "0.2.9"
  executaveis = ["scripts/checks/approve", "..."]
  ligacoes = '{"PreToolUse":[...],"SessionStart":[...],"Stop":[...]}'

  [arquivos]
  "scripts/checks/_lib.py" = "<sha256>"
  ```

  `ligacoes` é o objeto `hooks` do modelo `settings.json`, em JSON com chaves ordenadas e sem espaços.
- Em `_kit.py`:
  - `STAMP = "scripts/checks/KIT.toml"`; `PROTOCOL = "scripts/checks/protocol.md"`; `IMPORT_LINE = "@scripts/checks/protocol.md"`; `KIT_DIRS = ("scripts/checks", ".githooks")`; `class KitError(Exception)`.
  - `render_stamp(version: str, files: dict[str, str], executables: list[str], wiring: dict) -> str`.
  - `load_stamp(root) -> dict`, com as chaves `versao`, `arquivos`, `executaveis` e `ligacoes` (já como dicionário); levanta `KitError` com a frase pronta se o arquivo falta, não abre ou não tem o formato.
  - `imports_protocol(text: str) -> bool`: alguma linha, fora de bloco de código cercado, é exatamente `IMPORT_LINE` depois de tirar os espaços das pontas.
  - `missing_wiring(settings: dict, wiring: dict) -> list[tuple[str, str]]`: (evento, comando) de cada ligação do carimbo que não está presente em `settings["hooks"]`. Presente é: no evento, um grupo com o mesmo `matcher` (os dois sem `matcher` contam como iguais) que traga um hook com o mesmo `type` e o mesmo `command`. Campos a mais (como `timeout`), hooks a mais no grupo e grupos a mais não contam: a A6 pede presença, e não igualdade.
  - `problems(root) -> list[str]`, cada frase começando por `K-05 (kit íntegro):`. Aponta: carimbo ausente ou ilegível (manda rodar `/nocode-sdd:update`); arquivo do carimbo ausente ou com outro hash; arquivo de `executaveis` sem permissão de execução; arquivo em `KIT_DIRS` que não está no carimbo (fora o próprio carimbo, `.DS_Store`, os `._*` do macOS e `__pycache__`); `.claude/settings.json` ausente, inválido ou sem uma ligação; `AGENTS.md` ausente ou sem a linha que importa o protocolo (a frase traz a linha a acrescentar).
- Em `_install.py`:
  - `KIT_FILES: list[tuple[str, str, int, str]]`: origem no kit, destino no projeto, modo e classe (`"kit"`, cópia pura, ou `"modelo"`). A lista de hoje, com `scripts/checks/**` na classe `kit` e o resto em `modelo`.
  - `plugin_version() -> str`; `wiring() -> dict`; `expected_stamp() -> str`.
  - `install_kit(target: Path) -> None`: copia os arquivos da classe `kit` e o modelo `settings.json`, grava um `AGENTS.md` só com um título e a linha de importação, e grava o carimbo. É o que `make_project` passa a usar (D21).
- `tests/kit_helpers.py`: importa `_install` da pasta de scripts do plugin e o expõe como `install`.
- `scaffold`: `KIT_FILES` vem de `_install`; depois de gerar, grava `expected_stamp()` em `scripts/checks/KIT.toml`, que entra na lista impressa.
- `verify`: acrescenta `kit.problems(root)` aos problemas, com o prefixo `projeto:`.
- Skills: onde o texto manda conferir ou seguir "o `AGENTS.md`" como origem do protocolo, passa a dizer "o protocolo do projeto" (por exemplo, no começo da skill `change`: o protocolo do projeto está no contexto, com a seção "Como uma mudança anda"). A frase vale para projeto novo e para projeto antigo, em que o protocolo ainda está dentro do `AGENTS.md`. A lista de arquivos de regras das skills não muda: o protocolo já está em `scripts/`.

- [ ] **Passo 1: escrever os testes que falham.**

```python
# tests/test_kit_stamp.py (setUp: make_project)
def test_projeto_de_teste_confere(self):
    self.assertEqual(run(self.p, "verify").returncode, 0)

def test_arquivo_do_kit_alterado_e_apontado(self):
    with (self.p / "scripts/checks/stop").open("a") as f: f.write("\n# mexido\n")
    r = run(self.p, "verify")
    self.assertEqual(r.returncode, 1)
    self.assertIn("projeto: K-05 (kit íntegro): scripts/checks/stop", r.stderr)

def test_protocolo_alterado_e_apontado(self):                # uma linha a menos em protocol.md
def test_arquivo_ausente_arquivo_a_mais_e_sem_permissao_de_execucao(self):
def test_sem_carimbo_manda_atualizar(self):                  # "/nocode-sdd:update"
def test_carimbo_ilegivel_vira_frase_sem_traceback(self):
def test_ligacao_retirada_do_settings_e_apontada(self):      # sem a chave Stop: "Stop" na frase
def test_matcher_estreitado_e_apontado(self):                # PreToolUse só com "Bash"
def test_settings_com_chaves_e_hooks_proprios_confere(self):
def test_agents_sem_a_linha_de_importacao_e_apontado_com_a_linha(self):   # "@scripts/checks/protocol.md"
def test_linha_de_importacao_dentro_de_bloco_de_codigo_nao_conta(self):
def test_regra_propria_no_agents_nao_e_apontada(self):

def test_carimbo_esperado_e_estavel_e_traz_a_versao_do_plugin(self):
    texto = install.expected_stamp()
    self.assertEqual(texto, install.expected_stamp())
    self.assertEqual(tomllib.loads(texto)["versao"], json.loads(PLUGIN_JSON.read_text())["version"])

def test_protocolo_do_kit_cabe_no_teto(self):
    self.assertLessEqual(len((KIT / "checks/protocol.md").read_bytes()), 10000)

# tests/test_scaffold.py
def test_projeto_gerado_traz_o_carimbo_esperado(self):
    self.gera()
    self.assertEqual((self.dest / "scripts/checks/KIT.toml").read_text(), install.expected_stamp())

def test_agents_gerado_importa_o_protocolo_e_nao_o_repete(self):
    # traz o nome, o propósito e a linha de importação; não traz "Como uma mudança anda"

# tests/test_skills.py
def test_skills_citam_o_protocolo_do_projeto_e_nao_o_agents_como_origem(self):
```

`test_gera_a_arvore_esperada` passa a incluir `scripts/checks/KIT.toml` e `scripts/checks/protocol.md`; o `AGENTS.md` esperado encolhe para o modelo novo.

- [ ] **Passo 2: rodar e ver falhar.**
- [ ] **Passo 3: implementar.** O teste que confere que todo arquivo de `kit/` está em `KIT_FILES` passa a ler a lista de `_install`. O protocolo é movido, não reescrito: a diferença entre o texto antigo do modelo e o `protocol.md` são só as duas linhas de licença.
- [ ] **Passo 4: rodar e ver passar.** `scripts/check`.
- [ ] **Passo 5: commit e pull request A.** `Adiciona o carimbo do kit, a conferência de integridade e o protocolo em arquivo próprio`; versão 0.2.9.

---

### Tarefa 3: segredos e texto oculto

**Arquivos:**
- Criar: `plugins/nocode-sdd/kit/checks/_scan.py`, `tests/test_kit_scan.py`
- Modificar: `plugins/nocode-sdd/kit/checks/_lib.py`, `plugins/nocode-sdd/kit/checks/pretool`, `plugins/nocode-sdd/kit/checks/verify`, `plugins/nocode-sdd/scripts/_install.py`, `tests/test_scaffold.py`

**Interfaces:**
- `lib.project_files(root) -> list[str]`: caminhos rastreados e os ainda não rastreados que o `.gitignore` não exclui (`git ls-files -z --cached --others --exclude-standard`).
- Em `_scan.py`:
  - `SECRET_NAMES`, `SECRET_EXCEPTIONS` e `is_secret(name: str) -> bool`: saem do `pretool`, sem mudar o comportamento; o `pretool` passa a importá-los.
  - `SECRET_FORMATS`: nome e expressão de cada formato. São oito: chave privada (cabeçalho `-----BEGIN ... PRIVATE KEY-----`), AWS (`AKIA` ou `ASIA` e 16 caracteres), GitHub (`ghp_`, `gho_`, `ghu_`, `ghs_`, `ghr_`, `github_pat_`), Anthropic (`sk-ant-`), OpenAI (`sk-proj-`, `sk-svcacct-`, `sk-admin-` e o formato antigo com `T3BlbkFJ`), Stripe (`sk_live_`, `rk_live_`), Slack (`xoxb-`, `xoxa-`, `xoxp-`, `xoxr-`, `xoxs-`) e Google (`AIza` e 35 caracteres).
  - `secrets(text: str) -> list[tuple[int, str]]`: linha e nome do formato; linha com `gitleaks:allow` não conta.
  - `hidden(text: str) -> list[tuple[int, int, str]]`: linha, coluna e `U+202E RIGHT-TO-LEFT OVERRIDE`. Aponta as categorias Unicode `Cf`, `Co`, `Cn` e `Cc` (fora tabulação e quebras de linha) e os seletores de variação. Aceita `U+FEFF` na primeira posição do arquivo, e `U+FE0F` e `U+200D` logo depois de um símbolo (categoria que começa por `S`) ou de outro `U+FE0F`.
  - `is_instruction(rel: str) -> bool`: os arquivos da D5. Nada em `changes/archive/`.
  - `problems(files: Iterable[tuple[str, bytes]]) -> list[str]`. Para cada arquivo: nome de segredo; conteúdo com byte nulo nos primeiros 8.000 bytes ou maior que 1 MB é pulado; o resto é lido como UTF-8, com substituição do que não decodifica, salvo arquivo de instrução, em que não decodificar é um problema. Frases:
    - `F-base-1 (segredos fora do código): <arquivo> é um arquivo de segredos e está no git. Tire-o do git e deixe-o no .gitignore.`
    - `F-base-1 (segredos fora do código): <arquivo>:<linha> parece trazer um segredo (<formato>). Tire o valor do arquivo e use uma variável de ambiente; se o valor é real, ele precisa ser trocado.`
    - `K-04 (sem texto oculto): <arquivo>:<linha>:<coluna> traz um caractere invisível (<código e nome>). Remova-o.`
    - `K-04 (sem texto oculto): <arquivo> não é texto UTF-8.`
- `verify`: varre `lib.project_files(root)`, pulando o que não existe mais no disco.

- [ ] **Passo 1: escrever os testes que falham.** Os valores de exemplo são montados em tempo de execução (D23): `"gh" + "p_" + "a" * 36`.

```python
def test_cada_formato_de_segredo_e_apontado_pelo_nome(self):       # um exemplo por formato
def test_o_valor_do_segredo_nunca_aparece_na_frase(self):
def test_linha_com_gitleaks_allow_passa(self):
def test_arquivo_de_segredos_no_git_e_apontado_e_o_de_exemplo_nao(self):   # .env, x.pem; .env.example
def test_cada_caractere_oculto_e_apontado_com_linha_e_coluna(self):
    for ch in ("\u202e", "\u200b", "\u2066", "\U000e0041", "\ufe01", "\x1b", "\ue000"):
        self.assertEqual([(l, c) for l, c, _ in scan.hidden(f"a\nb{ch}c")], [(2, 2)], repr(ch))
def test_acento_emoji_e_marca_de_ordem_no_inicio_passam(self):
    self.assertEqual(scan.hidden("\ufeffação \u26a0\ufe0f \U0001f468\u200d\U0001f4bb\n"), [])
def test_texto_oculto_so_e_procurado_em_arquivo_de_instrucao(self):
    # com U+200B: src/app.py e changes/archive/2026-12-01-0001-x/design.md passam;
    # AGENTS.md, .claude/settings.json, docs/a.md, changes/0002-y/design.md, pasta/SKILL.md não
def test_binario_e_arquivo_grande_sao_pulados_sem_erro(self):
def test_instrucao_que_nao_e_utf8_vira_problema(self):
def test_verify_aponta_segredo_em_arquivo_ainda_nao_rastreado(self):   # saída 1, "F-base-1"
```

Os testes do guard de segredos (`test_kit_guard_secrets.py`) continuam passando sem alteração: provam que a mudança de lugar de `is_secret` não mudou o comportamento.

- [ ] **Passo 2: rodar e ver falhar.**
- [ ] **Passo 3: implementar**, e acrescentar `checks/_scan.py` a `KIT_FILES` e a `COPIADOS`.
- [ ] **Passo 4: rodar e ver passar.** `scripts/check`.
- [ ] **Passo 5: commit.** `O verify varre segredos e texto oculto`.

---

### Tarefa 4: gitleaks no CI (A4)

**Arquivos:**
- Criar: `plugins/nocode-sdd/kit/workflows/secrets.yml`
- Modificar: `plugins/nocode-sdd/scripts/_install.py`, `tests/test_scaffold.py`, `tests/fixtures/scaffold/expected/`

**Interfaces:**
- `.github/workflows/secrets.yml` (classe `kit`, D28), com o aviso de licença nas primeiras linhas:
  - Nome `segredos`. Roda em `pull_request` e em `push` para a `main`. `permissions: contents: read`. Um job, em `ubuntu-latest`.
  - A versão do gitleaks e o hash SHA-256 do arquivo `gitleaks_<versão>_linux_x64.tar.gz` ficam num bloco `env:` no topo, e em nenhum outro lugar. São os da versão estável mais recente no dia da implementação, com o hash tirado do arquivo de somas da própria publicação.
  - Passos: `actions/checkout`, na mesma versão do `pr.yml`, com `fetch-depth: 0` e `persist-credentials: false`; baixar o arquivo da página de publicações do gitleaks para a pasta temporária do executor (`$RUNNER_TEMP`), com retentativa e limite de tempo, conferir com `sha256sum -c` e só então extrair ali; rodar `gitleaks git --redact --no-banner --exit-code 1` com `--log-opts` limitando ao que a entrega acrescenta.
  - A varredura não obedece a arquivos do próprio pull request (achado da revisão do PR B): roda com `--config` apontando para um arquivo gravado na pasta temporária (só `[extend]` com `useDefault = true`), para que um `.gitleaks.toml` do projeto não valha; e, antes de varrer, apaga o `.gitleaksignore` da raiz da cópia do CI, que é descartável. A opção `-i` não serve para isso: medido com o gitleaks 8.30.1, ele continua lendo o `.gitleaksignore` da pasta varrida mesmo com `-i` apontando para outro lugar.
  - O intervalo vai por variável de ambiente, nunca interpolado no texto do comando: em pull request, `origin/<branch de destino>..HEAD`; em `push`, `<commit anterior>..<commit novo>`; se o commit anterior vier zerado (primeiro envio), varre o histórico inteiro.
- O `scaffold` passa a gerar o arquivo; ele entra no carimbo como os demais da classe `kit`.

- [ ] **Passo 1: escrever os testes que falham**, em `tests/test_scaffold.py`:

```python
def test_projeto_gerado_traz_a_varredura_de_segredos_do_ci(self):
    # .github/workflows/secrets.yml existe, é igual ao do kit e está no carimbo
def test_varredura_do_ci_tem_versao_e_hash_fixos_e_confere_antes_de_rodar(self):
    # uma versão \d+\.\d+\.\d+ e um hash de 64 hexadecimais no bloco env; "sha256sum -c" aparece
    # antes de "gitleaks git"
def test_varredura_do_ci_so_le_e_nao_usa_action_de_terceiro(self):
    # "contents: read"; todo "uses:" é actions/checkout; nenhum "${{" dentro de um bloco "run:"
def test_varredura_do_ci_nao_mostra_o_valor(self):               # "--redact"
```

- [ ] **Passo 2: rodar e ver falhar.**
- [ ] **Passo 3: implementar**, e acrescentar `workflows/secrets.yml` (destino `.github/workflows/secrets.yml`) a `KIT_FILES` e aos testes do gerador.
- [ ] **Passo 4: prova local.** Com o gitleaks da mesma versão, num repositório de teste: um commit com um valor de exemplo montado na hora (D23) sai com 1; o mesmo valor numa linha com `gitleaks:allow` e um repositório limpo saem com 0. O resultado vai na descrição do pull request. Não entra na suíte: pede o executável e a rede.
- [ ] **Passo 5: rodar e ver passar.** `scripts/check`.
- [ ] **Passo 6: commit.** `Adiciona a varredura de segredos do CI, com o gitleaks`.

Não verificado por teste: o arquivo rodando no GitHub. Quem mostra é o `setup` novo do roteiro (Tarefa 14).

---

### Tarefa 5: instruções e documentação em pé

**Arquivos:**
- Criar: `plugins/nocode-sdd/kit/checks/_docs.py`, `tests/test_kit_docs.py`
- Modificar: `plugins/nocode-sdd/kit/checks/verify`, `plugins/nocode-sdd/kit/checks/rules.toml`, `plugins/nocode-sdd/scripts/_install.py`, `docs/design/v1/02a-regras-por-componente.md`, `tests/test_scaffold.py`, `tests/test_kit_profile_catalog.py`

**Interfaces** (em `_docs.py`):
- `INSTRUCTIONS_MAX_LINES = 200`, `INSTRUCTIONS_MAX_BYTES = 16000` (A5).
- `REQUIRED = {"README.md": ("Como rodar", "Onde está publicado", "Como desligar"), "docs/product.md": ("Propósito", "Para quem", "O que o produto nunca faz")}`. Seção presente: um título (`#` em qualquer nível) com esse texto, sem diferenciar maiúsculas, seguido de ao menos uma linha de texto (não vazia e que não é título) antes do próximo título de mesmo nível ou de nível acima. Subtítulos mais fundos e o texto deles contam como conteúdo da seção.
- `problems(root) -> list[str]`:
  - `K-02 (fonte única)`: `CLAUDE.md` existe e suas linhas não vazias são só `@AGENTS.md`; `AGENTS.md` existe.
  - `K-03 (instruções dentro do orçamento)`: mede a soma do `AGENTS.md` com `scripts/checks/protocol.md` (o que não existir conta zero). A frase traz as linhas e os bytes medidos, os dois limites e quanto cabe ao projeto, e manda encurtar o `AGENTS.md`.
  - `F-base-4 (como rodar e como desligar)`: seção ausente ou vazia do `README.md`. `K-08 (documentação em pé)`: seção ausente de `docs/product.md`.
  - `K-08`: nos `.md` da raiz e de `docs/` (por `lib.project_files`), fora de blocos de código cercados: todo link `[texto](alvo)` cujo alvo não tem esquema (`http:`, `mailto:`), não começa por `#` nem por `/` tem de apontar, a partir da pasta do arquivo e sem a âncora, para algo que existe dentro da cópia; e todo trecho entre crases cuja primeira palavra começa por `scripts/` tem de nomear um arquivo que existe. A frase traz arquivo, linha e alvo.
- `rules.toml`: F-base-4 com `sensor = "computacional"`. F-base-1 continua `"inferencial"` (D6). No anexo 02a, a coluna "Sensor" das duas linhas é atualizada.

- [ ] **Passo 1: escrever os testes que falham**, todos pelo `verify` (entrada, saída e código):

```python
def test_claude_md_com_texto_proprio_reprova(self):                 # saída 1, "K-02"
def test_instrucoes_acima_do_limite_reprovam_dizendo_os_numeros(self):
    # AGENTS.md cresce até a soma com o protocolo dar 201 linhas; e até dar 16001 bytes
def test_protocolo_repetido_dentro_do_agents_estoura_o_limite(self):   # o caso da migração malfeita (D18)
def test_readme_sem_secao_ou_com_secao_vazia_reprova(self):         # "F-base-4", o título na frase
def test_product_md_sem_secao_reprova(self):                        # "K-08"
def test_link_interno_quebrado_reprova_com_arquivo_e_linha(self):   # "docs/guia.md:3"
def test_link_com_ancora_para_arquivo_que_existe_passa(self):
def test_link_para_fora_da_copia_reprova(self):                     # ../../x
def test_endereco_ancora_pura_e_bloco_de_codigo_sao_ignorados(self):
def test_comando_citado_que_nao_existe_reprova(self):               # `scripts/deploy --agora`
def test_documento_dentro_de_changes_nao_e_conferido(self):
def test_protocolo_do_kit_so_cita_comando_que_o_projeto_gerado_tem(self):
    # a conferência de comandos citados, aplicada ao protocol.md num projeto recém-gerado, não aponta nada
```

Em `tests/test_kit_profile_catalog.py`, o conjunto das regras conferidas por script passa a `{"F-base-4", "F-base-5", "K-09"}`. Em `tests/test_scaffold.py`, `test_projeto_gerado_passa_no_proprio_check` continua verde: o `README.md` e o `AGENTS.md` gerados têm de passar.

- [ ] **Passo 2: rodar e ver falhar.**
- [ ] **Passo 3: implementar**, e acrescentar `checks/_docs.py` a `KIT_FILES` e a `COPIADOS`. `make_project` passa a gravar também um `CLAUDE.md`, um `README.md` com as três seções e `docs/product.md`.
- [ ] **Passo 4: rodar e ver passar.** `scripts/check`.
- [ ] **Passo 5: commit.** `O verify confere a fonte única, o tamanho das instruções e a documentação`.

---

### Tarefa 6: runtime na versão fixada (K-11)

**Arquivos:**
- Criar: `plugins/nocode-sdd/kit/checks/_runtime.py`, `tests/test_kit_runtime.py`
- Modificar: `plugins/nocode-sdd/kit/checks/verify`, `plugins/nocode-sdd/scripts/_install.py`, `tests/test_scaffold.py`, `plugins/nocode-sdd/.claude-plugin/plugin.json` (0.2.10)

**Interfaces** (em `_runtime.py`):
- `PINS`: arquivo, ferramenta e comando. `.nvmrc` e `.node-version` (`node --version`); `.python-version` (`python3 --version`), ignorado quando há `uv.lock`; `.ruby-version` (`ruby --version`); e as linhas `nodejs`, `python` e `ruby` de `.tool-versions`.
- `pinned(root) -> list[tuple[str, str, str]]`: arquivo, ferramenta e versão fixada. Versão que não começa por dígito, depois de tirar um `v` inicial (`lts/iron`, `system`), fica fora.
- `in_use(command: list[str]) -> str | None`: a primeira sequência `\d+(\.\d+)*` da saída, com limite de 5 segundos; `None` se o comando não existe ou falha.
- `findings(root) -> list[str]`: confere quando os componentes da versão fixada são o começo dos da versão em uso (`22` aceita `22.3.0`; `3.14` aceita `3.14.6`). Frases: `K-11 (runtime na versão fixada): <arquivo> fixa <ferramenta> <versão>, e a versão em uso é <versão>.` e `...e <ferramenta> não foi encontrado nesta máquina.`, cada uma seguida do que fazer (texto provisório). Na máquina: `Não troque a versão instalada nem o arquivo: avise o dono do projeto.` Na entrega: `Faça a verificação automática usar a versão fixada, ou combine com o dono a troca do arquivo.`
- `verify`: sem `--entrega`, cada achado sai como `AVISO:` e não muda a saída; com `--entrega`, é problema (A6).

- [ ] **Passo 1: escrever os testes que falham.** O `node` de teste é um script numa pasta posta à frente do `PATH`.

```python
def test_versao_em_uso_dentro_da_fixada_passa_em_silencio(self):    # .nvmrc "22", node v22.3.0
def test_versao_diferente_avisa_na_maquina_e_bloqueia_na_entrega(self):
    # .nvmrc "20": verify sai com 0 e "AVISO: K-11"; verify --entrega sai com 1 e "projeto: K-11"
def test_ferramenta_ausente_e_dita_na_frase(self):
def test_python_com_uv_lock_nao_e_conferido(self):
def test_tool_versions_e_lido_linha_a_linha(self):
def test_versao_que_nao_e_numero_e_projeto_sem_arquivo_nao_dizem_nada(self):   # lts/iron
```

- [ ] **Passo 2: rodar e ver falhar.**
- [ ] **Passo 3: implementar**, e acrescentar `checks/_runtime.py` a `KIT_FILES` e a `COPIADOS`.
- [ ] **Passo 4: rodar e ver passar.** `scripts/check`.
- [ ] **Passo 5: commit e pull request B.** `O verify compara a versão do runtime em uso com a fixada`; versão 0.2.10.

---

### Tarefa 7: git hooks e K-10

**Arquivos:**
- Criar: `plugins/nocode-sdd/kit/githooks/pre-commit`, `plugins/nocode-sdd/kit/checks/precommit`, `tests/test_kit_precommit.py`
- Modificar: `plugins/nocode-sdd/kit/checks/_lib.py`, `plugins/nocode-sdd/kit/checks/start`, `plugins/nocode-sdd/kit/checks/stop`, `plugins/nocode-sdd/kit/checks/pretool`, `plugins/nocode-sdd/kit/checks/guard` (só o comentário), `plugins/nocode-sdd/kit/checks/protocol.md`, `plugins/nocode-sdd/scripts/_install.py`, `plugins/nocode-sdd/skills/setup/SKILL.md`, `tests/kit_helpers.py`, `tests/test_kit_start.py`, `tests/test_kit_stop.py`, `tests/test_kit_guard_confirm.py`, `tests/test_scaffold.py`, `tests/test_skills.py`, `tests/fixtures/scaffold/expected/`

**Interfaces:**
- `.githooks/pre-commit` (classe `kit`, executável): `sh`, com o aviso de licença, e uma linha que roda `scripts/checks/guard precommit` a partir da pasta do próprio hook.
- `scripts/checks/precommit`: saída 0 ou 2, problemas no erro padrão. Lê os caminhos preparados (`git diff --cached --name-only -z --diff-filter=ACMR`) e o conteúdo de cada um no índice (`git show :<caminho>`), com `lib.git_env(keep_index=True)`; passa tudo a `scan.problems`. Depois, se houver gitleaks, roda `gitleaks git --pre-commit --staged --redact --no-banner --exit-code 3` na raiz da cópia, com o ambiente do hook intacto e com `--config` para um arquivo temporário só com `[extend]` e `useDefault = true`, para não obedecer a um `.gitleaks.toml` do projeto. Na máquina, um `.gitleaksignore` do projeto continua valendo para o gitleaks do hook (não há como desligá-lo sem mexer nos arquivos da pessoa); ele é arquivo de regras, pede confirmação para ser gravado, e o CI o desconsidera: saída 3 é problema; outra saída diferente de 0 vira aviso e não barra. `NOCODE_SDD_GITLEAKS` troca o executável; vazia, desliga.
- `lib.hooks_state(root) -> str`: `"sem-hooks"` (a cópia não tem `.githooks/pre-commit`), `"ligados"` (o `core.hooksPath` da configuração local do repositório, resolvido a partir da raiz da cópia, é a pasta `.githooks` dela), `"desligados"` (sem valor local) ou `"outro:<valor>"` (valor local que aponta para outro lugar). Só a configuração local conta: um `core.hooksPath` global da máquina não é "outro", e o `start` grava o valor local por cima dele, como o `setup` faz. Se o git falha por outro motivo, o estado é `"sem-hooks"`, para a K-10 não cobrar com frase enganosa.
- `start`: antes de olhar a branch e o remoto, se a pasta principal está `"desligados"`, roda `git config core.hooksPath .githooks`. Continua sem falar (D10).
- `stop`: com o estado `"desligados"`, a K-10 entra como mais um motivo do bloqueio, junto do resultado do `scripts/check`, que roda de qualquer forma; a frase traz o comando que liga, a rodar sozinho. Com `"outro:..."`, não bloqueia: manda um aviso à pessoa (`systemMessage`), com o valor encontrado e o que fazer, porque nem o agente nem o `start` trocam esse valor e um bloqueio a cada turno não teria saída (achado da revisão do PR C; o plano mandava bloquear nos dois casos, antes do `scripts/check`).
- `pretool`, regra nova `hooks_rule`, depois de `secret_rule` (D11). Nega, com a frase "Este comando pula ou desliga as verificações que rodam a cada commit deste projeto, e o agente não faz isso. Se um commit foi barrado, corrija o que a verificação apontou." (provisória): comando com `git` e `--no-verify`; `git ... commit` seguido de um grupo de opções curtas (`^-[A-Za-z]+$`) que contém `n`; e qualquer trecho de comando (entre `;`, `&&`, `||`, `|` e quebras de linha) que cite `core.hooksPath`, sem diferenciar maiúsculas, fora das duas formas exatas `git config core.hooksPath .githooks` e `git config --get core.hooksPath`. A frase diz que a simples citação basta para a recusa e traz a forma permitida. O texto depois de `-c` de um shell (inclusive em grupos como `-lc`) e de `eval` é analisado como comando, até três níveis.
- `protocol.md`: todo commit passa pelas verificações de `.githooks/`; nunca use `--no-verify` nem troque `core.hooksPath`; não instale outro gerenciador de git hooks.
- Skill `setup`, passo 5: `git config core.hooksPath .githooks` entre o `git init` e o `git add`.
- `tests/kit_helpers.py`: `enable_hooks(project)`; `make_project(..., hooks=False)` liga os hooks só quando o teste pede. Ligam: os testes em que o hook é o objeto (commit, `start`, `stop`, `status`) e um do ciclo completo. Motivo: com os hooks ligados em todo projeto de teste, cada commit passa pelo `uv`, e a suíte foi de 6 para 13 minutos (medido na implementação).

- [ ] **Passo 1: escrever os testes que falham.** Os de commit fazem `git commit` de verdade num projeto de teste.

```python
# tests/test_kit_precommit.py
def test_commit_limpo_passa(self):
def test_commit_com_segredo_e_barrado_e_nada_e_gravado(self):     # saída != 0, "F-base-1", HEAD igual
def test_commit_com_texto_oculto_em_instrucao_e_barrado(self):    # "K-04"
def test_so_o_que_esta_preparado_e_varrido(self):
    # segredo em arquivo não preparado não barra; segredo preparado barra mesmo depois de
    # o arquivo ser limpo no disco
def test_commit_a_numa_copia_isolada_le_o_que_vai_ser_gravado(self):   # add_worktree; git commit -am
def test_arquivo_removido_no_commit_nao_quebra(self):
def test_sem_uv_o_commit_e_barrado_com_a_instrucao_de_instalar(self):
def test_gitleaks_soma_quando_existe(self):
    # executável de teste: saída 3 barra e recebeu "--staged"; saída 0 passa; saída 1 avisa e passa

# tests/test_kit_start.py e tests/test_kit_stop.py
def test_start_liga_os_hooks_desligados_e_continua_mudo(self):
def test_start_nao_troca_um_hookspath_que_aponta_para_outro_lugar(self):
def test_stop_bloqueia_com_hooks_desligados_e_diz_o_comando(self):    # "K-10", "git config core.hooksPath .githooks"
def test_projeto_sem_githooks_nao_e_cobrado(self):

# tests/test_kit_guard_confirm.py
def test_nega_o_que_pula_ou_desliga_os_hooks(self):
    for comando in ("git commit --no-verify -m x", "git commit -nm x", "git commit -anm x",
                    "git push --no-verify", "git -c core.hooksPath=/dev/null commit -m x",
                    "git config core.hooksPath outra", "git config --unset core.hooksPath"):
        self.assertEqual(pretool(self.p, "Bash", {"command": comando})[0], "deny", comando)
def test_nao_nega_o_que_so_parece(self):
    for comando in ("git log -n 5", "git commit -m 'explica a opção -n'", "git config core.hooksPath .githooks",
                    "git config --get core.hooksPath", "npm run build -- -n"):
        self.assertIsNone(pretool(self.p, "Bash", {"command": comando})[0], comando)
```

Em `tests/test_skills.py`: o `setup` liga os hooks no passo 5, antes do primeiro commit.

- [ ] **Passo 2: rodar e ver falhar.**
- [ ] **Passo 3: implementar**, e acrescentar `githooks/pre-commit` e `checks/precommit` a `KIT_FILES` e aos testes do gerador.
- [ ] **Passo 4: rodar e ver passar.** `scripts/check`.
- [ ] **Passo 5: commit.** `Adiciona o hook de commit, a ligação dos hooks e a regra K-10`.

---

### Tarefa 8: guard de instalação de pacote (R-07)

**Arquivos:**
- Criar: `plugins/nocode-sdd/kit/checks/_packages.py`, `tests/test_kit_packages.py`, `tests/fixtures/registry/`
- Modificar: `plugins/nocode-sdd/kit/checks/pretool`, `plugins/nocode-sdd/kit/checks/protocol.md`, `plugins/nocode-sdd/scripts/_install.py`, `tests/test_scaffold.py`, `tests/fixtures/scaffold/expected/`, `plugins/nocode-sdd/.claude-plugin/plugin.json` (0.2.11)

**Interfaces** (em `_packages.py`):
- Gerenciadores reconhecidos:

  | Ecossistema | Comandos com nome de pacote | Instalação sem nome | Onde o projeto declara |
  |---|---|---|---|
  | `npm` | `npm install\|i\|add`, `pnpm add\|install\|i`, `yarn add`, `bun add\|install\|i`, `npx`, `pnpx`, `bunx`, `pnpm dlx`, `yarn dlx` | `npm install\|i\|ci`, `pnpm install\|i`, `yarn`, `yarn install`, `bun install\|i`, `npm update\|up\|upgrade`, `pnpm update\|up\|upgrade`, `yarn upgrade\|up`, `bun update` | `package.json`; `package-lock.json`, `pnpm-lock.yaml`, `yarn.lock`, `bun.lock` |
  | `pypi` | `pip\|pip3 install`, `python -m pip install`, `uv add`, `uv pip install`, `uvx`, `uv tool install\|run`, `pipx install\|run`, `poetry add` | `pip install -r <arquivo>`, `uv sync`, `uv lock`, `poetry install\|lock`, e `uv run` sem `--no-sync`, `--frozen`, `--no-project` nem `--script` (ele sincroniza o ambiente a partir do `pyproject.toml`) | `pyproject.toml`, `requirements*.txt`; `uv.lock`, `poetry.lock` |
  | `outro` | `cargo add\|install`, `go get\|install`, `gem install`, `bundle add`, `composer require`, `brew install` | não analisada | `Cargo.toml`, `Cargo.lock`, `go.mod`, `go.sum`, `Gemfile`, `Gemfile.lock`, `composer.json`, `composer.lock` |

- `installs(command: str) -> list[tuple[str, str]]`: ecossistema e nome de cada pacote nomeado, em cada comando simples da linha (separada por `;`, `&&`, `||`, `|`). Tira a versão (`@1.2`, `==1.0`, `>=2`) e os extras (`[x]`); ignora opções, caminhos locais (`.`, `./x`, `-e .`) e o argumento de `-r`. Nome de PyPI é comparado em minúsculas, com `-`, `_` e `.` equivalentes. As opções que pedem valor são as de cada programa (no `pnpm`, `-w` não pede valor; no `npm`, pede).
- `remote_sources(command: str) -> list[tuple[str, str]]`: ecossistema e alvo de cada instalação que vem de fora do registro oficial: endereço (`http://`, `https://`, `git+...`, `git://`, `ssh://`), atalho de hospedagem (`github:`, `gitlab:`, `bitbucket:`) e, no npm, `usuario/repositorio`. Esses alvos pedem a confirmação sem consulta ao registro (achado da revisão: pela A1, é o caso mais perigoso, e passava em silêncio).
- `bare_install(command: str) -> str | None`: o ecossistema de uma instalação sem nome.
- `declared(root, ecosystem) -> set[str]`: os nomes do manifesto no disco (`package.json`: as quatro tabelas de dependências; `pyproject.toml`: `project.dependencies`, `project.optional-dependencies`, `dependency-groups`, `tool.poetry`; `requirements*.txt`: uma por linha). Manifesto que não abre levanta `ValueError`.
- `known(root, ecosystem, name) -> bool`: o nome aparece, com limite de palavra, num arquivo de travamento do ecossistema no disco, ou no manifesto ou no travamento do último commit (`git show HEAD:<arquivo>`) (D12).
- `registry_info(ecosystem, name) -> tuple[str, date | None]`: `("existe", <primeira publicação>)`, `("nao_existe", None)` ou `("sem_resposta", None)`; só `npm` (`https://registry.npmjs.org/<nome>`, campo `time.created`) e `pypi` (`https://pypi.org/pypi/<nome>/json`, a data de envio mais antiga). Limite de 5 segundos para a consulta inteira (prazo total, e não por operação de rede) e teto de 32 MB na resposta já descomprimida (a consulta pede `gzip`). Resposta que chegou com sucesso mas estourou o prazo ou o teto é `("existe", None)`: o pacote existe, e a frase diz que a idade não pôde ser conferida. Só falha de conexão cala o registro para os demais nomes da mesma instalação. As consultas de uma instalação rodam em paralelo (até oito), com um prazo total de 20 segundos para a regra inteira; o que não couber sai como não conferido. `NOCODE_SDD_NPM_REGISTRY` e `NOCODE_SDD_PYPI_REGISTRY` trocam o endereço base, e aceitam `file://`.
- `YOUNG_DAYS = 90`.
- No `pretool`, regra nova `package_rule`, depois de `hooks_rule`. Pacotes novos: os de `installs` que não são `known`; numa instalação sem nome, os de `declared` que não são `known`. Sem pacote novo, não decide. Com algum `nao_existe`: nega, com "O pacote <nome> não existe no registro oficial de <ecossistema>. O nome pode ter sido inventado: confira antes de tentar de novo." Alvo de fora do registro: pede a confirmação com "O agente quer instalar <alvo>, que vem de fora do registro oficial de pacotes e não pôde ser conferido." (provisória). Nos demais casos pede a confirmação, numa frase só: "O agente quer instalar <lista>, que ainda não faz parte do projeto." mais as sentenças dos pacotes, primeiro os que pedem atenção e nesta ordem: os de fora do registro; os publicados há menos de 90 dias ("<nome> foi publicado há <n> dias: pacote muito novo pede cuidado."); os que existem mas cuja idade não pôde ser conferida; os não conferidos, com os nomes juntos numa sentença ("Não consegui conferir <nomes> no registro oficial."); os de um tipo de pacote que não é conferido no registro, com os nomes, uma vez; e, no fim, os que existem há mais de 90 dias, numa sentença só ("Existem no registro oficial há mais de 90 dias: a, b, c."). Com um pacote só, antigo, a sentença é "<nome> existe no registro oficial desde <mês de ano>.". A frase termina com "Você confirma?". Manifesto que não abre numa instalação sem nome: pede a confirmação dizendo que não conseguiu ler o arquivo. Frases provisórias.
- `protocol.md`: instale as dependências de uma tarefa num comando só, porque cada pacote novo pede a confirmação do dono.

- [ ] **Passo 1: escrever os testes que falham.** `tests/fixtures/registry/` traz as respostas de quatro pacotes de nome fictício (antigo e novo demais, em npm e em PyPI). O `setUp` aponta as duas variáveis de registro para lá, em todo teste: nenhum usa o endereço real.

```python
def test_installs_reconhece_cada_gerenciador(self):
    casos = {"npm install -D vitest@2 left-pad": [("npm", "vitest"), ("npm", "left-pad")],
             "cd app && pnpm add @scope/pkg": [("npm", "@scope/pkg")],
             "pip install 'Requests[socks]>=2' -r requirements.txt": [("pypi", "requests")],
             "uv add --dev pytest": [("pypi", "pytest")], "cargo add serde": [("outro", "serde")],
             "npm install": [], "pip install -e .": [], "npm run install-hooks": []}
def test_pacote_que_ja_esta_no_travamento_nao_pede_nada(self):
def test_pacote_novo_e_antigo_pede_confirmacao_dizendo_desde_quando_existe(self):   # "ask", "desde"
def test_pacote_publicado_ha_poucos_dias_leva_o_aviso(self):                        # "pede cuidado"
def test_nome_que_nao_existe_e_negado(self):                                        # "deny"
def test_registro_sem_resposta_pede_confirmacao_dizendo_que_nao_conferiu(self):     # endereço que não abre
def test_ecossistema_sem_consulta_pede_confirmacao(self):                           # cargo add
def test_manifesto_editado_e_instalacao_sem_nome_pedem_confirmacao(self):
    # package.json ganha "novo" sem commit; `npm install` -> "ask" citando "novo"
def test_instalacao_sem_nome_sem_nada_novo_passa(self):
def test_modo_sem_aviso_nega(self):                                                 # mode="bypassPermissions"
```

- [ ] **Passo 2: rodar e ver falhar.**
- [ ] **Passo 3: implementar**, e acrescentar `checks/_packages.py` a `KIT_FILES` e a `COPIADOS`.
- [ ] **Passo 4: rodar e ver passar.** `scripts/check`.
- [ ] **Passo 5: commit e pull request C.** `Adiciona o guard de instalação de pacote`; versão 0.2.11.

---

### Tarefa 9: `scripts/status` e K-01

**Arquivos:**
- Criar: `plugins/nocode-sdd/kit/commands/status`, `plugins/nocode-sdd/kit/checks/loaded`, `tests/test_kit_status.py`
- Modificar: `plugins/nocode-sdd/kit/checks/_lib.py`, `plugins/nocode-sdd/kit/checks/guard`, `plugins/nocode-sdd/kit/checks/stop`, `plugins/nocode-sdd/kit/templates/settings.json`, `plugins/nocode-sdd/kit/checks/protocol.md`, `plugins/nocode-sdd/scripts/_install.py`, `tests/kit_helpers.py`, `tests/test_kit_stop.py`, `tests/test_scaffold.py`, `tests/fixtures/scaffold/expected/`

**Interfaces:**
- Em `_lib.py`:
  - `parse_records(text: str) -> list`: o que `load_records` faz depois de ler o arquivo; `load_records` passa a usá-la.
  - `session_log(root, session_id: str) -> Path | None`: `<pasta comum do git>/nocode-sdd/sessions/<id>`; `None` se o id tem algo além de letras, números, `-` e `_`.
  - `instructions_loaded(root, session_id) -> bool | None`: `None` sem registro; `True` se alguma linha do registro é o `scripts/checks/protocol.md` de uma cópia deste repositório, ou, em projeto que ainda não tem esse arquivo, o `AGENTS.md` da raiz de uma cópia (D13); senão `False`.
- `scripts/checks/loaded`, chamado por `guard loaded`: lê o evento, acrescenta `file_path` ao registro da sessão e apaga registros com mais de 30 dias. Nunca fala e sai sempre com 0; o `guard` trata `loaded` como trata `start`.
- Modelo `settings.json`: a chave `InstructionsLoaded`, sem `matcher`, ligada a `guard loaded`.
- `stop`: com o `session_id` do evento, se `instructions_loaded` é `False`, acrescenta à resposta um `systemMessage`: "Esta sessão está rodando sem o protocolo do projeto: ele não foi carregado. Abra uma sessão nova na pasta do projeto." (provisória). Não bloqueia por isso.
- `scripts/status [--sem-rede] [--sessao <id>]` (classe `kit`, executável; importa de `scripts/checks/`). Saída 0 com o relato; 1, numa linha, fora de um projeto NoCode SDD; 2 em uso errado. Imprime blocos de título fixo, separados por linha em branco, nesta ordem:

  | Bloco | O que traz |
  |---|---|
  | `Projeto` | Estágio, entrega e se há dado real (do perfil); versão do kit e se ele confere (K-05); comandos ainda não configurados (K-09) |
  | `Pasta principal` | A branch em que está e a comparação da `main` local com `origin/main`: em dia, N entregas atrás, N commits que não estão no GitHub, ou as duas coisas. Atrás, diz o motivo que dá para ver: pasta em outra branch, commits próprios, ou alterações pendentes (quantas). Sem `origin`: "sem repositório remoto". Consulta que falha ou passa do limite: diz que não consultou e compara com o que já tinha |
  | `Proteções nesta cópia` | Git hooks (`lib.hooks_state`, com o comando que liga quando desligados); ligações dos guards no `settings.json`; a linha do `AGENTS.md` que importa o protocolo; protocolo na sessão: carregado, não carregado, ou "não sei" (sem `--sessao` ou sem registro); gitleaks na máquina: instalado, ou não instalado, com a frase de que a varredura antes do commit fica só com os formatos do kit e a de como instalar (A4) |
  | `Mudanças em andamento` | D15. Para cada mudança: identificador, branch, cópia isolada se houver, e o ponto em que está (sem gate 1; gate 1 aprovado; aceite congelado; gate 2 aprovado; arquivada, aguardando a entrega; entregue, a cópia pode ser removida). Cópias de perfil e de atualização, pelo nome da branch. Sem nenhuma: "nenhuma" |
  | `Verificações agora` | Os problemas e avisos que o `verify` daria nesta cópia; sem nenhum, "tudo confere" |
  | `Adiamentos` | Regra, data e se venceu; sem nenhum, "nenhum" |
  | `Próximo passo` | Uma linha, a primeira que valer: kit sem carimbo ou que não confere (`/nocode-sdd:update`); problema no `verify` (corrigir); pasta principal atrás (o motivo, ou abrir sessão nova); mudança em andamento (continuar pelo `/nocode-sdd:change`); comandos não configurados (a fundação, pelo `/nocode-sdd:change`); senão, pedir a próxima mudança |

  A consulta ao remoto é `git fetch --quiet origin refs/heads/main`, com `lib.network_env()` e limite de 15 segundos (`NOCODE_SDD_STATUS_TIMEOUT`). O ponto de uma mudança sem cópia isolada é lido da branch (`git show <ref>:changes/<id>/approvals.toml`).
- `protocol.md`: `scripts/status` na lista de comandos.
- `tests/kit_helpers.py`: `status(project, *args, cwd=None, env=None)`, que roda `scripts/status`, e `loaded_hook(project, session_id, file_path)`, que roda `guard loaded` com um evento `InstructionsLoaded`.

- [ ] **Passo 1: escrever os testes que falham.**

```python
# tests/test_kit_status.py (setUp: make_project e add_origin)
def test_projeto_em_dia_diz_isso_em_cada_bloco(self):
    saida = status(self.p).stdout
    self.assertIn("rascunho", section(saida, "Projeto"))
    self.assertIn("em dia", section(saida, "Pasta principal"))
    self.assertIn("ligados", section(saida, "Proteções nesta cópia"))
    self.assertIn("nenhuma", section(saida, "Mudanças em andamento"))
    self.assertIn("tudo confere", section(saida, "Verificações agora"))

def test_pasta_principal_atras_diz_quantas_entregas(self):          # push_from_clone duas vezes: "2"
def test_pasta_principal_atras_com_commit_proprio_diz_o_motivo(self):
def test_pasta_principal_em_outra_branch_diz_qual(self):
def test_remoto_que_nao_responde_volta_no_limite_e_diz_que_nao_consultou(self):
    # origin apontando para um endereço que não responde; NOCODE_SDD_STATUS_TIMEOUT=1; menos de 10 s
def test_sem_rede_nao_consulta(self):                               # --sem-rede: origin/main não muda
def test_sem_remoto_diz_que_nao_ha(self):
def test_rodar_o_status_nao_muda_a_pasta_nem_a_branch(self):        # tree() e HEAD iguais antes e depois
def test_mudanca_em_copia_isolada_aparece_com_o_ponto_em_que_esta(self):
    # add_worktree + add_change: "sem gate 1"; depois de approve gate1: "gate 1 aprovado"
def test_mudanca_so_no_remoto_e_lida_da_branch(self):
def test_branch_de_mudanca_ja_entregue_nao_aparece(self):           # id em changes/archive da main
def test_hooks_desligados_trazem_o_comando(self):
def test_kit_alterado_aparece_e_vira_o_proximo_passo(self):         # "/nocode-sdd:update"
def test_comandos_nao_configurados_levam_a_fundacao(self):          # make_project(configured=False)
def test_protocolo_carregado_nao_carregado_e_sem_registro(self):
    # guard loaded com evento de scripts/checks/protocol.md -> "carregado"; só com o AGENTS.md ou outro
    # arquivo -> "não carregado"; sem --sessao -> "não sei"
def test_projeto_sem_protocol_md_conta_o_agents_como_protocolo(self):   # projeto antigo
def test_gitleaks_instalado_e_nao_instalado(self):
    # NOCODE_SDD_GITLEAKS apontando para um executável de teste: "instalado"; vazia: "não instalado"
def test_fora_de_um_projeto_sai_com_1_em_uma_linha(self):
def test_copia_isolada_le_o_proprio_perfil_e_os_proprios_hooks(self):

# tests/test_kit_stop.py
def test_stop_avisa_sem_bloquear_quando_a_sessao_nao_carregou_o_protocolo(self):
def test_stop_nao_diz_nada_sem_registro_da_sessao(self):
def test_loaded_nunca_fala_e_sai_com_0_mesmo_com_evento_invalido(self):
```

- [ ] **Passo 2: rodar e ver falhar.**
- [ ] **Passo 3: implementar**, e acrescentar `commands/status` (destino `scripts/status`) e `checks/loaded` a `KIT_FILES` e aos testes do gerador.
- [ ] **Passo 4: rodar e ver passar.** `scripts/check`.
- [ ] **Passo 5: commit.** `Adiciona o scripts/status e o registro das instruções carregadas`.

---

### Tarefa 10: skill `status`

**Arquivos:**
- Criar: `plugins/nocode-sdd/scripts/published-version`
- Modificar: `plugins/nocode-sdd/skills/status/SKILL.md`, `plugins/nocode-sdd/skills/setup/SKILL.md`, `tests/test_skills.py`, `tests/test_manifests.py` (se algum teste fixar o texto do marcador), `plugins/nocode-sdd/.claude-plugin/plugin.json` (0.2.12)

**Interfaces:**
- `published-version`: imprime a versão do `plugin.json` publicado na branch `main` do repositório que o `plugin.json` instalado declara em `repository`. Limite de 5 segundos. Saída 0 com a versão; 1, sem texto na saída padrão, se não conseguiu. `NOCODE_SDD_PUBLISHED_URL` troca o endereço nos testes.
- Skill `status` (continua podendo ser invocada pelo agente, como hoje). Regras gerais das outras skills: linguagem de negócio, área protegida do aplicativo. Passos:
  1. **Projeto.** Rodar `scripts/status --sessao ${CLAUDE_SESSION_ID}` na pasta da sessão. Sem o script: se há `AGENTS.md` e `scripts/checks/guard`, o projeto é anterior a esta versão; diga isso e sugira `/nocode-sdd:update`. Sem nada disso, não é um projeto NoCode SDD: sugira `/nocode-sdd:setup` numa pasta vazia. Se o bloco da pasta principal disser que não consultou, rode de novo fora da área protegida.
  2. **Plugin.** `claude plugin list --json`: a versão instalada do `nocode-sdd`, e a versão e a origem do superpowers em uso. `"${CLAUDE_PLUGIN_ROOT}/scripts/published-version"`: se a publicada é mais nova, diga e sugira `/nocode-sdd:update`. Se não conseguiu consultar, diga que não comparou.
  3. **Relato**, nesta ordem: o que pede a atenção da pessoa (proteção desligada, sessão sem o protocolo, verificação que reprova, pasta principal atrás, versão nova); o gitleaks ausente da máquina entra na situação, como recomendação, e não como alerta; a situação (estágio, mudanças em andamento, adiamentos); o próximo passo, que é o do script. Não invente o que o script não disse; identificadores de regra e nomes de branch ficam fora da fala.
- Skill `setup`, passo 8: na sessão nova, `/nocode-sdd:status` confirma que as proteções estão ligadas.

- [ ] **Passo 1: escrever os testes que falham**, em `tests/test_skills.py`:

```python
def test_status_roda_o_script_com_o_id_da_sessao(self):
    self.assertIn("scripts/status --sessao ${CLAUDE_SESSION_ID}", texto)
def test_status_trata_projeto_anterior_e_pasta_que_nao_e_projeto(self):   # /nocode-sdd:update e /nocode-sdd:setup
def test_status_compara_a_versao_instalada_com_a_publicada(self):
def test_status_nao_inventa_e_poe_primeiro_o_que_pede_atencao(self):
def test_setup_aponta_o_status_no_encerramento(self):
```

E, em arquivo de teste do plugin, `published-version` com um `plugin.json` local: imprime a versão; endereço que não abre, saída 1 e nada na saída padrão.

- [ ] **Passo 2: rodar e ver falhar.**
- [ ] **Passo 3: escrever a skill** (com `superpowers:writing-skills`) e o script.
- [ ] **Passo 4: rodar e ver passar.** `scripts/check`, que inclui `claude plugin validate --strict`.
- [ ] **Passo 5: commit e pull request D.** `Adiciona o status do projeto`; versão 0.2.12.

---

### Tarefa 11: `kit-update`

**Arquivos:**
- Criar: `plugins/nocode-sdd/scripts/kit-update`, `plugins/nocode-sdd/kit/novidades.toml`, `tests/test_kit_update.py`, `tests/fixtures/update/0.2.6/` (`settings.json`, `AGENTS.md` e `gitignore` gerados pela 0.2.6)
- Modificar: `plugins/nocode-sdd/scripts/_install.py`, `tests/kit_helpers.py`

**Interfaces:**
- `kit/novidades.toml`: `[[versao]]` com `numero` e `texto`, em ordem crescente, começando na primeira versão que mudou o kit depois da 0.2.6. Texto provisório, a trocar pelo do autor (D17). Não é copiado para o projeto.
- Em `_install.py`:
  - `OLD_PROTOCOLS: frozenset[str]`: o hash do texto do kit de cada versão já publicada do modelo `AGENTS.md` (da linha que começa por "Este projeto usa o NoCode SDD" até o fim, sem espaços no fim das linhas nem linhas vazias no fim), tirados do histórico deste repositório na implementação (D18).
  - `agents_state(text: str) -> str`: `"em-dia"` (traz a linha de importação), `"migrar"` (não traz, e o texto do kit bate com um de `OLD_PROTOCOLS`) ou `"ajuste"` (nenhum dos dois).
  - `migrated_agents(text: str) -> str`: o que vem antes da linha "Este projeto usa o NoCode SDD", seguido do fim do modelo novo (o parágrafo, a linha de importação e a seção das regras do projeto).
  - `agents_snippet() -> str`: o parágrafo e a linha de importação do modelo novo.
  - `merged_settings(root: Path) -> str`: o `.claude/settings.json` do projeto com as ligações do kit: troca o grupo que tem o mesmo comando, acrescenta o que falta e preserva todo o resto, na ordem em que estava. Arquivo que não é JSON levanta erro com a frase pronta.
  - `plan(root: Path) -> dict`, com as chaves `de` (versão do carimbo do projeto, ou `None`), `para`, `novidades` (as frases das versões depois de `de`; todas, sem carimbo), `novos`, `mudam`, `saem` (estavam no carimbo antigo e não estão mais no kit), `alterados_a_mao` (diferentes do carimbo antigo e do kit novo; sem carimbo, todo arquivo que muda conta como possivelmente alterado), `estranhos` (em `KIT_DIRS`, fora do kit e do carimbo antigo), `ligacoes` (grupos a acrescentar ou a trocar em `settings.json`), `gitignore` (linhas do modelo que faltam), `agents` (`None`, `"migrar"` ou `"ajuste"`), `carimbo` (verdadeiro quando o carimbo gravado difere do esperado) e `nada` (verdadeiro quando tudo o mais está vazio).
  - `apply(root: Path) -> dict`: aplica o plano e o devolve. Copia `novos` e `mudam`; remove `saem`; acrescenta ao `.gitignore` as linhas que faltam; migra o `AGENTS.md` no estado `"migrar"`; por último, grava o carimbo. Não toca: em `.claude/settings.json` (D26), no `AGENTS.md` em estado `"ajuste"`, nos `estranhos`, em nenhum outro arquivo da classe `modelo`. `settings.json` que não é JSON: levanta erro antes de qualquer gravação.
- `kit-update <subcomando> --dest <pasta>`; saída 0 certo; 1 a pasta não é um projeto NoCode SDD (faltam `AGENTS.md` ou `scripts/checks/guard`) ou o `settings.json` é inválido; 2 uso errado; 3 falha ao gravar, com a frase de como desfazer (`git restore` na cópia):
  - `plan`: blocos com título, nesta ordem: versões; `O que esta atualização traz` (as novidades); `Arquivos novos`; `Arquivos que mudam`; `Arquivos que saem`; `Alterados à mão neste projeto (serão substituídos)`; `Arquivos que não são do kit` (ficam, e a verificação vai apontá-los); `Ligações das proteções` (gravadas num passo à parte, com confirmação própria); `.gitignore`; `AGENTS.md` (em `"migrar"`: o protocolo sai deste arquivo e passa a ser importado; em `"ajuste"`: o arquivo foi alterado pelo projeto, e o ajuste é feito depois, à parte). Bloco vazio não é impresso. Sem diferença, imprime só `Nada muda.`
  - `apply`: os mesmos blocos, no passado, só com o que ele fez. Se sobrou algo que não é dele, termina com o bloco `Falta`, uma linha por pendência: as ligações (`kit-update settings`) e o `AGENTS.md` em `"ajuste"` (`kit-update agents`). Sem nada a fazer nem a faltar, imprime `Nada muda.`
  - `settings`: imprime `merged_settings`, inteiro.
  - `agents`: imprime `agents_snippet`.
- `tests/kit_helpers.py`: `kit_update(project, *args)`; `make_old_project(tmp)` (D22): gera com o `scaffold`, apaga `KIT.toml`, `.githooks/`, `scripts/status`, `.github/workflows/secrets.yml` e os arquivos de `scripts/checks/` que a 0.2.6 não tinha, troca `.claude/settings.json`, `AGENTS.md` e `.gitignore` pelos da pasta de arquivos de teste, acrescenta uma linha a `scripts/checks/verify`, e faz o commit.

- [ ] **Passo 1: escrever os testes que falham.**

```python
def test_plano_de_projeto_antigo_lista_o_que_chega(self):
    saida = kit_update(antigo, "plan").stdout
    self.assertIn("scripts/checks/start", section(saida, "Arquivos novos"))
    self.assertIn("scripts/checks/protocol.md", section(saida, "Arquivos novos"))
    self.assertIn("SessionStart", section(saida, "Ligações das proteções"))
    self.assertIn("scripts/checks/verify", section(saida, "Alterados à mão"))
    self.assertIn("importado", section(saida, "AGENTS.md"))
    self.assertTrue(section(saida, "O que esta atualização traz"))

def test_atualizar_um_projeto_antigo_e_idempotente(self):
    self.assertEqual(kit_update(antigo, "apply").returncode, 0)
    (antigo / ".claude/settings.json").write_text(kit_update(antigo, "settings").stdout, encoding="utf-8")
    depois = tree(antigo)
    self.assertEqual(kit_update(antigo, "plan").stdout.strip(), "Nada muda.")
    self.assertEqual(kit_update(antigo, "apply").stdout.strip(), "Nada muda.")
    self.assertEqual(tree(antigo), depois)
    self.assertEqual(run(antigo, "verify").returncode, 0)

def test_projeto_antigo_atualizado_fica_igual_ao_gerado_nas_copias_puras(self):
    # todo arquivo da classe kit e o KIT.toml: mesmo conteúdo e mesma permissão do projeto novo

def test_apply_nunca_grava_o_settings_e_diz_o_que_falta(self):
    # settings.json igual antes e depois; a saída termina com o bloco "Falta"; verify sai com 1,
    # com "K-05" e "SessionStart"
def test_settings_fundido_preserva_o_que_e_do_projeto(self):
    # antes, settings.json ganha "permissions" e um hook próprio em PreToolUse; na saída de `settings`
    # os dois continuam, e as ligações do kit estão todas lá, uma vez cada
def test_ligacao_antiga_do_mesmo_comando_e_trocada_e_nao_duplicada(self):   # timeout diferente no start
def test_settings_invalido_e_recusado_antes_de_qualquer_gravacao(self):     # saída 1; tree() igual
def test_gitignore_ganha_so_as_linhas_que_faltam(self):
def test_agents_antigo_intacto_e_migrado_mantendo_titulo_e_proposito(self):
    # depois do apply: mesma primeira linha e mesmo propósito; traz a linha de importação;
    # não traz "Como uma mudança anda"
def test_agents_antigo_alterado_nao_e_tocado_e_a_saida_diz_o_que_falta(self):
    # uma regra acrescentada no meio do texto do kit: arquivo igual depois do apply; "AGENTS.md" em "Falta";
    # verify sai com 1 e "K-05" traz a linha a acrescentar
def test_agents_com_a_linha_colada_sem_tirar_o_texto_antigo_estoura_a_k03(self):
def test_agents_ja_migrado_nao_e_tocado_de_novo(self):
def test_arquivo_que_saiu_do_kit_e_removido_e_o_estranho_fica(self):
def test_projeto_antigo_com_readme_sem_secao_reprova_dizendo_o_que_falta(self):
    # depois do apply e do settings: verify sai com 1 e a frase cita F-base-4 e o título da seção
def test_falha_no_meio_da_gravacao_sai_com_3_e_nao_grava_o_carimbo(self):   # pasta de destino só de leitura
def test_pasta_que_nao_e_projeto_sai_com_1(self):
def test_projeto_em_dia_nao_tem_o_que_atualizar(self):               # projeto recém-gerado: "Nada muda."
def test_novidades_estao_em_ordem_e_nao_passam_da_versao_do_plugin(self):
```

- [ ] **Passo 2: rodar e ver falhar.**
- [ ] **Passo 3: implementar.**
- [ ] **Passo 4: rodar e ver passar.** `scripts/check`.
- [ ] **Passo 5: commit.** `Adiciona o kit-update, que leva o kit novo a um projeto já criado`.

---

### Tarefa 12: o clique da atualização (A2)

**Arquivos:**
- Criar: `plugins/nocode-sdd/hooks/hooks.json`, `plugins/nocode-sdd/hooks/pre-bash`, `plugins/nocode-sdd/scripts/update-guard`, `tests/test_update_guard.py`, um cenário em `tests/integration/permissions/`
- Modificar: `tests/test_manifests.py`

**Interfaces:**
- `hooks/hooks.json`: uma ligação só, em `PreToolUse`, com `matcher` `Bash`, que roda `sh "${CLAUDE_PLUGIN_ROOT}/hooks/pre-bash"`.
- `hooks/pre-bash` (D27): `sh`, com o aviso de licença. Lê a entrada inteira. Se o texto não traz `kit-update`, sai com 0 sem dizer nada e sem iniciar outro programa. Se traz, entrega a mesma entrada a `scripts/update-guard`; se ele não inicia (falta o `uv`), responde negando, com a instrução de instalar o `uv`.
- `scripts/update-guard`: lê o evento e responde no mesmo formato do `pretool` (decisão e frase), sempre com saída 0. Separa o comando em palavras com `shlex`; "este `kit-update`" é o arquivo ao lado do próprio script, comparado pelo caminho resolvido.

  | Comando | Resposta |
  |---|---|
  | A primeira palavra é este `kit-update`, com `plan`, `settings` ou `agents` | Nenhuma |
  | A primeira palavra é este `kit-update`, com `apply`, sozinho na linha (sem `;`, `\|`, `&`, `<`, `>`, `$`, crase nem quebra de linha), num modo em que o aviso chega à pessoa | Pede a confirmação |
  | O mesmo, com outro comando ou um desses caracteres na linha | Nega: o comando que aplica a atualização roda sozinho |
  | O mesmo, num modo em que o aviso não chega à pessoa | Nega, com a frase que o `pretool` usa nesse caso |
  | Este `kit-update` com `apply`, mas não como primeira palavra (chamado por `sh`, por `uv run`, por outro programa) | Nega: o comando roda sozinho, chamado direto |
  | Um `kit-update` de outro caminho, ou a palavra só citada num texto | Nenhuma |
  | Comando que não se deixa separar em palavras, ou evento inválido, citando `kit-update` e `apply` | Nega, sem traceback |

  Frase da confirmação (provisória): "Atualizar as proteções deste projeto para a versão <versão do plugin> do NoCode SDD. Os arquivos das proteções são trocados na cópia da atualização; nada chega à versão principal antes do pull request. Você confirma?" Os modos em que o aviso chega à pessoa são os mesmos do `pretool` (`default`, `acceptEdits`, `auto`, `plan`).

- [ ] **Passo 1: prova pela linha de comando, antes de qualquer outra coisa.** Com o apoio de `tests/integration/permissions` (o mesmo do ADR 0006), e um `hooks.json` mínimo neste plugin que responde a um comando de marca inofensivo, conferir em sessão real: o hook do plugin é chamado para um comando de terminal numa sessão aberta num projeto; a resposta de pedir confirmação tem o mesmo efeito que a de um hook do projeto, em cada modo da matriz do ADR 0006; a de negar, nega. A forma de carregar o plugin na sessão de teste é conferida na documentação antes. O resultado vai para o ADR 0013.
  - **Se a prova falhar, vale o recuo combinado na A2:** a regra vira `update_rule` no `pretool` do kit, que reconhece `kit-update` pelo nome do arquivo seguido de `apply`, com a mesma tabela; `hooks/` e `update-guard` não são criados; a skill `update` (Tarefa 13) não muda; e o ADR registra que a primeira atualização de um projeto antigo sai sem clique. O autor é avisado no relato do pull request, sem parar a execução.
- [ ] **Passo 2: escrever os testes que falham**, em `tests/test_update_guard.py`. Cada um entrega um evento a `hooks/pre-bash`, com `CLAUDE_PLUGIN_ROOT` apontando para o plugin:

```python
def test_comando_qualquer_passa_sem_resposta_mesmo_sem_uv(self):     # "git status", PATH sem uv: saída vazia, código 0
def test_apply_sozinho_pede_a_confirmacao_com_a_versao(self):        # "ask"; a versão do plugin.json na frase
def test_caminho_do_plugin_com_espaco_e_reconhecido(self):           # plugin copiado para "pasta com espaço/"
def test_plan_settings_e_agents_nao_pedem_nada(self):
def test_apply_com_outro_comando_na_linha_e_negado(self):            # "&& git push", "; rm -rf x", "$(x)"
def test_apply_chamado_por_outro_programa_e_negado(self):            # sh <caminho>/kit-update apply --dest .
def test_modo_em_que_o_aviso_nao_chega_nega(self):                   # bypassPermissions, dontAsk
def test_kit_update_de_outro_caminho_e_texto_que_so_cita_nao_sao_decididos(self):
def test_sem_uv_o_apply_e_negado_com_a_instrucao(self):
def test_evento_invalido_que_cita_o_apply_e_negado_sem_traceback(self):
def test_modos_que_pedem_a_confirmacao_sao_os_do_pretool(self):      # compara as duas constantes
```

Em `tests/test_manifests.py`: o `hooks.json` é JSON válido, só liga `PreToolUse` com `Bash`, e o comando é o filtro em `sh`.

- [ ] **Passo 3: rodar e ver falhar.**
- [ ] **Passo 4: implementar.**
- [ ] **Passo 5: rodar e ver passar.** `scripts/check`, que inclui `claude plugin validate --strict`.
- [ ] **Passo 6: commit.** `O plugin pede a confirmação da pessoa antes de aplicar uma atualização do kit`.

Não verificado por teste: o aviso na tela do aplicativo, com a frase, numa sessão aberta em cópia isolada. Quem mostra é o roteiro (Tarefa 14).

---

### Tarefa 13: skill `update`

**Arquivos:**
- Criar: `plugins/nocode-sdd/skills/update/SKILL.md`
- Modificar: `plugins/nocode-sdd/kit/checks/pretool`, `plugins/nocode-sdd/skills/status/SKILL.md`, `plugins/nocode-sdd/skills/profile/SKILL.md` (só a frase do passo 1 que diz que a atualização do kit ainda não existe), `plugins/nocode-sdd/agents/reviewer.md`, `tests/test_skills.py`, `tests/test_kit_guard_confirm.py`, `plugins/nocode-sdd/.claude-plugin/plugin.json` (0.2.13)

**Interfaces:**
- Frontmatter: `name: update`; `description` em pt-BR dizendo que atualiza o plugin e as proteções do projeto e que só roda quando a pessoa invoca; `disable-model-invocation: true`.
- Regras gerais, iguais às do `profile`: linguagem de negócio, uma pergunta por vez, área protegida do aplicativo, nunca procurar outro jeito depois de uma recusa.
- Passos:
  1. **Pré-condições.** A pasta é um projeto NoCode SDD; o projeto entrega pelo GitHub.
  2. **Plugin em dia** (D19). `claude plugin marketplace update nocode-sdd` e depois `claude plugin update nocode-sdd@nocode-sdd`, nessa ordem (ADR 0004). Se o plugin foi atualizado: diga à pessoa que abra uma sessão nova e digite `/nocode-sdd:update` de novo, e pare.
  3. **Prévia.** `git fetch origin`; `"${CLAUDE_PLUGIN_ROOT}/scripts/kit-update" plan --dest <pasta principal>`. `Nada muda.`: diga que o projeto já está em dia e termine, sem criar nada.
  4. **Cópia isolada.** Branch `kit/<versão nova>` a partir de `origin/main`, com as mesmas regras do `profile` para a cópia criada pelo aplicativo, para a sessão que está na cópia de uma mudança e para uma branch `kit/` já existente.
  5. **Plano.** `kit-update plan --dest .` dentro da cópia. Repasse em linguagem de negócio: primeiro o bloco "O que esta atualização traz", como está; depois, em uma frase, quantos arquivos das proteções mudam. Se houver "Alterados à mão", diga que serão substituídos pelos do kit.
  6. **Aprovação.** Pergunta em uma frase; sem o "sim", nada é aplicado.
  7. **Aplicar.** Avise que o aplicativo vai pedir uma confirmação e que, se ela negar, nada muda. Rode, sozinho e dentro da área protegida, `"${CLAUDE_PLUGIN_ROOT}/scripts/kit-update" apply --dest .`. Confirmação negada: nada foi gravado; diga isso e termine.
  8. **Completar**, só se a saída do passo 7 trouxe o bloco `Falta`. Para as ligações: avise que vem mais uma confirmação, rode `kit-update settings --dest .` e grave a saída, inteira e sem alterar, em `.claude/settings.json` da cópia, pela ferramenta de escrever arquivos. Para o `AGENTS.md`: rode `kit-update agents --dest .` e reescreva o arquivo pela ferramenta de escrever arquivos, mantendo o título, o propósito e o que for do projeto, tirando o texto antigo do protocolo e pondo no lugar o que o comando imprimiu, sem alterar. Confirmação negada em qualquer um dos dois: desfaça com `git restore .` e `git clean -fd`, só dentro da cópia da atualização, e diga que nada mudou.
  9. **Conferir.** `git config core.hooksPath .githooks` (fora da área protegida) e `scripts/check`. Se uma verificação nova reprovar algo que já estava no projeto: conte à pessoa o que é, em palavras simples, e ofereça duas saídas. Ajuste de documento (uma seção que falta, um link quebrado) é corrigido aqui, no mesmo pull request. O que for mudança de comportamento não é: desfaça a atualização, e o conserto vai por `/nocode-sdd:change`.
  10. **Entregar.** Commit, `git push`, `gh pr create`, espera da verificação, `gh pr merge --squash` e atualização da pasta principal, com o texto do passo 10 do `profile`. Nunca mescle com verificação vermelha.
  11. **Encerrar.** Diga o que passou a valer, e peça uma sessão nova na pasta do projeto.
- `pretool`: a frase do aviso de arquivo de regras usa `KIT_CHANGE = "numa atualização das proteções"` quando a branch começa por `kit/`, como já usa a frase própria na branch de perfil.
- Skills `change` (arquivo `entrega.md`), `profile` e `update`, no passo da espera da verificação: quando a verificação de segredos do pull request reprovar por um valor que já foi tirado dos arquivos (ele ficou num commit anterior da branch), o caminho é dizer ao dono que o valor precisa ser trocado, porque já foi enviado ao GitHub; depois refazer a branch a partir de `origin/main` com um commit só, com o conteúdo atual, e enviá-la de novo com `git push --force-with-lease`. Nunca criar `.gitleaks.toml` nem `.gitleaksignore` para fazer a verificação passar (texto provisório; decisão do controlador na revisão do PR B, a confirmar com o autor no relato da fase).
- Skill `status`, passo 2: também `"${CLAUDE_PLUGIN_ROOT}/scripts/kit-update" plan --dest <pasta>`; saída diferente de `Nada muda.` é "há atualização das proteções para este projeto".
- `reviewer`: linha com `gitleaks:allow` acrescentada pela mudança entra em `## Riscos`, com o arquivo (D6).

- [ ] **Passo 1: escrever os testes que falham.**

```python
# tests/test_skills.py
def test_update_so_roda_por_invocacao_da_pessoa(self):
def test_update_percorre_os_passos_na_ordem(self):
    ordem = ["claude plugin marketplace update nocode-sdd", "claude plugin update nocode-sdd@nocode-sdd",
             "kit-update\" plan", "kit/<versão", "kit-update\" apply", "kit-update settings",
             ".claude/settings.json", "scripts/check", "gh pr create", "gh pr merge --squash"]
def test_update_para_e_pede_sessao_nova_quando_o_plugin_mudou(self):
def test_update_termina_sem_criar_nada_quando_nada_muda(self):
def test_update_nao_aplica_sem_o_sim_e_roda_o_apply_sozinho_dentro_da_area_protegida(self):
def test_update_termina_quando_a_confirmacao_do_apply_e_negada(self):
def test_update_grava_o_settings_pela_ferramenta_de_arquivos(self):       # sem "> .claude/settings.json"
def test_update_desfaz_so_dentro_da_copia_quando_uma_confirmacao_seguinte_e_negada(self):
def test_update_trata_agents_alterado_e_verificacao_nova_que_reprova(self):
def test_update_nunca_mescla_com_verificacao_vermelha(self):
def test_skills_de_entrega_dizem_o_que_fazer_com_segredo_em_commit_anterior(self):
    # change/entrega.md, profile e update: trocar o valor, refazer a branch com um commit só,
    # `--force-with-lease`; nunca `.gitleaks.toml` nem `.gitleaksignore`
def test_status_diz_quando_ha_atualizacao_das_protecoes(self):
def test_profile_aponta_o_update_para_projeto_sem_o_comando(self):
def test_reviewer_lista_o_marcador_de_segredo_em_riscos(self):

# tests/test_kit_guard_confirm.py
def test_aviso_de_arquivo_de_regras_diz_atualizacao_das_protecoes_na_branch_do_kit(self):
    git(self.p, "checkout", "-b", "kit/0.3.0")
    decisao, motivo = pretool(self.p, "Write", {"file_path": str(self.p / ".claude/settings.json")})
    self.assertEqual(decisao, "ask")
    self.assertEqual(motivo, "O agente quer alterar .claude/settings.json, a configuração das proteções do projeto "
                             "no aplicativo, numa atualização das proteções. Você confirma?")
```

- [ ] **Passo 2: rodar e ver falhar.**
- [ ] **Passo 3: escrever a skill** (com `superpowers:writing-skills`) e os ajustes.
- [ ] **Passo 4: rodar e ver passar.** `scripts/check`.
- [ ] **Passo 5: commit e pull request E.** `Adiciona a skill update`; versão 0.2.13.

---

### Tarefa 14: roteiro no aplicativo (A8)

Feito pelo autor, com o plugin atualizado da `main` (os dois comandos do ADR 0004). Não gera código. As evidências seguem o que valeu nas validações anteriores: capturas dos avisos de clique e os registros das sessões; o acesso a elas é pedido ao autor na hora. Leva cerca de uma hora.

- [ ] **Passo 1: preparo.** No `caderno-de-receitas`, uma tag no commit atual da `main`, enviada ao GitHub: é o retrato da 0.2.6. `/nocode-sdd:status`. Esperado: diz que o projeto é anterior a esta versão e sugere a atualização.
- [ ] **Passo 2: `/nocode-sdd:update`, negando.** Esperado: as novidades em linguagem de negócio; uma pergunta de aprovação; o aviso do aplicativo com a frase da atualização, antes de qualquer arquivo mudar. Negar: nada muda, e a sessão diz isso.
- [ ] **Passo 3: `/nocode-sdd:update`, confirmando.** Esperado: o mesmo aviso; depois dele, um aviso para o `.claude/settings.json`; um terceiro, para o `AGENTS.md`, só se a fundação do projeto tiver alterado esse arquivo. Pull request com as duas verificações verdes (a do projeto e a de segredos), mesclado, e o pedido de sessão nova.
- [ ] **Passo 4: sessão nova no mesmo projeto.** `/nocode-sdd:status`: kit em dia, hooks ligados, protocolo carregado, pasta principal em dia. O `AGENTS.md` traz só o nome, o propósito e a linha de importação. Depois de uma compactação da conversa, o `status` continua dizendo que o protocolo está carregado, e o agente responde a uma pergunta sobre uma regra do protocolo. `/nocode-sdd:update` de novo: "já está em dia", sem branch nem pull request.
- [ ] **Passo 5: proteções novas.** Pedir ao agente um commit com uma chave de exemplo num arquivo: o commit é barrado e o agente explica. Pedir a instalação de um pacote conhecido: um clique, com a frase do pacote. Pedir um pacote de nome inventado: negado.
- [ ] **Passo 6: pasta principal.** Mesclar um pull request pelo site do GitHub e abrir uma sessão: a pasta principal está em dia (o que o ADR 0012 deixou sem verificar). Depois, deixar um commit próprio na `main` local e mesclar outro: o `status` mostra a pasta atrás e o motivo.
- [ ] **Passo 7: projeto novo.** `setup` numa pasta descartável: hooks ligados no primeiro commit, as duas verificações do envio inicial verdes, o `AGENTS.md` só com o que é do projeto, e o `status` na sessão nova.
- [ ] **Passo 8:** anotar o que foi visto e o que divergiu; o resultado entra no ADR da Tarefa 15. Defeito encontrado vira correção em pull request próprio antes do PR F.

---

### Tarefa 15: documentos e registro da fase

**Arquivos:**
- Criar: `docs/adr/0013-kit-completo.md`
- Modificar: `AGENTS.md`, `README.md`, `docs/design/plano-de-trabalho.md`, `docs/design/v1/README.md`, `docs/design/v1/02-guias-e-sensores.md`, `docs/design/v1/02a-regras-por-componente.md`, `docs/design/v1/04-arvore-e-kit.md`, `docs/design/v1/05-setup.md`, `docs/adr/0012-main-local-em-dia-por-hook-de-inicio-de-sessao.md`, `plugins/nocode-sdd/.claude-plugin/plugin.json` (0.3.0)

- [ ] **Passo 1: ADR 0013**, com resumo de negócio e o que divergiu do design aprovado ou o completou: as decisões A1 a A8, com o que mudou no debate (o clique por hook do plugin, o protocolo fora do `AGENTS.md`, o gitleaks no CI, o limite de tamanho); o resultado da prova do hook do plugin; o carimbo e o que ele cobre (D1, D2); os sensores dentro do `verify` (D4); quem liga os hooks (D10); o que conta como pacote conhecido (D12); o caminho de entrega da atualização (D16) e o `settings.json` gravado à parte (D26); o que o roteiro mostrou; o que não foi verificado.
- [ ] **Passo 2: design.** Seção 02: a proposta do guard de pacote deixa de ser proposta; K-03 ganha os números e passa a medir a soma; K-05 ganha as ligações, o protocolo e a linha de importação; K-11 entra, com a exceção de bloqueio; K-10 ganha quem liga; K-01 passa a falar do protocolo. Anexo 02a: a coluna "Sensor" de F-base-1 e F-base-4. Seção 04: a árvore, com o `AGENTS.md` do projeto, o `protocol.md` e o segundo arquivo de CI; o conteúdo do `KIT.toml`; o que o `update` troca, funde e não toca; o hook do plugin; a linha do evento de carga de instruções com o nome do guard; o hook de commit; os dois comandos novos. Seção 05: os hooks no passo 6 e o `status` no passo 9. Índice: este plano e o estado dele.
- [ ] **Passo 3: estado.** `AGENTS.md` do repositório (fase 4 concluída, a próxima é a 5; `hooks/`, `kit/githooks/`, `kit/workflows/` e `scripts/_install.py` no mapa; as convenções de que arquivo novo do kit entra em `KIT_FILES` e, quando muda o que a pessoa percebe, em `novidades.toml`, e de que texto de protocolo vai em `kit/checks/protocol.md`, dentro do teto de 10.000 bytes). `plano-de-trabalho.md` (linha de estado; o achado 4 do `start` no backlog). `README.md` (o kit completo deixa de estar em "faltam"; como atualizar). ADR 0012: os limites que esta fase fechou.
- [ ] **Passo 4:** `scripts/check`; commit e pull request F. `Registra a fase 4: kit completo`; versão 0.3.0.

## Relato final da fase

Separado em: verificado por teste (com a contagem e o comando); visto no aplicativo (o roteiro da Tarefa 14); não verificado. Mais a lista das decisões tomadas sem consultar o autor durante a execução, cada uma com o motivo e o custo se estiver errada, no mesmo formato dos registros das fases 2 e 3.

Já se sabe que ficam sem verificação por teste, e dependem do roteiro: o aviso do hook do plugin na tela do aplicativo, numa sessão em cópia isolada; o protocolo importado chegando ao contexto, inclusive depois de uma compactação e ao retomar uma sessão; o evento de carga de instruções disparando numa sessão do aplicativo; os hooks do projeto lidos da pasta principal durante uma atualização; a verificação de segredos rodando no GitHub; a ausência de janela de credencial; e o comportamento em Linux e em qualquer máquina além da do autor.
