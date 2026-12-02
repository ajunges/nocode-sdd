# ADR 0004: como uma atualização chega a quem já instalou

Data: 2026-12-02. Estado: aceito como restrição conhecida.

## Resumo de negócio

Publicar uma versão nova não basta para ela chegar a quem já instalou. O comando de atualização do Claude Code, sozinho, responde que não há nada novo. É preciso rodar dois comandos, nesta ordem. O plugin precisa ensinar isso a quem usa, porque a falha é silenciosa.

## O que foi testado

Claude Code 2.1.334, macOS, ambiente de configuração isolado, marketplace adicionado a partir de uma branch de teste do repositório público.

1. Plugin instalado na versão 0.1.0.
2. Publicada na mesma branch uma versão 0.1.1, com um marcador no texto de uma skill.
3. `claude plugin update nocode-sdd@nocode-sdd`: respondeu "already at the latest version (0.1.0)". A instalação não mudou.
4. `claude plugin marketplace update nocode-sdd` e, em seguida, o mesmo `claude plugin update`: atualizou de 0.1.0 para 0.1.1. O marcador apareceu na cópia instalada.

Observações:

- O comportamento do passo 3 é o descrito nas issues 35752 e 14061 do Claude Code: o comando de atualização não busca o estado atual do marketplace. Em 2.1.334 continua assim.
- Nenhuma manipulação manual de cache foi necessária. O contorno são os dois comandos.
- A cópia da versão anterior permaneceu em cache ao lado da nova.
- A atualização automática vem desligada para marketplaces de terceiros.
- Um marketplace pode ser adicionado a partir de uma branch: `owner/repo#branch`.

## Decisão

- A documentação de atualização e a skill `update` instruem os dois comandos, nesta ordem.
- A skill `status` compara a versão instalada com a publicada e avisa quando houver diferença, porque a pessoa não tem como perceber sozinha.
- O ciclo de desenvolvimento do próprio plugin usa marketplace adicionado por caminho local, que lê os arquivos direto da pasta e não passa por esse caminho (ADR 0001).

## Não verificado

- Se ligar a atualização automática do marketplace contorna o problema.
- O mesmo fluxo pela interface do aplicativo Desktop.
- Se a cópia antiga em cache tem algum efeito quando o plugin passar a ter hooks.
