# 02. Catálogo de guias e sensores

## O modelo

Cada regra do NoCode SDD tem duas faces:

- o **guia** orienta antes da ação: uma linha no `AGENTS.md` do projeto, com o porquê;
- o **sensor** verifica depois: **computacional**, quando um script ou o CI confere, ou **inferencial**, quando quem confere é o revisor em contexto limpo.

Uma regra que só tem guia depende de obediência. O catálogo mostra as duas faces lado a lado para deixar visível onde falta verificação; cada ausência de sensor traz a justificativa.

## Identificadores

Cada regra tem um identificador curto e um nome, sempre escritos juntos: `R-02 (evidência antes de pronto)`. O identificador é neutro de idioma e não muda numa futura edição em inglês; o nome é traduzível.

- `R-nn`: regras de trabalho, valem em todo projeto.
- `F-<componente>-n`: regras de um componente do perfil, valem quando o componente está ligado.
- `K-nn`: regras de integridade do próprio kit e do repositório.

## Regras de trabalho

Doze regras, todas sempre ativas, uma linha cada no `AGENTS.md` gerado. A redação do porquê é do autor do projeto (**Pendente**).

| Regra | Guia (resumo) | Sensor na v1 |
|---|---|---|
| R-01 (dados reais) | Usar dado real quando existir; estimativa vem rotulada; nada de dado inventado em caminho de produção | Inferencial |
| R-02 (evidência antes de pronto) | Só dizer que está pronto depois de rodar, nesta sessão, o comando que prova, e mostrar o resultado | Computacional: guard de encerramento e CI |
| R-03 (testes são contrato) | Nunca apagar, pular ou afrouxar teste para passar; todo bug começa por um teste que o reproduz | Computacional: guard do aceite congelado; conferência de hash no CI |
| R-04 (causa raiz antes de corrigir) | Reproduzir e explicar a causa antes de corrigir; parar após duas tentativas sem sucesso | Nenhum. Depende de julgamento; a skill de depuração do superpowers cobre o método |
| R-05 (falhar alto) | Erro tem de aparecer: sem captura vazia, sem valor padrão que esconda dado ausente, sem alternativa silenciosa | Inferencial |
| R-06 (simples e no escopo) | Fazer só o pedido, do jeito mais simples | Inferencial: o revisor compara o que mudou com a proposta aprovada |
| R-07 (dependência verificada) | Reusar antes de construir; toda dependência nova é conferida e registrada | Computacional: guard de instalação de pacote; registro de componentes |
| R-08 (perguntar com opções) | Ambiguidade que muda o resultado vira pergunta com opções e recomendação, em linguagem de negócio | Computacional: o marcador `[PRECISA ESCLARECER]` num documento da mudança impede o primeiro gate |
| R-09 (decisões registradas) | Decisão relevante vira registro com resumo de negócio; erro que se repete vira teste, sensor ou regra | Computacional: exceção vencida reprova o CI |
| R-10 (custo consciente) | Escolher o caminho mais barato com qualidade aceitável; recurso pago tem teto e plano de remoção | Inferencial |
| R-11 (mesmas palavras) | Os termos do glossário aparecem iguais na spec, no código e na tela | Inferencial |
| R-12 (segurança por padrão) | Segredo nunca no código, na tela ou em registro; ação destrutiva só com confirmação | Computacional: guard de leitura de segredos; varredura de segredos |

## Baseline (F-base)

Vale em todo projeto, em qualquer estágio.

| Regra | O que exige | Sensor na v1 |
|---|---|---|
| F-base-1 (segredos fora do código) | Segredos em variáveis de ambiente ou cofre | Computacional: varredura local e no CI |
| F-base-2 (CI em todo pull request) | Verificações rodam a cada pull request e são exigidas para o merge | Computacional: o próprio CI; o setup confere a regra de proteção (a partir da fase 5) |
| F-base-3 (acesso a dados negado por padrão) | Havendo banco acessível pela aplicação, o acesso é negado por padrão e liberado por regra explícita | Inferencial na v1 |
| F-base-4 (como rodar e como desligar) | O README diz como rodar, onde está publicado e como desligar | Computacional: conferência das seções |
| F-base-5 (perfil válido) | O perfil existe, é válido e não tem exceção vencida | Computacional: o `verify`, que todo `scripts/check` e o CI chamam |

Sobre F-base-3: a pesquisa escreveu essa regra em termos de uma tecnologia específica de banco. Reescrita de forma agnóstica, ela não tem como ser conferida por um script genérico: cada banco expressa permissão de um jeito. Decisão: fica na baseline, com guia e revisor na v1; o sensor computacional entra junto dos padrões por tipo de projeto. Tirá-la da baseline deixaria sem cobertura a falha mais documentada em aplicativos feitos com IA.

## Integridade do kit e do repositório

Regras sobre o próprio mecanismo. Sem elas, as outras podem falhar em silêncio.

| Regra | O que confere | Onde |
|---|---|---|
| K-01 (instruções carregadas) | Numa sessão real, o protocolo do projeto (`scripts/checks/protocol.md`) chegou ao contexto do agente | Encerramento, que só avisa, e comando `status` |
| K-02 (fonte única) | `CLAUDE.md` só importa o `AGENTS.md`; nenhum adaptador repete regra | `scripts/check` e CI |
| K-03 (instruções dentro do orçamento) | A soma do `AGENTS.md` com o protocolo cabe em 200 linhas e 16.000 bytes; o protocolo do kit, sozinho, cabe em 10.000 bytes (conferido por teste no repositório do plugin) | `scripts/check` e CI |
| K-04 (sem texto oculto) | Arquivos de instrução e de configuração de agente não têm caracteres invisíveis | Antes do commit, `scripts/check` e CI |
| K-05 (kit íntegro) | Os arquivos do kit no projeto batem com o carimbo de versão; o `.claude/settings.json` traz as ligações dos guards que o carimbo registra (confere presença, não igualdade); o protocolo está intacto e o `AGENTS.md` traz a linha que o importa | `scripts/check`, CI e comando `update` |
| K-06 (runtime presente) | O `uv` existe e os scripts conseguem iniciar | Todo guard, antes de rodar |
| K-07 (mudança bem formada) | A pasta da mudança tem os arquivos exigidos pela sua trilha, o plano começa pelo congelamento, todo critério de aceite tem teste no relatório, cada teste falhou no congelamento e passa na entrega, e os arquivos aprovados batem com os hashes | Congelamento e entrega |
| K-08 (documentação em pé) | Documentos têm as seções exigidas, as referências internas existem e os comandos citados existem | `scripts/check` e CI |
| K-09 (comandos configurados) | Os comandos do projeto deixaram de ser esqueleto | O `verify`, chamado por todo `scripts/check` e pelo CI; avisa em rascunho, bloqueia a partir de piloto |
| K-10 (hooks ligados) | Os git hooks estão ligados nesta cópia do repositório. Quem liga: o `setup`, antes do primeiro commit; o `update`, na cópia da atualização; e o guard de início de sessão, sozinho, quando não há valor na configuração local. Valor que aponta para outro lugar não é trocado | Encerramento (desligados: bloqueia; outro lugar: só avisa a pessoa) e comando `status` |
| K-11 (runtime na versão fixada) | A versão em uso de Node, de Python (sem `uv.lock`) e de Ruby bate com a fixada em `.nvmrc`, `.node-version`, `.python-version`, `.ruby-version` ou `.tool-versions` | `scripts/check`, que só avisa; CI, que bloqueia |

K-08 resolve o ponto em aberto sobre documentação em prosa. Ciclo de teste-antes-do-código não se aplica a texto, e o superpowers não lista markdown entre as exceções que prevê. O `AGENTS.md` gerado declara que documentação é verificada por estrutura, não por teste, e K-08 é essa verificação. É escrita no próprio kit, sem ferramenta externa de lint.

## Quando um guard não consegue iniciar

Se o `uv` faltar, o script do guard nem começa. Pela documentação de hooks do Claude Code (consultada em 2026-12-02), um hook que não consegue iniciar, ou que sai com código diferente de 0 e de 2, é um erro que não bloqueia: aparece um aviso e o trabalho segue. Sem tratamento, a falta do `uv` desligaria todos os guards em silêncio.

Decisão: quando o guard não inicia, ele bloqueia toda ação a que está ligado, com a instrução de instalação na mensagem. Um guard sem o seu script não consegue ser seletivo: ou bloqueia tudo a que está ligado, ou libera tudo. Três ressalvas:

- antes de bloquear, o guard procura o `uv` nos locais usuais de instalação, para evitar parada total por falso alarme;
- o guard de encerramento avisa em vez de bloquear, porque sem o `uv` o agente não tem como corrigir nada e ficaria preso até o limite de tentativas;
- o guard de início de sessão não bloqueia nem avisa: ele é uma conveniência, não uma proteção, e a falta do `uv` já é dita pelo guard do primeiro comando (ADR 0012).

O mecanismo é um invólucro mínimo em shell em torno de cada guard. A opção nativa de marcar um hook como "falha bloqueia a ação" não basta: ela não procura o `uv` e não vale para o guard de encerramento.

## A partir de que estágio cada sensor bloqueia

Na v1, todo sensor computacional bloqueia desde o estágio rascunho. Há duas exceções. K-09 avisa em rascunho e bloqueia a partir de piloto. K-11 só avisa na máquina e bloqueia no CI, em qualquer estágio: na máquina o agente não consegue trocar a versão instalada, e bloquear prenderia a sessão num problema que sobra para a pessoa; no CI a versão vem de um arquivo do projeto, que o agente corrige. Motivo da regra geral: os sensores computacionais da v1 são todos de baseline ou de integridade, que valem sempre.

Os sensores inferenciais dos componentes seguem o estágio: o revisor classifica o achado como aviso ou como impedimento conforme o estágio em que a regra passa a bloquear, definido no anexo de regras por componente.

## Regras dos demais componentes

Os doze componentes além da baseline entram na v1 com guia e sensor inferencial. O revisor recebe a lista de regras dos componentes ligados e confere a mudança contra elas. Os sensores computacionais de cada componente chegam em versões seguintes, junto dos padrões por tipo de projeto.

A lista de regras por componente, com o estágio em que cada uma bloqueia, está no anexo [02a](02a-regras-por-componente.md). O que o `scripts/checks/profile rules` lista vem de `rules.toml`, que é a fonte que os scripts leem. Um teste confere que o anexo e o arquivo têm as mesmas regras, com o mesmo nome e estágio; o texto de cada exigência é mantido igual à mão.

Regra de componente que já bloqueia e não está cumprida impede a entrega de qualquer mudança da trilha feature, até ser cumprida ou adiada com validade (seção 01): o verificador confere o projeto inteiro, pelo que ele mostra, e não relê o código a cada mudança. A trilha leve não tem verificador e não confere essas regras ([ADR 0015](../../adr/0015-trilha-leve.md)). Uma exceção vale até a fase 5: a F-base-2 pede as verificações em todo pull request e exigidas para o merge, e a segunda metade depende da proteção da branch principal, que o plugin ainda não configura. Até lá o verificador confere só que as verificações rodam a cada pull request e registra a exigência para o merge em "O que não foi testado", sem tratá-la como impedimento ([ADR 0014](../../adr/0014-perfil-e-estagio.md)).

## Guard de instalação de pacote

A regra R-07 precisa funcionar em qualquer stack. O guard tem duas camadas (decisão A1 do plano da fase 4, entregue na 0.2.11; ADR 0013):

- **Genérica, para todo gerenciador reconhecido:** instalar um pacote que o projeto ainda não tem pede confirmação da pessoa. "Já tem" quer dizer que o nome aparece num arquivo de travamento do disco, ou no manifesto ou no travamento do último commit; o manifesto do disco não conta. A instalação sem nome (`npm install`, `uv sync`) compara o manifesto com isso, em npm e PyPI. O registro de componentes entra na conta quando existir (fase 6).
- **Aprofundada, só para npm e PyPI na v1:** confere se o pacote existe no registro oficial e há quanto tempo. Nome que não existe é negado; pacote publicado há menos de 90 dias leva um aviso de cuidado na frase da confirmação; os demais levam desde quando existem. Instalação de fora do registro oficial (endereço, repositório, outro registro) pede a confirmação com frase própria, sem consulta.

Motivo: a camada genérica dá cobertura ampla sem conhecer cada ecossistema; a aprofundada ataca os dois em que pacote inventado é mais documentado. A alternativa, verificação aprofundada em todos os ecossistemas, multiplicaria o código por gerenciador sem evidência de necessidade.

## Pendências desta seção

1. Redação do porquê de cada regra de trabalho, pelo autor do projeto.
