"""Testes do guard de instalação de pacote (R-07): reconhecimento dos comandos, leitura dos
manifestos e decisão do `pretool`. Nenhum teste acessa a rede: os registros apontam para pastas
locais (`file://`)."""
import itertools
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from datetime import date, timedelta
from urllib.error import HTTPError, URLError
from pathlib import Path
from unittest import mock

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit_helpers import git, make_project, pretool  # noqa: E402
import _packages as pk  # noqa: E402

REGISTRO = Path(__file__).resolve().parent / "fixtures" / "registry"
ANTIGO = "nocode-fixture-antigo"
NOVO = "nocode-fixture-novo"
INEXISTENTE = "nocode-fixture-inexistente"


def _npm_json(created):
    return json.dumps({"name": NOVO, "time": {"created": f"{created}T12:00:00.000Z"}})


def _pypi_json(created):
    return json.dumps({"info": {"name": NOVO},
                       "releases": {"1.0": [{"upload_time_iso_8601": f"{created}T12:00:00.000000Z"}]}})


class PackagesBase(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name).resolve()
        # Os pacotes "antigos" vêm da pasta de arquivos de teste; os "novos" são gerados aqui,
        # com a data relativa a hoje, para não envelhecerem.
        self.registro = self.tmp / "registro"
        shutil.copytree(REGISTRO, self.registro)
        self.ha_dias = 10
        criado = (date.today() - timedelta(days=self.ha_dias)).isoformat()
        (self.registro / "npm" / NOVO).write_text(_npm_json(criado), encoding="utf-8")
        (self.registro / "pypi" / NOVO).mkdir()
        (self.registro / "pypi" / NOVO / "json").write_text(_pypi_json(criado), encoding="utf-8")
        self.env = {"NOCODE_SDD_NPM_REGISTRY": (self.registro / "npm").as_uri(),
                    "NOCODE_SDD_PYPI_REGISTRY": (self.registro / "pypi").as_uri()}
        self.addCleanup(self._restaura_ambiente)
        self._antes = {k: os.environ.get(k) for k in self.env}
        os.environ.update(self.env)
        self.p = make_project(self.tmp / "p")

    def _restaura_ambiente(self):
        for chave, valor in self._antes.items():
            if valor is None:
                os.environ.pop(chave, None)
            else:
                os.environ[chave] = valor

    def bash(self, comando, mode="default"):
        return pretool(self.p, "Bash", {"command": comando}, mode=mode, env=self.env)

    def commit(self, **arquivos):
        for nome, texto in arquivos.items():
            (self.p / nome.replace("__", "/")).write_text(texto, encoding="utf-8")
        git(self.p, "add", "-A")
        git(self.p, "commit", "-m", "manifesto")


class InstallsTest(PackagesBase):
    def test_installs_reconhece_cada_gerenciador(self):
        casos = {
            "npm install -D vitest@2 left-pad": [("npm", "vitest"), ("npm", "left-pad")],
            "cd app && pnpm add @scope/pkg": [("npm", "@scope/pkg")],
            "pip install 'Requests[socks]>=2' -r requirements.txt": [("pypi", "requests")],
            "uv add --dev pytest": [("pypi", "pytest")],
            "cargo add serde": [("outro", "serde")],
            "npm install": [], "pip install -e .": [], "npm run install-hooks": [],
            "npm i a; npm add b | cat": [("npm", "a"), ("npm", "b")],
            "yarn add a@^1 && bun add b": [("npm", "a"), ("npm", "b")],
            "bun install c": [("npm", "c")],
            "npx create-thing --flag": [("npm", "create-thing")],
            "pnpm dlx tool arg": [("npm", "tool")],
            "yarn dlx tool": [("npm", "tool")],
            "bunx tool": [("npm", "tool")],
            "pnpx tool": [("npm", "tool")],
            "npx -p outro-pacote comando": [("npm", "outro-pacote")],
            "sudo npm install a": [("npm", "a")],
            "env CI=1 npm install a": [("npm", "a")],
            "/usr/local/bin/npm install a": [("npm", "a")],
            "CI=1 npm install a": [("npm", "a")],
            "npm install @scope/pkg@1.2.3": [("npm", "@scope/pkg")],
            "npm install --registry https://x.example/ a": [("npm", "a")],
            "npm install ./local ../outro pacote.tgz https://x.example/a.tgz github:u/r u/r":
                [],
            "pip3 install Foo_Bar.baz==1.0": [("pypi", "foo-bar-baz")],
            "python -m pip install a b": [("pypi", "a"), ("pypi", "b")],
            "python3.13 -m pip install a": [("pypi", "a")],
            "pip install --index-url https://x.example/simple a": [("pypi", "a")],
            "pip install -i https://x.example/simple -c cons.txt a": [("pypi", "a")],
            "pip install ./pacote.whl x.tar.gz": [],
            "pip install 'a>=1,<2; python_version>\"3\"'": [("pypi", "a")],
            "uv pip install a": [("pypi", "a")],
            "uv add a b --group dev": [("pypi", "a"), ("pypi", "b")],
            "uvx ruff check": [("pypi", "ruff")],
            "uvx --from pkg-a cmd": [("pypi", "pkg-a")],
            "uv tool install a": [("pypi", "a")],
            "uv tool run a": [("pypi", "a")],
            "pipx install a": [("pypi", "a")],
            "pipx run a": [("pypi", "a")],
            "poetry add a@^1 b": [("pypi", "a"), ("pypi", "b")],
            "uv sync": [], "uv lock": [], "poetry install": [],
            "cargo install ripgrep": [("outro", "ripgrep")],
            "go get github.com/x/y@v1.2": [("outro", "github.com/x/y")],
            "go install ./...": [],
            "gem install rails": [("outro", "rails")],
            "bundle add rack": [("outro", "rack")],
            "composer require vendor/pkg:^1.0": [("outro", "vendor/pkg")],
            "brew install --cask wget": [("outro", "wget")],
            "bash -c 'npm install a'": [("npm", "a")],
            "echo npm install a": [],
            "git commit -m 'npm install a'": [],
            "npm install a > log.txt 2>&1": [("npm", "a")],
            "npm install 'aspas abertas": [],
            "": [],
        }
        for comando, esperado in casos.items():
            self.assertEqual(pk.installs(comando), esperado, comando)

    def test_opcoes_com_valor_sao_por_programa(self):
        casos = {
            "pnpm add -w x": [("npm", "x")],
            "pnpm add -D -w typescript": [("npm", "typescript")],
            "npm install -w app x": [("npm", "x")],
            "npm install -p x": [("npm", "x")],
            "npx -p x comando": [("npm", "x")],
            "yarn add -W x": [("npm", "x")],
            "pnpm --filter app add x": [("npm", "x")],
            "bun add --cwd app x": [("npm", "x")],
        }
        for comando, esperado in casos.items():
            self.assertEqual(pk.installs(comando), esperado, comando)

    def test_remote_sources_reconhece_o_alvo_de_fora_do_registro(self):
        url = "https://exemplo.invalid/a.tgz"
        casos = {
            "pip install git+https://exemplo.invalid/x.git": [("pypi", "git+https://exemplo.invalid/x.git")],
            f"npm install {url}": [("npm", url)],
            "npm install github:u/r": [("npm", "github:u/r")],
            "npm install gitlab:u/r bitbucket:u/r": [("npm", "gitlab:u/r"), ("npm", "bitbucket:u/r")],
            "npm install u/r": [("npm", "u/r")],
            "uv add git+https://exemplo.invalid/x": [("pypi", "git+https://exemplo.invalid/x")],
            "pip install -e git+ssh://exemplo.invalid/x#egg=y": [("pypi", "git+ssh://exemplo.invalid/x#egg=y")],
            "pip install 'pkg @ https://exemplo.invalid/p.whl'": [("pypi", "https://exemplo.invalid/p.whl")],
            "npm install git://exemplo.invalid/x.git ssh://exemplo.invalid/y": [
                ("npm", "git://exemplo.invalid/x.git"), ("npm", "ssh://exemplo.invalid/y")],
            "pnpm add -w github:u/r": [("npm", "github:u/r")],
            "pip install ./pacote.whl": [], "npm install ./local": [], "pip install -e .": [],
            "npm install ../x ~/x /x file:../x": [], "pip install /abs/x.whl file:///x.whl": [],
            "npm install a b @s/p": [], "npm install ./dir/pacote.tgz dir/pacote.tgz": [],
            "echo npm install u/r": [], "npm install": [],
        }
        for comando, esperado in casos.items():
            self.assertEqual(pk.remote_sources(comando), esperado, comando)
            if esperado:
                self.assertEqual(pk.installs(comando), [i for i in pk.installs(comando)
                                                         if i not in esperado], comando)

    def test_bare_install_reconhece_a_instalacao_sem_nome(self):
        casos = {
            "npm install": "npm", "npm i": "npm", "npm ci": "npm", "pnpm install": "npm",
            "pnpm i": "npm", "yarn": "npm", "yarn install": "npm", "bun install": "npm",
            "bun i": "npm", "cd app && npm install --silent": "npm",
            "pip install -r requirements.txt": "pypi", "uv sync": "pypi", "uv lock": "pypi",
            "poetry install": "pypi", "poetry lock": "pypi", "pip install -e .": "pypi",
            "npm install a": None, "npm run install-hooks": None, "yarn build": None,
            "cargo build": None, "echo npm install": None, "pip install a": None, "": None,
        }
        for comando, esperado in casos.items():
            self.assertEqual(pk.bare_install(comando), esperado, comando)

    def test_comando_sem_instalacao_nao_le_arquivo_nem_chama_o_git(self):
        for comando in ("ls -la", "git status", "npm run install-hooks", "echo install"):
            self.assertEqual((pk.installs(comando), pk.bare_install(comando)), ([], None), comando)

    def test_check_sai_cedo_sem_ler_arquivo_nem_chamar_o_git(self):
        with mock.patch.object(pk.lib, "git_output", side_effect=AssertionError("git")), \
                mock.patch.object(pk, "declared", side_effect=AssertionError("arquivo")):
            for comando in ("ls -la", "npm run install-hooks", "git commit -m 'npm install x'"):
                self.assertIsNone(pk.check(self.tmp / "nao-existe", comando), comando)


class ManifestTest(PackagesBase):
    def test_declared_le_o_package_json(self):
        (self.p / "package.json").write_text(json.dumps({
            "dependencies": {"a": "1"}, "devDependencies": {"b": "1"},
            "peerDependencies": {"c": "1"}, "optionalDependencies": {"d": "1"},
            "scripts": {"e": "x"}}), encoding="utf-8")
        self.assertEqual(pk.declared(self.p, "npm"), {"a", "b", "c", "d"})

    def test_declared_ignora_o_que_nao_vem_do_registro(self):
        (self.p / "package.json").write_text(json.dumps({"dependencies": {
            "a": "workspace:*", "b": "file:../b", "c": "github:u/r", "d": "^1"}}), encoding="utf-8")
        self.assertEqual(pk.declared(self.p, "npm"), {"d"})

    def test_declared_le_o_pyproject_e_os_requirements(self):
        (self.p / "pyproject.toml").write_text(
            '[project]\nname = "x"\ndependencies = ["Foo_Bar>=1", "baz[extra]"]\n'
            '[project.optional-dependencies]\nweb = ["flask"]\n'
            '[dependency-groups]\ndev = ["pytest", {include-group = "web"}]\n'
            '[tool.poetry.dependencies]\npython = "^3.12"\nrich = "^13"\n'
            '[tool.poetry.group.docs.dependencies]\nmkdocs = "*"\n', encoding="utf-8")
        (self.p / "requirements-dev.txt").write_text(
            "# nota\n-r base.txt\nrequests==2.0  # fixo\n\n--index-url https://x.example/\n"
            "https://x.example/a.whl\n", encoding="utf-8")
        self.assertEqual(pk.declared(self.p, "pypi"),
                         {"foo-bar", "baz", "flask", "pytest", "rich", "mkdocs", "requests"})

    def test_declared_sem_manifesto_e_outro_ecossistema_devolvem_vazio(self):
        self.assertEqual(pk.declared(self.p, "npm"), set())
        self.assertEqual(pk.declared(self.p, "outro"), set())

    def test_declared_com_manifesto_invalido_levanta_value_error(self):
        (self.p / "package.json").write_text("{nao e json", encoding="utf-8")
        with self.assertRaises(ValueError):
            pk.declared(self.p, "npm")
        (self.p / "pyproject.toml").write_text("[x\n", encoding="utf-8")
        with self.assertRaises(ValueError):
            pk.declared(self.p, "pypi")
        (self.p / "package.json").write_text("[1]", encoding="utf-8")
        with self.assertRaises(ValueError):
            pk.declared(self.p, "npm")

    def test_known_pelo_travamento_no_disco(self):
        (self.p / "package-lock.json").write_text(
            '{"packages": {"node_modules/left-pad": {}, "node_modules/@s/pkg": {}}}',
            encoding="utf-8")
        self.assertTrue(pk.known(self.p, "npm", "left-pad"))
        self.assertTrue(pk.known(self.p, "npm", "@s/pkg"))
        self.assertFalse(pk.known(self.p, "npm", "left"))
        self.assertFalse(pk.known(self.p, "npm", "pad-left"))

    def test_known_pypi_trata_separadores_como_iguais(self):
        (self.p / "uv.lock").write_text('[[package]]\nname = "foo-bar"\n', encoding="utf-8")
        self.assertTrue(pk.known(self.p, "pypi", "foo-bar"))
        self.assertTrue(pk.known(self.p, "pypi", "foo-bar"))
        self.assertFalse(pk.known(self.p, "pypi", "foo"))

    def test_known_pelo_manifesto_do_ultimo_commit_e_nao_pelo_do_disco(self):
        self.commit(**{"package.json": json.dumps({"dependencies": {"commitado": "1"}})})
        (self.p / "package.json").write_text(
            json.dumps({"dependencies": {"commitado": "1", "editado": "1"}}), encoding="utf-8")
        self.assertTrue(pk.known(self.p, "npm", "commitado"))
        self.assertFalse(pk.known(self.p, "npm", "editado"))

    def test_known_sem_git_ou_sem_commit_nao_quebra(self):
        vazio = self.tmp / "vazio"
        vazio.mkdir()
        self.assertFalse(pk.known(vazio, "npm", "a"))
        git(vazio, "init", "-b", "main")
        self.assertFalse(pk.known(vazio, "npm", "a"))


class RegistryTest(PackagesBase):
    def test_registry_info_npm_e_pypi(self):
        self.assertEqual(pk.registry_info("npm", ANTIGO), ("existe", date(2015, 3, 10)))
        self.assertEqual(pk.registry_info("pypi", ANTIGO), ("existe", date(2016, 5, 20)))
        self.assertEqual(pk.registry_info("pypi", "Nocode_Fixture.Antigo"),
                         ("existe", date(2016, 5, 20)))
        estado, criado = pk.registry_info("npm", NOVO)
        self.assertEqual((estado, (date.today() - criado).days), ("existe", self.ha_dias))

    def test_registry_info_nome_que_nao_existe(self):
        self.assertEqual(pk.registry_info("npm", INEXISTENTE), ("nao_existe", None))
        self.assertEqual(pk.registry_info("pypi", INEXISTENTE), ("nao_existe", None))

    def test_registry_info_sem_resposta_nunca_levanta(self):
        (self.registro / "npm" / "quebrado").write_text("isto nao e json", encoding="utf-8")
        (self.registro / "npm" / "sem-data").write_text('{"time": {}}', encoding="utf-8")
        (self.registro / "npm" / "lista").write_text("[1]", encoding="utf-8")
        for nome in ("quebrado", "sem-data", "lista"):
            self.assertEqual(pk.registry_info("npm", nome), ("sem_resposta", None), nome)
        os.environ["NOCODE_SDD_NPM_REGISTRY"] = "nada://endereco"
        self.assertEqual(pk.registry_info("npm", ANTIGO), ("sem_resposta", None))
        self.assertEqual(pk.registry_info("outro", "serde"), ("sem_resposta", None))

    def test_limite_de_cinco_segundos(self):
        self.assertEqual(pk.TIMEOUT, 5)
        self.assertEqual(pk.YOUNG_DAYS, 90)
        self.assertEqual(pk.MAX_RESPONSE, 32 * 1024 * 1024)

    def _resposta(self, partes):
        class Resposta:
            def __init__(self):
                self.partes = list(partes)

            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

            def read(self, n=-1):
                return self.partes.pop(0) if self.partes else b""
        return Resposta()

    def test_resposta_que_passa_do_prazo_total_vira_sem_resposta(self):
        corpo = [b'{"time": ', b'{"created": ', b'"2015-03-10T12:00:00Z"}}']
        relogio = itertools.count(0, 3)  # cada leitura "gasta" 3 s, sem dormir
        with mock.patch("urllib.request.urlopen", return_value=self._resposta(corpo)), \
                mock.patch.object(pk.time, "monotonic", side_effect=lambda: next(relogio)):
            self.assertEqual(pk.registry_info("npm", "x"), ("sem_resposta", None))
        relogio = itertools.count(0, 0)
        with mock.patch("urllib.request.urlopen", return_value=self._resposta(corpo)), \
                mock.patch.object(pk.time, "monotonic", side_effect=lambda: next(relogio)):
            self.assertEqual(pk.registry_info("npm", "x"), ("existe", date(2015, 3, 10)))

    def test_resposta_maior_que_o_teto_vira_sem_resposta(self):
        corpo = [b'{"time": {"created": "2015-03-10T12:00:00Z"}', b'}' + b" " * 100]
        with mock.patch("urllib.request.urlopen", return_value=self._resposta(corpo)), \
                mock.patch.object(pk, "MAX_RESPONSE", 50):
            self.assertEqual(pk.registry_info("npm", "x"), ("sem_resposta", None))

    def test_erros_do_registro(self):
        def erro(codigo):
            return HTTPError("https://exemplo.invalid/x", codigo, "m", {}, None)
        for causa, esperado in ((erro(404), "nao_existe"), (erro(500), "sem_resposta"),
                                (URLError("sem rede"), "sem_resposta"),
                                (TimeoutError(), "sem_resposta")):
            with mock.patch("urllib.request.urlopen", side_effect=causa):
                self.assertEqual(pk.registry_info("npm", "x"), (esperado, None), repr(causa))

    def test_importar_o_modulo_nao_importa_a_rede(self):
        kit = Path(__file__).resolve().parent.parent / "plugins" / "nocode-sdd" / "kit" / "checks"
        codigo = ("import sys; sys.dont_write_bytecode = True; sys.path.insert(0, sys.argv[1]); "
                  "import _packages; "
                  "bad = [m for m in ('urllib.request', 'http.client') if m in sys.modules]; "
                  "sys.exit(1 if bad else 0)")
        resultado = subprocess.run([sys.executable, "-I", "-c", codigo, str(kit)],
                                   capture_output=True, text=True)
        self.assertEqual(resultado.returncode, 0, resultado.stderr)


class PackageRuleTest(PackagesBase):
    def test_pacote_que_ja_esta_no_travamento_nao_pede_nada(self):
        (self.p / "package-lock.json").write_text(f'{{"node_modules/{INEXISTENTE}": {{}}}}',
                                                  encoding="utf-8")
        self.assertEqual(self.bash(f"npm install {INEXISTENTE}"), (None, ""))

    def test_pacote_que_ja_esta_no_manifesto_do_ultimo_commit_nao_pede_nada(self):
        self.commit(**{"package.json": json.dumps({"dependencies": {INEXISTENTE: "1"}})})
        self.assertEqual(self.bash(f"npm install {INEXISTENTE}"), (None, ""))

    def test_pacote_novo_e_antigo_pede_confirmacao_dizendo_desde_quando_existe(self):
        decisao, motivo = self.bash(f"npm install {ANTIGO}")
        self.assertEqual(decisao, "ask")
        self.assertEqual(
            motivo,
            f"O agente quer instalar {ANTIGO}, que ainda não faz parte do projeto. "
            f"{ANTIGO} existe no registro oficial desde março de 2015. Você confirma?")
        decisao, motivo = self.bash(f"pip install {ANTIGO}==1.0")
        self.assertEqual(decisao, "ask")
        self.assertIn(f"{ANTIGO} existe no registro oficial desde maio de 2016.", motivo)

    def test_pacote_publicado_ha_poucos_dias_leva_o_aviso(self):
        for comando in (f"npm install {NOVO}", f"uv add {NOVO}"):
            decisao, motivo = self.bash(comando)
            self.assertEqual(decisao, "ask", comando)
            self.assertIn(f"{NOVO} foi publicado há {self.ha_dias} dias: pacote muito novo pede cuidado.",
                          motivo)

    def test_nome_que_nao_existe_e_negado(self):
        for comando, registro in ((f"npm install {INEXISTENTE}", "npm"),
                                  (f"pip install {INEXISTENTE}", "PyPI")):
            decisao, motivo = self.bash(comando)
            self.assertEqual(decisao, "deny", comando)
            self.assertEqual(
                motivo,
                f"O pacote {INEXISTENTE} não existe no registro oficial de {registro}. "
                "O nome pode ter sido inventado: confira antes de tentar de novo.")

    def test_nome_que_nao_existe_e_negado_em_qualquer_modo(self):
        decisao, motivo = self.bash(f"npm install {INEXISTENTE}", mode="bypassPermissions")
        self.assertEqual(decisao, "deny")
        self.assertIn("não existe no registro oficial", motivo)

    def test_registro_sem_resposta_pede_confirmacao_dizendo_que_nao_conferiu(self):
        decisao, motivo = pretool(self.p, "Bash", {"command": f"npm install {ANTIGO}"},
                                  env={**self.env, "NOCODE_SDD_NPM_REGISTRY": "nada://endereco"})
        self.assertEqual(decisao, "ask")
        self.assertIn(f"Não consegui conferir {ANTIGO} no registro oficial.", motivo)

    def test_ecossistema_sem_consulta_pede_confirmacao(self):
        decisao, motivo = self.bash("cargo add serde")
        self.assertEqual(decisao, "ask")
        self.assertEqual(
            motivo, "O agente quer instalar serde, que ainda não faz parte do projeto. "
                    "Este tipo de pacote não é conferido no registro. Você confirma?")

    def test_varios_pacotes_novos_na_mesma_frase(self):
        decisao, motivo = self.bash(f"npm install {ANTIGO} {NOVO} && cargo add serde")
        self.assertEqual(decisao, "ask")
        self.assertIn(f"{ANTIGO}, {NOVO} e serde, que ainda não fazem parte do projeto.", motivo)
        self.assertEqual(motivo.count("Você confirma?"), 1)

    def test_manifesto_editado_e_instalacao_sem_nome_pedem_confirmacao(self):
        self.commit(**{"package.json": json.dumps({"dependencies": {}})})
        (self.p / "package.json").write_text(
            json.dumps({"dependencies": {ANTIGO: "1"}}), encoding="utf-8")
        decisao, motivo = self.bash("npm install")
        self.assertEqual(decisao, "ask")
        self.assertIn(ANTIGO, motivo)
        self.assertIn("existe no registro oficial desde março de 2015", motivo)

    def test_manifesto_editado_com_nome_inexistente_e_negado(self):
        (self.p / "pyproject.toml").write_text(
            f'[project]\nname = "x"\ndependencies = ["{INEXISTENTE}"]\n', encoding="utf-8")
        for comando in ("uv sync", "pip install -r requirements.txt"):
            decisao, motivo = self.bash(comando)
            self.assertEqual(decisao, "deny", comando)
            self.assertIn(INEXISTENTE, motivo)

    def test_instalacao_sem_nome_sem_nada_novo_passa(self):
        self.commit(**{"package.json": json.dumps({"dependencies": {"a": "1"}})})
        for comando in ("npm install", "npm ci", "yarn", "pnpm i", "cd . && npm install --silent"):
            self.assertEqual(self.bash(comando), (None, ""), comando)
        self.assertEqual(self.bash("uv sync"), (None, ""))

    def test_manifesto_que_nao_abre_numa_instalacao_sem_nome_pede_confirmacao(self):
        (self.p / "package.json").write_text("{quebrado", encoding="utf-8")
        decisao, motivo = self.bash("npm install")
        self.assertEqual(decisao, "ask")
        self.assertIn("Não consegui ler", motivo)
        self.assertIn("package.json", motivo)

    def test_projeto_sem_git_nao_quebra(self):
        fora = self.tmp / "fora"
        fora.mkdir()
        (fora / "scripts").mkdir()
        shutil.copytree(self.p / "scripts" / "checks", fora / "scripts" / "checks")
        decisao, motivo = pretool(fora, "Bash", {"command": f"npm install {ANTIGO}"},
                                  env=self.env)
        self.assertEqual(decisao, "ask")
        self.assertIn(ANTIGO, motivo)

    def test_falsos_positivos_nao_decidem(self):
        for comando in ("npm run install-hooks", "pip install -e .", "npm install",
                        "echo 'rode npm install depois'", "git commit -m 'uv add x'",
                        "pip install -r requirements.txt", "ls", "brew list"):
            self.assertEqual(self.bash(comando), (None, ""), comando)

    def test_alvo_de_fora_do_registro_pede_confirmacao_com_a_frase(self):
        for comando, alvo in (
                ("pip install git+https://exemplo.invalid/x.git", "git+https://exemplo.invalid/x.git"),
                ("npm install https://exemplo.invalid/a.tgz", "https://exemplo.invalid/a.tgz"),
                ("npm install github:u/r", "github:u/r"), ("npm install u/r", "u/r"),
                ("uv add git+https://exemplo.invalid/x", "git+https://exemplo.invalid/x")):
            decisao, motivo = self.bash(comando)
            self.assertEqual(decisao, "ask", comando)
            self.assertEqual(
                motivo, f"O agente quer instalar {alvo}, que vem de fora do registro oficial de "
                        "pacotes e não pôde ser conferido. Você confirma?", comando)
            self.assertEqual(self.bash(comando, mode="bypassPermissions")[0], "deny", comando)

    def test_alvo_local_nao_vira_alvo_de_fora(self):
        for comando in ("pip install ./pacote.whl", "npm install ./local", "pip install -e .",
                        "npm install file:../x"):
            self.assertEqual(self.bash(comando), (None, ""), comando)

    def test_alvo_de_fora_junto_de_pacote_com_nome_na_mesma_confirmacao(self):
        decisao, motivo = self.bash(f"npm install {ANTIGO} github:u/r")
        self.assertEqual(decisao, "ask")
        self.assertIn(f"{ANTIGO} existe no registro oficial desde março de 2015.", motivo)
        self.assertIn("github:u/r, que vem de fora do registro oficial", motivo)
        self.assertEqual(motivo.count("Você confirma?"), 1)
        decisao, motivo = self.bash(f"npm install {INEXISTENTE} github:u/r")
        self.assertEqual(decisao, "deny")
        self.assertIn("não existe no registro oficial", motivo)

    def test_alvo_de_fora_nao_mostra_credencial(self):
        decisao, motivo = self.bash("npm install https://usuario:segredo@exemplo.invalid/a.tgz")
        self.assertEqual(decisao, "ask")
        self.assertIn("https://exemplo.invalid/a.tgz", motivo)
        self.assertNotIn("segredo", motivo)
        self.assertNotIn("usuario", motivo)

    def test_modo_sem_aviso_nega(self):
        decisao, motivo = self.bash(f"npm install {ANTIGO}", mode="bypassPermissions")
        self.assertEqual(decisao, "deny")
        self.assertIn("modo de permissão", motivo)

    def test_so_o_terminal_e_olhado(self):
        decisao, _ = pretool(self.p, "Read", {"file_path": str(self.p / "README.md")},
                             env=self.env)
        self.assertIsNone(decisao)


if __name__ == "__main__":
    unittest.main()
