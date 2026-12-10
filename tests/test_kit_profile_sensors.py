"""Testes do `verify` com o perfil: F-base-5, K-09 e o efeito do estágio no guard de encerramento."""
import json
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

from kit_helpers import (
    add_worktree, make_project, profile_cli, run, section, stop_hook, write_profile,
)

COMANDOS = "scripts/check, scripts/test, scripts/accept, scripts/build"
K09 = "projeto: K-09 (comandos configurados): "
ONTEM = date.today() - timedelta(days=1)


def excecao(regra, vence_em):
    return {"regra": regra, "motivo": "docs/adr/0001-x.md", "vence_em": vence_em}


class SensorsTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)

    def test_k09_avisa_em_rascunho_e_bloqueia_a_partir_de_piloto(self):
        p = make_project(self.tmp, configured=False)
        r = run(p, "verify")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout, "")
        self.assertIn("AVISO: K-09 (comandos configurados): " + COMANDOS + " ainda não conferem o projeto.", r.stderr)
        self.assertIn("avisa no estágio rascunho e bloqueia a partir de piloto.", r.stderr)
        for estagio in ("piloto", "lancado", "operado"):
            write_profile(p, estagio=estagio)
            r = run(p, "verify")
            self.assertEqual(r.returncode, 1, estagio)
            self.assertIn(K09 + COMANDOS, r.stderr)
            self.assertIn("peça à pessoa que volte o estágio pelo /nocode-sdd:profile.", r.stderr)
            self.assertNotIn("AVISO", r.stderr)

    def test_k09_cita_so_os_comandos_ainda_nao_configurados(self):
        p = make_project(self.tmp, stage="piloto", configured=False)
        for nome in ("check", "build"):
            f = p / "scripts" / nome
            f.write_text("".join(l for l in f.read_text(encoding="utf-8").splitlines(keepends=True)
                                 if "nao-configurado" not in l), encoding="utf-8")
        r = run(p, "verify")
        self.assertEqual(r.returncode, 1)
        self.assertIn(K09 + "scripts/test, scripts/accept ainda não foram configurados", r.stderr)
        self.assertIn("no estágio piloto", r.stderr)
        self.assertNotIn("scripts/build", r.stderr)

    def test_comandos_configurados_passam_em_qualquer_estagio_e_em_silencio(self):
        p = make_project(self.tmp)
        for estagio in ("rascunho", "piloto", "lancado", "operado"):
            write_profile(p, estagio=estagio)
            r = run(p, "verify")
            self.assertEqual((r.returncode, r.stdout, r.stderr), (0, "", ""), estagio)

    def test_sem_perfil_bloqueia(self):
        p = make_project(self.tmp)
        (p / "docs" / "profile.toml").unlink()
        r = run(p, "verify")
        self.assertEqual(r.returncode, 1)
        self.assertEqual(r.stderr.strip(), "projeto: docs/profile.toml não existe. Restaure-o pelo git.")

    def test_perfil_da_fase_2_bloqueia_e_manda_rodar_o_profile(self):
        p = make_project(self.tmp)
        (p / "docs" / "profile.toml").write_text(
            'versao_do_perfil = 1\nestagio = "rascunho"\nentrega = "github"\n'
            'dados_reais = false\ndecidido_em = 2026-12-06\n', encoding="utf-8")
        r = run(p, "verify")
        self.assertEqual(r.returncode, 1)
        self.assertIn("projeto: ", r.stderr)
        self.assertIn("/nocode-sdd:profile", r.stderr)
        self.assertNotIn("Traceback", r.stderr)

    def test_perfil_ilegivel_ou_invalido_bloqueia_sem_traceback(self):
        p = make_project(self.tmp)
        arquivo = p / "docs" / "profile.toml"
        casos = {
            "formato": lambda: arquivo.write_text("estagio = [\n", encoding="utf-8"),
            "utf8": lambda: arquivo.write_bytes(b"\xff\xfe\x00"),
            "tipo": lambda: arquivo.write_text("estagio = 3\n", encoding="utf-8"),
            "excecoes": lambda: arquivo.write_text(
                arquivo.read_text(encoding="utf-8") + "\n[excecoes]\nx = 1\n", encoding="utf-8"),
            "pasta": lambda: (arquivo.unlink(), arquivo.mkdir()),
        }
        for nome, estraga in casos.items():
            with self.subTest(nome):
                write_profile(p)
                estraga()
                r = run(p, "verify")
                self.assertEqual(r.returncode, 1, r.stderr)
                self.assertNotIn("Traceback", r.stderr)
                for linha in r.stderr.strip().splitlines():
                    self.assertTrue(linha.startswith("projeto: "), linha)

    def test_adiamento_vencido_bloqueia_e_o_que_vence_hoje_nao(self):
        p = make_project(self.tmp)
        write_profile(p, audiencia="externa", excecoes=[excecao("F-auth-1", ONTEM)])
        r = run(p, "verify")
        self.assertEqual(r.returncode, 1)
        self.assertIn(f"projeto: o adiamento da regra F-auth-1 venceu em {ONTEM.isoformat()}", r.stderr)
        write_profile(p, audiencia="externa", excecoes=[excecao("F-auth-1", date.today())])
        r = run(p, "verify")
        self.assertEqual((r.returncode, r.stderr), (0, ""))

    def test_com_perfil_invalido_a_k09_nao_e_avaliada(self):
        p = make_project(self.tmp, stage="piloto", configured=False)
        (p / "docs" / "profile.toml").write_text("estagio = 3\n", encoding="utf-8")
        r = run(p, "verify")
        self.assertEqual(r.returncode, 1)
        self.assertNotIn("K-09", r.stderr)

    def test_entrega_tambem_confere_o_perfil_e_a_k09(self):
        p = make_project(self.tmp, configured=False)
        r = run(p, "verify", "--entrega")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("AVISO: K-09", r.stderr)
        write_profile(p, estagio="piloto")
        r = run(p, "verify", "--entrega")
        self.assertEqual(r.returncode, 1)
        self.assertIn(K09, r.stderr)

    def test_guard_de_encerramento_bloqueia_com_a_frase_do_perfil_invalido(self):
        p = make_project(self.tmp, hooks=True)
        (p / "docs/profile.toml").write_text('estagio = 3\n', encoding="utf-8")
        bloqueio = json.loads(stop_hook(p).stdout)
        self.assertEqual(bloqueio["decision"], "block")
        self.assertIn("projeto:", bloqueio["reason"])
        self.assertNotIn("Traceback", bloqueio["reason"])

    def test_guard_le_o_estagio_da_copia_em_que_a_sessao_esta(self):
        p = make_project(self.tmp, configured=False, hooks=True)
        copia = add_worktree(p, "change/0001-exemplo")
        write_profile(copia, estagio="piloto")
        bloqueio = json.loads(stop_hook(p, cwd=copia).stdout)
        self.assertEqual(bloqueio["decision"], "block")
        self.assertIn("K-09", bloqueio["reason"])
        self.assertEqual(stop_hook(p).stdout.strip(), "")

    def test_diff_avisa_o_que_bloquearia_agora(self):
        p = make_project(self.tmp, configured=False)
        saida = profile_cli(p, "diff", "--set", "estagio=piloto").stdout
        bloco = section(saida, "bloquearia agora")
        self.assertIn("Conferido por script, bloquearia agora:", bloco)
        self.assertIn("K-09", bloco)
        em_rascunho = profile_cli(p, "diff", "--set", "dados_reais=false").stdout
        self.assertNotIn("bloquearia agora", em_rascunho)
        configurado = make_project(Path(tempfile.mkdtemp(dir=self.tmp)))
        self.assertNotIn("bloquearia agora", profile_cli(configurado, "diff", "--set", "estagio=piloto").stdout)

if __name__ == "__main__":
    unittest.main()
