# ADR 0003: os scripts do kit rodam em Python gerenciado pelo uv

Data: 2026-12-02. Estado: aceito. Substitui a decisão anterior de piso em Python 3.9.

## Resumo de negócio

Os scripts que protegem cada projeto passam a rodar sempre na mesma versão de Python, em qualquer máquina. Em troca, quem usa o plugin precisa ter uma ferramenta instalada, o `uv`, que baixa essa versão sozinha na primeira execução.

## Contexto

Os scripts do kit são guards e verificações que rodam na máquina de cada pessoa, a cada ação do agente. A primeira decisão foi escrevê-los para o Python 3.9, a versão que vem com o macOS, para não exigir instalação nenhuma.

O primeiro CI mostrou o custo dessa escolha: os executores do GitHub passaram a usar Ubuntu 26.04, que não oferece mais o 3.9. O 3.9 também deixou de receber correções da comunidade Python no fim de 2025 e não lê TOML nem YAML.

## Alternativas consideradas

| Alternativa | A favor | Contra |
|---|---|---|
| Piso 3.9, roda em qualquer versão mais nova | Nada a instalar | Linguagem antiga e sem suporte; CI depende de imagem fixada que sairá de linha; o script não controla qual Python o executa |
| Exigir Python recente, sem gerenciador | Linguagem atual | Nada garante que um hook disparado pelo aplicativo encontre o Python novo e não o antigo do sistema |
| Runtime gerenciado pelo `uv` (escolhida) | Mesma versão em macOS, Linux, Windows e CI; linguagem atual; o script declara o que exige | `uv` vira pré-requisito; download na primeira execução; sem `uv`, os guards não iniciam |

## Decisão

- Todo script Python do repositório e do kit começa com `#!/usr/bin/env -S uv run --script` e um bloco de metadados que declara `requires-python = "==3.14.*"` e `dependencies = []`.
- A versão fixada vive em `.python-version`. Um teste reprova script que declare outra versão, outro interpretador ou dependência externa.
- Só biblioteca padrão continua valendo: o `uv` baixa o Python, e nada mais.
- O CI roda em `ubuntu-latest` e `macos-latest` com o `uv` instalando a versão fixada.

## Medido

Nesta máquina (macOS, uv 0.12.0, Python 3.14.6 já instalado): o script `check-version-bump`, executado pelo shebang do `uv`, levou entre 0,06 e 0,09 segundo por execução, incluindo duas chamadas ao git.

## Não verificado

- Execução de um hook pelo aplicativo Desktop em outras máquinas. Na máquina do autor, em 2026-12-04, um guard de teste disparado por uma sessão do aplicativo encontrou o `uv` e rodou em cerca de 90 milissegundos (ADR 0006). A explicação provável: numa sessão aberta pelo Desktop no macOS, o aplicativo em si tem um `PATH` mínimo (`/usr/bin:/bin:/usr/sbin:/sbin`), mas o processo do Claude Code que ele inicia recebe o `PATH` completo do shell da pessoa, incluindo a pasta do Homebrew onde o `uv` fica. Hooks são filhos desse processo. Isso depende de o perfil do shell da pessoa expor o `uv`; se não expuser, os guards não iniciam, e é preciso decidir se isso bloqueia o trabalho ou só avisa.
- Tempo da primeira execução numa máquina sem o Python 3.14, e o comportamento sem rede.
- Windows.

## Consequências

- O setup precisa conferir a presença do `uv` e orientar a instalação.
- O `uv` entra no registro de componentes de cada projeto gerado.
- A escolha de JSON para o perfil vinha da falta de leitor de TOML no Python 3.9. Com o 3.14 essa restrição acabou, e o formato do perfil volta a ser ponto em aberto no documento de design.
- Subir a versão fixada é uma mudança deliberada: `.python-version` e os metadados dos scripts mudam juntos.

## Atualização de 2026-12-06: cabeçalho sem cache

O cabeçalho passa a ser `#!/usr/bin/env -S uv run --no-cache --script`, e o invólucro dos guards chama `uv run --no-cache --script`. Decisão do autor na demonstração da fase 2 (ADR 0009, decisão 3).

Motivo: o aplicativo roda os comandos do agente numa área protegida que não deixa gravar na pasta de cache do `uv`. Com o cabeçalho antigo, todo comando do kit falhava ali com "Could not acquire lock" e era repetido fora dela. No comando de aprovação, isso tirava da tela a frase do guard e pedia dois cliques em vez de um.

| Alternativa | A favor | Contra |
|---|---|---|
| `--no-cache` no cabeçalho (escolhida) | Nenhum arquivo novo; vale para qualquer pasta de onde o comando for chamado | Muda a convenção; cada execução fica cerca de 60 milissegundos mais lenta (medido: de cerca de 35 para cerca de 95) |
| `uv.toml` com a pasta de cache ao lado dos scripts | O cabeçalho não muda | Cria uma pasta de cache dentro do projeto, relativa à pasta de onde o comando é chamado |
| Variável `UV_CACHE_DIR` no comando | Nada muda no kit | O guard só aceita o comando de aprovação na forma única e limpa, sem prefixo |

Sem dependências a instalar, o cache não guarda nada que estes scripts reaproveitem: o Python gerenciado pelo `uv` fica em outra pasta.

Verificado: um teste da suíte roda um comando do kit e um guard com a pasta de cache só de leitura, e falhava com o cabeçalho antigo; rodados à mão em 2026-12-06, os testes de aprovação, dos guards e do ciclo passam dentro da área protegida da máquina do autor (86 testes, uv 0.13.12). Não verificado: a primeira execução numa máquina sem o Python 3.14, que precisa baixar o interpretador e não cabe na área protegida; o aviso do gate com a frase do guard gravando no primeiro clique, no aplicativo.

## Atualização de 2026-12-07: o macOS sai dos pull requests

Decisão do autor. O job `testes (macos-latest)` deixa de rodar em pull request e continua rodando a cada envio à `main`. O job `testes (ubuntu-latest)` segue nos dois eventos. O workflow ganha disparo manual (`workflow_dispatch`), que roda os dois sistemas na branch escolhida: é o caminho para conferir o macOS num pull request antes do merge, quando a mudança pedir.

**Por quê.** A espera vinha da fila de máquinas macOS do GitHub, não dos testes. Levantamento de 2026-12-07 pela API do GitHub, nas 48 execuções do workflow que o repositório tinha:

- nas execuções recentes, o job do macOS roda em 3,2 a 5,6 minutos, contra 1,3 a 1,9 do Ubuntu;
- o Ubuntu nunca esperou mais que alguns segundos por uma máquina; o macOS esperou mais de cinco minutos em 14 de 47 jobs, e até dez;
- em 2026-12-07 o job do macOS foi cancelado sem receber máquina, em tentativas seguidas, em dois pull requests; parte delas caiu num incidente do GitHub Actions (19:29 a 20:09 UTC), e a primeira foi antes dele;
- nenhuma execução registrada mostra o macOS falhando em teste com o Ubuntu verde.

Ressalva do levantamento: a API guarda só a última tentativa de cada execução.

**O que se perde.** Um defeito que só aparece no macOS deixa de barrar o pull request: aparece depois do merge, na verificação da `main`, e a correção vira outro pull request. Quem desenvolve o plugin roda `scripts/check` num macOS antes de cada commit, o que cobre parte desse risco; quem contribuir a partir de Linux não tem essa cobertura até o merge.

**Alternativas.** Manter os dois sistemas em todo pull request (a espera continua, e um pull request pode ficar parado por falta de máquina). Tirar o macOS de vez (a v1 suporta macOS e ninguém o verificaria).

**Para quando a `main` for protegida.** A verificação exigida para o merge tem de ser só `testes (ubuntu-latest)`; exigir a do macOS travaria todo pull request, porque ela não roda mais neles.
