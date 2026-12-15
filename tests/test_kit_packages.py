"""Testes do guard de instalação de pacote (R-07): reconhecimento dos comandos, leitura dos
manifestos e decisão do `pretool`. Nenhum teste acessa a rede: os registros apontam para pastas
locais (`file://`)."""
import gzip
import io
import itertools
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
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


def _erro_http(codigo):
    """Resposta de erro do registro; com um corpo, o `HTTPError` não cria arquivo temporário."""
    return HTTPError("https://exemplo.invalid/x", codigo, "m", {}, io.BytesIO(b""))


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
            "": [],
        }
        for comando, esperado in casos.items():
            self.assertEqual(pk.installs(comando), esperado, comando)

    def test_aspas_de_comentario_nao_escondem_o_comando(self):
        # O shell não lê aspa dentro de comentário. Duas linhas comentadas com apóstrofo faziam
        # a leitura por palavras tratar a instalação entre elas como texto entre aspas. As
        # palavras do comentário continuam na análise: só as aspas saem.
        casos = {
            "# don't forget\nnpm install a  # it's needed": [("npm", "a"), ("npm", "its"), ("npm", "needed")],
            "echo ok # '\nnpm install a # '": [("npm", "a")],
            "ls # \"\nnpm install a # \"": [("npm", "a")],
            "uv add a # it's": [("pypi", "a"), ("pypi", "its")],
            "pip install a # don't": [("pypi", "a"), ("pypi", "dont")],
            "bash -c 'npm install a' # \"": [("npm", "a")],
            "bash -lc \"uv add a # '\"": [("pypi", "a")],
            "npm install a > log.txt 2>&1 # '": [("npm", "a")],
            "npm install a # nota; npm install b": [("npm", "a"), ("npm", "nota"), ("npm", "b")],
            # Não é comentário: no meio da palavra, entre aspas ou escapado.
            "echo a#b ; npm install a": [("npm", "a")],
            "echo '# texto' && npm install a": [("npm", "a")],
            "echo \"# it's\" && npm install a": [("npm", "a")],
            "echo \\# && npm install a": [("npm", "a")],
            "npm install a '#b' c": [("npm", "a"), ("npm", "c")],
            "npm install github:u/r#v1 a": [("npm", "a")],
            # Parece comentário e o shell roda: nada pode deixar de ser lido.
            "X=\\ #1 npm install a": [("npm", "a")],
            "echo fix\\ #12 ; npm install a": [("npm", "a")],
            # Tirar as aspas separaria o `--prefix` do nome: vale a soma das duas leituras.
            "npm install ${X:+ #} --prefix 'x; y' a": [("npm", "a")],
        }
        for comando, esperado in casos.items():
            self.assertEqual(pk.installs(comando), esperado, comando)
        # Com o possível comentário, a instalação continua contando como sem nome.
        for comando in ("npm install # instala tudo", "npm install #", "npm i # it's"):
            self.assertEqual(pk.bare_install(comando), "npm", comando)
        self.assertEqual(pk.bare_install("pip install -r requirements.txt # it's"), "pypi")
        self.assertEqual(pk.bare_install("uv sync # don't"), "pypi")
        for comando in ("# npm install a", "echo oi # npm install a", "ls # it's\n# don't"):
            self.assertFalse(pk.has_install(comando), comando)

    def test_so_tira_aspas_de_comentario_e_de_corpo_de_heredoc(self):
        casos = {
            "a 'b # c' \"d # e\" \\# f": "a 'b # c' \"d # e\" \\# f",
            "a # b's \"c\nd 'e'": "a # bs c\nd 'e'",
            "a # b\\ c\\'d \\\ne": "a # b cd \\\ne",
            "a\\ #b's": "a\\ #b's",
            "${X:+ #} git 'commit'": "${X:+ #} git commit",
            "cat <<EOF\nit's \"x\nEOF\ny 'z'": "cat <<EOF\nits x\nEOF\ny 'z'",
            "cat <<-'A B'\n\tit's\n\tA B\ny 'z'": "cat <<-'A B'\n\tits\n\tA B\ny 'z'",
            "cat <<< 'x # y'": "cat <<< 'x # y'",
            "x <<EOF\nsem fim 'a": "x <<EOF\nsem fim a",
        }
        for comando, esperado in casos.items():
            self.assertEqual(pk.without_inert_quotes(comando), esperado, comando)

    def test_corpo_de_heredoc_nao_abre_nem_fecha_aspas_do_comando(self):
        casos = {
            "cat <<EOF\nit's\nEOF\nnpm install a": [("npm", "a")],
            "cat <<'EOF'\nit's \"x\nEOF\necho 'k' ; npm install a ; echo 'z'": [("npm", "a")],
            "cat <<-EOF\n\tdon't\n\tEOF\nnpm install a # '": [("npm", "a")],
            "cat <<A <<B\nit's\nA\ndon't\nB\nnpm install a": [("npm", "a")],
            # O corpo entregue a um shell roda: continua na análise.
            "bash <<EOF\nnpm install a\nEOF": [("npm", "a")],
            # `<<<` não é heredoc.
            "cat <<< 'x # y' ; npm install a": [("npm", "a")],
        }
        for comando, esperado in casos.items():
            self.assertEqual(pk.installs(comando), esperado, comando)
        self.assertFalse(pk.has_install("cat > n.md <<'EOF'\nDon't # forget\nEOF"))

    def test_aspa_que_nao_fecha_nao_desarma_o_reconhecimento(self):
        # Sem saber onde as aspas valem, a análise segue sem elas em vez de desistir da linha.
        casos = {
            "npm install 'aspas abertas": [("npm", "aspas"), ("npm", "abertas")],
            "echo $'it\\'s' ; npm install a": [("npm", "a")],
            "echo \"abre ; npm install a": [("npm", "a")],
        }
        for comando, esperado in casos.items():
            self.assertEqual(pk.installs(comando), esperado, comando)
        # O texto com apóstrofo que não é instalação segue sem decisão.
        for comando in ("echo it's", "git commit -F - <<'EOF'\nIt's done\nEOF",
                        "grep -rn \"it's\" docs", "git commit -m 'don''t' # it's"):
            self.assertFalse(pk.has_install(comando), comando)

    def test_comando_embrulhado_num_shell_em_outras_formas(self):
        for comando in ("sh -ce 'npm install a'", "bash -cx 'npm install a'",
                        "bash -c -- 'npm install a'", "bash -lc 'npm install a'",
                        "bash -euo pipefail -c 'npm install a'", "bash -c -e 'npm install a'",
                        "bash -c -o pipefail 'npm install a'", "ksh -c 'npm install a'",
                        "bash -c -O extglob 'npm install a'",
                        "sudo timeout 60 npm install a", "sudo env CI=1 npm install a",
                        "nohup nice npm install a",
                        "eval npm install a", "eval 'npm install a'",
                        "timeout 60 npm install a", "timeout -k 5 2m npm install a",
                        "{ npm install a; }", "! npm install a",
                        "if true; then npm install a; fi",
                        "if npm install a; then echo ok; else echo falhou; fi",
                        "for p in x y; do npm install a; done",
                        "while false; do npm install a; done"):
            self.assertEqual(pk.installs(comando), [("npm", "a")], comando)
        for comando in ("bash script.sh -x", "bash --rcfile npm install a", "bash -c 'echo oi'",
                        "sh -c ls arg", "timeout 60 pytest", "if true; then echo npm install a; fi"):
            self.assertEqual(pk.installs(comando), [], comando)

    def test_embrulho_e_relido_ate_um_limite_de_niveis(self):
        self.assertEqual(pk.installs("eval eval eval npm install a"), [("npm", "a")])
        self.assertEqual(pk.installs("bash -c \"sh -c 'eval npm install a'\""), [("npm", "a")])
        self.assertEqual(pk.installs("npx -c \"npx -c 'npx -c ls'\""), [])
        # Além do limite não relê, e avisa quem chamou: o `pretool` nega o comando.
        inicio = time.monotonic()
        for comando in ("eval " * 400 + "npm install a # x", "eval eval eval eval ls",
                        "npx -c \"npx -c 'npx -c \\\"npx -c ls\\\"'\"",
                        "bash -c \"eval sh -c 'eval ls'\""):
            for leitura in (pk.installs, pk.has_install, pk.bare_install, pk.remote_sources):
                with self.assertRaises(pk.TooWrapped, msg=comando):
                    leitura(comando)
        self.assertLess(time.monotonic() - inicio, 2)

    def test_apelidos_do_npm_para_os_subcomandos_que_instalam(self):
        for sub in ("in", "ins", "inst", "insta", "instal", "isnt", "isnta", "isntal", "isntall",
                    "it", "install-test"):
            self.assertEqual(pk.installs(f"npm {sub} a"), [("npm", "a")], sub)
            self.assertEqual(pk.bare_install(f"npm {sub}"), "npm", sub)
        for sub in ("clean-install", "ic", "install-clean", "isntall-clean", "cit", "sit",
                    "install-ci-test", "clean-install-test", "u", "udpate"):
            self.assertEqual(pk.bare_install(f"npm {sub}"), "npm", sub)
        for sub in ("init", "info", "t", "run", "ls", "uninstall"):
            self.assertFalse(pk.has_install(f"npm {sub} a"), sub)

    def test_comandos_que_rodam_pacote_sem_instalar_no_projeto(self):
        casos = {
            "npm exec tool": [("npm", "tool")],
            "npm x tool arg": [("npm", "tool")],
            "npm exec -- tool --help": [("npm", "tool")],
            "npm exec --package=outro-pacote -- comando": [("npm", "outro-pacote")],
            "npm exec --package outro-pacote -- comando": [("npm", "outro-pacote")],
            "npm exec --package a --package b -- comando": [("npm", "a"), ("npm", "b")],
            "npm --prefix x exec tool": [("npm", "tool")],
            "npm exec --yes tool": [("npm", "tool")],
            # O texto do `-c` roda num shell, com os pacotes de `--package` à mão.
            "npx -c 'npm install a'": [("npm", "a")],
            "npm exec -c 'npm install a'": [("npm", "a")],
            "npm exec --call='pip install a'": [("pypi", "a")],
            "npx -p outro-pacote -c 'comando --flag'": [("npm", "outro-pacote")],
            "npm x -y tool": [("npm", "tool")],
            "bun x tool arg": [("npm", "tool")],
            "bun x -p outro-pacote comando": [("npm", "outro-pacote")],
            "pnpm dlx --package=outro-pacote comando": [("npm", "outro-pacote")],
            "yarn dlx -p outro-pacote comando": [("npm", "outro-pacote")],
            "uv run --with rich pytest": [("pypi", "rich")],
            "uv run -w rich pytest": [("pypi", "rich")],
            "uv run --env-file .env --with rich pytest": [("pypi", "rich")],
            "uv run --package app --only-group dev --color never -w rich pytest": [("pypi", "rich")],
            "uvx -w rich tool": [("pypi", "tool"), ("pypi", "rich")],
            "uv tool run -w rich tool": [("pypi", "tool"), ("pypi", "rich")],
            "uv run --with a,b --with=c python x.py": [("pypi", "a"), ("pypi", "b"), ("pypi", "c")],
            "uv run --no-project --with a python x.py": [("pypi", "a")],
            # Depois do comando que o `uv run` roda, a opção é dele, não do `uv`.
            "uv run pytest --with a": [],
            "uv run python x.py": [],
            # Só rodam o que já está instalado no projeto.
            "npm exec": [], "pnpm exec tool": [], "yarn exec tool": [], "npm explain tool": [],
        }
        for comando, esperado in casos.items():
            self.assertEqual(pk.installs(comando), esperado, comando)
        self.assertTrue(pk.has_install("uv run --no-project --with a python x.py"))
        self.assertFalse(pk.has_install("npm exec"))
        # Conta como instalação sem nome, como o `pip -r`. O arquivo só é lido se for um
        # `requirements*.txt` da raiz.
        self.assertEqual(pk.bare_install("uv run --no-project --with-requirements r.txt x.py"), "pypi")
        self.assertEqual(pk.bare_install("uv run --no-sync --with-requirements=r.txt x.py"), "pypi")
        self.assertIsNone(pk.bare_install("uv run --no-project x.py --with-requirements r.txt"))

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

    def test_instalacao_sem_nome_que_atualiza_ou_sincroniza(self):
        casos = {
            "uv run pytest": "pypi", "uv run python x.py": "pypi", "uv run --python 3.12 pytest": "pypi",
            "uv run --with rich pytest": "pypi", "cd app && uv run pytest -k x": "pypi",
            "uv run --no-sync pytest": None, "uv run --frozen pytest": None,
            "uv run --no-project pytest": None, "uv run --script x.py": None,
            "uv --frozen run pytest": None, "uv run --python 3.12 --no-sync pytest": None,
            "uv run": "pypi", "uv tool run ruff": None,
            "npm update": "npm", "npm up": "npm", "npm upgrade": "npm",
            "pnpm update": "npm", "pnpm up": "npm", "pnpm upgrade": "npm",
            "yarn upgrade": "npm", "yarn up": "npm", "bun update": "npm",
            "npm outdated": None, "yarn upgrade-interactive": None, "echo npm update": None,
        }
        for comando, esperado in casos.items():
            self.assertEqual(pk.bare_install(comando), esperado, comando)

    def test_registro_diferente_do_oficial_entra_em_remote_sources(self):
        casos = {
            "npm install x --registry https://outro.invalid/": [("npm", "https://outro.invalid/")],
            "npm install --registry=https://outro.invalid/ x": [("npm", "https://outro.invalid/")],
            "pnpm add x --registry https://outro.invalid/": [("npm", "https://outro.invalid/")],
            "pip install x -i https://outro.invalid/simple": [("pypi", "https://outro.invalid/simple")],
            "pip install x --index-url https://outro.invalid/simple":
                [("pypi", "https://outro.invalid/simple")],
            "pip install x --extra-index-url=https://outro.invalid/simple":
                [("pypi", "https://outro.invalid/simple")],
            "uv pip install x --index https://outro.invalid/simple":
                [("pypi", "https://outro.invalid/simple")],
            "uv add x --index https://outro.invalid/simple": [("pypi", "https://outro.invalid/simple")],
            "python -m pip install x -i https://outro.invalid/simple":
                [("pypi", "https://outro.invalid/simple")],
            "pip install x -i https://a.invalid/ --extra-index-url https://b.invalid/":
                [("pypi", "https://a.invalid/"), ("pypi", "https://b.invalid/")],
            "npm install x": [], "pip install x": [],
            "npm view x --registry https://outro.invalid/": [],
            "pip download x -i https://outro.invalid/simple": [],
        }
        for comando, esperado in casos.items():
            self.assertEqual(pk.remote_sources(comando), esperado, comando)
        # Os pacotes com nome continuam sendo conferidos e listados.
        self.assertEqual(pk.installs("npm install x --registry https://outro.invalid/"), [("npm", "x")])
        self.assertEqual(pk.installs("pip install x -i https://outro.invalid/simple"), [("pypi", "x")])

    def test_apelido_de_pacote_confere_o_nome_que_sera_instalado(self):
        casos = {
            "npm install x@npm:y": [("npm", "y")],
            "npm install x@npm:y@^1.2": [("npm", "y")],
            "npm install x@npm:@escopo/y@1": [("npm", "@escopo/y")],
            "npm install @escopo/x@npm:y": [("npm", "y")],
            "npm install z x@npm:y": [("npm", "z"), ("npm", "y")],
        }
        for comando, esperado in casos.items():
            self.assertEqual(pk.installs(comando), esperado, comando)

    def test_valor_de_opcao_nao_vira_nome_de_pacote(self):
        casos = {
            "uv add x --rev abc": [("pypi", "x")],
            "uv add x --tag v1": [("pypi", "x")],
            "uv add x --branch b": [("pypi", "x")],
            "uv add x --git https://exemplo.invalid/r --rev abc": [("pypi", "x")],
            "uv add --git https://exemplo.invalid/r --branch b x": [("pypi", "x")],
            "pip install --upgrade-strategy eager x": [("pypi", "x")],
            "pip install --progress-bar off x": [("pypi", "x")],
            "uv pip install --progress-bar off x": [("pypi", "x")],
        }
        for comando, esperado in casos.items():
            self.assertEqual(pk.installs(comando), esperado, comando)
        self.assertEqual(pk.remote_sources("uv add x --git https://exemplo.invalid/r --tag v1"),
                         [("pypi", "https://exemplo.invalid/r")])
        self.assertEqual(pk.remote_sources("uv add --git https://exemplo.invalid/r x"),
                         [("pypi", "https://exemplo.invalid/r")])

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

    def test_known_nome_sem_escopo_nao_vale_para_o_pacote_com_escopo(self):
        def trava(texto):
            (self.p / "package-lock.json").write_text(texto, encoding="utf-8")
        trava('{"packages": {"node_modules/ms": {}}}')
        self.assertTrue(pk.known(self.p, "npm", "ms"))
        trava('{"packages": {"node_modules/a": {}, "node_modules/a/node_modules/ms": {}}}')
        self.assertTrue(pk.known(self.p, "npm", "ms"))
        trava('{"packages": {"node_modules/@types/ms": {}}}')
        self.assertFalse(pk.known(self.p, "npm", "ms"))
        self.assertTrue(pk.known(self.p, "npm", "@types/ms"))
        trava('{"packages": {"node_modules/@radix-ui/react-dialog": {}}}')
        self.assertFalse(pk.known(self.p, "npm", "react-dialog"))
        self.assertTrue(pk.known(self.p, "npm", "@radix-ui/react-dialog"))
        (self.p / "package-lock.json").unlink()
        (self.p / "yarn.lock").write_text('"@tanstack/react-query@^5.0.0":\n  version "5.0.0"\n',
                                          encoding="utf-8")
        self.assertFalse(pk.known(self.p, "npm", "react-query"))
        self.assertTrue(pk.known(self.p, "npm", "@tanstack/react-query"))

    def test_arquivos_de_travamento_e_manifesto_sao_lidos_uma_vez_por_chamada(self):
        chamadas = []
        original = pk.lib.git_output

        def conta(*args):
            chamadas.append(args)
            return original(*args)
        with mock.patch.object(pk.lib, "git_output", side_effect=conta):
            pk._new_packages(self.p, "npm install a")
            com_um = len(chamadas)
            chamadas.clear()
            pk._new_packages(self.p, "npm install a b c d e")
        self.assertEqual(len(chamadas), com_um)
        self.assertEqual(com_um, len(pk.MANIFESTS["npm"]) + len(pk.LOCKS["npm"]))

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

    def _resposta(self, partes, cabecalhos=None):
        class Resposta:
            def __init__(self):
                self.partes = list(partes)
                self.headers = dict(cabecalhos or {})

            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

            def read(self, n=-1):
                return self.partes.pop(0) if self.partes else b""

            read1 = read
        return Resposta()

    def test_a_consulta_pede_gzip_e_le_a_resposta_comprimida(self):
        corpo = gzip.compress(b'{"time": {"created": "2015-03-10T12:00:00Z"}}')
        partes = [corpo[:10], corpo[10:25], corpo[25:]]  # chega aos poucos
        resposta = self._resposta(partes, {"Content-Encoding": "gzip"})
        with mock.patch("urllib.request.urlopen", return_value=resposta) as urlopen:
            self.assertEqual(pk.registry_info("npm", "x"), ("existe", date(2015, 3, 10)))
        pedido = urlopen.call_args.args[0]
        self.assertEqual(pedido.get_header("Accept-encoding"), "gzip")

    def test_resposta_sem_compressao_continua_funcionando(self):
        corpo = [b'{"time": {"created": ', b'"2015-03-10T12:00:00Z"}}']
        with mock.patch("urllib.request.urlopen", return_value=self._resposta(corpo)):
            self.assertEqual(pk.registry_info("npm", "x"), ("existe", date(2015, 3, 10)))

    def test_o_teto_vale_para_o_tamanho_ja_descomprimido(self):
        # Pequeno comprimido, grande descomprimido: o teto de 100 bytes é estourado.
        corpo = gzip.compress(b'{"time": {"created": "2015-03-10T12:00:00Z"}}' + b" " * 5000)
        self.assertLess(len(corpo), 100)
        resposta = self._resposta([corpo], {"Content-Encoding": "gzip"})
        with mock.patch("urllib.request.urlopen", return_value=resposta), \
                mock.patch.object(pk, "MAX_RESPONSE", 100):
            self.assertEqual(pk.registry_info("npm", "x"), ("existe", None))

    def test_gzip_corrompido_vira_sem_resposta(self):
        resposta = self._resposta([b"isto nao e gzip"], {"Content-Encoding": "gzip"})
        with mock.patch("urllib.request.urlopen", return_value=resposta):
            self.assertEqual(pk.registry_info("npm", "x"), ("sem_resposta", None))

    def test_resposta_que_passa_do_prazo_total_existe_mas_sem_a_idade(self):
        corpo = [b'{"time": ', b'{"created": ', b'"2015-03-10T12:00:00Z"}}']
        relogio = itertools.count(0, 3)  # cada leitura "gasta" 3 s, sem dormir
        with mock.patch("urllib.request.urlopen", return_value=self._resposta(corpo)), \
                mock.patch.object(pk.time, "monotonic", side_effect=lambda: next(relogio)):
            self.assertEqual(pk.registry_info("npm", "x"), ("existe", None))
        relogio = itertools.count(0, 0)
        with mock.patch("urllib.request.urlopen", return_value=self._resposta(corpo)), \
                mock.patch.object(pk.time, "monotonic", side_effect=lambda: next(relogio)):
            self.assertEqual(pk.registry_info("npm", "x"), ("existe", date(2015, 3, 10)))

    def test_resposta_maior_que_o_teto_existe_mas_sem_a_idade(self):
        corpo = [b'{"time": {"created": "2015-03-10T12:00:00Z"}', b'}' + b" " * 100]
        with mock.patch("urllib.request.urlopen", return_value=self._resposta(corpo)), \
                mock.patch.object(pk, "MAX_RESPONSE", 50):
            self.assertEqual(pk.registry_info("npm", "x"), ("existe", None))

    def test_leitura_que_estoura_o_tempo_do_soquete_existe_mas_sem_a_idade(self):
        resposta = self._resposta([b'{"time": '])
        leitura = resposta.read
        chamadas = []

        def lenta(n=-1):
            chamadas.append(1)
            if len(chamadas) > 1:
                raise TimeoutError("timed out")
            return leitura(n)
        resposta.read = resposta.read1 = lenta
        with mock.patch("urllib.request.urlopen", return_value=resposta):
            self.assertEqual(pk.registry_info("npm", "x"), ("existe", None))

    def test_erros_do_registro(self):
        erro = _erro_http
        for causa, esperado in ((erro(404), "nao_existe"), (erro(500), "sem_resposta"),
                                (erro(403), "sem_resposta"),
                                (URLError("sem rede"), "sem_resposta"),
                                (TimeoutError(), "sem_resposta")):
            with mock.patch("urllib.request.urlopen", side_effect=causa):
                self.assertEqual(pk.registry_info("npm", "x"), (esperado, None), repr(causa))

    def test_importar_o_modulo_nao_importa_a_rede(self):
        kit = Path(__file__).resolve().parent.parent / "plugins" / "nocode-sdd" / "kit" / "checks"
        codigo = ("import sys; sys.dont_write_bytecode = True; sys.path.insert(0, sys.argv[1]); "
                  "import _packages; "
                  "bad = [m for m in ('urllib.request', 'http.client', 'concurrent.futures', 'zlib') "
                  "if m in sys.modules]; "
                  "sys.exit(1 if bad else 0)")
        resultado = subprocess.run([sys.executable, "-I", "-c", codigo, str(kit)],
                                   capture_output=True, text=True)
        self.assertEqual(resultado.returncode, 0, resultado.stderr)

class RegistryFailureTest(PackagesBase):
    """O que a regra faz com cada tipo de falha do registro (consultas simuladas, sem rede)."""

    def _urlopen(self, por_nome):
        """`urlopen` falso: `por_nome` leva o nome do pacote (último trecho do endereço) a uma
        resposta ou a uma exceção."""
        def urlopen(pedido, timeout=None):
            nome = pedido.full_url.removesuffix("/json").rstrip("/").rsplit("/", 1)[-1]
            acao = por_nome[nome]
            if callable(acao):  # erro criado só se for levantado, para não sobrar sem fechar
                acao = acao()
            if isinstance(acao, BaseException):
                raise acao
            return acao
        return urlopen

    def _resposta(self, partes):
        return RegistryTest._resposta(self, partes)

    def test_pacote_grande_que_estoura_o_teto_existe_e_nao_cala_o_registro(self):
        grande = self._resposta([b'{"time": {"created": "2015-03-10T12:00:00Z"}}' + b" " * 500])
        falso = self._urlopen({
            "pacote-grande": grande,
            INEXISTENTE: lambda: _erro_http(404)})
        with mock.patch("urllib.request.urlopen", side_effect=falso), \
                mock.patch.object(pk, "MAX_RESPONSE", 100), mock.patch.object(pk, "MAX_WORKERS", 1):
            decisao, motivo = pk.check(self.p, f"npm install pacote-grande {INEXISTENTE}")
        self.assertEqual(decisao, "deny")  # o nome inventado continua negado
        self.assertIn(INEXISTENTE, motivo)

    def test_pacote_que_estoura_o_teto_diz_que_existe_sem_a_idade(self):
        grande = self._resposta([b'{"time": {"created": "2015-03-10T12:00:00Z"}}' + b" " * 500])
        with mock.patch("urllib.request.urlopen", return_value=grande), \
                mock.patch.object(pk, "MAX_RESPONSE", 100):
            decisao, motivo = pk.check(self.p, "npm install pacote-grande")
        self.assertEqual(decisao, "ask")
        self.assertIn("pacote-grande existe no registro oficial; não consegui conferir há quanto "
                      "tempo.", motivo)

    def test_falha_de_conexao_cala_o_registro_para_os_demais_nomes(self):
        falso = self._urlopen({
            "primeiro": URLError("sem rede"),
            INEXISTENTE: lambda: _erro_http(404)})
        with mock.patch("urllib.request.urlopen", side_effect=falso), \
                mock.patch.object(pk, "MAX_WORKERS", 1):
            decisao, motivo = pk.check(self.p, f"npm install primeiro {INEXISTENTE}")
        self.assertEqual(decisao, "ask")  # o segundo nem foi perguntado
        self.assertIn(f"Não consegui conferir primeiro e {INEXISTENTE} no registro oficial.", motivo)

    def test_erro_5xx_tambem_cala_o_registro(self):
        falso = self._urlopen({
            "primeiro": lambda: _erro_http(503),
            INEXISTENTE: lambda: _erro_http(404)})
        with mock.patch("urllib.request.urlopen", side_effect=falso), \
                mock.patch.object(pk, "MAX_WORKERS", 1):
            decisao, _ = pk.check(self.p, f"npm install primeiro {INEXISTENTE}")
        self.assertEqual(decisao, "ask")

    def test_o_silencio_vale_so_para_o_ecossistema_que_falhou(self):
        falso = self._urlopen({
            "primeiro": URLError("sem rede"),
            INEXISTENTE: lambda: _erro_http(404)})
        with mock.patch("urllib.request.urlopen", side_effect=falso), \
                mock.patch.object(pk, "MAX_WORKERS", 1):
            decisao, motivo = pk.check(self.p, f"npm install primeiro && pip install {INEXISTENTE}")
        self.assertEqual(decisao, "deny")
        self.assertIn("PyPI", motivo)


class ParallelTest(PackagesBase):
    """As consultas de uma instalação rodam juntas, com prazo para a regra inteira."""

    def _espera_estar_em_paralelo(self, quantas):
        ativas, lock, juntas = [0], threading.Lock(), threading.Event()
        pico = [0]

        def consulta(ecossistema, nome, limite=None):
            with lock:
                ativas[0] += 1
                pico[0] = max(pico[0], ativas[0])
                if ativas[0] >= quantas:
                    juntas.set()
            juntas.wait(10)  # as primeiras só avançam quando há `quantas` em andamento
            with lock:
                ativas[0] -= 1
            return "existe", date(2015, 3, 10)
        return consulta, pico

    def test_dez_consultas_rodam_ate_oito_ao_mesmo_tempo(self):
        nomes = [f"pacote-{i}" for i in range(10)]
        consulta, pico = self._espera_estar_em_paralelo(8)
        inicio = time.monotonic()
        with mock.patch.object(pk, "_registry_query", side_effect=consulta):
            decisao, motivo = pk.check(self.p, "npm install " + " ".join(nomes))
        self.assertLess(time.monotonic() - inicio, 5)
        self.assertEqual(pico[0], 8)
        self.assertEqual(decisao, "ask")
        # A ordem na frase é a do comando, e não a da chegada.
        self.assertIn("Existem no registro oficial há mais de 90 dias: " + ", ".join(nomes) + ".", motivo)

    def test_o_que_nao_termina_no_prazo_sai_como_nao_conferido(self):
        solta = threading.Event()
        self.addCleanup(solta.set)

        def consulta(ecossistema, nome, limite=None):
            if nome == "lento":
                solta.wait(10)
            return "existe", date(2015, 3, 10)
        with mock.patch.object(pk, "_registry_query", side_effect=consulta), \
                mock.patch.object(pk, "RULE_LIMIT", 0.3):
            inicio = time.monotonic()
            decisao, motivo = pk.check(self.p, "npm install rapido lento outro")
            gasto = time.monotonic() - inicio
        self.assertLess(gasto, 3)
        self.assertEqual(decisao, "ask")
        self.assertIn("Não consegui conferir lento no registro oficial.", motivo)
        self.assertIn("Existem no registro oficial há mais de 90 dias: rapido, outro.", motivo)
        self.assertTrue(pk.LEFTOVER)
        pk.LEFTOVER = False
        solta.set()
        fim = time.monotonic() + 5
        while any(t.name.startswith("ThreadPoolExecutor") for t in threading.enumerate()) \
                and time.monotonic() < fim:
            time.sleep(0.05)
        self.assertFalse([t for t in threading.enumerate() if t.name.startswith("ThreadPoolExecutor")])

    def test_consulta_pendente_que_nao_esta_rodando_nem_terminou_marca_sobra(self):
        from concurrent.futures import Future
        parada = Future()  # nem rodando nem terminada: a thread a pegou da fila depois do `wait`
        self.addCleanup(setattr, pk, "LEFTOVER", False)
        pool = mock.MagicMock()
        pool.submit.side_effect = [parada, Future()]
        with mock.patch("concurrent.futures.ThreadPoolExecutor", return_value=pool), \
                mock.patch("concurrent.futures.wait", side_effect=lambda fs, timeout=None: (set(), set(fs))):
            pk._lookup([("npm", "a"), ("npm", "b")])
        self.assertIs(pk.LEFTOVER, True)

    def test_falha_ao_criar_a_thread_marca_sobra(self):
        self.addCleanup(setattr, pk, "LEFTOVER", False)
        pool = mock.MagicMock()
        pool.submit.side_effect = RuntimeError("sem thread")
        with mock.patch("concurrent.futures.ThreadPoolExecutor", return_value=pool):
            pk._lookup([("npm", "a"), ("npm", "b")])
        self.assertIs(pk.LEFTOVER, True)

    def test_erro_dentro_da_consulta_vira_nao_conferido(self):
        def consulta(ecossistema, nome, limite=None):
            if nome == "quebra":
                raise RuntimeError("falha qualquer")
            return "existe", date(2015, 3, 10)
        with mock.patch.object(pk, "_registry_query", side_effect=consulta):
            decisao, motivo = pk.check(self.p, "npm install quebra bom")
        self.assertEqual(decisao, "ask")
        self.assertIn("Não consegui conferir quebra no registro oficial.", motivo)

    def test_o_guard_termina_mesmo_com_consulta_pendurada(self):
        kit = Path(__file__).resolve().parent.parent / "plugins" / "nocode-sdd" / "kit" / "checks"
        evento = json.dumps({"tool_name": "Bash", "tool_input": {"command": "npm install aa bb"},
                             "permission_mode": "default", "cwd": str(self.p)})
        codigo = (
            "import sys, time, importlib.machinery, importlib.util\n"
            "sys.dont_write_bytecode = True\n"
            f"sys.path.insert(0, {str(kit)!r})\n"
            "import _packages as pk\n"
            "pk._registry_query = lambda *a, **k: time.sleep(60)\n"
            "pk.RULE_LIMIT = 0.5\n"
            f"loader = importlib.machinery.SourceFileLoader('pretool', {str(kit / 'pretool')!r})\n"
            "spec = importlib.util.spec_from_loader('pretool', loader)\n"
            "mod = importlib.util.module_from_spec(spec); loader.exec_module(mod)\n"
            "sys.exit(mod.main())\n")
        inicio = time.monotonic()
        resultado = subprocess.run([sys.executable, "-I", "-c", codigo], input=evento,
                                   capture_output=True, text=True, timeout=30)
        self.assertLess(time.monotonic() - inicio, 20)
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        self.assertIn("Não consegui conferir aa e bb", json.loads(resultado.stdout)[
            "hookSpecificOutput"]["permissionDecisionReason"])


class PackageRuleTest(PackagesBase):
    def test_negacao_de_outra_regra_vence_o_pedido_de_confirmacao_do_pacote(self):
        # Sem isto, o clique no aviso do pacote rodaria junto uma aprovação de gate que ninguém viu.
        for comando in (f"npm install {ANTIGO} && scripts/checks/approve gate1",
                        f"scripts/checks/approve gate1; pip install {ANTIGO}"):
            decisao, motivo = self.bash(comando)
            self.assertEqual(decisao, "deny", comando)
            self.assertIn("O comando de aprovação roda sozinho", motivo)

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

    def test_nome_que_nao_existe_e_negado_tambem_nas_formas_que_escapavam(self):
        # Achados da revisão de segurança de 2026-12-14: apóstrofo em comentário e os comandos
        # que rodam um pacote sem instalá-lo no projeto.
        for comando, registro in ((f"uv add {INEXISTENTE} # '", "PyPI"),
                                  (f"pip install {INEXISTENTE} # it's", "PyPI"),
                                  (f"# don't forget\nnpm install {INEXISTENTE} # it's needed", "npm"),
                                  (f"npx -c 'npm install {INEXISTENTE}'", "npm"),
                                  (f"npm exec {INEXISTENTE}", "npm"),
                                  (f"npm x {INEXISTENTE}", "npm"),
                                  (f"npm exec --package={INEXISTENTE} -- comando", "npm"),
                                  (f"bun x {INEXISTENTE}", "npm"),
                                  (f"sh -ce 'npm install {INEXISTENTE}'", "npm"),
                                  (f"uv run --with {INEXISTENTE} python x.py", "PyPI")):
            decisao, motivo = self.bash(comando)
            self.assertEqual(decisao, "deny", comando)
            self.assertIn(f"O pacote {INEXISTENTE} não existe no registro oficial de {registro}.",
                          motivo, comando)

    def test_instalacao_embrulhada_alem_do_limite_e_negada(self):
        # O `npx -c` não conta como embrulho na regra dos hooks de commit: quem nega é a de pacotes.
        for comando in (f"eval eval eval eval npm install {INEXISTENTE}",
                        f"npx -c \"npx -c 'npx -c \\\"npx -c \\\\\\\"npm install {ANTIGO}\\\\\\\"\\\"'\"",
                        f"npm install {ANTIGO} && npx -c \"npx -c 'npx -c \\\"npx -c ls\\\"'\""):
            decisao, motivo = self.bash(comando)
            self.assertEqual(decisao, "deny", comando)
            self.assertIn("embrulhado demais para ser conferido", motivo, comando)

    def test_pacote_que_existe_pede_confirmacao_nas_formas_que_escapavam(self):
        for comando in (f"npm exec {ANTIGO}", f"bun x {ANTIGO}",
                        f"uv run --with {ANTIGO} python x.py", f"uv add {ANTIGO} # '"):
            decisao, motivo = self.bash(comando)
            self.assertEqual(decisao, "ask", comando)
            self.assertIn(f"O agente quer instalar {ANTIGO}, que ainda não faz parte do projeto.",
                          motivo, comando)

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
                    "Este tipo de pacote não é conferido no registro: serde. Você confirma?")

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

    def test_nome_sem_escopo_nao_passa_porque_so_existe_o_pacote_com_escopo(self):
        (self.p / "package-lock.json").write_text(
            f'{{"packages": {{"node_modules/@escopo/{INEXISTENTE}": {{}}, '
            f'"node_modules/@escopo/{ANTIGO}": {{}}}}}}', encoding="utf-8")
        decisao, motivo = self.bash(f"npm install {INEXISTENTE}")
        self.assertEqual(decisao, "deny")
        self.assertIn(INEXISTENTE, motivo)
        decisao, motivo = self.bash(f"npm i {ANTIGO}")
        self.assertEqual(decisao, "ask")
        self.assertEqual(self.bash(f"npm i @escopo/{ANTIGO}"), (None, ""))

    def _pyproject(self, *dependencias):
        lista = ", ".join(f'"{d}"' for d in dependencias)
        (self.p / "pyproject.toml").write_text(
            f'[project]\nname = "x"\ndependencies = [{lista}]\n', encoding="utf-8")

    def test_uv_run_com_dependencia_nova_no_pyproject_pede_confirmacao(self):
        self._pyproject(ANTIGO)
        decisao, motivo = self.bash("uv run pytest")
        self.assertEqual(decisao, "ask")
        self.assertIn(ANTIGO, motivo)
        self.assertIn("existe no registro oficial desde maio de 2016", motivo)

    def test_uv_run_com_tudo_no_travamento_nao_decide(self):
        self._pyproject(ANTIGO)
        (self.p / "uv.lock").write_text(f'[[package]]\nname = "{ANTIGO}"\n', encoding="utf-8")
        self.assertEqual(self.bash("uv run pytest"), (None, ""))

    def test_uv_run_que_nao_sincroniza_ou_sem_pyproject_nao_decide(self):
        self.assertEqual(self.bash("uv run pytest"), (None, ""))  # sem pyproject
        self._pyproject(ANTIGO)
        for comando in ("uv run --no-sync pytest", "uv run --frozen pytest",
                        "uv run --no-project pytest", "uv run --script x.py"):
            self.assertEqual(self.bash(comando), (None, ""), comando)

    def test_opcao_do_programa_rodado_pelo_uv_run_nao_e_opcao_de_instalacao(self):
        comandos = ("uv run python -i x.py", "uv run sed -i s/a/b/ f.txt", "uv run pytest --index foo")
        for comando in comandos:  # sem pyproject.toml
            self.assertEqual(self.bash(comando), (None, ""), comando)
            self.assertIsNone(pk.check(self.p, comando), comando)
        self._pyproject(ANTIGO)
        (self.p / "uv.lock").write_text(f'[[package]]\nname = "{ANTIGO}"\n', encoding="utf-8")
        for comando in comandos:  # projeto com tudo no uv.lock
            self.assertEqual(self.bash(comando), (None, ""), comando)

    def test_opcao_do_proprio_uv_run_continua_contando(self):
        decisao, motivo = self.bash("uv run --index https://outro.invalid/ pytest")
        self.assertEqual(decisao, "ask")
        self.assertIn("https://outro.invalid/, que vem de fora do registro oficial", motivo)

    def test_atualizacao_com_dependencia_nova_no_manifesto_pede_confirmacao(self):
        self.commit(**{"package.json": json.dumps({"dependencies": {}})})
        (self.p / "package.json").write_text(
            json.dumps({"dependencies": {ANTIGO: "1"}}), encoding="utf-8")
        for comando in ("npm update", "pnpm up", "yarn upgrade", "bun update"):
            decisao, motivo = self.bash(comando)
            self.assertEqual(decisao, "ask", comando)
            self.assertIn(ANTIGO, motivo, comando)

    def test_atualizacao_sem_nada_novo_nao_decide(self):
        self.commit(**{"package.json": json.dumps({"dependencies": {"a": "1"}})})
        self.assertEqual(self.bash("npm update"), (None, ""))

    def test_registro_diferente_do_oficial_pede_confirmacao_com_o_endereco(self):
        for comando in (f"npm install {ANTIGO} --registry https://outro.invalid/",
                        f"pip install {ANTIGO} -i https://outro.invalid/",
                        f"pip install {ANTIGO} --index-url https://outro.invalid/",
                        f"pip install {ANTIGO} --extra-index-url https://outro.invalid/"):
            decisao, motivo = self.bash(comando)
            self.assertEqual(decisao, "ask", comando)
            self.assertIn("https://outro.invalid/, que vem de fora do registro oficial", motivo, comando)
            self.assertIn(f"{ANTIGO} existe no registro oficial desde", motivo, comando)

    def test_apelido_confere_o_pacote_que_sera_instalado(self):
        decisao, motivo = self.bash(f"npm install x@npm:{INEXISTENTE}")
        self.assertEqual(decisao, "deny")
        self.assertIn(INEXISTENTE, motivo)
        decisao, motivo = self.bash(f"npm install inventado@npm:{ANTIGO}")
        self.assertEqual(decisao, "ask")
        self.assertIn(f"{ANTIGO} existe no registro oficial desde março de 2015.", motivo)

    def _registra(self, ecossistema, nome, criado):
        if ecossistema == "npm":
            (self.registro / "npm" / nome).write_text(_npm_json(criado), encoding="utf-8")

    def test_seis_pacotes_a_frase_comeca_pelos_que_pedem_atencao(self):
        antigo2 = "nocode-fixture-antigo-2"
        self._registra("npm", antigo2, "2016-01-01")
        (self.registro / "npm" / "quebrado").write_text("isto nao e json", encoding="utf-8")
        decisao, motivo = self.bash(
            f"npm install {ANTIGO} {antigo2} {NOVO} quebrado github:u/r && cargo add serde")
        self.assertEqual(decisao, "ask")
        self.assertEqual(
            motivo,
            f"O agente quer instalar {ANTIGO}, {antigo2}, {NOVO}, quebrado e serde, que ainda não "
            "fazem parte do projeto. "
            "O agente quer instalar github:u/r, que vem de fora do registro oficial de pacotes e "
            "não pôde ser conferido. "
            f"{NOVO} foi publicado há {self.ha_dias} dias: pacote muito novo pede cuidado. "
            "Não consegui conferir quebrado no registro oficial. "
            "Este tipo de pacote não é conferido no registro: serde. "
            f"Existem no registro oficial há mais de 90 dias: {ANTIGO}, {antigo2}. "
            "Você confirma?")

    def test_um_antigo_entre_varios_vai_para_o_fim_sem_a_data(self):
        decisao, motivo = self.bash(f"npm install {ANTIGO} {NOVO}")
        self.assertEqual(decisao, "ask")
        self.assertTrue(motivo.endswith(
            f"{NOVO} foi publicado há {self.ha_dias} dias: pacote muito novo pede cuidado. "
            f"{ANTIGO} existe no registro oficial há mais de 90 dias. Você confirma?"), motivo)

    def test_o_limite_de_noventa_dias_na_borda(self):
        for dias, jovem in ((89, True), (90, False)):
            criado = (date.today() - timedelta(days=dias)).isoformat()
            (self.registro / "npm" / NOVO).write_text(_npm_json(criado), encoding="utf-8")
            decisao, motivo = self.bash(f"npm install {NOVO}")
            self.assertEqual(decisao, "ask")
            if jovem:
                self.assertIn(f"{NOVO} foi publicado há 89 dias", motivo)
            else:
                self.assertNotIn("foi publicado há", motivo)
                self.assertIn(f"{NOVO} existe no registro oficial desde", motivo)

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
