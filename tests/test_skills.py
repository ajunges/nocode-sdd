"""Testes das skills do plugin que dependem de outros arquivos do repositório."""
import re
import unittest
from pathlib import Path

from test_manifests import frontmatter

ROOT = Path(__file__).resolve().parent.parent
PLUGIN = ROOT / "plugins" / "nocode-sdd"
SKILLS = PLUGIN / "skills"
AGENTS_DIR = PLUGIN / "agents"
KIT = PLUGIN / "kit"


class SkillsTest(unittest.TestCase):
    def test_setup_so_roda_por_invocacao_da_pessoa(self):
        self.assertEqual(frontmatter(SKILLS / "setup" / "SKILL.md")["disable-model-invocation"], "true")

    def test_skills_so_citam_arquivos_do_kit_que_existem(self):
        for path in sorted(SKILLS.glob("*/SKILL.md")):
            texto = path.read_text(encoding="utf-8")
            for nome in re.findall(r"scripts/checks/([a-z_]+)", texto):
                self.assertTrue((KIT / "checks" / nome).exists(), f"{path.parent.name}: {nome}")

    def test_skills_e_agent_nao_citam_outros_plugins_nem_mcp(self):
        for path in [*SKILLS.glob("*/SKILL.md"), *AGENTS_DIR.glob("*.md")]:
            texto = path.read_text(encoding="utf-8")
            self.assertNotIn("mcp__", texto, path.name)
            for plugin in re.findall(r"\b([a-z][a-z0-9-]+):[a-z][a-z0-9-]+\b", texto):
                self.assertIn(plugin, ("superpowers", "nocode-sdd"), path.name)

    def test_reviewer_declara_ferramentas_e_o_formato_do_relatorio(self):
        path = AGENTS_DIR / "reviewer.md"
        campos = frontmatter(path)
        self.assertEqual(campos["name"], "reviewer")
        self.assertEqual(campos["tools"], "Read, Grep, Glob, Bash, Write")
        self.assertIn("Impedimentos: nenhum", path.read_text(encoding="utf-8"))

    def test_reviewer_traz_as_secoes_do_relatorio_na_ordem(self):
        texto = (AGENTS_DIR / "reviewer.md").read_text(encoding="utf-8")
        titulos = ["## O que mudou para quem usa", "## Critérios de aceite", "## Arquivos sensíveis alterados",
                   "## Riscos", "## O que não foi testado"]
        posicoes = [texto.find(titulo) for titulo in titulos]
        self.assertNotIn(-1, posicoes)
        self.assertEqual(posicoes, sorted(posicoes))

    def test_reviewer_roda_accept_e_verify_e_nunca_aprova(self):
        texto = (AGENTS_DIR / "reviewer.md").read_text(encoding="utf-8")
        self.assertIn("scripts/accept", texto)
        self.assertIn("scripts/checks/verify", texto)
        self.assertNotIn("approve gate2", texto)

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

    def test_setup_retoma_projeto_ja_preparado_no_passo_2(self):
        passo2 = self.secoes_do_setup()[2]
        for marcador in ("AGENTS.md", "scripts/checks/guard", "docs/profile.toml", "git remote"):
            self.assertIn(marcador, passo2)

    def test_setup_configura_identidade_do_git_so_no_repositorio(self):
        texto = (SKILLS / "setup" / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("git config user.name", self.secoes_do_setup()[5])
        self.assertNotIn("--global", texto)

    def test_setup_usa_mktemp_para_as_respostas(self):
        self.assertIn("mktemp", self.secoes_do_setup()[4])

    def test_setup_nao_cita_mcp_nem_caminho_absoluto(self):
        texto = (SKILLS / "setup" / "SKILL.md").read_text(encoding="utf-8")
        self.assertNotRegex(texto, r"MCP")
        self.assertNotRegex(texto, r"/(Users|home)/")


if __name__ == "__main__":
    unittest.main()
