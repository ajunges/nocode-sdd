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

    def test_setup_cita_os_comandos_dos_passos_na_ordem(self):
        texto = (SKILLS / "setup" / "SKILL.md").read_text(encoding="utf-8")
        posicao = -1
        for comando in ("scaffold", "git init -b main", "gh repo create",
                        "scripts/check", "gh run watch", "/nocode-sdd:change"):
            achado = texto.find(comando, posicao + 1)
            self.assertNotEqual(achado, -1, f"falta ou fora de ordem: {comando}")
            posicao = achado

    def test_setup_nao_cita_mcp_nem_caminho_absoluto(self):
        texto = (SKILLS / "setup" / "SKILL.md").read_text(encoding="utf-8")
        self.assertNotRegex(texto, r"MCP")
        self.assertNotRegex(texto, r"/(Users|home)/")


if __name__ == "__main__":
    unittest.main()
