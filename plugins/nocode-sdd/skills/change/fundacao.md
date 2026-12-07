# Pontos da fundação

Este arquivo completa o passo 3 do comando `change` e vale só quando a mudança é a fundação (`0001-fundacao`).

Na fundação, a conversa precisa fechar os pontos abaixo. Escolhas de tecnologia são suas: explique cada uma à pessoa em uma frase, sem perguntar.

- A tecnologia do projeto, com um registro de decisão em `docs/adr/`.
- O que `scripts/check`, `scripts/test`, `scripts/accept` e `scripts/build` passam a rodar. Em `scripts/check`, mantenha a chamada a `scripts/checks/verify`. Os testes de `tests/acceptance/` ficam fora de `scripts/check` e de `scripts/test`.
- O relatório dos testes de aceite, em JUnit XML, em `reports/acceptance.xml`.
- A seção "Como rodar" do `README.md`: o comando ou endereço para ver o projeto funcionando.
- O que `.github/workflows/pr.yml` precisa instalar para rodar tudo isso.
- Um único critério de aceite: um teste de exemplo que falha e depois passa, pelo comando local, pelo relatório e pela verificação automática no GitHub.
