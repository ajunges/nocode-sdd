"""Testes do sensor que exige nova versão quando o plugin muda.

Cada teste monta um repositório git temporário e roda o script contra ele.
"""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "check-version-bump"
MANIFEST = Path("plugins/nocode-sdd/.claude-plugin/plugin.json")
SKILL = Path("plugins/nocode-sdd/skills/status/SKILL.md")


class VersionBumpTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self._tmp.name)
        self.git("init", "-q", "-b", "main")

    def tearDown(self):
        self._tmp.cleanup()

    def git(self, *args):
        subprocess.run(
            ["git", "-c", "user.name=teste", "-c", "user.email=teste@example.com", *args],
            cwd=self.repo, check=True, capture_output=True,
        )

    def write(self, relative, content):
        path = self.repo / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")

    def write_manifest(self, version):
        self.write(MANIFEST, json.dumps({"name": "nocode-sdd", "version": version}))

    def commit(self, message):
        self.git("add", "-A")
        self.git("commit", "-q", "-m", message)

    def base_with_plugin(self):
        self.write_manifest("0.1.0")
        self.write(SKILL, "primeira versão\n")
        self.commit("base")
        self.git("checkout", "-q", "-b", "mudanca")

    def run_check(self):
        return subprocess.run(
            [sys.executable, str(SCRIPT), "main"],
            cwd=self.repo, capture_output=True, text=True,
        )

    def test_plugin_mudou_e_versao_nao_reprova(self):
        self.base_with_plugin()
        self.write(SKILL, "segunda versão\n")
        self.commit("muda a skill")
        result = self.run_check()
        self.assertEqual(result.returncode, 1)
        self.assertIn("0.1.0", result.stderr)

    def test_plugin_mudou_e_versao_subiu_passa(self):
        self.base_with_plugin()
        self.write(SKILL, "segunda versão\n")
        self.write_manifest("0.1.1")
        self.commit("muda a skill e a versão")
        self.assertEqual(self.run_check().returncode, 0)

    def test_mudanca_fora_do_plugin_passa(self):
        self.base_with_plugin()
        self.write("README.md", "texto\n")
        self.commit("muda o README")
        self.assertEqual(self.run_check().returncode, 0)

    def test_plugin_novo_sem_manifesto_na_base_passa(self):
        self.write("README.md", "texto\n")
        self.commit("base sem plugin")
        self.git("checkout", "-q", "-b", "mudanca")
        self.write_manifest("0.1.0")
        self.commit("cria o plugin")
        self.assertEqual(self.run_check().returncode, 0)


if __name__ == "__main__":
    unittest.main()
