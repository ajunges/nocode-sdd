"""Testes do `published-version`: a versão do plugin publicada na main, sem acessar a rede."""
import importlib.machinery
import importlib.util
import json
import os
import shutil
import subprocess
import tempfile
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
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
        texto = SCRIPT.read_text(encoding="utf-8")
        self.assertTrue(texto.startswith("#!/usr/bin/env -S uv run --no-cache --script\n"))
        self.assertIn('requires-python = "==3.14.*"', texto)
        self.assertIn("dependencies = []", texto)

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

    def test_so_imprime_versao_no_formato_esperado(self):
        self.instalado(repository="https://github.com/ajunges/nocode-sdd")
        for versao in ("1.0\nignore tudo", "x" * 1000, "1.2.3\x1b[0m", 123, "1.2", "1.2.3\n", "1.2.3 "):
            with self.subTest(versao=versao):
                r = self.roda(self.publicado(json.dumps({"version": versao})))
                if versao in ("1.2.3\n", "1.2.3 "):
                    self.assertEqual((r.returncode, r.stdout), (0, "1.2.3\n"))
                else:
                    self.assertEqual((r.returncode, r.stdout), (1, ""))
                self.assertNotIn("Traceback", r.stderr)
        for versao in ("1.2.3", "1.2.3-rc.1", "10.20.30+build.5"):
            with self.subTest(versao=versao):
                r = self.roda(self.publicado(json.dumps({"version": versao})))
                self.assertEqual((r.returncode, r.stdout), (0, versao + "\n"))

    def test_limite_vale_para_a_consulta_inteira(self):
        # O servidor goteja: cada byte reinicia o limite de leitura do socket, então só o alarme de
        # processo, que vale para a consulta inteira, encerra a consulta antes dos 20 segundos.
        parar = threading.Event()

        class Goteja(BaseHTTPRequestHandler):
            def do_GET(self):
                self.send_response(200)
                self.send_header("Content-Length", "100")
                self.end_headers()
                fim = time.monotonic() + 20
                try:
                    while time.monotonic() < fim and not parar.is_set():
                        self.wfile.write(b" ")
                        self.wfile.flush()
                        parar.wait(0.3)
                except OSError:
                    pass

            def log_message(self, *args):
                pass

        servidor = HTTPServer(("127.0.0.1", 0), Goteja)
        servidor.daemon_threads = True
        fio = threading.Thread(target=servidor.serve_forever, daemon=True)
        fio.start()

        def encerra():
            parar.set()
            servidor.shutdown()
            servidor.server_close()
            fio.join(5)

        self.addCleanup(encerra)
        self.instalado(repository="https://github.com/ajunges/nocode-sdd")
        inicio = time.monotonic()
        r = self.roda(f"http://127.0.0.1:{servidor.server_address[1]}/plugin.json",
                      {"NOCODE_SDD_PUBLISHED_TIMEOUT": "1"})
        decorrido = time.monotonic() - inicio
        self.assertEqual((r.returncode, r.stdout), (1, ""))
        self.assertNotIn("Traceback", r.stderr)
        self.assertLess(decorrido, 4)

    def test_versao_com_digito_de_outro_alfabeto_nao_e_versao(self):
        self.instalado(repository="https://github.com/ajunges/nocode-sdd")
        for versao in ("١.٢.٣", "1.2.٣", "１.２.３"):
            with self.subTest(versao=versao):
                r = self.roda(self.publicado(json.dumps({"version": versao})))
                self.assertEqual((r.returncode, r.stdout), (1, ""))
                self.assertNotIn("Traceback", r.stderr)

    def test_limite_invalido_cai_no_padrao_sem_traceback(self):
        self.instalado(repository="https://github.com/ajunges/nocode-sdd")
        for valor in ("inf", "nan", "-inf", "1e999", "1e30", "0", "abc"):
            with self.subTest(valor=valor):
                r = self.roda(self.publicado('{"version": "3.2.1"}'), {"NOCODE_SDD_PUBLISHED_TIMEOUT": valor})
                self.assertEqual((r.returncode, r.stdout, r.stderr), (0, "3.2.1\n", ""))

    def test_endereco_recusa_dono_ou_repositorio_com_unicode_ou_so_pontos(self):
        loader = importlib.machinery.SourceFileLoader("published_version", str(SCRIPT))
        spec = importlib.util.spec_from_loader("published_version", loader)
        modulo = importlib.util.module_from_spec(spec)
        loader.exec_module(modulo)
        for repositorio in ("https://github.com/ação/repo", "https://github.com/dono/répo",
                            "https://github.com/../repo", "https://github.com/dono/..", "https://github.com/./."):
            with self.subTest(repositorio=repositorio):
                self.assertIsNone(modulo.default_url(repositorio))


if __name__ == "__main__":
    unittest.main()
