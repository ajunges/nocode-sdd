"""Testes da política de runtime: scripts Python rodam pelo uv, na versão fixada.

Motivo (ADR 0003): com o uv, todo script roda na mesma versão de Python em
qualquer máquina, em vez de depender do `python3` que o sistema encontrar.
"""
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit_helpers import make_project, pretool, run  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
PYTHON_VERSION_FILE = ROOT / ".python-version"
# `--no-cache`: o script roda onde a pasta de cache do uv não pode ser gravada, como na
# área protegida em que o aplicativo executa os comandos do agente (ADR 0003, atualização).
UV_SHEBANG = "#!/usr/bin/env -S uv run --no-cache --script"
# Pastas com scripts executáveis: os do repositório e os do kit.
SCRIPT_DIRS = [
    ROOT / "scripts",
    ROOT / "plugins" / "nocode-sdd" / "kit",
    ROOT / "plugins" / "nocode-sdd" / "scripts",
    ROOT / "tests" / "integration",
]


def python_scripts():
    """Arquivos executáveis cujo shebang pede Python, direto ou pelo uv."""
    found = []
    for folder in SCRIPT_DIRS:
        for path in sorted(folder.rglob("*")):
            # .work guarda os projetos de teste de tests/integration (mantidos após falha).
            if not path.is_file() or ".work" in path.relative_to(folder).parts:
                continue
            first_line = path.read_text(encoding="utf-8", errors="replace").split("\n", 1)[0]
            if first_line.startswith("#!") and ("python" in first_line or "uv run" in first_line):
                found.append(path)
    return found


class RuntimeTest(unittest.TestCase):
    def setUp(self):
        self.version = PYTHON_VERSION_FILE.read_text(encoding="utf-8").strip()

    def test_versao_fixada_tem_formato_maior_ponto_menor(self):
        self.assertRegex(self.version, r"^3\.\d+$")

    def test_existe_ao_menos_um_script_python(self):
        self.assertTrue(python_scripts())

    def test_scripts_python_rodam_pelo_uv(self):
        for script in python_scripts():
            with self.subTest(script=script.name):
                first_line = script.read_text(encoding="utf-8").split("\n", 1)[0]
                self.assertEqual(first_line, UV_SHEBANG)

    def test_scripts_declaram_a_versao_fixada(self):
        expected = '# requires-python = "=={}.*"'.format(self.version)
        for script in python_scripts():
            with self.subTest(script=script.name):
                self.assertIn(expected, script.read_text(encoding="utf-8").splitlines())

    def test_scripts_nao_declaram_dependencias_externas(self):
        # Só biblioteca padrão: nada é baixado além do próprio Python.
        for script in python_scripts():
            with self.subTest(script=script.name):
                self.assertIn("# dependencies = []", script.read_text(encoding="utf-8").splitlines())

    @unittest.skipIf(os.geteuid() == 0, "o administrador grava mesmo em pasta só de leitura")
    def test_kit_roda_sem_gravar_no_cache_do_uv(self):
        # Chamado direto (pelo cabeçalho) e pelo invólucro dos guards.
        with tempfile.TemporaryDirectory() as tmp:
            project = make_project(tmp)
            cache = Path(tmp) / "cache-so-de-leitura"
            cache.mkdir()
            cache.chmod(0o500)
            env = {"UV_CACHE_DIR": str(cache)}
            try:
                result = run(project, "verify", env=env)
                guard = pretool(project, "Read", {"file_path": str(project / "README.md")}, env=env)
            finally:
                cache.chmod(0o700)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(guard, (None, ""))


if __name__ == "__main__":
    unittest.main()
