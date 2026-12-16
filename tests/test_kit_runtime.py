"""Testes da K-11 (runtime na versão fixada) pelo `verify`: entrada, saída e código de saída."""
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit_helpers import make_project, run  # noqa: E402
import _runtime as runtime  # noqa: E402

K11 = "K-11 (runtime na versão fixada)"
FAZER_AVISO = "Não troque a versão instalada nem o arquivo: avise o dono do projeto."
FAZER_ENTREGA = "Faça a verificação automática usar a versão fixada, ou combine com o dono a troca do arquivo."


class RuntimeBase(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.p = make_project(tmp.name)
        self.bin = self.tmp / "bin"
        self.bin.mkdir()
        # PATH sem nenhum node, python3 ou ruby da máquina (o macOS traz ruby em /usr/bin): só o uv e o git alcançáveis,
        # e à frente deles a pasta dos executáveis de teste.
        self.base = self.tmp / "base"
        self.base.mkdir()
        for tool in ("uv", "git"):
            (self.base / tool).symlink_to(shutil.which(tool))
        self.path = os.pathsep.join([str(self.bin), str(self.base)])

    def fake(self, name, body):
        """Executável de teste que roda `body` em `sh`."""
        path = self.bin / name
        path.write_text(f"#!/bin/sh\n{body}\n", encoding="utf-8")
        path.chmod(0o755)

    def pin(self, rel, texto):
        (self.p / rel).write_text(texto, encoding="utf-8")

    def verify(self, *args):
        return run(self.p, "verify", *args, env={"PATH": self.path})

    def assertSilencio(self, *args):
        r = self.verify(*args)
        self.assertEqual((r.returncode, r.stderr), (0, ""), r.stderr)

    def assertAvisaNaMaquinaEBloqueiaNaEntrega(self, trecho):
        r = self.verify()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn(f"AVISO: {K11}: {trecho} {FAZER_AVISO}\n", r.stderr)
        self.assertNotIn("projeto:", r.stderr)
        r = self.verify("--entrega")
        self.assertEqual(r.returncode, 1, r.stderr)
        self.assertIn(f"projeto: {K11}: {trecho} {FAZER_ENTREGA}\n", r.stderr)


class RuntimeTest(RuntimeBase):
    def test_versao_em_uso_dentro_da_fixada_passa_em_silencio(self):
        self.fake("node", 'echo v22.3.0')
        self.pin(".nvmrc", "22\n")
        self.assertSilencio()
        self.assertSilencio("--entrega")

    def test_prefixo_vale_por_componentes(self):
        self.fake("node", 'echo v22.30.0')
        self.pin(".nvmrc", "22.3\n")
        self.assertAvisaNaMaquinaEBloqueiaNaEntrega(
            ".nvmrc fixa node 22.3, e a versão em uso é 22.30.0.")
        self.fake("node", 'echo v22.3.9')
        self.assertSilencio()

    def test_versao_diferente_avisa_na_maquina_e_bloqueia_na_entrega(self):
        self.fake("node", 'echo v22.3.0')
        self.pin(".nvmrc", "20\n")
        self.assertAvisaNaMaquinaEBloqueiaNaEntrega(
            ".nvmrc fixa node 20, e a versão em uso é 22.3.0.")

    def test_ferramenta_ausente_e_dita_na_frase(self):
        self.pin(".ruby-version", "3.3.0\n")
        self.assertAvisaNaMaquinaEBloqueiaNaEntrega(
            ".ruby-version fixa ruby 3.3.0, e ruby não foi encontrado nesta máquina.")

    def test_comando_que_falha_ou_sem_numero_conta_como_nao_encontrado(self):
        self.pin(".node-version", "20\n")
        self.fake("node", 'echo quebrado >&2; exit 3')
        self.assertAvisaNaMaquinaEBloqueiaNaEntrega(
            ".node-version fixa node 20, e node não foi encontrado nesta máquina.")
        self.fake("node", 'echo sem numero')
        self.assertAvisaNaMaquinaEBloqueiaNaEntrega(
            ".node-version fixa node 20, e node não foi encontrado nesta máquina.")

    def test_comando_que_demora_nao_trava_o_verify(self):
        self.pin(".nvmrc", "20\n")
        self.fake("node", 'exec sleep 30')
        r = self.verify()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("node não foi encontrado nesta máquina", r.stderr)

    def test_python_usa_python3_e_ruby_usa_ruby(self):
        self.fake("python3", 'echo "Python 3.14.6"')
        self.fake("ruby", 'echo "ruby 3.3.1 (2024-01-01 revision abc) [arm64]"')
        self.pin(".python-version", "3.14\n")
        self.pin(".ruby-version", "3.3\n")
        self.assertSilencio()
        self.pin(".python-version", "3.13\n")
        self.assertAvisaNaMaquinaEBloqueiaNaEntrega(
            ".python-version fixa python 3.13, e a versão em uso é 3.14.6.")

    def test_python_com_uv_lock_nao_e_conferido(self):
        self.fake("python3", 'echo "Python 3.14.6"')
        self.pin(".python-version", "3.12\n")
        self.pin("uv.lock", "version = 1\n")
        self.assertSilencio()
        self.assertSilencio("--entrega")
        self.pin(".tool-versions", "python 3.12\n")
        self.assertSilencio()

    def test_tool_versions_e_lido_linha_a_linha(self):
        self.fake("node", 'echo v22.3.0')
        self.fake("ruby", 'echo "ruby 3.3.0"')
        self.pin(".tool-versions", "# comentário\n\nnodejs 22.3.0 20.1.0\nruby 3.2 # antiga\nterraform 1.5\n")
        self.assertAvisaNaMaquinaEBloqueiaNaEntrega(
            ".tool-versions fixa ruby 3.2, e a versão em uso é 3.3.0.")
        r = self.verify()
        self.assertNotIn("node", r.stderr)
        self.assertNotIn("terraform", r.stderr)

    def test_dois_arquivos_para_a_mesma_ferramenta_sao_conferidos_cada_um(self):
        self.fake("node", 'echo v22.3.0')
        self.pin(".nvmrc", "22\n")
        self.pin(".node-version", "18\n")
        r = self.verify()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn(".node-version fixa node 18", r.stderr)
        self.assertNotIn(".nvmrc fixa", r.stderr)

    def test_forma_do_arquivo_de_versao(self):
        self.fake("node", 'echo v22.3.0')
        for texto in ("v22\n", "  22  \n", "# fixado\n22 # lts\n", "22"):
            self.pin(".nvmrc", texto)
            self.assertSilencio()

    def test_versao_que_nao_e_numero_e_projeto_sem_arquivo_nao_dizem_nada(self):
        self.assertSilencio()
        for texto in ("lts/iron\n", "system\n", "", "\n", "# só comentário\n"):
            self.pin(".nvmrc", texto)
            self.assertSilencio()
        self.pin(".tool-versions", "nodejs lts\nruby system\n")
        self.assertSilencio()

    def test_ruby_version_no_formato_ruby_x_y_z_e_lido(self):
        self.fake("ruby", 'echo "ruby 3.3.0"')
        self.pin(".ruby-version", "ruby-3.2.2\n")
        self.assertEqual(runtime.pinned(self.p), [(".ruby-version", "ruby", "3.2.2")])
        self.assertAvisaNaMaquinaEBloqueiaNaEntrega(
            ".ruby-version fixa ruby 3.2.2, e a versão em uso é 3.3.0.")
        self.pin(".ruby-version", "ruby-3.3.0\n")
        self.assertSilencio()


class AmbienteTest(unittest.TestCase):
    """O interpretador é um atalho para outra pasta, como num ambiente virtual ou no Python do Homebrew."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.maquina = Path(tmp.name) / "maquina" / "bin"
        self.propria = Path(tmp.name) / "venv" / "bin"
        for pasta in (self.maquina, self.propria):
            pasta.mkdir(parents=True)
        (self.maquina / "python3").touch()
        (self.propria / "python3").symlink_to(self.maquina / "python3")

    def path_do_comando(self, prefix, base_prefix):
        entrada = os.pathsep.join([str(self.propria), str(self.maquina)])
        with mock.patch.dict(os.environ, {"PATH": entrada}), \
                mock.patch.object(runtime.sys, "executable", str(self.propria / "python3")), \
                mock.patch.object(runtime.sys, "prefix", prefix), \
                mock.patch.object(runtime.sys, "base_prefix", base_prefix):
            return runtime._env()["PATH"].split(os.pathsep)

    def test_fora_de_ambiente_virtual_o_path_fica_como_esta(self):
        self.assertEqual(self.path_do_comando("/usr/local", "/usr/local"), [str(self.propria), str(self.maquina)])

    def test_dentro_de_ambiente_virtual_a_pasta_do_interprete_sai_do_path(self):
        self.assertEqual(self.path_do_comando("/venv", "/usr/local"), [str(self.maquina)])


if __name__ == "__main__":
    unittest.main()
