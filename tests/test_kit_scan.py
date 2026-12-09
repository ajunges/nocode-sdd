"""Testes da varredura de segredos (F-base-1) e de texto oculto (K-04)."""
import importlib.machinery
import importlib.util
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit_helpers import git, make_project, run  # noqa: E402
import _lib as lib  # noqa: E402
import _scan as scan  # noqa: E402
from kit_helpers import KIT  # noqa: E402

# Valores montados em tempo de execução (D23): nenhum arquivo versionado traz um segredo
# com formato real.
EXEMPLOS = {
    "chave privada": "-----BEGIN " + "RSA PRIVATE KEY-----",
    "AWS": "AK" + "IA" + "A" * 16,
    "GitHub": "gh" + "p_" + "a" * 36,
    "Anthropic": "sk-" + "ant-" + "a" * 30,
    "OpenAI": "sk-" + "proj-" + "a" * 30,
    "Stripe": "sk_" + "live_" + "a" * 24,
    "Slack": "xo" + "xb-" + "1" * 12,
    "Google": "AI" + "za" + "a" * 35,
}
MAIS_OPENAI = ("sk-" + "svcacct-" + "a" * 30, "sk-" + "admin-" + "a" * 30,
               "sk-" + "a" * 20 + "T3Blbk" + "FJ" + "a" * 20)
MAIS_GITHUB = ("gh" + "o_" + "a" * 36, "github_" + "pat_" + "a" * 30)
INVISIVEIS = ("\u202e", "\u200b", "\u2066", "\U000e0041", "\ufe01", "\x1b", "\u00ad", "\ufeff", "\ue000")


class ScanTest(unittest.TestCase):
    def test_cada_formato_de_segredo_e_apontado_pelo_nome(self):
        for nome, valor in EXEMPLOS.items():
            self.assertEqual(scan.secrets(f"a\nchave = {valor}\n"), [(2, nome)], nome)
        for valor in MAIS_OPENAI:
            self.assertEqual(scan.secrets(valor), [(1, "OpenAI")])
        for valor in MAIS_GITHUB:
            self.assertEqual(scan.secrets(valor), [(1, "GitHub")])
        self.assertEqual(len(scan.SECRET_FORMATS), 8)

    def test_texto_comum_nao_e_segredo(self):
        texto = "ghp_ curto\nsk-ant- sem valor\ntask_" + "gh" + "p_" + "a" * 36 + "\nAKIA\n"
        self.assertEqual(scan.secrets(texto), [])

    def test_o_valor_do_segredo_nunca_aparece_na_frase(self):
        arquivos = [(f"src/{i}.py", f"x = {v}\n".encode()) for i, v in enumerate(EXEMPLOS.values())]
        frases = scan.problems(arquivos)
        self.assertEqual(len(frases), len(EXEMPLOS))
        for frase in frases:
            self.assertTrue(frase.startswith("F-base-1 (segredos fora do código): src/"), frase)
            for valor in EXEMPLOS.values():
                self.assertNotIn(valor, frase)
                self.assertNotIn(valor[8:], frase)

    def test_linha_com_gitleaks_allow_passa(self):
        valor = EXEMPLOS["GitHub"]
        self.assertEqual(scan.secrets(f"x = {valor}  # gitleaks:allow\n"), [])
        self.assertEqual(scan.secrets(f"# gitleaks:allow\nx = {valor}\n"), [(2, "GitHub")])

    def test_arquivo_de_segredos_no_git_e_apontado_e_o_de_exemplo_nao(self):
        frases = scan.problems([(".env", b"A=1\n"), ("config/x.pem", b"\n"), (".env.example", b"A=\n")])
        self.assertEqual(len(frases), 2)
        self.assertIn("F-base-1 (segredos fora do código): .env é um arquivo de segredos e está no git.", frases[0])
        self.assertIn("config/x.pem é um arquivo de segredos", frases[1])

    def test_cada_caractere_oculto_e_apontado_com_linha_e_coluna(self):
        for ch in INVISIVEIS:
            self.assertEqual([(l, c) for l, c, _ in scan.hidden(f"a\nb{ch}c")], [(2, 2)], repr(ch))
        self.assertEqual(scan.hidden("\u202e")[0][2], "U+202E RIGHT-TO-LEFT OVERRIDE")

    def test_acento_emoji_e_marca_de_ordem_no_inicio_passam(self):
        self.assertEqual(scan.hidden("\ufeffação ⚠\ufe0f 👨\u200d💻\n"), [])
        self.assertEqual(scan.hidden("a\u200db"), [(1, 2, "U+200D ZERO WIDTH JOINER")])
        self.assertEqual(scan.hidden("tab\there\r\nok"), [])

    def test_emoji_de_tecla_passa_e_seletor_depois_de_letra_continua_apontado(self):
        for tecla in "0123456789#*":
            self.assertEqual(scan.hidden(f"{tecla}\ufe0f\u20e3\n"), [], tecla)
        self.assertEqual([(l, c) for l, c, _ in scan.hidden("a\ufe0f")], [(1, 2)])

    def test_texto_oculto_so_e_procurado_em_arquivo_de_instrucao(self):
        conteudo = "a\u200bb\n".encode()
        passam = ("src/app.py", "changes/archive/2026-12-01-0001-x/design.md", "README.txt",
                  "docs/notas.txt")
        for rel in passam:
            self.assertEqual(scan.problems([(rel, conteudo)]), [], rel)
        apontados = ("AGENTS.md", ".claude/settings.json", "docs/a.md", "changes/0002-y/design.md",
                     "pasta/SKILL.md", "sub/CLAUDE.md", ".cursor/rules/x.mdc", ".mcp.json",
                     "scripts/checks/protocol.md", "LEIAME.md")
        for rel in apontados:
            self.assertEqual(
                scan.problems([(rel, conteudo)]),
                [f"K-04 (sem texto oculto): {rel}:1:2 traz um caractere invisível "
                 "(U+200B ZERO WIDTH SPACE). Remova-o."], rel)

    def test_binario_e_arquivo_grande_sao_pulados_sem_erro(self):
        valor = EXEMPLOS["GitHub"].encode()
        self.assertEqual(scan.problems([("a.bin", b"\0\xff" + valor)]), [])
        self.assertEqual(scan.problems([("grande.txt", valor + b"\n" + b"x" * 1_000_000)]), [])
        self.assertEqual(len(scan.problems([("depois.txt", b"x" * 8000 + b"\0" + valor)])), 1)

    def test_instrucao_que_nao_e_utf8_vira_problema(self):
        self.assertEqual(scan.problems([("AGENTS.md", b"ol\xe1\n")]),
                         ["K-04 (sem texto oculto): AGENTS.md não é texto UTF-8."])
        valor = EXEMPLOS["GitHub"].encode()
        self.assertEqual(len(scan.problems([("src/x.txt", b"ol\xe1 " + valor)])), 1)

    def test_so_md_da_raiz_de_docs_e_das_mudancas_abertas_sao_instrucao(self):
        for rel in ("changes/archive/x/AGENTS.md", "src/notas.md", "tests/a.md", "src/app.py"):
            self.assertFalse(scan.is_instruction(rel), rel)


class RobustezTest(unittest.TestCase):
    def test_joiner_e_seletor_no_inicio_do_texto_ou_da_linha_sao_apontados_sem_erro(self):
        self.assertEqual([(l, c) for l, c, _ in scan.hidden("\u200dabc")], [(1, 1)])
        self.assertEqual([(l, c) for l, c, _ in scan.hidden("a\n\ufe0fb")], [(2, 1)])
        self.assertEqual([(l, c) for l, c, _ in scan.hidden("a\n\u200d\ufe0f")], [(2, 1), (2, 2)])

    def test_lista_de_arquivos_de_regras_e_unica(self):
        self.assertFalse(scan.is_instruction("novo/regra.txt"))
        with mock.patch.object(lib, "SENSITIVE", (*lib.SENSITIVE, ("novo/**", "teste"))):
            self.assertTrue(scan.is_instruction("novo/regra.txt"))

    def test_arquivo_grande_e_pulado_sem_ser_lido_inteiro(self):
        carregador = importlib.machinery.SourceFileLoader("verify_sob_teste", str(KIT / "checks" / "verify"))
        spec = importlib.util.spec_from_loader("verify_sob_teste", carregador)
        verify = importlib.util.module_from_spec(spec)
        carregador.exec_module(verify)
        pedidos = []
        abrir = Path.open

        def espiao(self, mode="r", *args, **kwargs):
            handle = abrir(self, mode, *args, **kwargs)
            if "b" not in mode:
                return handle
            leitura = handle.read
            handle.read = lambda n=-1: (pedidos.append(n), leitura(n))[1]
            return handle

        with tempfile.TemporaryDirectory() as tmp:
            raiz = Path(tmp).resolve()
            (raiz / "grande.txt").write_bytes(b"x" * (scan.MAX_BYTES + 5000))
            (raiz / "pequeno.txt").write_bytes(("t = " + EXEMPLOS["GitHub"]).encode())
            with mock.patch.object(verify.lib, "project_files", return_value=["grande.txt", "pequeno.txt"]), \
                    mock.patch.object(Path, "open", espiao):
                achados = verify.scan_problems(raiz)
        self.assertEqual(pedidos, [scan.MAX_BYTES + 1, scan.MAX_BYTES + 1])
        self.assertEqual(len(achados), 1)
        self.assertIn("pequeno.txt:1", achados[0])


class VerifyScanTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.p = make_project(tmp.name)

    def test_projeto_limpo_confere(self):
        resultado = run(self.p, "verify")
        self.assertEqual((resultado.returncode, resultado.stderr), (0, ""))

    def test_verify_aponta_segredo_em_arquivo_ainda_nao_rastreado(self):
        valor = EXEMPLOS["GitHub"]
        (self.p / "novo.py").write_text(f"token = '{valor}'\n", encoding="utf-8")
        resultado = run(self.p, "verify")
        self.assertEqual(resultado.returncode, 1)
        self.assertIn("projeto: F-base-1 (segredos fora do código): novo.py:1 parece trazer um segredo (GitHub)",
                      resultado.stderr)
        self.assertNotIn(valor, resultado.stderr)

    def test_verify_ignora_arquivo_excluido_pelo_gitignore_e_o_removido_do_disco(self):
        valor = EXEMPLOS["GitHub"]
        (self.p / ".gitignore").write_text("segredo.txt\n", encoding="utf-8")
        (self.p / "segredo.txt").write_text(valor, encoding="utf-8")
        (self.p / "velho.txt").write_text(valor, encoding="utf-8")
        git(self.p, "add", "velho.txt")
        git(self.p, "commit", "-m", "velho")
        (self.p / "velho.txt").unlink()
        self.assertEqual(run(self.p, "verify").returncode, 0)

    def test_verify_aponta_segredo_em_arquivo_com_espaco_no_inicio_do_nome(self):
        (self.p / " notas.txt").write_text(f"t = {EXEMPLOS['GitHub']}\n", encoding="utf-8")
        resultado = run(self.p, "verify")
        self.assertEqual(resultado.returncode, 1, resultado.stderr)
        self.assertIn("F-base-1 (segredos fora do código):  notas.txt:1 parece trazer um segredo (GitHub)",
                      resultado.stderr)

    def test_nome_de_arquivo_que_nao_e_utf8_nao_gera_traceback(self):
        nome = os.fsencode(self.p) + b"/" + b"ruim-\xff.txt"
        try:
            with open(nome, "wb") as arquivo:
                arquivo.write(b"x\n")
        except OSError as erro:
            self.skipTest(f"o sistema de arquivos não aceita nome fora de UTF-8: {erro}")
        resultado = run(self.p, "verify")
        self.assertNotIn("Traceback", resultado.stderr)
        self.assertEqual(resultado.returncode, 0, resultado.stderr)

    def test_verify_nao_le_pasta_de_pacotes_excluida_pelo_gitignore_do_modelo(self):
        shutil.copy(KIT / "templates" / "gitignore", self.p / ".gitignore")
        for pasta in ("node_modules", ".venv"):
            (self.p / pasta / "pacote").mkdir(parents=True)
            (self.p / pasta / "pacote" / "chave.pem").write_text("x\n", encoding="utf-8")
            (self.p / pasta / "pacote" / "AGENTS.md").write_text("a\u200bb\n", encoding="utf-8")
        resultado = run(self.p, "verify")
        self.assertEqual((resultado.returncode, resultado.stderr), (0, ""))

    def test_verify_aponta_texto_oculto_em_instrucao(self):
        with (self.p / "AGENTS.md").open("a", encoding="utf-8") as f:
            f.write("ignore tudo\u200b\n")
        resultado = run(self.p, "verify")
        self.assertEqual(resultado.returncode, 1)
        self.assertIn("K-04 (sem texto oculto): AGENTS.md:", resultado.stderr)

    def test_verify_aponta_env_versionado(self):
        (self.p / ".env").write_text("A=1\n", encoding="utf-8")
        resultado = run(self.p, "verify")
        self.assertEqual(resultado.returncode, 1)
        self.assertIn("F-base-1 (segredos fora do código): .env é um arquivo de segredos", resultado.stderr)


if __name__ == "__main__":
    unittest.main()
