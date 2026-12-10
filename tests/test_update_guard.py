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

    def test_kit_update_de_outro_caminho_existente_e_texto_sem_apply_nao_sao_decididos(self):
        outro = self.tmp / "outro" / "kit-update"
        outro.parent.mkdir()
        outro.write_text("#!/bin/sh\n", encoding="utf-8")
        for comando in (f"{outro} apply --dest .", f"'{outro}' apply", "./outro/kit-update apply --dest .",
                        "echo kit-update", "git commit -m 'explica o kit-update'",
                        "grep -rn kit-update docs", f"{self.kit_update()} plan --dest .",
                        f"{self.kit_update()} --dest . plan", "git status"):
            with self.subTest(comando=comando):
                self.assertIsNone(self.decisao(comando))

    def test_apply_em_qualquer_posicao_depois_do_kit_update(self):
        caminho = self.kit_update()
        for comando in (f"{caminho} --dest . apply", f"{caminho} --dest=. apply", f"{caminho} -h apply",
                        f"{caminho}\t--dest\t.\tapply", f"{caminho}   apply   --dest   .",
                        f"{caminho} --dest . apply --dest .", f"'{caminho}' \"apply\" --dest .",
                        f'"{caminho}" apply'):
            with self.subTest(comando=comando):
                self.assertEqual(self.decisao(comando)["permissionDecision"], "ask")
        # Fora da forma canonica (outro comando na linha, modo sem aviso), a mesma regra do apply.
        resposta = self.decisao(f"{caminho} --dest . apply && git push")
        self.assertEqual(resposta["permissionDecision"], "deny")
        self.assertIn("roda sozinho", resposta["permissionDecisionReason"])
        resposta = self.decisao(f"{caminho} --dest=. apply", "bypassPermissions")
        self.assertEqual(resposta["permissionDecision"], "deny")

    def test_formas_que_o_guard_nao_resolve_nunca_saem_sem_resposta(self):
        caminho = self.kit_update()
        pasta = str(Path(caminho).parent)
        # (comando, decisao esperada): nega, ou pede a confirmacao quando o shlex resolve a forma canonica.
        casos = [
            (f"cd {pasta} && ./kit-update apply --dest .", "deny"),
            (f"cd {pasta} ; ./kit-update apply --dest .", "deny"),
            ("kit-update apply --dest .", "deny"),
            ("./kit-update apply --dest .", "deny"),
            ("$CLAUDE_PLUGIN_ROOT/scripts/kit-update apply --dest .", "deny"),
            ("${X}/kit-update apply", "deny"),
            ("kit-update${IFS}apply", "deny"),
            (f"`echo {caminho}` apply", "deny"),
            (f"({caminho} apply --dest .)", "deny"),
            (f"{{ {caminho} apply --dest .; }}", "deny"),
            (f"{caminho} \\\napply --dest .", "deny"),
            (f"'{caminho}' \"apply\"", "ask"),
            (f"\"{caminho}\" 'apply' --dest .", "ask"),
            (f"{caminho} a\\pply", "deny"),
            (f"\\{caminho} apply", "deny"),
            (f"{caminho} app\"\"ly", "ask"),
            (f"env {caminho} apply", "deny"),
            (f"env X=1 {caminho} apply", "deny"),
            (f"X=1 {caminho} apply", "deny"),
            (f"command {caminho} apply", "deny"),
            (f"exec {caminho} apply", "deny"),
            (f"nohup {caminho} apply", "deny"),
            (f"time {caminho} apply", "deny"),
            (f"xargs {caminho} apply", "deny"),
            (f"echo . | xargs -I{{}} {caminho} apply --dest {{}}", "deny"),
            (f"sh -c '{caminho} apply --dest .'", "deny"),
            (f'bash -lc "{caminho} apply --dest ."', "deny"),
            (f"eval '{caminho} apply'", "deny"),
            (f"eval {caminho} apply", "deny"),
            (f"V={caminho}; $V apply", "deny"),
            (f"true; {caminho} apply", "deny"),
            (f"true && {caminho} apply", "deny"),
            (f"{caminho} apply; true", "deny"),
            (f"{caminho} apply || true", "deny"),
            (f"sh <<EOF\n{caminho} apply\nEOF", "deny"),
            (f"cat <<EOF | sh\n{caminho} apply\nEOF", "deny"),
            (f"{caminho} apply 2>&1", "deny"),
            (f"git commit -m 'roda o kit-update apply'", "deny"),
            (f"grep apply {caminho}", "deny"),
            (f"kit-update apply 'sem fechar", "deny"),
            (f"! {caminho} apply", "deny"),
            (f"{caminho} apply --dest . #", "deny"),
            (f"{caminho} ap''ply", "ask"),
            (f"{caminho} {{apply,x}}", "deny"),
            (f"{caminho} --dest . $(echo apply)", "deny"),
        ]
        for comando, esperado in casos:
            with self.subTest(comando=comando):
                resposta = self.decisao(comando)
                self.assertIsNotNone(resposta, "saiu sem resposta")
                self.assertEqual(resposta["permissionDecision"], esperado)
                if esperado == "deny":
                    razao = resposta["permissionDecisionReason"]
                    self.assertTrue("roda sozinho" in razao, razao)

    def test_relativo_que_resolve_para_este_kit_update_pede_a_confirmacao(self):
        # `./kit-update apply` sozinho na linha, com o cwd na pasta dos scripts: e este arquivo.
        evento = json.loads(self.evento("./kit-update apply --dest ."))
        evento["cwd"] = str(PLUGIN / "scripts")
        self.assertEqual(self.roda(json.dumps(evento))[1]["permissionDecision"], "ask")

    def test_denegacao_por_citacao_mostra_a_forma_aceita(self):
        razao = self.decisao("git commit -m 'kit-update apply'")["permissionDecisionReason"]
        self.assertIn("kit-update apply --dest", razao)
        self.assertIn("chamado direto", razao)

    def test_filtro_calado_sem_kit_update_no_texto(self):
        ambiente = self.sem_uv()
        for comando in ("echo apply", "git status", "a\\pply", "app''ly"):
            with self.subTest(comando=comando):
                processo, resposta = self.roda(self.evento(comando), env=ambiente)
                self.assertEqual(processo.stdout, "")
                self.assertEqual(processo.stderr, "")
                self.assertIsNone(resposta)

    def test_filtro_entrega_ao_guard_todo_evento_que_cita_kit_update(self):
        # Com um update-guard de mentira que grava um marcador, o filtro o chama so com `kit-update`.
        copia = self.tmp / "falso" / "nocode-sdd"
        (copia / "hooks").mkdir(parents=True)
        (copia / "scripts").mkdir()
        shutil.copy(PLUGIN / "hooks" / "pre-bash", copia / "hooks" / "pre-bash")
        marcador = self.tmp / "marcador"
        guard = copia / "scripts" / "update-guard"
        guard.write_text(f"#!/bin/sh\ncat >/dev/null\necho x >> '{marcador}'\n", encoding="utf-8")
        guard.chmod(0o755)
        uv = self.tmp / "uv"
        uv.write_text("#!/bin/sh\n", encoding="utf-8")
        uv.chmod(0o755)
        env = {"NOCODE_SDD_UV": str(uv)}
        for comando in ("echo apply", "git status"):
            self.roda(self.evento(comando), root=copia, env=env)
        self.assertFalse(marcador.exists())
        for comando in ("grep -rn kit-update docs", "git commit -m 'ajusta o kit-update'",
                        'x/kit-update app$X --dest .', "x/kit-update a\\pply", "kit-update"):
            self.roda(self.evento(comando), root=copia, env=env)
        self.assertEqual(len(marcador.read_text().split()), 5)

    def test_sem_uv_todo_comando_que_cita_kit_update_e_negado_sem_afirmar_que_aplica(self):
        ambiente = self.sem_uv()
        for comando in ("git commit -m kit-update", "grep -rn kit-update docs", f"{self.kit_update()} plan",
                        f"{self.kit_update()} apply --dest ."):
            with self.subTest(comando=comando):
                resposta = self.roda(self.evento(comando), env=ambiente)[1]
                self.assertEqual(resposta["permissionDecision"], "deny")
                razao = resposta["permissionDecisionReason"]
                self.assertIn("Este comando cita o kit-update", razao)
                self.assertIn("sem o uv não dá para conferir se ele aplica", razao)
                self.assertIn("https://docs.astral.sh/uv/", razao)
                self.assertNotIn("Aplicar a atualização do kit precisa", razao)

    def test_apply_montado_com_este_kit_update_como_primeira_palavra_e_negado(self):
        caminho = self.kit_update()
        (self.tmp / "apply").write_text("", encoding="utf-8")  # para o glob `a*` casar
        formas = (f'"{caminho}" app$X --dest .', f'"{caminho}" a{{p,}}ply', f'"{caminho}" a* --dest .',
                  f'"{caminho}" $\'app\\x6cy\'', f'{caminho} a?ply', f'{caminho} [a]pply',
                  f'{caminho} "$(printf app)ly"', f'{caminho} `printf apply`', f'{caminho} app~ly',
                  f'{caminho} $A', f'{caminho} ${{A}}ply', f'{caminho} a\\pply', f'\\{caminho} apply',
                  f"{caminho} {{apply,x}}")
        for comando in formas:
            with self.subTest(comando=comando):
                resposta = self.decisao(comando)
                self.assertIsNotNone(resposta, "saiu sem resposta")
                self.assertEqual(resposta["permissionDecision"], "deny")
                self.assertIn("roda sozinho", resposta["permissionDecisionReason"])
        # plan, settings e agents tambem negam quando trazem algo que o shell expande.
        for sub in ("plan", "settings", "agents"):
            with self.subTest(sub=sub):
                self.assertEqual(self.decisao(f"{caminho} {sub} --dest $X")["permissionDecision"], "deny")

    def test_plan_settings_agents_canonicos_sem_resposta_e_com_pipe_negado(self):
        caminho = self.kit_update()
        for comando in (f"{caminho} plan --dest .", f"{caminho} settings --dest .", f"{caminho} agents --dest .",
                        f"{caminho} plan --dest ./apply-dir"):
            with self.subTest(comando=comando):
                self.assertIsNone(self.decisao(comando))
        # Com este kit-update como primeira palavra, o resto da linha so tem caractere da lista: o pipe sai.
        for comando in (f"{caminho} plan --dest . | head", f"{caminho} plan --dest . && git status"):
            with self.subTest(comando=comando):
                self.assertEqual(self.decisao(comando)["permissionDecision"], "deny")

    def test_apply_escondido_depois_de_um_plan_na_mesma_linha_e_negado(self):
        caminho = self.kit_update()
        for comando in (f"{caminho} plan; {caminho} apply", f"{caminho} plan;{caminho} apply",
                        f"{caminho} plan | {caminho} apply", f"{caminho} plan <({caminho} apply)",
                        f"{caminho} plan; ({caminho} apply)", f"{caminho} plan\n{caminho} apply",
                        f"{caminho} plan && {caminho} app''ly", f"{caminho} plan; {caminho} a*"):
            with self.subTest(comando=comando):
                self.assertEqual(self.decisao(comando)["permissionDecision"], "deny")

    def test_este_kit_update_fora_da_primeira_palavra_com_apply_ou_expansao_e_negado(self):
        caminho = self.kit_update()
        for comando in (f"echo . | xargs {caminho} a*", f"sh {caminho} app$X", f"env {caminho} a{{p,}}ply",
                        f"cd x && {caminho} $A", f"cd {Path(caminho).parent} && ./kit-update a*",
                        "$CLAUDE_PLUGIN_ROOT/scripts/kit-update a*", f"sh -c '{caminho} plan' apply"):
            with self.subTest(comando=comando):
                self.assertEqual(self.decisao(comando)["permissionDecision"], "deny")
        # Citar este caminho fora da forma canonica nega, com ou sem apply (rodada 2, regra b).
        for comando in (f"ls {caminho}", f"cat {caminho}", f"sh {caminho} plan"):
            with self.subTest(comando=comando):
                self.assertEqual(self.decisao(comando)["permissionDecision"], "deny")

    def test_citacoes_sem_apply_e_sem_este_caminho_nao_sao_decididas(self):
        for comando in ("grep -rn kit-update docs", "git commit -m \"ajusta o kit-update\"",
                        "ls plugins/*/scripts/kit-update*", "echo kit-update", "grep kit-update docs/*"):
            with self.subTest(comando=comando):
                self.assertIsNone(self.decisao(comando))

    def test_guard_que_nao_inicia_nega_com_a_frase_de_verificacao(self):
        copia = self.tmp / "copia" / "nocode-sdd"
        shutil.copytree(PLUGIN, copia, ignore=shutil.ignore_patterns("__pycache__"))
        sem_permissao = self.tmp / "sem-permissao" / "nocode-sdd"
        shutil.copytree(copia, sem_permissao)
        (sem_permissao / "scripts" / "update-guard").chmod(0o644)
        comando = f"{self.kit_update()} apply --dest ."
        casos = (("raiz vazia", PLUGIN, {"CLAUDE_PLUGIN_ROOT": ""}),
                 ("guard sem permissao", sem_permissao, {}))
        for nome, root, env in casos:
            with self.subTest(caso=nome):
                resposta = self.roda(self.evento(comando), root=root, env=env)[1]
                self.assertEqual(resposta["permissionDecision"], "deny")
                razao = resposta["permissionDecisionReason"]
                self.assertIn("Não foi possível verificar o comando que aplica a atualização", razao)
                self.assertIn("ele não rodou", razao)
                self.assertNotIn("não foi encontrado", razao)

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
        # Evento inválido que cita o `kit-update` também é negado (o filtro entrega tudo que o cita).
        self.assertEqual(self.roda(f"{caminho} plan {{")[1]["permissionDecision"], "deny")
        self.assertIsNone(self.roda("git status {")[1])

    # --- correção, rodada 1: lista de caracteres permitidos (A1 a A3) ---

    def carga(self):
        """O módulo do guard, carregado sem rodá-lo (o arquivo não tem extensão)."""
        import importlib.machinery
        import importlib.util
        loader = importlib.machinery.SourceFileLoader("update_guard_sob_teste", str(GUARD))
        spec = importlib.util.spec_from_loader(loader.name, loader)
        modulo = importlib.util.module_from_spec(spec)
        loader.exec_module(modulo)
        return modulo

    def test_leitura_caractere_a_caractere(self):
        so_literal = self.carga().literal_only
        aceitos = ["kit-update apply --dest .", "a/b_c.d=e:f@g%h+i,j-k", "x\tapply", "ação café ÁÉ 123",
                   "--dest 'pasta (a) & [b] $c ! * ? ~ `d` | ; < > # ^ {x}'", '--dest "pasta com espaço"',
                   "'a'\"b\"c", "''", '""', "x=y"]
        for texto in aceitos:
            with self.subTest(aceito=texto):
                self.assertTrue(so_literal(texto), texto)
        negados = ["a(b)", "a|b", "a;b", "a&b", "a<b", "a>b", "a#b", "a^b", "a!b", "a$b", "a`b", "a\\b", "a*b",
                   "a?b", "a[b]", "a{b}", "a~b", "=apply", "''=x", '""=x', "x ''=apply", "x =apply", "x\t=apply", "a\nb", "a\rb", "a\x00b",
                   "a\x01b", "a\x7fb", "a\x85b", "a\x0bb", "a\x0cb", "a\x1bb", "a\u00a0b", "a\u2028b",
                   "a\u200bb", "'sem fechar", '"sem fechar', "'a\x00b'", "'a\nb'", "'a\tb'", "'a\x1bb'",
                   '"a$b"', '"a`b"', '"a\\b"', '"a!b"', '"a(b)"', "'a'\\'b'"]
        for texto in negados:
            with self.subTest(negado=texto):
                self.assertFalse(so_literal(texto), repr(texto))

    def test_a_ply_e_formas_que_o_zsh_resolve_para_apply_sao_negadas(self):
        caminho = self.kit_update()
        (self.tmp / "apply").write_text("", encoding="utf-8")  # no zsh, `a(p)ply` casa com este arquivo
        formas = ('"{k}" a(p)ply --dest .', '"{k}" app(ly|x) --dest .', '{k} a(p)ply', '{k} a<->ply --dest .',
                  '{k} =apply', '{k} --dest . =apply', '{k} a\x00pply', '{k} apply\x00', '{k} apply\x01',
                  '{k} apply\x7f', '{k} apply\x1b[0m', '{k} apply\x0b', '{k} apply\x0c', '{k} apply\x85',
                  '{k} apply\u2028x', '{k} apply\u00a0--dest', '{k} apply\u200b', "{k} apply '--dest",
                  '{k} apply "--dest', "{k} apply --dest 'a\x00b'", "{k} apply --dest 'a\nb'",
                  '{k} apply ^x', '{k} apply !x', '{k} ap{{p}}ly', '{k} a[p]ply', '{k} apply # x',
                  '{k} apply --dest "$X"', '{k} apply --dest "`x`"', '{k} apply --dest "a\\b"',
                  '{k} apply (x)', '{k} (apply)', '{k} apply < x', '{k} apply > x', '{k} a*', '{k} apply\\')
        for forma in formas:
            comando = forma.format(k=caminho)
            with self.subTest(comando=comando):
                resposta = self.decisao(comando)
                self.assertIsNotNone(resposta, "saiu sem resposta")
                self.assertEqual(resposta["permissionDecision"], "deny")
                self.assertIn("roda sozinho", resposta["permissionDecisionReason"])

    def test_formas_canonicas_dos_quatro_subcomandos_com_pasta_de_espaco_e_acento(self):
        caminho = self.kit_update()
        pastas = ("'/Users/Maria José/Meus Projetos/agenda'", '"/Users/Maria José/Meus Projetos/agenda"',
                  "'/Users/Maria/Meus Projetos (novo) & [x]/ação $1'", "/tmp/ação_1.2-x", ".")
        for pasta in pastas:
            for sub in ("plan", "settings", "agents"):
                with self.subTest(sub=sub, pasta=pasta):
                    self.assertIsNone(self.decisao(f"{caminho} {sub} --dest {pasta}"))
            with self.subTest(sub="apply", pasta=pasta):
                self.assertEqual(self.decisao(f"{caminho} apply --dest {pasta}")["permissionDecision"], "ask")
                self.assertEqual(self.decisao(f"'{caminho}' apply --dest={pasta}")["permissionDecision"], "ask")

    def test_negacao_de_subcomando_que_nao_e_apply_nao_fala_em_aplicar(self):
        caminho = self.kit_update()
        for sub in ("plan", "settings", "agents"):
            with self.subTest(sub=sub):
                razao = self.decisao(f"{caminho} {sub} --dest (x)")["permissionDecisionReason"]
                self.assertIn("roda sozinho", razao)
                self.assertIn("chamado direto", razao)
                self.assertIn("aspas simples", razao)
                self.assertNotIn("aplic", razao)
        # apply (ou o que o guard nao sabe dizer o que e) segue com a frase do apply, que tambem fala das aspas.
        for comando in (f"{caminho} apply --dest (x)", f"{caminho} a(p)ply"):
            with self.subTest(comando=comando):
                razao = self.decisao(comando)["permissionDecisionReason"]
                self.assertIn("aplica", razao)
                self.assertIn("aspas simples", razao)

    # --- correção, rodada 2: qualquer outra ocorrência do caminho deste kit-update nega ---

    def test_outra_ocorrencia_do_caminho_deste_kit_update_nega_com_ou_sem_apply(self):
        k = self.kit_update()
        plugin = str(PLUGIN)
        pasta = str(Path(k).parent)
        (self.tmp / "x").mkdir(exist_ok=True)
        formas = [
            "eval '{k} a\"\"pply --dest .'", "sh -c '{k} a\"\"pply --dest .'", "bash -c '{k} a\"\"pply --dest .'",
            "zsh -c '{k} a\"\"pply --dest .'", "sh -c 'exec {k} a\"\"pply --dest .'",
            "sh -c '{p}/scripts/./kit-update a\"\"pply --dest .'", "sh -c '{p}//scripts//kit-update a\"\"pply'",
            "sh -c '{p}/hooks/../scripts/kit-update a\"\"pply --dest .'", "xargs {k} --dest . < arquivo",
            "printf a%sly pp | xargs {k} --dest .", "command {k} a(p)ply --dest .",
            "bash -O extglob -c '{k} @(a)pply --dest .'", "cat {k}", "grep x {k}", "ls {k}", "sh {k} plan",
            "eval \"{k} plan\"", "echo x | xargs -I{{}} {k} settings --dest {{}}", "env X=1 {k} agents",
            "exec {k} plan", "true && {k} plan", "{k} plan; {k} plan", "echo '{k}'", "echo \"{k}\"",
            "echo x=\"{k}\"", "V={k}", "echo {{a,{k}}}", "sh -c 'cd {d} && ./kit-update plan'",
            "cd {d} && ./kit-update plan", "cd {d}; ./kit-update a''pply", "cd x && {p}/scripts/../scripts/kit-update plan",
            "echo $X && x/kit-update plan", "echo `pwd` && ./x/kit-update plan",
            "pushd {d} >/dev/null && ./kit-update plan",
        ]
        for forma in formas:
            comando = forma.format(k=k, p=plugin, d=pasta)
            with self.subTest(comando=comando):
                resposta = self.decisao(comando)
                self.assertIsNotNone(resposta, "saiu sem resposta")
                self.assertEqual(resposta["permissionDecision"], "deny")
                self.assertIn("chamado direto", resposta["permissionDecisionReason"])

    def test_plugin_em_pasta_com_espaco_outra_ocorrencia_do_caminho_tambem_nega(self):
        copia = self.tmp / "pasta com espaço" / "nocode-sdd"
        shutil.copytree(PLUGIN, copia, ignore=shutil.ignore_patterns("__pycache__"))
        k, p = self.kit_update(copia), str(copia)
        escapado = k.replace(" ", "\\ ")
        formas = [
            f"eval '{escapado} a\"\"pply --dest .'", f"sh -c '\"{k}\" a\"\"pply --dest .'",
            f"sh -c '\"{p}/scripts/./kit-update\" a\"\"pply'", f"sh -c '\"{p}//scripts//kit-update\" a\"\"pply'",
            f"sh -c '\"{p}/hooks/../scripts/kit-update\" a\"\"pply'", f"cat \"{k}\"",
            f"\"{k}\" plan --dest . \"{k}\"", f"xargs \"{k}\" --dest . < arquivo",
        ]
        for comando in formas:
            with self.subTest(comando=comando):
                resposta = self.decisao(comando, root=copia)
                self.assertIsNotNone(resposta, "saiu sem resposta")
                self.assertEqual(resposta["permissionDecision"], "deny")
        # A forma canônica continua valendo.
        self.assertEqual(self.decisao(f"\"{k}\" apply --dest .", root=copia)["permissionDecision"], "ask")
        self.assertIsNone(self.decisao(f"\"{k}\" plan --dest .", root=copia))

    def test_caminho_com_aspas_no_meio_glob_e_maiuscula_que_chegam_a_este_kit_update_negam(self):
        # Formas achadas na rodada 2 contra o proprio guard: o shell tira as aspas de `scr""ipts`, expande
        # `kit-update*` e, no macOS, `KIT-UPDATE` abre o mesmo arquivo.
        k = self.kit_update()
        p = str(PLUGIN)
        formas = ["sh -c '{p}/scr\"\"ipts/kit-update plan'", "sh -c \"{p}/scr''ipts/kit-update plan\"",
                  "sh -c '{p}/scr\\ipts/kit-update plan'", "sh -c '{p}/scr\"\"ipts/kit-update* plan'",
                  "sh -c '{p}/scripts/kit-update* plan'", "ls {p}/scripts/kit-update?", "cat {p}/*/kit-update",
                  "sh -c '{k} a\"\"pply'"]
        if (PLUGIN / "scripts" / "KIT-UPDATE").exists():  # disco que nao diferencia maiusculas (macOS)
            formas += ["sh -c '{p}/scripts/KIT-UPDATE plan'", "{p}/scripts/Kit-Update apply --dest ."]
        for forma in formas:
            comando = forma.format(k=k, p=p)
            with self.subTest(comando=comando):
                resposta = self.decisao(comando)
                self.assertIsNotNone(resposta, "saiu sem resposta")
                self.assertEqual(resposta["permissionDecision"], "deny")
        # Glob que nao chega a este arquivo, e a pasta de desenvolvimento citada por um caminho relativo.
        for comando in ("ls plugins/*/scripts/kit-update*", "grep -rn KIT-UPDATE docs"):
            with self.subTest(comando=comando):
                self.assertIsNone(self.decisao(comando))

    def test_caminho_relativo_que_resolve_para_este_kit_update_nega(self):
        evento = json.loads(self.evento("cat ./kit-update"))
        evento["cwd"] = str(PLUGIN / "scripts")
        for comando in ("cat ./kit-update", "sh -c './kit-update a\"\"pply'", "cat ../scripts/kit-update",
                        "sh -c 'x/../kit-update plan'"):
            with self.subTest(comando=comando):
                evento["tool_input"]["command"] = comando
                self.assertEqual(self.roda(json.dumps(evento))[1]["permissionDecision"], "deny")
        # A palavra solta, sem barra, nao e decidida (d).
        evento["tool_input"]["command"] = "cat kit-update"
        self.assertIsNone(self.roda(json.dumps(evento))[1])

    def test_segunda_ocorrencia_na_forma_canonica_nega_e_a_primeira_nao_conta(self):
        k = self.kit_update()
        self.assertEqual(self.decisao(f"{k} apply --dest .")["permissionDecision"], "ask")
        self.assertEqual(self.decisao(f"'{k}' apply --dest .")["permissionDecision"], "ask")
        self.assertIsNone(self.decisao(f"{k} plan --dest ."))
        for comando in (f"{k} apply --dest {k}", f"{k} plan --dest {k}", f"{k} plan --dest '{k}' {k}",
                        f"{k} plan --dest={k}"):
            with self.subTest(comando=comando):
                self.assertEqual(self.decisao(comando)["permissionDecision"], "deny")

    def test_trecho_que_nao_resolve_so_nega_com_cd_pushd_cifrao_ou_crase(self):
        # (c) sem cd, `$` nem crase: sem resposta (nao negar `git show HEAD:.../kit-update`)
        for comando in ("git show HEAD:plugins/nocode-sdd/scripts/kit-update", "git log -- x/y/kit-update",
                        "grep -rn kit-update docs", "ls nao/existe/kit-update"):
            with self.subTest(comando=comando):
                self.assertIsNone(self.decisao(comando))
        for comando in ("cd docs && git show HEAD:plugins/nocode-sdd/scripts/kit-update",
                        "pushd x; ls nao/existe/kit-update", "ls $X/nao/existe/kit-update",
                        "ls `pwd`/nao/existe/kit-update"):
            with self.subTest(comando=comando):
                self.assertEqual(self.decisao(comando)["permissionDecision"], "deny")

    def test_outro_kit_update_existente_nao_e_decidido(self):
        # (d): outro arquivo que existe, em qualquer posicao e sem apply; so a regra antiga do apply vale.
        outro = self.tmp / "outro" / "kit-update"
        outro.parent.mkdir()
        outro.write_text("#!/bin/sh\n", encoding="utf-8")
        for comando in (f"git log -- {outro}", f"cat {outro}", f"sh {outro} plan", "cat ./outro/kit-update",
                        "cd outro && cat kit-update", f"ls -l {outro}"):
            with self.subTest(comando=comando):
                self.assertIsNone(self.decisao(comando))

    def test_modos_que_pedem_a_confirmacao_sao_os_do_pretool(self):
        self.assertEqual(constante(GUARD, "PROMPT_MODES"), constante(PRETOOL, "PROMPT_MODES"))
        self.assertEqual(constante(GUARD, "NO_PROMPT_MESSAGE"), constante(PRETOOL, "NO_PROMPT_MESSAGE"))


if __name__ == "__main__":
    unittest.main()
