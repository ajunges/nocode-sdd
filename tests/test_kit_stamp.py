"""Testes do carimbo do kit e da regra K-05 (kit íntegro)."""
import json
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit_helpers import KIT, PLUGIN, install, make_project, run  # noqa: E402

PLUGIN_JSON = PLUGIN / ".claude-plugin" / "plugin.json"


def _carimbo_com_ligacoes(ligacoes):
    return ('versao = "1"\nexecutaveis = []\nligacoes = \'' + ligacoes + '\'\n[arquivos]\n').encode()


class KitStampTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.p = make_project(tmp.name)

    def verify(self):
        return run(self.p, "verify")

    def settings(self, mudar):
        caminho = self.p / ".claude/settings.json"
        dados = json.loads(caminho.read_text(encoding="utf-8"))
        mudar(dados)
        caminho.write_text(json.dumps(dados), encoding="utf-8")

    def test_projeto_de_teste_confere(self):
        self.assertEqual(self.verify().returncode, 0)

    def test_arquivo_do_kit_alterado_e_apontado(self):
        with (self.p / "scripts/checks/stop").open("a") as f:
            f.write("\n# mexido\n")
        r = self.verify()
        self.assertEqual(r.returncode, 1)
        self.assertIn("projeto: K-05 (kit íntegro): scripts/checks/stop", r.stderr)
        self.assertIn("Restaure-o pelo git ou rode `/nocode-sdd:update`.", r.stderr)

    def test_protocolo_alterado_e_apontado(self):
        caminho = self.p / "scripts/checks/protocol.md"
        linhas = caminho.read_text(encoding="utf-8").splitlines(keepends=True)
        caminho.write_text("".join(linhas[:-1]), encoding="utf-8")
        r = self.verify()
        self.assertEqual(r.returncode, 1)
        self.assertIn("K-05 (kit íntegro): scripts/checks/protocol.md", r.stderr)
        self.assertIn("Restaure-o pelo git ou rode `/nocode-sdd:update`.", r.stderr)

    def test_arquivo_ausente_arquivo_a_mais_e_sem_permissao_de_execucao(self):
        (self.p / "scripts/checks/freeze").unlink()
        (self.p / "scripts/checks/meu_script.py").write_text("x = 1\n", encoding="utf-8")
        (self.p / "scripts/checks/__pycache__").mkdir()
        (self.p / "scripts/checks/__pycache__/x.pyc").write_bytes(b"x")
        (self.p / "scripts/checks/.DS_Store").write_bytes(b"x")
        (self.p / "scripts/checks/archive").chmod(0o644)
        r = self.verify()
        self.assertEqual(r.returncode, 1)
        linhas = [l for l in r.stderr.splitlines() if "K-05" in l]
        self.assertEqual(len(linhas), 3, r.stderr)
        self.assertTrue(any("scripts/checks/freeze não existe" in l for l in linhas))
        self.assertTrue(any("scripts/checks/meu_script.py não faz parte do kit" in l for l in linhas))
        self.assertTrue(any("scripts/checks/archive perdeu a permissão de execução" in l for l in linhas))

    def test_sem_carimbo_manda_atualizar(self):
        (self.p / "scripts/checks/KIT.toml").unlink()
        r = self.verify()
        self.assertEqual(r.returncode, 1)
        self.assertIn("K-05 (kit íntegro)", r.stderr)
        self.assertIn("/nocode-sdd:update", r.stderr)

    def test_carimbo_ilegivel_vira_frase_sem_traceback(self):
        for conteudo in (b"isto = [nao fecha", b"\xff\xfe", b'versao = 3\n', b'versao = "1"\nligacoes = "{"\n',
                         _carimbo_com_ligacoes('{"Stop":3}'), _carimbo_com_ligacoes('{"Stop":[3]}'),
                         _carimbo_com_ligacoes('{"Stop":[{"hooks":3}]}'),
                         _carimbo_com_ligacoes('{"Stop":[{"hooks":[3]}]}'),
                         _carimbo_com_ligacoes('{"Stop":[{"hooks":[{"type":"command","command":3}]}]}')):
            with self.subTest(conteudo=conteudo):
                (self.p / "scripts/checks/KIT.toml").write_bytes(conteudo)
                r = self.verify()
                self.assertEqual(r.returncode, 1)
                self.assertIn("K-05 (kit íntegro)", r.stderr)
                self.assertIn("/nocode-sdd:update", r.stderr)
                self.assertNotIn("Traceback", r.stderr)

    def test_ligacao_retirada_do_settings_e_apontada(self):
        self.settings(lambda d: d["hooks"].pop("Stop"))
        r = self.verify()
        self.assertEqual(r.returncode, 1)
        self.assertIn("K-05 (kit íntegro)", r.stderr)
        self.assertIn("Stop", r.stderr)
        self.assertIn(f"({install.wiring()['Stop'][0]['hooks'][0]['command']})", r.stderr)
        self.assertIn("Acrescente de volta", r.stderr)
        self.assertNotIn("pelo git", [l for l in r.stderr.splitlines() if "ligação" in l][0])

    def test_settings_ausente_ou_invalido_e_apontado(self):
        caminho = self.p / ".claude/settings.json"
        caminho.write_text("{nao", encoding="utf-8")
        r = self.verify()
        self.assertIn("K-05 (kit íntegro): não consegui ler .claude/settings.json", r.stderr)
        caminho.unlink()
        r = self.verify()
        self.assertIn("K-05 (kit íntegro): .claude/settings.json não existe", r.stderr)

    def test_matcher_estreitado_e_apontado(self):
        self.settings(lambda d: d["hooks"]["PreToolUse"][0].update(matcher="Bash"))
        r = self.verify()
        self.assertEqual(r.returncode, 1)
        self.assertIn("PreToolUse", r.stderr)

    def test_hook_proprio_dentro_do_grupo_do_kit_confere(self):
        self.settings(lambda d: d["hooks"]["Stop"][0]["hooks"].append({"type": "command", "command": "meu"}))
        self.assertEqual(self.verify().returncode, 0)

    def test_campo_a_mais_na_ligacao_do_kit_confere(self):
        self.settings(lambda d: d["hooks"]["Stop"][0]["hooks"][0].update(timeout=30))
        self.assertEqual(self.verify().returncode, 0)

    def test_settings_com_marca_de_ordem_de_bytes_confere(self):
        caminho = self.p / ".claude/settings.json"
        caminho.write_bytes(b"\xef\xbb\xbf" + caminho.read_bytes())
        self.assertEqual(self.verify().returncode, 0)

    def test_carimbo_so_e_ignorado_no_caminho_exato(self):
        (self.p / "scripts/checks/sub").mkdir()
        (self.p / "scripts/checks/sub/KIT.toml").write_text("x = 1\n", encoding="utf-8")
        r = self.verify()
        self.assertEqual(r.returncode, 1)
        self.assertIn("scripts/checks/sub/KIT.toml não faz parte do kit", r.stderr)

    def test_metadados_do_macos_sao_ignorados(self):
        (self.p / "scripts/checks/._verify").write_bytes(b"x")
        self.assertEqual(self.verify().returncode, 0)

    def test_frase_de_arquivo_a_mais_manda_rodar_com_minuscula(self):
        (self.p / "scripts/checks/meu_script.py").write_text("x = 1\n", encoding="utf-8")
        r = self.verify()
        self.assertIn("Se é do kit, rode `/nocode-sdd:update`.", r.stderr)

    def test_settings_com_chaves_e_hooks_proprios_confere(self):
        def mudar(d):
            d["permissions"] = {"allow": ["Bash(ls)"]}
            d["hooks"]["PreToolUse"].append({"matcher": "Bash", "hooks": [{"type": "command", "command": "meu"}]})
            d["hooks"]["PostToolUse"] = [{"hooks": [{"type": "command", "command": "outro"}]}]
        self.settings(mudar)
        self.assertEqual(self.verify().returncode, 0)

    def test_agents_sem_a_linha_de_importacao_e_apontado_com_a_linha(self):
        (self.p / "AGENTS.md").write_text("# Projeto\n", encoding="utf-8")
        r = self.verify()
        self.assertEqual(r.returncode, 1)
        self.assertIn("K-05 (kit íntegro)", r.stderr)
        self.assertIn("@scripts/checks/protocol.md", r.stderr)
        (self.p / "AGENTS.md").unlink()
        self.assertIn("AGENTS.md não existe", self.verify().stderr)

    def test_linha_de_importacao_dentro_de_bloco_de_codigo_nao_conta(self):
        (self.p / "AGENTS.md").write_text("# P\n\n```\n@scripts/checks/protocol.md\n```\n", encoding="utf-8")
        self.assertEqual(self.verify().returncode, 1)
        (self.p / "AGENTS.md").write_text("# P\n\n```\nx\n```\n  @scripts/checks/protocol.md  \n", encoding="utf-8")
        self.assertEqual(self.verify().returncode, 0)

    def test_regra_propria_no_agents_nao_e_apontada(self):
        with (self.p / "AGENTS.md").open("a") as f:
            f.write("\n## Regras deste projeto\n\nSempre responder em português.\n")
        self.assertEqual(self.verify().returncode, 0)


class StampContentTest(unittest.TestCase):
    def test_carimbo_esperado_e_estavel_e_traz_a_versao_do_plugin(self):
        texto = install.expected_stamp()
        self.assertEqual(texto, install.expected_stamp())
        self.assertEqual(tomllib.loads(texto)["versao"], json.loads(PLUGIN_JSON.read_text())["version"])

    def test_carimbo_esperado_traz_aviso_executaveis_e_ligacoes(self):
        texto = install.expected_stamp()
        self.assertEqual(texto.splitlines()[:2], ["# SPDX-License-Identifier: MIT", "# Copyright (c) 2026 André Junges"])
        dados = tomllib.loads(texto)
        self.assertIn("scripts/checks/protocol.md", dados["arquivos"])
        self.assertNotIn("scripts/checks/KIT.toml", dados["arquivos"])
        self.assertIn("scripts/checks/verify", dados["executaveis"])
        self.assertNotIn("scripts/checks/_lib.py", dados["executaveis"])
        self.assertEqual(dados["executaveis"], sorted(dados["executaveis"]))
        self.assertEqual(json.loads(dados["ligacoes"]), install.wiring())
        self.assertNotIn('": ', dados["ligacoes"])

    def test_linhas_de_arquivo_do_carimbo_trazem_a_marca_de_falso_alarme_do_gitleaks(self):
        # Caminho com "secrets" ao lado de um hash: a regra genérica de chave do gitleaks reprova a
        # linha, e o commit e o CI da atualização param no carimbo do próprio kit. A marca é comentário:
        # quem lê o carimbo como TOML não a vê.
        texto = install.expected_stamp()
        linhas = texto.split("[arquivos]\n", 1)[1].splitlines()
        self.assertEqual(len(linhas), len(tomllib.loads(texto)["arquivos"]))
        self.assertIn(".github/workflows/secrets.yml", tomllib.loads(texto)["arquivos"])
        for linha in linhas:
            self.assertTrue(linha.endswith('"  # gitleaks:allow'), linha)
        self.assertNotIn("gitleaks:allow", texto.split("[arquivos]\n", 1)[0])

    def test_protocolo_do_kit_cabe_no_teto(self):
        self.assertLessEqual(len((KIT / "checks/protocol.md").read_bytes()), 10000)

    def test_protocolo_do_kit_comeca_pelo_aviso_de_licenca_em_comentarios(self):
        linhas = (KIT / "checks/protocol.md").read_text(encoding="utf-8").splitlines()
        self.assertEqual(linhas[0], "<!-- SPDX-License-Identifier: MIT -->")
        self.assertEqual(linhas[1], "<!-- Copyright (c) 2026 André Junges -->")


if __name__ == "__main__":
    unittest.main()
