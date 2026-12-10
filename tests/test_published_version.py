"""Testes do `published-version`: a versão do plugin publicada na main, sem acessar a rede."""
import importlib.machinery
import importlib.util
import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "plugins" / "nocode-sdd" / "scripts" / "published-version"


class PublishedVersionTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name)
        # Um plugin instalado de mentira: o script lê o plugin.json ao lado dele.
        self.plugin = self.dir / "plugin"
        (self.plugin / "scripts").mkdir(parents=True)
        (self.plugin / ".claude-plugin").mkdir()
        shutil.copy(SCRIPT, self.plugin / "scripts" / "published-version")

    def instalado(self, **campos):
        manifesto = {"name": "nocode-sdd", "version": "0.0.1", **campos}
        (self.plugin / ".claude-plugin" / "plugin.json").write_text(json.dumps(manifesto), encoding="utf-8")

    def publicado(self, texto):
        arquivo = self.dir / "publicado.json"
        arquivo.write_text(texto, encoding="utf-8")
        return arquivo.as_uri()

    def roda(self, url=None, env_extra=None):
        env = {"PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(self.dir)}
        if url is not None:
            env["NOCODE_SDD_PUBLISHED_URL"] = url
        env.update(env_extra or {})
        for chave in ("UV_CACHE_DIR", "TMPDIR"):
            if chave in os.environ:
                env[chave] = os.environ[chave]
        return subprocess.run([str(self.plugin / "scripts" / "published-version")],
                              capture_output=True, text=True, env=env, timeout=60)

    def test_script_e_executavel_e_usa_o_cabecalho_do_plugin(self):
        self.assertTrue(SCRIPT.stat().st_mode & 0o111)
        self.assertTrue(SCRIPT.read_text(encoding="utf-8").startswith("#!/usr/bin/env -S uv run --no-cache --script\n"))

    def test_imprime_a_versao_do_plugin_json_publicado(self):
        self.instalado(repository="https://github.com/ajunges/nocode-sdd")
        r = self.roda(self.publicado('{"name": "nocode-sdd", "version": "9.8.7"}'))
        self.assertEqual((r.returncode, r.stdout, r.stderr), (0, "9.8.7\n", ""))

    def test_endereco_que_nao_abre_sai_1_sem_texto_na_saida_padrao(self):
        self.instalado(repository="https://github.com/ajunges/nocode-sdd")
        r = self.roda((self.dir / "nao-existe.json").as_uri())
        self.assertEqual((r.returncode, r.stdout), (1, ""))
        self.assertNotIn("Traceback", r.stderr)

    def test_resposta_invalida_sai_1_sem_traceback(self):
        self.instalado(repository="https://github.com/ajunges/nocode-sdd")
        for texto in ("isto não é JSON", "[1, 2]", '{"name": "x"}', '{"version": 3}', '{"version": ""}'):
            with self.subTest(texto=texto):
                r = self.roda(self.publicado(texto))
                self.assertEqual((r.returncode, r.stdout), (1, ""))
                self.assertNotIn("Traceback", r.stderr)

    def test_resposta_grande_demais_sai_1(self):
        self.instalado(repository="https://github.com/ajunges/nocode-sdd")
        grande = json.dumps({"version": "1.0.0", "enchimento": "x" * 300_000})
        r = self.roda(self.publicado(grande))
        self.assertEqual((r.returncode, r.stdout), (1, ""))

    def test_sem_repository_ou_de_outro_tipo_sai_1_sem_consultar(self):
        for campos in ({}, {"repository": {"type": "git", "url": "https://github.com/a/b"}},
                       {"repository": "https://gitlab.com/a/b"}, {"repository": "https://github.com/so-um-nome"}):
            with self.subTest(campos=campos):
                self.instalado(**campos)
                r = self.roda()
                self.assertEqual((r.returncode, r.stdout), (1, ""))
                self.assertNotIn("Traceback", r.stderr)

    def test_plugin_json_ilegivel_sai_1(self):
        (self.plugin / ".claude-plugin" / "plugin.json").write_text("{", encoding="utf-8")
        r = self.roda()
        self.assertEqual((r.returncode, r.stdout), (1, ""))
        self.assertNotIn("Traceback", r.stderr)

    def test_o_endereco_padrao_sai_do_repository_do_github(self):
        # Carrega o script como módulo, sem rodar o main: confere o endereço montado, sem rede.
        loader = importlib.machinery.SourceFileLoader("published_version", str(SCRIPT))
        spec = importlib.util.spec_from_loader("published_version", loader)
        modulo = importlib.util.module_from_spec(spec)
        loader.exec_module(modulo)
        self.assertEqual(
            modulo.default_url("https://github.com/ajunges/nocode-sdd"),
            "https://raw.githubusercontent.com/ajunges/nocode-sdd/main/plugins/nocode-sdd/.claude-plugin/plugin.json")
        self.assertIsNone(modulo.default_url("https://gitlab.com/a/b"))
        self.assertIsNone(modulo.default_url({"url": "https://github.com/a/b"}))


if __name__ == "__main__":
    unittest.main()
