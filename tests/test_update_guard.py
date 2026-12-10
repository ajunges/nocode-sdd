"""Testes do hook do plugin que pede a confirmação antes de aplicar uma atualização do kit.

Cada teste entrega um evento a `hooks/pre-bash`, como o Claude Code faz, com
`CLAUDE_PLUGIN_ROOT` apontando para o plugin.
"""
import ast
import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PLUGIN = ROOT / "plugins" / "nocode-sdd"
PRETOOL = PLUGIN / "kit" / "checks" / "pretool"
GUARD = PLUGIN / "scripts" / "update-guard"
VERSION = json.loads((PLUGIN / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))["version"]


def constante(arquivo, nome):
    """Valor de uma constante de módulo, lida sem importar nem rodar o arquivo."""
    for node in ast.parse(arquivo.read_text(encoding="utf-8")).body:
        if isinstance(node, ast.Assign) and any(getattr(t, "id", None) == nome for t in node.targets):
            return ast.literal_eval(node.value)
    raise KeyError(nome)


class UpdateGuardTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def kit_update(self, root=PLUGIN):
        return str(root / "scripts" / "kit-update")

    def evento(self, comando, modo="default"):
        return json.dumps({
            "hook_event_name": "PreToolUse", "tool_name": "Bash", "permission_mode": modo,
            "cwd": str(self.tmp), "tool_input": {"command": comando},
        })

    def roda(self, entrada, root=PLUGIN, env=None, sh="sh"):
        """Entrega `entrada` (texto) a hooks/pre-bash. Devolve (processo, resposta ou None)."""
        ambiente = {**os.environ, "CLAUDE_PLUGIN_ROOT": str(root), **(env or {})}
        processo = subprocess.run(
            [sh, str(root / "hooks" / "pre-bash")], input=entrada, env=ambiente,
            capture_output=True, text=True, cwd=self.tmp,
        )
        self.assertEqual(processo.returncode, 0, processo.stderr)
        self.assertNotIn("Traceback", processo.stderr)
        self.assertNotIn("Traceback", processo.stdout)
        resposta = None
        if processo.stdout.strip():
            resposta = json.loads(processo.stdout)["hookSpecificOutput"]
            self.assertEqual(resposta["hookEventName"], "PreToolUse")
        return processo, resposta

    def decisao(self, comando, modo="default", **kwargs):
        return self.roda(self.evento(comando, modo), **kwargs)[1]

    def sem_uv(self):
        """Ambiente sem o `uv` em nenhum dos lugares onde o hook o procura."""
        bin_dir = self.tmp / "bin"
        bin_dir.mkdir()
        for nome in ("sh", "cat", "env", "dirname"):
            achado = shutil.which(nome)
            self.assertIsNotNone(achado, nome)
            (bin_dir / nome).symlink_to(achado)
        casa = self.tmp / "casa"
        casa.mkdir()
        return {"PATH": str(bin_dir), "HOME": str(casa), "NOCODE_SDD_UV": str(self.tmp / "nao-existe")}

    def test_comando_qualquer_passa_sem_resposta_mesmo_sem_uv(self):
        processo, resposta = self.roda(self.evento("git status"), env=self.sem_uv())
        self.assertEqual(processo.stdout, "")
        self.assertEqual(processo.stderr, "")
        self.assertIsNone(resposta)

    def test_apply_sozinho_pede_a_confirmacao_com_a_versao(self):
        resposta = self.decisao(f"{self.kit_update()} apply --dest .")
        self.assertEqual(resposta["permissionDecision"], "ask")
        razao = resposta["permissionDecisionReason"]
        self.assertIn(f"para a versão {VERSION} do NoCode SDD", razao)
        self.assertTrue(razao.endswith("Você confirma?"), razao)
        for modo in ("default", "acceptEdits", "auto", "plan"):
            with self.subTest(modo=modo):
                got = self.decisao(f"{self.kit_update()} apply --dest .", modo)
                self.assertEqual(got["permissionDecision"], "ask")

    def test_caminho_do_plugin_com_espaco_e_reconhecido(self):
        copia = self.tmp / "pasta com espaço" / "nocode-sdd"
        shutil.copytree(PLUGIN, copia, ignore=shutil.ignore_patterns("__pycache__"))
        comando = f"'{self.kit_update(copia)}' apply --dest ."
        resposta = self.decisao(comando, root=copia)
        self.assertEqual(resposta["permissionDecision"], "ask")
        # Com o plugin de outra pasta, o mesmo comando é de outro `kit-update`: ninguém decide.
        self.assertIsNone(self.decisao(comando))

    def test_plan_settings_e_agents_nao_pedem_nada(self):
        for sub in ("plan", "settings", "agents"):
            with self.subTest(sub=sub):
                self.assertIsNone(self.decisao(f"{self.kit_update()} {sub} --dest ."))

    def test_apply_com_outro_comando_na_linha_e_negado(self):
        base = f"{self.kit_update()} apply --dest ."
        for comando in (f"{base} && git push", f"{base}; rm -rf x", f"{base} $(x)", f"{base} | cat",
                        f"{base} `x`", f"{base} > saida", f"{base}\ngit push", f"{base} &"):
            with self.subTest(comando=comando):
                resposta = self.decisao(comando)
                self.assertEqual(resposta["permissionDecision"], "deny")
                self.assertIn("roda sozinho", resposta["permissionDecisionReason"])

    def test_apply_chamado_por_outro_programa_e_negado(self):
        caminho = self.kit_update()
        for comando in (f"sh {caminho} apply --dest .", f"uv run {caminho} apply --dest .",
                        f"sh -c '{caminho} apply --dest .'", f"cd x && {caminho} apply --dest .",
                        f"env X=1 {caminho} apply"):
            with self.subTest(comando=comando):
                resposta = self.decisao(comando)
                self.assertEqual(resposta["permissionDecision"], "deny")
                self.assertIn("chamado direto", resposta["permissionDecisionReason"])

    def test_modo_em_que_o_aviso_nao_chega_nega(self):
        frase = constante(PRETOOL, "NO_PROMPT_MESSAGE")
        for modo in ("bypassPermissions", "dontAsk", "inventado"):
            with self.subTest(modo=modo):
                resposta = self.decisao(f"{self.kit_update()} apply --dest .", modo)
                self.assertEqual(resposta["permissionDecision"], "deny")
                self.assertEqual(resposta["permissionDecisionReason"], frase)
        # Evento sem modo nenhum: o aviso não chega, nega.
        evento = json.loads(self.evento(f"{self.kit_update()} apply"))
        del evento["permission_mode"]
        resposta = self.roda(json.dumps(evento))[1]
        self.assertEqual(resposta["permissionDecision"], "deny")
        self.assertEqual(resposta["permissionDecisionReason"], frase)

    def test_kit_update_de_outro_caminho_e_texto_que_so_cita_nao_sao_decididos(self):
        for comando in ("/outro/lugar/kit-update apply --dest .", "./kit-update apply",
                        "echo kit-update apply", "git commit -m 'explica o kit-update apply'",
                        "grep -rn kit-update apply docs", "kit-update apply"):
            with self.subTest(comando=comando):
                self.assertIsNone(self.decisao(comando))

    def test_sem_uv_o_apply_e_negado_com_a_instrucao(self):
        processo, resposta = self.roda(
            self.evento(f"{self.kit_update()} apply --dest ."), env=self.sem_uv())
        self.assertEqual(resposta["permissionDecision"], "deny")
        self.assertIn("uv", resposta["permissionDecisionReason"])
        self.assertIn("https://docs.astral.sh/uv/", resposta["permissionDecisionReason"])

    def test_evento_invalido_que_cita_o_apply_e_negado_sem_traceback(self):
        caminho = self.kit_update()
        entradas = (
            f'{{"tool_input": {{"command": "{caminho} apply',                       # JSON cortado
            f"{caminho} apply --dest .",                                           # texto puro
            json.dumps({"tool_input": {"command": 42, "nota": f"{caminho} apply"}}),  # comando que não é texto
            self.evento(f"{caminho} apply --dest 'sem fechar"),                    # aspas abertas
            json.dumps([f"{caminho} apply"]),                                      # JSON que não é objeto
        )
        for entrada in entradas:
            with self.subTest(entrada=entrada[:50]):
                resposta = self.roda(entrada)[1]
                self.assertEqual(resposta["permissionDecision"], "deny")
        # Evento inválido que não cita o `apply` não é decidido.
        self.assertIsNone(self.roda(f"{caminho} plan {{")[1])

    def test_modos_que_pedem_a_confirmacao_sao_os_do_pretool(self):
        self.assertEqual(constante(GUARD, "PROMPT_MODES"), constante(PRETOOL, "PROMPT_MODES"))
        self.assertEqual(constante(GUARD, "NO_PROMPT_MESSAGE"), constante(PRETOOL, "NO_PROMPT_MESSAGE"))


if __name__ == "__main__":
    unittest.main()
