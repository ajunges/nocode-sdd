"""Testes das skills do plugin que dependem de outros arquivos do repositório."""
import ast
import json
import os
import re
import subprocess
import tempfile
import tomllib
import unittest
from pathlib import Path

from test_manifests import frontmatter

ROOT = Path(__file__).resolve().parent.parent
PLUGIN = ROOT / "plugins" / "nocode-sdd"
SKILLS = PLUGIN / "skills"
AGENTS_DIR = PLUGIN / "agents"
KIT = PLUGIN / "kit"

# Passo do `change` -> arquivo de apoio, na mesma pasta do `SKILL.md`, que o passo manda ler.
ARQUIVOS_DE_APOIO_DO_CHANGE = {2: "triagem.md", 3: "fundacao.md", 10: "entrega.md"}

# Frases do texto de referência (a skill antes do enxugamento do commit 8d7aead), escolhidas nos dez passos.
# Cada uma tem de aparecer uma vez, byte a byte, em `SKILL.md` ou em um arquivo de apoio.
FRASES_DO_CHANGE = [
    "costuma dizer que a operação não é permitida, sem nenhuma das frases dos guards",
    "Se um passo falhar, pare e diga o que falhou. Não avance sobre ele.",
    "Confirme que o protocolo do projeto está no seu contexto",
    "Mudança terminada (já mesclada) não está em andamento.",
    "Fundação aberta (`change/0001-fundacao`): retome-a, sem perguntar.",
    "Uma reabertura anula o estágio que cita e os posteriores: volte ao passo 3 (gate 1), ao 7 (congelamento) ou ao 9 (gate 2).",
    "sem remover a cópia antiga.",
    "(por exemplo, um cadastro público num projeto cuja audiência é só a própria pessoa),",
    "Um único critério de aceite: um teste de exemplo que falha e depois passa, pelo comando local, pelo relatório e pela verificação automática no GitHub.",
    "(o número é o prefixo de quatro dígitos do id)",
    "Dúvida em aberto leva a marca `[PRECISA ESCLARECER: ...]`",
    "Se a pessoa negar a confirmação, nada foi gravado: quando ela voltar a escrever, não repita o comando; "
    "pergunte o que ela quer mudar e volte ao passo 3 ou 4.",
    "volte ao passo que o resolve (em geral o 4).",
    "o plano é refeito: `tasks.md` é substituído por um plano para o que foi aprovado de novo.",
    "Motivo: cada gravação pede um clique da pessoa, e cliques espalhados pela construção a obrigam a acompanhar tudo de perto.",
    "cada arquivo pede um clique dela e, se outro pedido de arquivo aparecer depois, você avisa antes.",
    "A pasta `.superpowers/`, que o superpowers cria durante a construção, fica onde está: o git a ignora, e ela não é apagada.",
    "ela diz o que falta (critério sem teste que falha, relatório mais antigo que os testes, nenhum teste novo, arquivo do gate 1 alterado).",
    "Nunca escreva nem corrija o relatório você: relatório novo só vem de um novo despacho do agent.",
    "Se o impedimento for algo construído fora do que foi aprovado, ou qualquer coisa que exija mudar o que o gate 1 aprovou, "
    "explique à pessoa e, se ela quiser a mudança, faça a reabertura do gate 1 e volte ao passo 3.",
    "Se a pessoa pedir ajuste, volte ao passo 7 (ou reabra o gate 1, se o ajuste muda o que foi aprovado). "
    "Se a pessoa negar a confirmação, nada foi gravado: quando ela voltar a escrever, não repita o comando; "
    "pergunte o que ela quer mudar e trate como pedido de ajuste.",
    "Nunca mescle com algo vermelho.",
    "Termine dizendo à pessoa, em linguagem de negócio, o que foi entregue e como ver funcionando.",
]


class SkillsTest(unittest.TestCase):
    def test_setup_so_roda_por_invocacao_da_pessoa(self):
        self.assertEqual(frontmatter(SKILLS / "setup" / "SKILL.md")["disable-model-invocation"], "true")

    def test_skills_so_citam_arquivos_do_kit_que_existem(self):
        for path in sorted(SKILLS.rglob("*.md")):
            texto = path.read_text(encoding="utf-8")
            for nome in re.findall(r"scripts/checks/([a-z_]+)", texto):
                self.assertTrue((KIT / "checks" / nome).exists(), f"{path.parent.name}: {nome}")

    def test_skills_e_agent_nao_citam_outros_plugins_nem_mcp(self):
        for path in [*SKILLS.rglob("*.md"), *AGENTS_DIR.glob("*.md")]:
            texto = path.read_text(encoding="utf-8")
            self.assertNotIn("mcp__", texto, path.name)
            # `gitleaks:allow` é a marca de linha do verificador de segredos, não um plugin.
            for plugin in re.findall(r"\b([a-z][a-z0-9-]+):[a-z][a-z0-9-]+\b", texto.replace("gitleaks:allow", "")):
                self.assertIn(plugin, ("superpowers", "nocode-sdd"), path.name)

    def test_reviewer_le_as_regras_no_protocolo_do_projeto(self):
        texto = (AGENTS_DIR / "reviewer.md").read_text(encoding="utf-8")
        self.assertIn("`scripts/checks/protocol.md` (regras R-01 a R-12", texto)
        self.assertIn("em projeto que ainda não tem esse arquivo, o `AGENTS.md`", texto)

    def test_reviewer_declara_ferramentas_e_o_formato_do_relatorio(self):
        path = AGENTS_DIR / "reviewer.md"
        campos = frontmatter(path)
        self.assertEqual(campos["name"], "reviewer")
        # Sem Write: o aplicativo recusou a gravação do report.md pelo subagent (ADR 0009, achado 4).
        self.assertEqual(campos["tools"], "Read, Grep, Glob, Bash")
        self.assertIn("Impedimentos: nenhum", path.read_text(encoding="utf-8"))

    def test_reviewer_devolve_o_relatorio_como_resposta_e_nao_grava_arquivo(self):
        secoes = self.secoes_do_reviewer()
        devolve = secoes["O que você devolve"]
        self.assertIn("resposta final", devolve)
        self.assertIn("não grava", devolve)
        self.assertIn("changes/<id>/report.md", devolve)
        self.assertIn("qualquer arquivo", secoes["O que você nunca faz"])

    def test_change_grava_o_relatorio_do_reviewer_sem_alterar(self):
        passo8 = self.secoes_do_change()[8]
        self.assertIn("changes/<id>/report.md", passo8)
        self.assertIn("exatamente como veio", passo8)
        self.assertLess(passo8.index("nocode-sdd:reviewer"), passo8.index("exatamente como veio"))
        # A lista de impedimentos faz parte do relatório, e o novo despacho tem limite.
        self.assertIn("lista de impedimentos", passo8)
        self.assertIn("uma vez", passo8)
        self.assertIn("pare", passo8)
        self.assertIn("lista", self.secoes_do_reviewer()["O que você devolve"].split("\n", 2)[1])

    def test_reviewer_traz_as_secoes_do_relatorio_na_ordem(self):
        texto = (AGENTS_DIR / "reviewer.md").read_text(encoding="utf-8")
        titulos = ["## O que mudou para quem usa", "## Critérios de aceite", "## Arquivos sensíveis alterados",
                   "## Riscos", "## O que não foi testado"]
        posicoes = []
        for titulo in titulos:
            achado = re.search(rf"^{re.escape(titulo)}$", texto, flags=re.MULTILINE)
            posicoes.append(achado.start() if achado else -1)
        self.assertNotIn(-1, posicoes)
        self.assertEqual(posicoes, sorted(posicoes))

    def test_reviewer_roda_accept_e_verify_e_nunca_aprova(self):
        texto = (AGENTS_DIR / "reviewer.md").read_text(encoding="utf-8")
        self.assertIn("scripts/accept", texto)
        self.assertIn("scripts/checks/verify", texto)
        self.assertNotIn("approve gate2", texto)

    def secoes_do_reviewer(self):
        texto = (AGENTS_DIR / "reviewer.md").read_text(encoding="utf-8")
        partes = re.split(r"^## (O que você [a-zê ]+)\n", texto, flags=re.MULTILINE)
        return {titulo: corpo for titulo, corpo in zip(partes[1::2], partes[2::2])}

    def test_reviewer_so_cita_approve_freeze_e_archive_na_secao_do_que_nunca_faz(self):
        secoes = self.secoes_do_reviewer()
        self.assertEqual(len(secoes), 6)
        for titulo, corpo in secoes.items():
            for comando in ("approve", "freeze", "archive"):
                if titulo != "O que você nunca faz":
                    self.assertNotIn(f"scripts/checks/{comando}", corpo, titulo)
        self.assertIn("scripts/checks/approve", secoes["O que você nunca faz"])

    def test_reviewer_limita_a_linha_de_impedimentos_a_ultima_linha(self):
        devolve = self.secoes_do_reviewer()["O que você devolve"]
        self.assertIn("última linha", devolve)
        self.assertIn("uma única vez", devolve)
        self.assertIn("releia", devolve)

    def test_reviewer_diz_o_que_fazer_quando_accept_ou_verify_falham(self):
        roda = self.secoes_do_reviewer()["O que você roda"]
        self.assertIn("continue", roda)
        self.assertIn("não atendido", roda)
        self.assertIn("origin/main", self.secoes_do_reviewer()["O que você lê"])

    def secoes_do_setup(self):
        texto = (SKILLS / "setup" / "SKILL.md").read_text(encoding="utf-8")
        partes = re.split(r"^## (\d+)\. ", texto, flags=re.MULTILINE)
        return {int(n): corpo for n, corpo in zip(partes[1::2], partes[2::2])}

    def test_setup_cita_cada_comando_na_secao_do_seu_passo(self):
        secoes = self.secoes_do_setup()
        self.assertEqual(sorted(secoes), list(range(1, 9)))
        esperado = {1: "claude plugin list", 4: "scaffold", 5: "git init -b main",
                    6: "gh repo create", 7: "scripts/check", 8: "/nocode-sdd:change"}
        for passo, comando in esperado.items():
            self.assertIn(comando, secoes[passo], f"passo {passo}: {comando}")
        self.assertIn("gh run watch", secoes[7])

    def test_setup_liga_os_hooks_no_passo_5_antes_do_primeiro_commit(self):
        passo5 = self.secoes_do_setup()[5]
        ligar = "git config core.hooksPath .githooks"
        self.assertIn(ligar, passo5)
        self.assertIn("num comando só para isso", passo5)
        self.assertLess(passo5.index("git init -b main"), passo5.index(ligar))
        self.assertLess(passo5.index(ligar), passo5.index("git add -A"))

    def test_setup_retoma_projeto_ja_preparado_no_passo_2(self):
        passo2 = self.secoes_do_setup()[2]
        for marcador in ("AGENTS.md", "scripts/checks/guard", "docs/profile.toml", "git remote"):
            self.assertIn(marcador, passo2)

    def test_setup_trata_como_vazia_a_pasta_claude_sem_arquivos(self):
        passo2 = self.secoes_do_setup()[2]
        self.assertIn("`.claude`", passo2)
        self.assertIn("find .claude -type f", passo2)

    def test_skills_distinguem_a_area_protegida_do_aplicativo_das_protecoes_do_projeto(self):
        for skill in ("setup", "change"):
            with self.subTest(skill=skill):
                texto = (SKILLS / skill / "SKILL.md").read_text(encoding="utf-8")
                regras = texto.split("\n## 1. ", 1)[0]
                self.assertIn("área protegida", regras)
                self.assertIn("de novo fora da área protegida", regras)
                self.assertIn("rede", regras)

    def test_change_roda_os_comandos_do_kit_dentro_da_area_protegida(self):
        texto = self.texto_do_change()
        regras = texto[:texto.index("## 1. ")]
        self.assertIn("`scripts/checks/` rodam dentro dela", regras)
        secoes = self.secoes_do_change()
        for passo in (5, 9):
            self.assertIn("dentro da área protegida", secoes[passo], passo)

    def test_setup_cita_o_git_init_entre_os_comandos_que_esbarram_na_area_protegida(self):
        texto = (SKILLS / "setup" / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("`git init`", texto.split("\n## 1. ", 1)[0])

    def test_setup_retomado_confere_o_envio_e_repete_o_aviso_do_privado(self):
        passo2 = self.secoes_do_setup()[2]
        self.assertIn("git ls-remote --heads origin main", passo2)
        self.assertIn("git push -u origin main", passo2)
        self.assertIn("aviso do passo 3", passo2)

    def test_setup_diz_o_efeito_pratico_do_repositorio_privado(self):
        passo3 = self.secoes_do_setup()[3]
        self.assertIn("não muda o funcionamento", passo3)
        self.assertIn("nem em repositório público nem em privado", passo3)

    def test_setup_separa_verificacao_que_falhou_de_verificacao_que_nao_comecou(self):
        passo7 = self.secoes_do_setup()[7]
        self.assertIn("gh run view", passo7)
        self.assertIn("não corrige", passo7)

    def test_setup_espera_todas_as_execucoes_do_commit_enviado(self):
        # Desde a 0.2.10 o primeiro envio dispara duas verificações (pr e segredos).
        passo7 = self.secoes_do_setup()[7]
        self.assertNotIn("--limit 1", passo7)
        self.assertIn("gh run list --commit", passo7)
        self.assertIn("git rev-parse HEAD", passo7)
        self.assertNotIn("$(", passo7)
        self.assertIn("cada", passo7)

    def test_reviewer_nao_lista_a_marca_que_o_proprio_kit_grava(self):
        texto = (AGENTS_DIR / "reviewer.md").read_text(encoding="utf-8")
        item = next(linha for linha in texto.splitlines() if linha.startswith("5. "))
        self.assertIn("changes/<id>/approvals.toml", item)
        self.assertIn("scripts/checks/KIT.toml", item)

    def test_change_diz_os_caracteres_proibidos_no_motivo_ja_na_regra_da_reabertura(self):
        texto = self.texto_do_change()
        regra = next(linha for linha in texto.splitlines() if linha.startswith("- Para mudar algo já aprovado"))
        self.assertIn("quebra de linha", regra)
        self.assertIn("crase", regra)

    def test_setup_configura_identidade_do_git_so_no_repositorio(self):
        texto = (SKILLS / "setup" / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("git config user.name", self.secoes_do_setup()[5])
        self.assertNotIn("--global", texto)

    def test_setup_le_as_perguntas_do_kit_no_passo_3(self):
        passo3 = self.secoes_do_setup()[3]
        self.assertIn('kit/checks/profile" questions', passo3)
        self.assertNotIn("estágio", passo3)
        self.assertIn("Só se pergunta quando", passo3)
        self.assertNotIn("3b só vale", passo3)

    def test_setup_repassa_o_bloco_das_regras_que_ja_bloqueiam_sem_afirmar_o_que_avisa(self):
        passo4 = self.secoes_do_setup()[4]
        self.assertNotIn("quase tudo só avisa", passo4)
        self.assertIn("Regras que passam a bloquear", passo4)

    def test_setup_confirma_o_perfil_entre_gravar_as_respostas_e_gerar(self):
        passo4 = self.secoes_do_setup()[4]
        ordem = [passo4.index(t) for t in ("mktemp", "atributos", "diff --novo --answers", "scripts/scaffold")]
        self.assertEqual(ordem, sorted(ordem))

    def test_setup_nao_lista_scripts_check_entre_o_que_esbarra_na_area_protegida(self):
        texto = (SKILLS / "setup" / "SKILL.md").read_text(encoding="utf-8")
        regras = texto.split("\n## 1. ", 1)[0]
        frase = next(l for l in regras.splitlines() if "Costuma acontecer com" in l)
        self.assertTrue(frase.rstrip().endswith("Costuma acontecer com o `gh`, com o `git init` e com o script do passo 4."), frase)
        self.assertNotIn("scripts/check", frase)

    def test_setup_cria_o_temporario_na_pasta_temporaria_e_apaga_em_comando_proprio(self):
        passo4 = self.secoes_do_setup()[4]
        self.assertIn('`mktemp "${TMPDIR:-/tmp}/nocode-sdd-respostas.XXXXXX"`', passo4)
        self.assertIn("Saída 0: apague o arquivo temporário num comando só para isso, sem juntar com outro comando", passo4)

    def test_setup_envia_as_chaves_que_o_gerador_exige(self):
        scaffold = (PLUGIN / "scripts" / "scaffold").read_text(encoding="utf-8")
        chaves = ast.literal_eval(re.search(r"^REQUIRED = (\(.*\))$", scaffold, re.MULTILINE).group(1))
        passo4 = self.secoes_do_setup()[4]
        for chave in (*chaves, "atributos"):
            self.assertIn(f"`{chave}`", passo4, chave)

    def test_setup_diz_no_passo_8_que_o_perfil_muda_pelo_comando_profile(self):
        self.assertIn("/nocode-sdd:profile", self.secoes_do_setup()[8])

    def test_nenhuma_skill_repete_o_texto_das_perguntas(self):
        perguntas = [q["texto"] for q in tomllib.loads(
            (KIT / "checks" / "questions.toml").read_text(encoding="utf-8"))["pergunta"]]
        for path in SKILLS.rglob("*.md"):
            texto = path.read_text(encoding="utf-8")
            for pergunta in perguntas:
                self.assertNotIn(pergunta, texto, path.parent.name)

    def test_setup_usa_mktemp_para_as_respostas(self):
        self.assertIn("mktemp", self.secoes_do_setup()[4])

    def test_setup_nao_cita_mcp_nem_caminho_absoluto(self):
        texto = (SKILLS / "setup" / "SKILL.md").read_text(encoding="utf-8")
        self.assertNotRegex(texto, r"MCP")
        self.assertNotRegex(texto, r"/(Users|home)/")

    def secoes_do_change(self, com_arquivos_de_apoio=True):
        """Passo -> texto. Por padrão é o que o agente acaba lendo: o corpo do passo em `SKILL.md` com o
        arquivo de apoio para o qual ele aponta (ARQUIVOS_DE_APOIO_DO_CHANGE) inserido logo depois do parágrafo
        que contém o ponteiro, que é onde o agente o lê."""
        texto = (SKILLS / "change" / "SKILL.md").read_text(encoding="utf-8")
        partes = re.split(r"^## (\d+)\. ", texto, flags=re.MULTILINE)
        secoes = {int(n): corpo for n, corpo in zip(partes[1::2], partes[2::2])}
        if com_arquivos_de_apoio:
            for passo, nome in ARQUIVOS_DE_APOIO_DO_CHANGE.items():
                apoio = (SKILLS / "change" / nome).read_text(encoding="utf-8")
                caminho = f"${{CLAUDE_PLUGIN_ROOT}}/skills/change/{nome}"
                paragrafos = secoes[passo].rstrip("\n").split("\n\n")
                onde = next(i for i, p in enumerate(paragrafos) if caminho in p)
                paragrafos.insert(onde + 1, apoio.rstrip("\n"))
                secoes[passo] = "\n\n".join(paragrafos) + "\n"
        return secoes

    def texto_do_change(self):
        """`SKILL.md` do change com o conteúdo de cada arquivo de apoio junto ao passo que aponta para ele."""
        texto = (SKILLS / "change" / "SKILL.md").read_text(encoding="utf-8")
        regras = re.split(r"^## 1\. ", texto, maxsplit=1, flags=re.MULTILINE)[0]
        secoes = self.secoes_do_change()
        return regras + "".join(f"## {n}. {corpo}\n" for n, corpo in sorted(secoes.items()))

    def test_change_tem_os_tres_arquivos_de_apoio_e_cada_passo_aponta_para_o_seu(self):
        bruto = self.secoes_do_change(com_arquivos_de_apoio=False)
        for passo, nome in ARQUIVOS_DE_APOIO_DO_CHANGE.items():
            with self.subTest(arquivo=nome):
                texto = (SKILLS / "change" / nome).read_text(encoding="utf-8")
                self.assertTrue(texto.strip())
                self.assertFalse(texto.startswith("---"), "sem frontmatter")
                self.assertTrue(texto.startswith("# "), "começa por um título de uma linha")
                caminho = f"${{CLAUDE_PLUGIN_ROOT}}/skills/change/{nome}"
                self.assertEqual(bruto[passo].count(caminho), 1, passo)
                for outro, outro_passo in bruto.items():
                    if outro != passo:
                        self.assertNotIn(caminho, outro_passo, f"{nome} citado no passo {outro}")
                self.assertIn("siga-o inteiro", bruto[passo])

    def test_change_mantem_os_dez_titulos_em_ordem_e_aponta_a_triagem_antes_do_resto(self):
        texto = (SKILLS / "change" / "SKILL.md").read_text(encoding="utf-8")
        numeros = [int(n) for n in re.findall(r"^## (\d+)\. ", texto, flags=re.MULTILINE)]
        self.assertEqual(numeros, list(range(1, 11)))
        self.assertIn("\n## 2. Triagem\n", texto)
        self.assertIn("\n## 10. Arquivar e entregar\n", texto)
        bruto = self.secoes_do_change(com_arquivos_de_apoio=False)
        # Ao fim da triagem a sessão tem de estar na cópia, com o id e o passo conhecidos (o resto da skill depende disso).
        for exigencia in ("dentro da cópia isolada da mudança", "identificador", "em que passo começar ou retomar"):
            self.assertIn(exigencia, bruto[2])
        self.assertIn("antes de seguir para o passo que ele indicar", bruto[2])
        self.assertNotIn("antes de ir ao passo", bruto[2])
        self.assertIn("Se a mudança é a fundação (`0001-fundacao`)", bruto[3])
        self.assertIn("os pontos dele entram na conversa", bruto[3])

    def test_change_aponta_a_fundacao_antes_de_invocar_o_brainstorming(self):
        bruto = self.secoes_do_change(com_arquivos_de_apoio=False)
        self.assertLess(bruto[3].index("fundacao.md"), bruto[3].index("superpowers:brainstorming"))
        lido = self.secoes_do_change()[3]
        self.assertLess(lido.index("# Pontos da fundação"), lido.index("superpowers:brainstorming"))

    def test_change_nomeia_os_tres_arquivos_de_apoio_nas_regras_gerais(self):
        texto = (SKILLS / "change" / "SKILL.md").read_text(encoding="utf-8")
        regras = texto[:texto.index("\n## 1. ")]
        for nome in ARQUIVOS_DE_APOIO_DO_CHANGE.values():
            self.assertIn(f"`{nome}`", regras)

    def test_change_manda_reler_o_arquivo_toda_vez_tambem_depois_de_resumir_a_conversa(self):
        texto = (SKILLS / "change" / "SKILL.md").read_text(encoding="utf-8")
        regras = texto[:texto.index("\n## 1. ")]
        frase = next(l for l in regras.splitlines() if "arquivos ao lado deste" in l)
        for trecho in ("passos 2, 3 (na fundação) e 10", "toda vez que chegar ao passo",
                       "também quando a conversa foi resumida", "não tem mais o texto dele"):
            self.assertIn(trecho, frase)

    def test_change_nao_perde_nenhuma_frase_ao_dividir_a_skill(self):
        pasta = SKILLS / "change"
        uniao = "\n".join(p.read_text(encoding="utf-8") for p in sorted(pasta.glob("*.md")))
        for frase in FRASES_DO_CHANGE:
            with self.subTest(frase=frase[:60]):
                self.assertEqual(uniao.count(frase), 1)

    def test_change_percorre_os_passos_na_ordem(self):
        secoes = self.secoes_do_change()
        self.assertEqual(sorted(secoes), list(range(1, 11)))
        esperado = {3: ["superpowers:brainstorming"], 4: ["acceptance.md"],
                    5: ["scripts/checks/approve gate1"], 6: ["superpowers:writing-plans"],
                    7: ["superpowers:subagent-driven-development", "scripts/checks/freeze"],
                    8: ["nocode-sdd:reviewer"], 9: ["scripts/checks/approve gate2"],
                    10: ["scripts/checks/archive", "gh pr create", "gh pr merge", "git pull --ff-only"]}
        for passo, marcos in esperado.items():
            posicoes = []
            for marco in marcos:
                self.assertIn(marco, secoes[passo], f"passo {passo}: {marco}")
                posicoes.append(secoes[passo].index(marco))
            self.assertEqual(posicoes, sorted(posicoes), f"passo {passo}")
        # Atualizado na 0.2.7 (ADR 0011, achado 5): a espera é descrita pelo resultado; o comando é uma das formas.
        espera = "Espere a verificação automática terminar no commit que você enviou"
        self.assertLess(secoes[10].index("gh pr create"), secoes[10].index(espera))
        self.assertLess(secoes[10].index(espera), secoes[10].index("gh pr merge"))
        self.assertIn("gh pr checks --watch", secoes[10])
        self.assertIn("confira uma vez com `gh pr checks` que o resultado é desse commit", secoes[10])

    def test_change_faz_a_triagem_no_passo_2(self):
        passo2 = self.secoes_do_change()[2]
        for marcador in ("git fetch origin", "origin/main", "0001-fundacao", "git branch -m change/",
                         "superpowers:using-git-worktrees"):
            self.assertIn(marcador, passo2)

    def test_change_ensina_a_reabertura_e_nunca_manda_editar_approvals(self):
        texto = self.texto_do_change()
        self.assertIn("scripts/checks/approve reabertura", texto)
        for linha in texto.splitlines():
            if "approvals.toml" in linha:
                self.assertTrue("nunca" in linha.lower() or "leia" in linha.lower(), linha)

    def test_change_traz_o_frontmatter_do_plano(self):
        campos = frontmatter(SKILLS / "change" / "SKILL.md")
        self.assertEqual(campos["name"], "change")
        self.assertEqual(campos["argument-hint"], '"[o que você quer mudar]"')
        self.assertNotIn("disable-model-invocation", campos)

    def test_change_retoma_mudanca_arquivada_e_diz_como_decidir_a_validade(self):
        passo2 = self.secoes_do_change()[2]
        self.assertIn("changes/archive", passo2)
        self.assertIn("anula", passo2)
        self.assertIn("scripts/checks/verify", passo2)

    def test_change_repete_gh_pr_checks_enquanto_nao_ha_verificacoes(self):
        passo10 = self.secoes_do_change()[10]
        self.assertIn("dez segundos", passo10)
        self.assertIn("seis vezes", passo10)

    def test_change_trata_teste_de_aceite_errado_e_refaz_o_plano_na_reabertura(self):
        secoes = self.secoes_do_change()
        self.assertIn("approve reabertura congelamento", secoes[8])
        self.assertIn("tasks.md", secoes[6])
        self.assertIn("reabertura", secoes[6])

    def test_reviewer_e_change_citam_a_linha_que_o_approve_exige(self):
        linha = constante(KIT / "checks" / "approve", "NO_BLOCKERS")
        for path in (AGENTS_DIR / "reviewer.md", SKILLS / "change" / "SKILL.md"):
            self.assertIn(f"`{linha}`", path.read_text(encoding="utf-8"), path.name)

    def test_reviewer_descreve_a_correspondencia_de_teste_como_o_kit(self):
        regra = re.compile(constante(KIT / "checks" / "_lib.py", "_JUNIT_CRITERION"))
        confere = self.secoes_do_reviewer()["O que você confere"]
        item1 = confere.split("\n2. ", 1)[0]
        self.assertIn("maiúsculas", item1)
        self.assertNotIn("não casa", item1)
        formas = re.findall(r"`([A-Za-z]{2}[-_]\d{4}[-_]\d{2})`", item1)
        self.assertGreaterEqual(len({f[2] + f[7] for f in formas}), 2, formas)
        for forma in formas:
            self.assertEqual(regra.findall(forma), [(forma[3:7], forma[8:10])], forma)

    def test_change_escreve_o_approve_na_forma_que_o_pretool_aceita(self):
        chamada = re.compile(constante(KIT / "checks" / "pretool", "_APPROVE_CALL"))
        proibido = re.compile(constante(KIT / "checks" / "pretool", "_APPROVE_UNSAFE"))
        texto = self.texto_do_change()
        comandos = re.findall(r"`(scripts/checks/approve [^`]*)`", texto)
        self.assertGreaterEqual(len(comandos), 4)
        for comando in comandos:
            # Os marcadores <...> são preenchidos pelo agente: um estágio ou um texto.
            for estagio in ("gate1", "congelamento", "gate2"):
                real = comando.replace("<gate1|congelamento|gate2>", estagio)
                real = re.sub(r'"<[^>"]*>"', '"o motivo"', real)
                with self.subTest(comando=real):
                    self.assertIsNotNone(chamada.fullmatch(real))
                    self.assertIsNone(proibido.search(real))

    def test_change_lista_mudancas_abertas_antes_de_reservar(self):
        passo2 = self.secoes_do_change()[2]
        for marcador in ("git worktree list", "git worktree add", "--state all"):
            self.assertIn(marcador, passo2)
        self.assertLess(passo2.index("git worktree list"), passo2.index("Reserve o identificador"))
        self.assertLess(passo2.index("branch começa com `claude/`"), passo2.index("crie a cópia isolada como o protocolo do projeto manda"))

    def test_change_diz_como_reentrar_no_passo_7(self):
        secoes = self.secoes_do_change()
        self.assertIn("primeira tarefa não concluída", secoes[7])
        self.assertIn("ao fim do `tasks.md`", secoes[7])
        self.assertIn("duas voltas", secoes[7])
        self.assertIn("git log -1 --format=%cI -- changes/<id>/tasks.md", secoes[2])
        self.assertIn("congelamento", secoes[6])

    def test_change_trata_a_confirmacao_negada(self):
        secoes = self.secoes_do_change()
        texto = self.texto_do_change()
        regras = texto[:texto.index("## 1. ")]
        for trecho in (regras, secoes[5], secoes[9]):
            self.assertIn("negar a confirmação", trecho)
        # Negar encerra o turno do agente no aplicativo: a pessoa precisa saber antes (ADR 0009, achado 5).
        self.assertIn("o que acontece se ela negar", regras)
        self.assertIn("próxima mensagem", regras)
        for passo in (5, 9):
            self.assertIn("se ela negar", secoes[passo], passo)

    def test_change_junta_e_anuncia_as_alteracoes_em_arquivos_de_regras(self):
        secoes = self.secoes_do_change()
        self.assertIn("numa tarefa só", secoes[6])
        self.assertIn("uma vez", secoes[6])
        aviso = secoes[7][:secoes[7].index("superpowers:subagent-driven-development")]
        self.assertIn("quantos são e em qual tarefa estão juntos", aviso)
        self.assertIn("fora dessa tarefa, avise do mesmo jeito antes de alterar", aviso)
        # Quem edita são os subagents, que leem o protocolo do projeto, não a skill.
        modelo = (KIT / "checks" / "protocol.md").read_text(encoding="utf-8")
        self.assertIn("numa tarefa só", modelo)
        self.assertIn("pare e devolva", modelo)
        self.assertIn("o plano diz qual e por quê", modelo)

    def test_change_avisa_dos_cliques_em_uma_frase_sem_a_lista_hoje_depois(self):
        # Atualizado na 0.2.7 (ADR 0011, achado 1): a lista "hoje/depois" falhou em duas validações e saiu.
        passo7 = self.secoes_do_change()[7]
        aviso = passo7[:passo7.index("superpowers:subagent-driven-development")]
        self.assertIn("Antes de invocar a construção", aviso)
        self.assertIn("em uma frase", aviso)
        self.assertIn("cada arquivo pede um clique dela", aviso)
        self.assertNotIn("Hoje:", self.texto_do_change())
        self.assertNotIn("Depois da mudança:", self.texto_do_change())

    def test_change_usa_o_cabecalho_task_nas_tarefas_do_plano(self):
        passo6 = self.secoes_do_change()[6]
        self.assertIn("`### Task 1: Congelamento do aceite`", passo6)
        self.assertIn("só reconhece a palavra `Task`", passo6)
        self.assertNotIn("### Tarefa 1", passo6)
        # O freeze aceita as duas formas (tests/test_kit_freeze.py).
        self.assertIn("(Task|Tarefa)", (KIT / "checks" / "_lib.py").read_text(encoding="utf-8"))

    def test_change_manda_rodar_scripts_check_antes_de_congelar_na_tarefa_1_do_plano_e_preserva_a_pasta_de_rascunho(self):
        # Quem escreve e congela a primeira tarefa é o subagent, que lê o texto da tarefa em `tasks.md`
        # (passo 6) e o `AGENTS.md` do projeto, não o passo 7. Por isso a frase mora no passo 6 (revisão de 8d7aead, I1).
        secoes = self.secoes_do_change()
        frase = ("A Tarefa 1 roda `scripts/check` antes de `scripts/checks/freeze` e corrige o que ele apontar "
                 "nos testes de aceite: depois de congelado, o teste só muda com reabertura.")
        passo6, passo7 = secoes[6], secoes[7]
        self.assertEqual(passo6.count(frase), 1)
        cabecalho = 'não tiver a palavra "congelamento".'
        self.assertEqual(passo6.index(frase), passo6.index(cabecalho) + len(cabecalho) + 1)
        self.assertNotIn("rode `scripts/check` e corrija", passo7)
        self.assertNotIn("antes de `scripts/checks/freeze`", passo7)
        self.assertIn("A primeira tarefa termina com `scripts/checks/freeze`", passo7)
        self.assertIn("A pasta `.superpowers/`, que o superpowers cria durante a construção, fica onde está: "
                      "o git a ignora, e ela não é apagada", passo7)

    def test_modelo_do_agents_md_manda_rodar_scripts_check_antes_do_freeze_na_primeira_tarefa(self):
        modelo = (KIT / "checks" / "protocol.md").read_text(encoding="utf-8")
        linha = next(l for l in modelo.splitlines() if l.startswith("- A primeira tarefa de todo plano"))
        self.assertLess(linha.index("`scripts/check`"), linha.index("`scripts/checks/freeze`"))
        self.assertLess(linha.index("`scripts/accept`"), linha.index("`scripts/check`"))
        self.assertIn("corrigir o que ele apontar nos testes de aceite", linha)

    def test_skills_citam_o_protocolo_do_projeto_e_nao_o_agents_como_origem(self):
        # O protocolo mora em scripts/checks/protocol.md, importado pelo AGENTS.md; em projeto antigo
        # ele ainda está dentro do AGENTS.md. A skill fala do protocolo, não do arquivo que o carrega.
        pasta = SKILLS / "change"
        texto = "\n".join(p.read_text(encoding="utf-8") for p in sorted(pasta.glob("*.md")))
        for antiga in ("`AGENTS.md` do projeto já fixa", "o `AGENTS.md` do projeto está", "regra do `AGENTS.md`",
                       "o `AGENTS.md` manda"):
            self.assertNotIn(antiga, texto)
        for nova in ("O protocolo do projeto já fixa as respostas de sempre",
                     "Confirme que o protocolo do projeto está no seu contexto",
                     "pela regra do protocolo do projeto",
                     "como o protocolo do projeto manda"):
            self.assertIn(nova, texto)

    def test_change_traz_a_versao_principal_sem_abrir_editor_de_mensagem(self):
        secoes = self.secoes_do_change()
        for passo in (3, 8):
            self.assertIn("`git merge --no-edit origin/main`", secoes[passo], passo)
            self.assertNotIn("git merge origin/main", secoes[passo], passo)
        self.assertIn("não há o que refazer no passo 7", secoes[8])
        self.assertIn("despache o agent de novo e siga", secoes[8])
        self.assertNotIn("e despache o agent de novo e siga", secoes[8])

    def test_change_faz_o_commit_do_plano_e_marca_as_tarefas(self):
        secoes = self.secoes_do_change()
        self.assertIn("git add changes/<id>/tasks.md", secoes[6])
        self.assertIn("marque as caixas", secoes[7])
        # Só a reabertura do congelamento vira tarefa nova; a do gate 1 refaz o plano (passo 6).
        self.assertIn("reabertura do congelamento", secoes[7])
        self.assertIn("reabertura do gate 1", secoes[7])
        self.assertIn("passo 6", secoes[7])

    def trilha_leve(self):
        return (SKILLS / "change" / "leve.md").read_text(encoding="utf-8")

    def test_change_escolhe_a_trilha_na_triagem_e_aponta_a_leve(self):
        triagem = (SKILLS / "change" / "triagem.md").read_text(encoding="utf-8")
        nova = triagem[triagem.index("**Mudança nova.**"):]
        self.assertIn("Leia o arquivo `leve.md`, na mesma pasta deste", nova)
        # A variável da pasta do plugin só é trocada dentro do SKILL.md, não em arquivo lido do disco.
        self.assertNotIn("${CLAUDE_PLUGIN_ROOT}", triagem + self.trilha_leve())
        self.assertNotIn("só existe a trilha feature", triagem)
        # A fundação vem antes de tudo; a pessoa pode trocar a trilha; a dúvida cai no ciclo completo.
        self.assertLess(nova.index("0001-fundacao"), nova.index("leve.md"))
        for trecho in ("a pessoa pode trocar", "Na dúvida", "ciclo completo"):
            self.assertIn(trecho, nova)
        # Plugin novo em projeto com kit antigo: o protocolo do projeto ainda manda tudo pela trilha feature.
        self.assertIn('"Trilha leve"', nova)
        self.assertIn("`/nocode-sdd:update`", nova)
        # A escolha vem antes de reservar o identificador, que a trilha leve não tem.
        self.assertLess(nova.index("leve.md"), nova.index("Reserve o identificador"))

    def test_change_diz_no_topo_que_a_branch_light_segue_a_trilha_leve(self):
        texto = (SKILLS / "change" / "SKILL.md").read_text(encoding="utf-8")
        regras = texto[:texto.index("\n## 1. ")]
        linha = next(l for l in regras.splitlines() if "`leve.md`" in l)
        self.assertIn("`light/`", linha)
        self.assertIn("${CLAUDE_PLUGIN_ROOT}/skills/change/leve.md", linha)
        self.assertIn("os passos 3 a 10 não valem", linha)
        # Pedido novo feito de dentro dessa cópia passa pela triagem.
        self.assertIn("continuar aquele ajuste ou correção", linha)

    def test_trilha_leve_percorre_os_passos_na_ordem(self):
        texto = self.trilha_leve()
        marcos = ("light/<AAAA-MM-DD>-<nome-curto>", "teste que reproduz", "causa", "`scripts/check`", "`scripts/test`",
                  "`scripts/accept`", "funcionando", "Sem o ok da pessoa", "git push -u origin light/",
                  "git switch --detach origin/main")
        posicoes = [texto.index(marco) for marco in marcos]
        self.assertEqual(posicoes, sorted(posicoes))

    def test_trilha_leve_nao_usa_os_gates_nem_o_revisor(self):
        texto = self.trilha_leve()
        for comando in ("scripts/checks/approve", "scripts/checks/freeze", "`nocode-sdd:reviewer`",
                        "`superpowers:writing-plans`"):
            self.assertNotIn(comando, texto)
        self.assertIn("Não invoque `superpowers:brainstorming`", texto)

    def test_trilha_leve_entrega_pela_mesma_lista_da_entrega_completa(self):
        texto = self.trilha_leve()
        self.assertIn("Leia o arquivo `entrega.md`, na mesma pasta deste", texto)
        entrega = (SKILLS / "change" / "entrega.md").read_text(encoding="utf-8")
        # Os números citados na trilha leve têm de continuar apontando para estes itens.
        self.assertIn("dos itens 4 a 7", texto)
        for item in ("4. `gh pr create`", "5. Espere a verificação automática", "6. Tudo verde", "7. Depois do merge"):
            self.assertIn(f"\n{item}", entrega)

    def test_trilha_leve_diz_quando_volta_ao_ciclo_completo(self):
        volta = self.trilha_leve().split("\n## Quando volta ao ciclo completo\n", 1)[1].split("\n## ", 1)[0]
        for trecho in ("comportamento aprovado", "dependência nova", "arquivo de regras", "gh pr close",
                       "git branch -m reference/", "git switch --detach origin/main"):
            self.assertIn(trecho, volta)
        # O ciclo completo também não altera o aceite de mudança entregue: mandar para lá seria um beco sem saída.
        self.assertNotIn("teste de aceite", volta)

    def test_trilha_leve_para_quando_um_teste_de_aceite_teria_de_mudar(self):
        secao = self.trilha_leve().split("\n## Quando um teste de aceite teria de mudar\n", 1)[1]
        self.assertIn("nem pelo ciclo completo", secao)
        self.assertIn("não procure outro jeito", secao)

    def test_trilha_leve_se_retoma_mesmo_sem_copia_isolada(self):
        triagem = (SKILLS / "change" / "triagem.md").read_text(encoding="utf-8")
        abertas = triagem[:triagem.index("**Retomada.**")]
        self.assertIn('git branch -a --list "*light/*"', abertas)
        self.assertIn("gh pr list --head <branch> --state all --json number,state", abertas)
        self.assertIn("git worktree add <pasta> <branch>", self.trilha_leve())

    def test_skills_saem_da_copia_da_trilha_leve_antes_de_criar_a_propria(self):
        for skill in ("profile", "update"):
            texto = (SKILLS / skill / "SKILL.md").read_text(encoding="utf-8")
            self.assertIn("(a branch começa com `change/` ou `light/`, ou a cópia está sem branch)", texto, skill)

    def test_change_desfaz_o_arquivamento_so_pelo_revert(self):
        passo10 = self.secoes_do_change()[10]
        self.assertIn("git revert", passo10)
        self.assertIn("approve reabertura", passo10)
        self.assertIn("git add changes/<id>", self.secoes_do_change()[9])
        self.assertNotIn("git add -A", self.secoes_do_change()[9])

    def test_change_entra_na_copia_pela_ferramenta_nativa(self):
        passo2 = self.secoes_do_change()[2]
        retomar = passo2[passo2.index("Para retomar"):passo2.index("**Retomada.**")]
        self.assertIn("`EnterWorktree`", retomar)
        self.assertIn("`path`", retomar)
        self.assertIn("cd <pasta>", retomar)
        self.assertIn("Daqui em diante, trabalhe e rode todos os comandos dentro dessa cópia", retomar)
        nova = passo2[passo2.index("**Mudança nova.**"):]
        self.assertIn("`ExitWorktree`", nova)
        self.assertLess(nova.index("`ExitWorktree`"), nova.index("crie a cópia isolada como o protocolo do projeto manda"))

    def test_change_preenche_como_rodar_na_fundacao(self):
        self.assertIn('"Como rodar"', self.secoes_do_change()[3])

    def texto_do_profile(self):
        return (SKILLS / "profile" / "SKILL.md").read_text(encoding="utf-8")

    def passos_do_profile(self):
        """Passos numerados do `profile`: número -> texto (o passo 1 vai até o 2, e assim por diante)."""
        partes = re.split(r"^## (\d+)\. ", self.texto_do_profile(), flags=re.M)
        return {int(n): corpo for n, corpo in zip(partes[1::2], partes[2::2])}

    def test_profile_so_roda_por_invocacao_da_pessoa(self):
        campos = frontmatter(SKILLS / "profile" / "SKILL.md")
        self.assertEqual(campos["name"], "profile")
        self.assertEqual(campos["disable-model-invocation"], "true")
        self.assertEqual(campos["argument-hint"], '"[o que você quer ver ou mudar]"')

    def test_profile_percorre_os_passos_na_ordem(self):
        texto = self.texto_do_profile()
        ordem = ["scripts/checks/profile show", "profile/<AAAA-MM-DD>", "scripts/checks/profile questions",
                 "scripts/checks/profile diff", "scripts/checks/profile render", "gh pr create",
                 "gh pr merge --squash"]
        posicoes = [texto.index(t) for t in ordem]
        self.assertEqual(posicoes, sorted(posicoes))
        self.assertEqual(sorted(self.passos_do_profile()), list(range(1, 11)))

    def test_profile_grava_pela_ferramenta_e_nunca_por_redirecionamento(self):
        texto = self.texto_do_profile()
        passo8 = self.passos_do_profile()[8]
        self.assertIn("ferramenta de escrever arquivos", passo8)
        self.assertLess(passo8.index("avis"), passo8.index("ferramenta de escrever arquivos"))
        self.assertNotRegex(texto, r">\s*docs/profile\.toml")
        self.assertNotIn("--data", texto)

    def test_profile_para_quando_a_mudanca_bloquearia_e_nao_grava_sem_aprovacao(self):
        passos = self.passos_do_profile()
        self.assertIn("bloquearia agora", passos[6])
        self.assertIn("pare", passos[6])
        self.assertIn("sem gravar", passos[6])
        self.assertIn("\"sim\"", passos[7])
        self.assertIn("nada é gravado", passos[7])
        # `render` só aparece depois da aprovação: o passo 6 mostra a diferença, não o arquivo.
        self.assertNotIn("profile render", passos[6])
        self.assertNotIn("profile render", passos[7])

    def test_profile_pergunta_do_dado_real_ao_avancar_o_estagio(self):
        passo5 = self.passos_do_profile()[5]
        self.assertIn("dado real", passo5)
        self.assertIn("piloto", passo5)
        self.assertIn("dados de pessoas", passo5)
        self.assertIn("--set dados_reais=true", passo5)
        self.assertIn("--set estagio=", passo5)
        for estagio in ("Rascunho", "Piloto", "Lançado", "Operado"):
            self.assertIn(estagio, passo5)
        self.assertIn("nunca avance", passo5)

    def test_profile_trata_sessao_em_copia_de_mudanca_e_projeto_sem_o_comando(self):
        passos = self.passos_do_profile()
        self.assertIn("scripts/checks/profile", passos[1])
        self.assertIn("atualização do kit", passos[1])
        self.assertIn("pare", passos[1])
        passo4 = passos[4]
        self.assertIn("claude/", passo4)
        self.assertIn("git branch -m", passo4)
        self.assertIn("origin/main", passo4)
        self.assertIn("change/", passo4)
        self.assertIn("`ExitWorktree`", passo4)
        self.assertIn("sem remover a cópia", passo4)
        self.assertIn("superpowers:using-git-worktrees", passo4)

    def test_profile_tem_saida_nos_pontos_de_parada(self):
        passos = self.passos_do_profile()
        texto = self.texto_do_profile()
        self.assertIn("nada: termina aqui, sem criar nada", passos[3])
        self.assertIn("scripts/checks/profile check", texto)
        self.assertIn("Nada muda", passos[6])
        self.assertIn("pare aqui, sem gravar", passos[6])
        self.assertIn("git pull --ff-only", passos[10])
        regras = texto.split("\n## 1. ", 1)[0]
        self.assertIn("de novo fora da área protegida", regras)
        self.assertIn("Nunca procure outro jeito", regras)

    def test_profile_diz_o_que_ficou_quando_para_sem_gravar(self):
        passos = self.passos_do_profile()
        self.assertIn("nada foi gravado nem será entregue", passos[4])
        self.assertIn("a cópia fica onde está, vazia, e será reaproveitada na próxima vez", passos[4])
        self.assertIn("Não remova branches nem cópias", passos[4])
        for n in (6, 7):
            self.assertIn("como diz o passo 4", passos[n])

    def test_profile_procura_mudanca_de_perfil_em_andamento_antes_de_criar(self):
        passo4 = self.passos_do_profile()[4]
        self.assertIn('git branch -a --list "*profile/*"', passo4)
        self.assertIn("git worktree list", passo4)
        self.assertIn("gh pr list --head <branch> --state all --json number,state", passo4)
        self.assertIn("`MERGED`", passo4)
        self.assertIn("retomá-la ou começar outra", passo4)
        self.assertIn("passo 9 ou 10", passo4)
        self.assertIn("a espera do passo 10", passo4)
        self.assertIn("reuse-a em vez de criar outra", passo4)
        self.assertLess(passo4.index('git branch -a --list "*profile/*"'), passo4.index("git branch -m"))
        self.assertLess(passo4.index('git branch -a --list "*profile/*"'), passo4.index("superpowers:using-git-worktrees"))

    def test_ajustes_da_validacao_da_fase_3(self):
        # ADR 0011, achados 2, 3, 4 e 6: o que as sessões do roteiro mostraram que faltava dizer.
        passos = self.passos_do_profile()
        self.assertIn("vale esta regra, não a de renomear", passos[4])
        self.assertIn("Pergunte só o que a pessoa pediu para mudar", passos[5])
        self.assertIn("não couber em nenhuma opção", passos[5])
        self.assertIn("Chame cada regra pelo nome, sem o código", passos[6])
        self.assertIn("Nunca peça à pessoa que rode um comando", self.texto_do_profile())
        self.assertIn("Nunca peça à pessoa que rode um comando", self.texto_do_change())
        self.assertIn("Branches `profile/*` são mudanças de perfil", self.secoes_do_change()[2])
        self.assertIn("não couber em nenhuma opção", self.secoes_do_setup()[3])
        self.assertNotIn("Co-Authored-By", (SKILLS / "setup" / "SKILL.md").read_text(encoding="utf-8"))

    def test_profile_separa_procurar_de_retomar_e_so_conta_branch_profile(self):
        passo4 = self.passos_do_profile()[4]
        procurar = passo4[passo4.index("**Procurar.**"):passo4.index("**Retomar.**")]
        retomar = passo4[passo4.index("**Retomar.**"):passo4.index("- Sessão numa cópia criada")]
        self.assertIn("Só contam branches cujo nome, sem o `remotes/origin/` das remotas, começa com `profile/`", procurar)
        self.assertTrue(procurar.rstrip().endswith("pergunte se quer retomá-la ou começar outra."), procurar[-80:])
        self.assertNotIn("?", procurar)
        self.assertIn("crie a cópia para essa branch, sem criar outra", retomar)
        self.assertIn("reuse-a em vez de criar outra", retomar)
        self.assertIn("`EnterWorktree`", retomar)
        self.assertIn("`path`", retomar)
        self.assertIn("cd <pasta>", retomar)
        self.assertIn("saia dela antes", retomar)
        # Sair da cópia de uma mudança vem antes de criar ou de entrar na cópia (M3 da revisão de 8d7aead).
        self.assertLess(retomar.index("saia dela antes"), retomar.index("crie a cópia para essa branch"))
        self.assertLess(retomar.index("saia dela antes"), retomar.index("`EnterWorktree`"))
        self.assertNotIn("entre nela como no caso seguinte", passo4)

    def test_profile_diz_o_que_vem_depois_de_sem_verificacoes_e_so_fecha_pr_existente(self):
        passo10 = self.passos_do_profile()[10]
        self.assertIn("`gh pr close`, se já houver pull request", passo10)
        self.assertIn("diga à pessoa que a verificação automática não começou, não mescle e pare: "
                      "`/nocode-sdd:profile` de novo retoma a espera", passo10)

    def test_profile_manda_seguir_a_regra_da_ultima_versao_salva_se_o_perfil_ja_estava_danificado(self):
        self.assertIn("siga a regra da última versão salva", self.passos_do_profile()[6])

    def test_profile_so_oferece_adiar_regra_de_componente_quando_a_mudanca_bloquearia(self):
        passo6 = self.passos_do_profile()[6]
        self.assertIn("as saídas que o próprio bloco diz", passo6)
        self.assertIn("`/nocode-sdd:change`", passo6)
        self.assertIn("não avançar o estágio agora", passo6)
        self.assertIn("Só ofereça adiar a regra citada se ela for de componente", passo6)
        self.assertIn("nunca uma de base (`F-base-n`) nem do kit (`K-nn`)", passo6)
        self.assertNotIn("adiar a regra que bloquearia", passo6)
        self.assertIn("nunca as de base (`F-base-n`) nem as do kit (`K-nn`)", self.passos_do_profile()[5])

    def test_profile_retira_adiamento_de_dados_e_exigencia_legal_com_dado_real(self):
        passo5 = self.passos_do_profile()[5]
        self.assertIn("F-priv e F-reg", passo5)
        self.assertIn("só pode ser adiada enquanto não há dado real", passo5)
        self.assertIn("`--retirar <regra>`", passo5)
        self.assertIn("junto com o avanço de estágio", passo5)
        self.assertIn("esse adiamento termina com a mudança", passo5)

    def test_profile_separa_mudanca_recusada_de_perfil_danificado(self):
        passo6 = self.passos_do_profile()[6]
        self.assertIn("recusar a mudança (sai com código 1 ou 2", passo6)
        self.assertIn("nada foi danificado", passo6)
        self.assertIn("só está danificado se o `show` ou o `check` do passo 2", passo6)
        regras = self.texto_do_profile().split("\n## 1. ", 1)[0]
        self.assertIn("git restore --source origin/main -- docs/profile.toml", regras)
        self.assertIn("git fetch origin", regras)
        self.assertIn("será descartado", regras)
        self.assertIn('só restaure com o "sim" dela', regras)
        self.assertNotIn("git restore docs/profile.toml", regras)

    def test_profile_pergunta_a_condicional_quando_a_condicao_passa_a_valer(self):
        passo5 = self.passos_do_profile()[5]
        self.assertIn("passa a valer", passo5)
        self.assertIn("pergunte essa também e passe a resposta no mesmo comando", passo5)
        self.assertIn("se a pessoa completa as respostas de um projeto antigo que já está em piloto ou além "
                      "e guarda dados de pessoas, pergunte também se já existe dado real", passo5)

    def test_profile_numera_o_registro_de_decisao_mesmo_sem_a_pasta(self):
        passo5 = self.passos_do_profile()[5]
        self.assertIn("quatro dígitos", passo5)
        self.assertIn("`0001` quando `docs/adr/` não existe ou está vazia", passo5)
        self.assertIn("a pasta é criada junto com o registro", passo5)

    def test_profile_le_o_perfil_antes_de_gravar(self):
        passo8 = self.passos_do_profile()[8]
        self.assertIn("ferramenta de ler arquivos", passo8)
        self.assertLess(passo8.index("ferramenta de ler arquivos"), passo8.index("ferramenta de escrever arquivos"))

    def test_profile_oferece_duas_saidas_quando_a_entrega_falha_ou_fica_vermelha(self):
        passo10 = self.passos_do_profile()[10]
        self.assertIn("ou se as verificações voltarem vermelhas", passo10)
        self.assertIn("Corrigir e enviar de novo", passo10)
        self.assertIn("é uma mudança para `/nocode-sdd:change`, e a mudança do perfil espera", passo10)
        self.assertIn("Ou desistir", passo10)
        self.assertIn("gh pr close", passo10)
        self.assertIn("a versão principal fica como estava", passo10)
        self.assertIn("Nunca mescle com verificação vermelha", passo10)
        self.assertIn("não mescle", passo10)

    def test_reviewer_recebe_as_regras_do_perfil_e_classifica_pelo_veredito(self):
        secoes = self.secoes_do_reviewer()
        self.assertIn("scripts/checks/profile rules", secoes["O que você roda"])
        confere = secoes["O que você confere"]
        for trecho in ("bloqueia", "avisa", "adiada", "conferida por script", "ainda não se aplica", "/nocode-sdd:profile"):
            self.assertIn(trecho, confere)
        self.assertIn("o projeto inteiro, não só a mudança", confere)
        self.assertIn("três resultados: cumprida, não cumprida ou ainda não se aplica", confere)
        self.assertNotIn("Cumprida", confere)
        self.assertIn("- não cumprida e marcada `bloqueia` é impedimento, mesmo que a mudança não a tenha causado", confere)
        self.assertIn("(as outras o script já conferiu)", confere)
        self.assertIn("não releia o código inteiro a cada mudança", confere)
        self.assertIn("o que o projeto mostra", confere)
        self.assertIn("vai em `## Riscos`, com o estágio a partir do qual passa a bloquear", confere)
        self.assertIn("uma linha em `## Riscos`, com a data até a qual vale", confere)
        self.assertIn("uma linha em `## O que não foi testado`", confere)
        self.assertIn("docs/profile.toml", secoes["O que você lê"])
        self.assertIn("a partir de <estágio ou do primeiro dado real>", secoes["O que você roda"])

    def test_reviewer_trata_o_problema_do_proprio_perfil_como_regra_nao_cumprida(self):
        confere = self.secoes_do_reviewer()["O que você confere"]
        self.assertIn("adiamento vencido", confere)
        self.assertIn("resposta que falta", confere)
        self.assertIn("regra do perfil não cumprida, é impedimento, com a sugestão de a pessoa rodar `/nocode-sdd:profile`", confere)

    def test_reviewer_so_confere_que_o_ci_roda_a_cada_pull_request_na_f_base_2(self):
        secoes = self.secoes_do_reviewer()
        confere = secoes["O que você confere"]
        for trecho in ("Na F-base-2, confira só que as verificações rodam a cada pull request (`.github/workflows/pr.yml`)",
                       "registre isso numa linha em `## O que não foi testado`, nunca como impedimento"):
            self.assertIn(trecho, confere)
        for titulo, corpo in secoes.items():
            if titulo != "O que você confere":
                self.assertNotIn("F-base-2", corpo)

    def test_reviewer_tem_seis_impedimentos_e_os_mesmos_cinco_titulos(self):
        texto = (AGENTS_DIR / "reviewer.md").read_text(encoding="utf-8")
        lista = texto.split("### O que é impedimento\n", 1)[1].split("## O que você nunca faz", 1)[0]
        itens = re.findall(r"^- ", lista, flags=re.MULTILINE)
        self.assertEqual(len(itens), 6)
        self.assertIn("regra do perfil que já bloqueia neste estágio e não está cumprida", lista)
        self.assertIn("perfil alterado dentro da mudança", lista)
        self.assertIn("num dos seis itens", lista)
        self.assertNotIn("quatro", texto)
        titulos = re.findall(r"^## (O que mudou para quem usa|Critérios de aceite|Arquivos sensíveis alterados|Riscos|O que não foi testado)$",
                             texto, flags=re.MULTILINE)
        self.assertEqual(len(titulos), 5)
        modelo = texto.split("```\n", 1)[1].split("```", 1)[0]
        self.assertEqual(re.findall(r"^## .*$", modelo, flags=re.MULTILINE),
                         ["## O que mudou para quem usa", "## Critérios de aceite", "## Arquivos sensíveis alterados",
                          "## Riscos", "## O que não foi testado"])

    def test_reviewer_trata_perfil_alterado_na_mudanca_como_impedimento(self):
        confere = self.secoes_do_reviewer()["O que você confere"]
        self.assertNotIn("difere da versão da `main`", confere)
        self.assertIn("`docs/profile.toml` aparece na lista de arquivos que a branch mudou desde que saiu da `main`", confere)
        self.assertIn("`git diff --stat origin/main...HEAD`", confere)
        self.assertIn("uma mudança de perfil que entrou na `main` depois não conta", confere)
        self.assertIn("O perfil só muda pelo `/nocode-sdd:profile`: alterado dentro da mudança é impedimento", confere)

    def test_reviewer_confere_os_sinais_de_perfil_desatualizado(self):
        confere = self.secoes_do_reviewer()["O que você confere"]
        for sinal in ("coluna com cara de dado pessoal e o perfil sem `F-priv`",
                      "cadastro público e o perfil sem `F-auth`",
                      "biblioteca de IA e o perfil sem `F-llm`",
                      "biblioteca de pagamento e o perfil sem `F-money`",
                      "dado real guardado com `dados_reais = false`"):
            self.assertIn(sinal, confere)
        self.assertIn("Cada sinal vai em `## Riscos`, com a sugestão de a pessoa rodar `/nocode-sdd:profile`", confere)
        self.assertIn("Você avisa; a pessoa decide", confere)

    def test_reviewer_e_change_seguem_sem_o_comando_em_projeto_antigo(self):
        roda = self.secoes_do_reviewer()["O que você roda"]
        self.assertIn("Se `scripts/checks/profile` não existir (projeto preparado antes das regras do perfil)", roda)
        self.assertIn("diga isso em `## Riscos` e siga sem as conferências do perfil", roda)
        passo3 = self.secoes_do_change()[3]
        self.assertIn("Se `scripts/checks/profile` não existir (projeto preparado antes das regras do perfil), siga sem as regras", passo3)

    def test_change_le_as_regras_na_descoberta(self):
        passo3 = self.secoes_do_change()[3]
        self.assertIn("scripts/checks/profile rules", passo3)
        self.assertIn("leve as regras para o design", passo3)
        self.assertIn("contradiz uma resposta do perfil", passo3)
        self.assertIn("sugira `/nocode-sdd:profile` antes de seguir", passo3)
        self.assertLess(passo3.index("Antes da conversa, rode `scripts/checks/profile rules`"),
                        passo3.index("invoque `superpowers:brainstorming`"))
        self.assertIn("traga-a para esta cópia com `git fetch origin` e `git merge --no-edit origin/main`, e rode `scripts/checks/profile rules` de novo antes de seguir", passo3)
        self.assertNotIn("`docs/profile.toml`", self.secoes_do_change()[6].split("o plano junta", 1)[0])
        self.assertIn("O perfil só muda pelo `/nocode-sdd:profile`", self.secoes_do_change()[6])
        passo8 = self.secoes_do_change()[8]
        self.assertIn("traga-a para esta cópia com `git fetch origin` e `git merge --no-edit origin/main`, despache o agent de novo", passo8)
        self.assertIn("Regra do perfil não cumprida volta ao passo 7 como qualquer impedimento", passo8)
        self.assertIn("o caminho é `/nocode-sdd:profile`", passo8)
        self.assertIn("nunca altera `docs/profile.toml`", passo8)

    def texto_do_status(self):
        return (SKILLS / "status" / "SKILL.md").read_text(encoding="utf-8")

    def passos_do_status(self):
        partes = re.split(r"^## (\d+)\. ", self.texto_do_status(), flags=re.M)
        return {int(n): corpo for n, corpo in zip(partes[1::2], partes[2::2])}

    def test_status_continua_podendo_ser_invocada_pelo_agente(self):
        campos = frontmatter(SKILLS / "status" / "SKILL.md")
        self.assertEqual(campos["name"], "status")
        self.assertNotIn("disable-model-invocation", campos)

    def test_status_roda_o_script_com_o_id_da_sessao(self):
        passos = self.passos_do_status()
        self.assertEqual(sorted(passos), [1, 2, 3])
        self.assertIn("scripts/status --sessao ${CLAUDE_SESSION_ID}", passos[1])
        self.assertIn("de novo fora da área protegida", self.texto_do_status().split("\n## 1. ", 1)[0])
        self.assertIn("não consultei", passos[1])
        self.assertIn("fora da área protegida", passos[1])

    def test_status_trata_projeto_anterior_e_pasta_que_nao_e_projeto(self):
        passo1 = self.passos_do_status()[1]
        self.assertIn("`AGENTS.md`", passo1)
        self.assertIn("scripts/checks/guard", passo1)
        self.assertIn("/nocode-sdd:update", passo1)
        self.assertIn("/nocode-sdd:setup", passo1)
        self.assertIn("pasta vazia", passo1)

    def test_status_compara_a_versao_instalada_com_a_publicada(self):
        passo2 = self.passos_do_status()[2]
        self.assertIn("claude plugin list --json", passo2)
        self.assertIn("superpowers", passo2)
        self.assertIn('"${CLAUDE_PLUGIN_ROOT}/scripts/published-version"', passo2)
        self.assertIn("/nocode-sdd:update", passo2)
        self.assertIn("não comparou", passo2)

    def test_status_tenta_a_versao_publicada_de_novo_fora_da_area_protegida(self):
        passo2 = self.passos_do_status()[2]
        self.assertIn("de novo fora da área protegida", passo2)
        self.assertIn("sem apontar causa", passo2)

    def test_status_diz_como_comparar_as_versoes(self):
        passo2 = self.passos_do_status()[2]
        self.assertIn("número a número", passo2)
        self.assertIn("0.2.12", passo2)
        self.assertIn("não como texto", passo2)

    def test_status_diz_o_que_as_verificacoes_cobrem_e_o_que_sao_avisos(self):
        passo3 = self.passos_do_status()[3]
        self.assertIn("não rodam os comandos do projeto", passo3)
        self.assertIn("os testes não foram rodados pelo status", passo3)
        self.assertIn("não quer dizer que os testes passam", passo3)
        self.assertIn("começam por `AVISO:`", passo3)
        self.assertIn("não reprovam", passo3)

    def test_status_trata_erro_de_uso_e_nao_cita_sem_rede(self):
        passo1 = self.passos_do_status()[1]
        self.assertIn("saída 2", passo1)
        self.assertIn("sem `--sessao`", passo1)
        self.assertIn("protocolo foi carregado nesta sessão", passo1)
        self.assertNotIn("--sem-rede", self.texto_do_status())

    def test_status_nomeia_o_caso_de_pasta_que_nao_e_projeto(self):
        passo1 = self.passos_do_status()[1]
        self.assertNotIn("trate como o caso acima", passo1)
        self.assertIn("saída 1", passo1)
        self.assertIn("não é um projeto NoCode SDD", passo1)

    def test_status_so_para_na_pasta_que_nao_e_projeto(self):
        passo1 = self.passos_do_status()[1]
        self.assertNotIn("Em qualquer dos dois casos, pare aqui", passo1)
        self.assertIn("siga para o passo 2", passo1)

    def test_status_nao_inventa_e_poe_primeiro_o_que_pede_atencao(self):
        passo3 = self.passos_do_status()[3]
        minusculo = passo3.lower()
        atencao = minusculo.index("o que pede a atenção")
        situacao = minusculo.index("a situação:")
        proximo = minusculo.index("o próximo passo,")
        self.assertLess(atencao, situacao)
        self.assertLess(situacao, proximo)
        self.assertIn("gitleaks", passo3)
        self.assertIn("recomendação", passo3)
        self.assertIn("Não invente", passo3)
        self.assertIn("identificadores de regra", passo3)
        self.assertIn("nomes de branch", passo3)

    def test_setup_aponta_o_status_no_encerramento(self):
        passo8 = (SKILLS / "setup" / "SKILL.md").read_text(encoding="utf-8").split("\n## 8. ", 1)[1]
        self.assertIn("/nocode-sdd:status", passo8)
        self.assertIn("proteções estão ligadas", passo8)

    def test_profile_descricao_diz_que_so_roda_quando_a_pessoa_invoca(self):
        descricao = frontmatter(SKILLS / "profile" / "SKILL.md")["description"]
        self.assertIn("Só roda quando a pessoa invoca.", descricao)

    def texto_do_update(self):
        return (SKILLS / "update" / "SKILL.md").read_text(encoding="utf-8")

    def passos_do_update(self):
        partes = re.split(r"^## (\d+)\. ", self.texto_do_update(), flags=re.M)
        return {int(n): corpo for n, corpo in zip(partes[1::2], partes[2::2])}

    def test_update_so_roda_por_invocacao_da_pessoa(self):
        campos = frontmatter(SKILLS / "update" / "SKILL.md")
        self.assertEqual(campos["name"], "update")
        self.assertEqual(campos["disable-model-invocation"], "true")
        self.assertIn("Só roda quando a pessoa invoca.", campos["description"])
        self.assertIn("plugin", campos["description"])
        self.assertIn("proteções", campos["description"])
        self.assertLess(len(self.texto_do_update().encode("utf-8")), 20000)

    def test_update_percorre_os_passos_na_ordem(self):
        texto = self.texto_do_update()
        ordem = ["claude plugin marketplace update nocode-sdd", "claude plugin update nocode-sdd@nocode-sdd",
                 "kit-update\" plan", "kit/<versão", "kit-update\" apply", "kit-update\" settings",
                 ".claude/settings.json", "scripts/check", "gh pr create", "gh pr merge --squash"]
        posicoes = [texto.index(t) for t in ordem]
        self.assertEqual(posicoes, sorted(posicoes))
        self.assertEqual(sorted(self.passos_do_update()), list(range(1, 12)))

    def test_update_confere_as_pre_condicoes(self):
        passo1 = self.passos_do_update()[1]
        self.assertIn("docs/profile.toml", passo1)
        self.assertIn("/nocode-sdd:setup", passo1)
        self.assertIn("GitHub", passo1)
        self.assertIn("pare", passo1)

    def test_update_para_e_pede_sessao_nova_quando_o_plugin_mudou(self):
        passo2 = self.passos_do_update()[2]
        self.assertIn("sessão nova", passo2)
        self.assertIn("`/nocode-sdd:update` de novo", passo2)
        self.assertIn("pare", passo2)
        self.assertLess(passo2.index("claude plugin marketplace update"), passo2.index("claude plugin update"))

    def test_update_termina_sem_criar_nada_quando_nada_muda(self):
        passo3 = self.passos_do_update()[3]
        self.assertIn("git fetch origin", passo3)
        self.assertIn("`Nada muda.`", passo3)
        self.assertIn("já está em dia", passo3)
        self.assertIn("sem criar nada", passo3)
        self.assertNotIn("kit-update\" apply", passo3)

    def test_update_repassa_o_que_a_atualizacao_traz_e_os_alterados_a_mao(self):
        passo5 = self.passos_do_update()[5]
        self.assertIn("O que esta atualização traz", passo5)
        self.assertIn("como está", passo5)
        self.assertIn("quantos arquivos", passo5)
        self.assertIn("Alterados à mão", passo5)
        self.assertIn("serão substituídos", passo5)
        self.assertIn("(será removido)", passo5)

    def test_update_diz_o_que_fazer_com_as_saidas_1_e_3_do_kit_update(self):
        texto = self.texto_do_update()
        regras = texto.split("\n## 1. ", 1)[0]
        self.assertIn("saída 1", regras)
        self.assertIn("repasse a frase", regras)
        self.assertIn("saída 3", self.passos_do_update()[7])
        self.assertIn("git restore .", self.passos_do_update()[7])
        self.assertIn("instalar o `uv`", self.passos_do_update()[7])

    def test_update_nao_aplica_sem_o_sim_e_roda_o_apply_sozinho_dentro_da_area_protegida(self):
        passos = self.passos_do_update()
        self.assertIn("\"sim\"", passos[6])
        self.assertIn("nada é aplicado", passos[6])
        for n in (3, 4, 5, 6):
            self.assertNotIn("kit-update\" apply", passos[n])
        passo7 = passos[7]
        self.assertIn("confirmação", passo7)
        self.assertIn("nada muda", passo7)
        self.assertIn("sozinho", passo7)
        self.assertIn("dentro da área protegida", passo7)
        for proibido in ("`cd`", "`&&`", "pipe", "redirecionamento"):
            self.assertIn(proibido, passo7)
        self.assertLess(passo7.index("confirmação"), passo7.index("kit-update\" apply"))

    def test_update_termina_quando_a_confirmacao_do_apply_e_negada(self):
        passo7 = self.passos_do_update()[7]
        negada = passo7[passo7.index("Confirmação negada"):]
        self.assertIn("nada foi gravado", negada)
        self.assertIn("termine", negada)

    def test_update_liga_os_hooks_depois_do_apply_e_antes_de_gravar_o_settings(self):
        texto = self.texto_do_update()
        liga = "git config core.hooksPath .githooks"
        passo7 = self.passos_do_update()[7]
        self.assertIn(liga, passo7)
        self.assertNotIn(liga, self.passos_do_update()[9])
        self.assertLess(passo7.index("kit-update\" apply"), passo7.index(liga))
        self.assertLess(texto.rindex(liga), texto.index("kit-update\" settings"))

    def test_update_grava_o_settings_pela_ferramenta_de_arquivos(self):
        texto = self.texto_do_update()
        passo8 = self.passos_do_update()[8]
        self.assertIn("Falta", passo8)
        self.assertIn("ferramenta de escrever arquivos", passo8)
        self.assertIn("inteira e sem alterar", passo8)
        self.assertLess(passo8.index("avise"), passo8.index("ferramenta de escrever arquivos"))
        self.assertNotRegex(texto, r">\s*\.claude/settings\.json")
        self.assertNotRegex(texto, r">\s*AGENTS\.md")

    def test_update_desfaz_so_dentro_da_copia_quando_uma_confirmacao_seguinte_e_negada(self):
        passo8 = self.passos_do_update()[8]
        self.assertIn("`git restore .`", passo8)
        self.assertIn("`git clean -fd`", passo8)
        self.assertIn("só dentro da cópia da atualização", passo8)
        self.assertIn("nada mudou", passo8)

    def test_update_trata_agents_alterado_e_verificacao_nova_que_reprova(self):
        passos = self.passos_do_update()
        self.assertIn("kit-update\" agents", passos[8])
        self.assertIn("o que for do projeto", passos[8])
        passo9 = passos[9]
        self.assertIn("scripts/check", passo9)
        self.assertIn("duas saídas", passo9)
        self.assertIn("no mesmo pull request", passo9)
        self.assertIn("/nocode-sdd:change", passo9)
        self.assertIn("desfaça a atualização", passo9)

    def test_update_entrega_como_o_profile_e_nunca_mescla_com_verificacao_vermelha(self):
        passo10 = self.passos_do_update()[10]
        for trecho in ("git push -u origin kit/<versão nova>", "gh pr create", "gh pr checks --watch",
                       "gh pr merge --squash", "git pull --ff-only",
                       "`/nocode-sdd:update` de novo retoma a espera"):
            self.assertIn(trecho, passo10)
        self.assertIn("Nunca mescle com verificação vermelha", passo10)
        self.assertIn("sessão nova", self.passos_do_update()[11])

    def test_update_prepara_a_copia_como_o_profile(self):
        passo4 = self.passos_do_update()[4]
        for trecho in ('git branch -a --list "*kit/*"', "git worktree list", "gh pr list --head <branch> --state all --json number,state",
                       "`MERGED`", "git branch -m kit/<versão nova>", "`ExitWorktree`", "superpowers:using-git-worktrees",
                       "origin/main"):
            self.assertIn(trecho, passo4)
        self.assertLess(passo4.index('git branch -a --list "*kit/*"'), passo4.index("git branch -m"))

    def test_skills_de_entrega_dizem_o_que_fazer_com_segredo_em_commit_anterior(self):
        for nome in ("change/entrega.md", "profile/SKILL.md", "update/SKILL.md"):
            texto = (SKILLS / nome).read_text(encoding="utf-8")
            self.assertIn("já foi enviado ao GitHub", texto, nome)
            self.assertIn("o valor precisa ser trocado", texto, nome)
            self.assertIn("um commit só", texto, nome)
            self.assertIn("git push --force-with-lease", texto, nome)
            self.assertIn("Nunca crie `.gitleaks.toml` nem `.gitleaksignore`", texto, nome)
            self.assertLess(texto.index("o valor precisa ser trocado"), texto.index("git push --force-with-lease"), nome)

    def test_skills_de_entrega_voltam_a_espera_e_avisam_que_a_branch_foi_refeita(self):
        paragrafos = []
        for nome in ("change/entrega.md", "profile/SKILL.md", "update/SKILL.md"):
            texto = (SKILLS / nome).read_text(encoding="utf-8")
            paragrafo = next(p for p in texto.split("\n\n") if p.startswith("Se a verificação de segredos reprovar"))
            paragrafos.append(paragrafo)
            self.assertIn("reset --soft", paragrafo, nome)
            self.assertIn("merge-base", paragrafo, nome)
            depois = paragrafo[paragrafo.index("git push --force-with-lease"):]
            self.assertIn("volte à espera da verificação automática", depois, nome)
            self.assertIn("foi refeita com um commit só", depois, nome)
            self.assertLess(depois.index("volte à espera"), depois.index("Nunca crie"), nome)
        self.assertEqual(len(set(paragrafos)), 1)

    def test_update_so_encerra_com_nada_muda_quando_nao_ha_o_que_entregar(self):
        passos = self.passos_do_update()
        nada = passos[5][passos[5].index("começa por `Nada muda.`"):]
        for trecho in ("git status --porcelain", "git log origin/main..HEAD", "gh pr list --head", "MERGED", "por entregar"):
            self.assertIn(trecho, nada)
        self.assertLess(nada.index("git status --porcelain"), nada.index("já está em dia"))
        self.assertLess(nada.index("gh pr list --head"), nada.index("já está em dia"))
        self.assertIn("passo 9", nada)
        self.assertIn("passo 10", nada)
        self.assertIn("por entregar", passos[4][passos[4].index("**Retomar.**"):])
        self.assertIn("a próxima vez", passos[10][passos[10].index("desistir"):])

    def test_update_confere_onde_esta_uma_vez_e_cita_antes_de_gravar_entregar_e_desfazer(self):
        passos = self.passos_do_update()
        regras = self.texto_do_update().split("\n## 1. ", 1)[0]
        conferencia = regras[regras.index("Conferência de lugar"):]
        conferencia = conferencia[:conferencia.index("\n- ")] if "\n- " in conferencia else conferencia
        for trecho in ("git rev-parse --show-toplevel", "git branch --show-current", "`kit/`", "não rode o comando",
                       "a atualização não foi aplicada", "`git restore .`", "`git clean -fd`", "`git add -A`"):
            self.assertIn(trecho, conferencia)
        for n, comando in ((7, 'kit-update" apply'), (8, "git restore ."), (9, "git restore ."), (10, "git add -A")):
            passo = passos[n]
            self.assertIn("conferência de lugar", passo, n)
            self.assertLess(passo.index("conferência de lugar"), passo.index(comando), n)
        self.assertNotIn("git rev-parse --show-toplevel", passos[7].replace(conferencia, ""))

    def test_update_para_quando_o_plugin_carregado_e_mais_velho_que_o_instalado(self):
        passo2 = self.passos_do_update()[2]
        depois = passo2[passo2.index("claude plugin update"):]
        self.assertIn("claude plugin list --json", depois)
        self.assertIn('"${CLAUDE_PLUGIN_ROOT}/.claude-plugin/plugin.json"', depois)
        self.assertIn("mais velha", depois)
        self.assertIn("mais nova", depois)
        self.assertIn("pasta de desenvolvimento", depois)
        self.assertNotIn("diferente", depois)
        self.assertIn("sessão nova", depois)
        self.assertIn("pare", depois)
        self.assertLess(depois.index("plugin.json"), depois.index("sessão nova"))

    def linhas_do_kit_update(self, texto):
        achados = re.findall(r'"\$\{CLAUDE_PLUGIN_ROOT\}/scripts/kit-update" (plan|apply|settings|agents) --dest (\.|<[^>]+>)', texto)
        return achados

    def decisao_do_hook(self, comando, modo="default"):
        """Entrega o comando ao `hooks/pre-bash` do plugin, como o aplicativo faz. Devolve a decisão ou None."""
        with tempfile.TemporaryDirectory() as tmp:
            evento = json.dumps({"hook_event_name": "PreToolUse", "tool_name": "Bash", "permission_mode": modo,
                                 "cwd": str(Path(tmp).resolve()), "tool_input": {"command": comando}})
            processo = subprocess.run(["sh", str(PLUGIN / "hooks" / "pre-bash")], input=evento, capture_output=True,
                                      text=True, cwd=tmp, env={**os.environ, "CLAUDE_PLUGIN_ROOT": str(PLUGIN)})
        self.assertEqual(processo.returncode, 0, processo.stderr)
        if not processo.stdout.strip():
            return None
        return json.loads(processo.stdout)["hookSpecificOutput"]["permissionDecision"]

    def test_update_manda_os_comandos_do_kit_update_na_forma_que_o_hook_aceita(self):
        passos = self.passos_do_update()
        passo7, passo8 = passos[7], passos[8]
        for trecho in ("por extenso", "entre aspas", "primeira palavra", "sem variável", "`sh`", "`uv run`", "`cd`",
                       "`&&`", "pipe", "redirecionamento", "sem mais nada na linha", "negada pelo aplicativo"):
            self.assertIn(trecho, passo7)
        for n in (3, 5):
            self.assertIn("sem `~` nem variável" if n == 3 else "kit-update\" plan --dest .", passos[n])
        self.assertIn("sem `~` nem variável", self.passos_do_status()[2])
        self.assertNotIn("chamado como no passo 7", passo8)
        # As linhas reais da skill, com o caminho do plugin no lugar da variável, passam pelo hook de verdade.
        linhas = {}
        for n in (3, 5, 7, 8):
            for verbo, dest in self.linhas_do_kit_update(passos[n]):
                linhas[verbo] = (n, dest)
        for n, passo in ((7, passo7), (8, passo8)):
            for linha in passo.splitlines():
                if linha.startswith('"${CLAUDE_PLUGIN_ROOT}'):
                    self.assertRegex(linha, r'^"\$\{CLAUDE_PLUGIN_ROOT\}/scripts/kit-update" (apply|settings|agents) --dest \.$')
        self.assertEqual(sorted(linhas), ["agents", "apply", "plan", "settings"])
        for verbo, (n, dest) in linhas.items():
            if dest.startswith("<"):
                dest = "/tmp/projeto-principal"
            comando = f'"{PLUGIN}/scripts/kit-update" {verbo} --dest {dest}'
            self.assertEqual(self.decisao_do_hook(comando), "ask" if verbo == "apply" else None, comando)
        for linha in self.linhas_do_kit_update(self.texto_do_status()):
            comando = f'"{PLUGIN}/scripts/kit-update" {linha[0]} --dest /tmp/projeto-principal'
            self.assertIsNone(self.decisao_do_hook(comando), comando)

    def test_update_repassa_a_negacao_que_nao_e_da_pessoa_sem_tentar_outra_forma(self):
        passo7 = self.passos_do_update()[7]
        nega = passo7[passo7.index("sem ter perguntado"):]
        for trecho in ("o comando roda sozinho", "modo de permissão", "falta o `uv`", "não é decisão da pessoa",
                       "palavras simples", "pare", "sem tentar outra forma", "exceção"):
            self.assertIn(trecho, nega)
        self.assertLess(passo7.index("kit-update\" apply"), passo7.index("sem ter perguntado"))
        self.assertLess(passo7.index("sem ter perguntado"), passo7.index("Confirmação negada"))

    def test_update_so_encerra_na_previa_com_a_pasta_principal_em_dia(self):
        passo3 = self.passos_do_update()[3]
        for trecho in ("`main`", "git status --porcelain", "igual a `origin/main`", "passo 4", "decide"):
            self.assertIn(trecho, passo3)
        self.assertLess(passo3.index("igual a `origin/main`"), passo3.index("já está em dia"))
        self.assertLess(passo3.index("já está em dia"), passo3.index("passo 4"))

    def test_update_e_status_so_leem_nada_muda_como_primeira_linha(self):
        passos = self.passos_do_update()
        for n in (3, 5):
            self.assertIn("começa por `Nada muda.`", passos[n])
            self.assertIn("Arquivos que não são do kit", passos[n])
        status2 = self.passos_do_status()[2]
        self.assertIn("começar por `Nada muda.`", status2)
        self.assertIn("Arquivos que não são do kit", status2)

    def test_status_roda_a_previa_da_atualizacao_sozinha_na_linha(self):
        # Achado da validação da fase 4: o agente somou `; echo "exit=$?"` à prévia e o hook do
        # plugin negou o comando; a pessoa viu "1 bloqueada" sem explicação.
        status2 = self.passos_do_status()[2]
        self.assertIn("sozinho na linha", status2)
        self.assertLess(status2.index('kit-update" plan'), status2.index("sozinho na linha"))
        self.assertLess(status2.index("sozinho na linha"), status2.index("começar por `Nada muda.`"))

    def test_update_religa_os_hooks_ao_retomar_depois_de_trocar_ou_entrar_na_copia(self):
        passo4 = self.passos_do_update()[4]
        retomar = passo4[passo4.index("**Retomar.**"):passo4.index("**Criar.**")]
        liga = "git config core.hooksPath .githooks"
        self.assertIn(liga, retomar)
        self.assertLess(retomar.index("`git switch <branch>`"), retomar.index("`EnterWorktree`"))
        self.assertLess(retomar.index("`git switch <branch>`"), retomar.index(liga))
        self.assertLess(retomar.index("`EnterWorktree`"), retomar.index(liga))
        self.assertLess(retomar.index(liga), retomar.index("Rode o passo 5"))
        self.assertNotIn("não vem junto com a cópia", passo4)
        self.assertIn("repositório inteiro", retomar)
        self.assertIn("rodar de novo não faz mal", retomar)

    def test_update_usa_outro_nome_quando_a_branch_da_versao_ja_existe_e_nao_e_para_retomar(self):
        passo4 = self.passos_do_update()[4]
        self.assertIn("kit/<versão nova>-<AAAA-MM-DD>", passo4)
        self.assertIn("`-2`", passo4)
        self.assertIn("`-3`", passo4)
        trecho = passo4[passo4.index("kit/<versão nova>-<AAAA-MM-DD>") - 700:passo4.index("kit/<versão nova>-<AAAA-MM-DD>")]
        for t in ("já existe", "mesclado", "começar outra"):
            self.assertIn(t, trecho)
        self.assertLess(passo4.index("kit/<versão nova>-<AAAA-MM-DD>"), passo4.index("git branch -m"))

    def test_update_remove_a_copia_e_a_branch_vazias_antes_de_dizer_que_esta_em_dia(self):
        passos = self.passos_do_update()
        nada = passos[5][passos[5].index("começa por `Nada muda.`"):]
        em_dia = nada.index("já está em dia")
        for trecho in ("git worktree remove", "git branch -d", "recusar", "não insista"):
            self.assertIn(trecho, nada)
            self.assertLess(nada.index(trecho), em_dia, trecho)
        self.assertLess(nada.index("git worktree remove"), nada.index("git branch -d"))
        self.assertLess(nada.index("`ExitWorktree`"), nada.index("git worktree remove"))
        self.assertNotIn("git branch -D", self.texto_do_update())
        final4 = passos[4][passos[4].index("Se a conversa terminar"):]
        self.assertIn("Não remova branches nem cópias", final4)
        self.assertIn("passo 5", final4)

    def test_update_vai_direto_ao_passo_8_quando_o_kit_do_projeto_ja_e_o_da_atualizacao(self):
        passo5 = self.passos_do_update()[5]
        trecho = passo5[passo5.index("Se a saída não começa por `Nada muda.`, mas"):]
        trecho = trecho[:trecho.index("\n\n")]
        for t in ("Versões", "carimbo", "Ligações das proteções", "AGENTS.md", "passo 8", "sem nova aprovação",
                  "novo `apply`", "Arquivos que não são do kit", "Entradas do carimbo ignoradas", "não entram"):
            self.assertIn(t, trecho)
        self.assertLess(trecho.index("passo 8"), trecho.index("sem nova aprovação"))
        # o critério e a versão do carimbo, não só a lista de blocos: projeto ainda não aplicado fica de fora
        self.assertNotIn("só traz", passo5)
        self.assertIn("passo 5", self.passos_do_update()[8][:600])

    def test_update_so_remove_a_copia_que_criou_e_so_apaga_branch_kit(self):
        passos = self.passos_do_update()
        nada = passos[5][passos[5].index("começa por `Nada muda.`"):]
        self.assertIn("nunca a pasta em que a sessão começou", nada)
        self.assertLess(nada.index("nunca a pasta em que a sessão começou"), nada.index("git worktree remove"))
        depois = nada[nada.index("git branch -d"):]
        self.assertIn("começa por `kit/`", depois[:160])

    def test_update_cita_a_conferencia_de_lugar_antes_do_reset_e_do_envio_forcado_do_segredo(self):
        passo10 = self.passos_do_update()[10]
        segredo = passo10.index("Se a verificação de segredos reprovar")
        antes = passo10[:segredo].rstrip().split("\n\n")[-1]
        for t in ("conferência de lugar", "git reset --soft", "envio forçado"):
            self.assertIn(t, antes)

    def test_update_encerra_sem_o_bloco_de_novidades_na_retomada_que_dizia_nada_muda(self):
        passo11 = self.passos_do_update()[11]
        self.assertIn("O que esta atualização traz", passo11)
        self.assertIn("`Nada muda.`", passo11)
        self.assertIn("não existe", passo11)
        self.assertIn("descrição do pull request", passo11)
        self.assertIn("versão do kit", passo11)

    def test_update_diz_onde_instalar_o_uv_e_mostra_o_codigo_do_gh(self):
        passo7 = self.passos_do_update()[7]
        uv = passo7[passo7.index("Quando falta o `uv`"):]
        uv = uv[:uv.index("Siga quando")]
        self.assertIn("painel Terminal", uv)
        self.assertIn("comando que a mensagem traz", uv)
        passo10 = self.passos_do_update()[10]
        refresh = passo10[passo10.index("gh auth refresh -s workflow"):]
        self.assertIn("código", refresh[:400])
        self.assertIn("digita no navegador", refresh[:400])

    def test_update_escreve_o_dest_e_os_caminhos_na_forma_do_hook_e_grava_com_o_caminho_completo(self):
        passos = self.passos_do_update()
        passo7 = passos[7]
        for t in ("`--dest .`", "aspas simples", "letras, dígitos e `/ . _ -`"):
            self.assertIn(t, passo7)
        passo8 = passos[8]
        self.assertIn("caminho completo da cópia", passo8)
        self.assertLess(passo8.index("caminho completo da cópia"), passo8.index("ferramenta de escrever arquivos"))
        self.assertIn("aspas simples", passos[3])

    def test_update_e_status_tratam_link_simbolico_e_apply_fora_de_kit_como_saida_1(self):
        regras = self.texto_do_update().split("\n## 1. ", 1)[0]
        saida1 = regras[regras.index("Na saída 1"):]
        for t in ("link simbólico", "fora de uma branch `kit/`"):
            self.assertIn(t, saida1)
        self.assertIn("link simbólico", self.passos_do_status()[2])

    def test_update_a_linha_com_caminho_de_pasta_com_espaco_e_parenteses_passa_pelo_hook(self):
        dest = "'/tmp/Meu Projeto (v2) & [a]'"
        for verbo in ("plan", "apply", "settings", "agents"):
            comando = f'"{PLUGIN}/scripts/kit-update" {verbo} --dest {dest}'
            self.assertEqual(self.decisao_do_hook(comando), "ask" if verbo == "apply" else None, comando)
        sem_aspas = f'"{PLUGIN}/scripts/kit-update" apply --dest /tmp/Meu Projeto (v2)'
        self.assertEqual(self.decisao_do_hook(sem_aspas), "deny")

    def test_update_avisa_do_que_sai_e_do_que_fica_no_agents_e_so_diz_que_pode_haver_confirmacao(self):
        passo8 = self.passos_do_update()[8]
        self.assertNotIn("vem mais uma confirmação", passo8)
        self.assertEqual(passo8.count("o aplicativo pode pedir mais uma confirmação"), 2)
        agents = passo8[passo8.index("**Instruções do agente"):]
        for trecho in ("o que sai", "o que fica", "o texto antigo do protocolo", "o título, o propósito e o que é do projeto"):
            self.assertIn(trecho, agents)
        self.assertLess(agents.index("o que fica"), agents.index("ferramenta de escrever arquivos"))

    def test_update_pede_o_sim_antes_de_autorizar_o_envio_do_arquivo_de_workflow(self):
        passo10 = self.passos_do_update()[10]
        workflow = passo10[passo10.index("permissão `workflow`"):]
        self.assertIn("git push", passo10[:passo10.index("permissão `workflow`")])
        self.assertLess(workflow.index("\"sim\""), workflow.index("gh auth refresh -s workflow"))
        self.assertIn("abre o navegador", workflow)
        self.assertIn("tente o envio de novo", workflow)

    def test_novidades_estao_em_linguagem_de_negocio(self):
        dados = tomllib.loads((KIT / "novidades.toml").read_text(encoding="utf-8"))
        self.assertEqual(len(dados["versao"]), 13)
        for versao in dados["versao"]:
            texto = versao["texto"]
            for proibido in ("scripts/", ".md", ".toml", "`"):
                self.assertNotIn(proibido, texto, versao["numero"])
            self.assertIsNone(re.search(r"\b(guard|commit|carimbo)\b|\bCI\b", texto, re.I), versao["numero"])

    def test_status_diz_quando_ha_atualizacao_das_protecoes(self):
        passo2 = self.passos_do_status()[2]
        self.assertIn('"${CLAUDE_PLUGIN_ROOT}/scripts/kit-update" plan --dest', passo2)
        self.assertIn("`Nada muda.`", passo2)
        self.assertIn("atualização das proteções", passo2)
        self.assertIn("saída 1", passo2)
        self.assertIn("pasta principal", passo2)

    def test_profile_aponta_o_update_para_projeto_sem_o_comando(self):
        passo1 = self.passos_do_profile()[1]
        self.assertIn("`/nocode-sdd:update`", passo1)
        self.assertNotIn("que ainda não existe", passo1)

    def test_reviewer_lista_o_marcador_de_segredo_em_riscos(self):
        confere = self.secoes_do_reviewer()["O que você confere"]
        self.assertIn("`gitleaks:allow`", confere)
        self.assertIn("entra em `## Riscos`, com o arquivo", confere)

    def test_reviewer_explica_o_marcador_de_segredo_fora_da_condicao_de_quem_usa_o_produto(self):
        item5 = next(l for l in self.secoes_do_reviewer()["O que você confere"].splitlines() if l.startswith("5. "))
        condicao, marcador = item5.split("Independentemente da condição acima,", 1)
        self.assertIn("aponte só violação que afeta quem usa o produto", condicao)
        self.assertNotIn("gitleaks:allow", condicao)
        self.assertIn("`gitleaks:allow`", marcador)
        self.assertIn("um trecho que a varredura de segredos foi instruída a ignorar", marcador)
        self.assertIn("palavras simples", marcador)


def constante(path, nome):
    """Valor literal de uma constante de nível de módulo de um script do kit, sem importá-lo."""
    for node in ast.parse(path.read_text(encoding="utf-8")).body:
        if isinstance(node, ast.Assign) and any(getattr(t, "id", None) == nome for t in node.targets):
            valor = node.value
            if isinstance(valor, ast.Call):  # re.compile(<literal>)
                valor = valor.args[0]
            return ast.literal_eval(valor)
    raise KeyError(f"{nome} não existe em {path.name}")


if __name__ == "__main__":
    unittest.main()
