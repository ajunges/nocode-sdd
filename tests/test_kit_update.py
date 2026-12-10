"""Testes do `kit-update`: leva o kit novo a um projeto já criado por uma versão anterior."""
import json
import subprocess
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit_helpers import (  # noqa: E402
    ANSWERS, KIT, OLD_FIXTURES, PLUGIN, install, kit_update, make_old_project, run, scaffold, section, status, tree,
)
import _kit  # noqa: E402

START = '"$CLAUDE_PROJECT_DIR"/scripts/checks/guard start'


def ler(caminho):
    return Path(caminho).read_text(encoding="utf-8")


class KitUpdateTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name).resolve()
        self.antigo = make_old_project(self.tmp)

    def settings_fundido(self):
        """Grava no projeto o `settings.json` que o passo à parte gravaria."""
        saida = kit_update(self.antigo, "settings")
        self.assertEqual(saida.returncode, 0, saida.stderr)
        (self.antigo / ".claude/settings.json").write_text(saida.stdout, encoding="utf-8")

    def atualiza_tudo(self):
        self.assertEqual(kit_update(self.antigo, "apply").returncode, 0)
        self.settings_fundido()

    def test_plano_de_projeto_antigo_lista_o_que_chega(self):
        saida = kit_update(self.antigo, "plan").stdout
        self.assertIn("scripts/checks/start", section(saida, "Arquivos novos"))
        self.assertIn("scripts/checks/protocol.md", section(saida, "Arquivos novos"))
        self.assertIn("SessionStart", section(saida, "Ligações das proteções"))
        self.assertIn("scripts/checks/verify", section(saida, "Alterados à mão"))
        self.assertIn("importado", section(saida, "AGENTS.md"))
        self.assertTrue(section(saida, "O que esta atualização traz"))

    def test_atualizar_um_projeto_antigo_e_idempotente(self):
        self.assertEqual(kit_update(self.antigo, "apply").returncode, 0)
        self.settings_fundido()
        depois = tree(self.antigo)
        self.assertEqual(kit_update(self.antigo, "plan").stdout.strip(), "Nada muda.")
        self.assertEqual(kit_update(self.antigo, "apply").stdout.strip(), "Nada muda.")
        self.assertEqual(tree(self.antigo), depois)
        self.assertEqual(run(self.antigo, "verify").returncode, 0)

    def test_projeto_antigo_atualizado_fica_igual_ao_gerado_nas_copias_puras(self):
        novo = self.tmp / "novo"
        self.assertEqual(scaffold(novo, ANSWERS).returncode, 0)
        self.atualiza_tudo()
        gerado, atualizado = tree(novo), tree(self.antigo)
        copias = [dest for _, dest, _, classe in install.KIT_FILES if classe == "kit"] + [_kit.STAMP]
        for dest in copias:
            with self.subTest(arquivo=dest):
                self.assertEqual(atualizado[dest], gerado[dest])

    def test_apply_nunca_grava_o_settings_e_diz_o_que_falta(self):
        antes = ler(self.antigo / ".claude/settings.json")
        saida = kit_update(self.antigo, "apply")
        self.assertEqual(saida.returncode, 0, saida.stderr)
        self.assertEqual(ler(self.antigo / ".claude/settings.json"), antes)
        ultimo = saida.stdout.strip().split("\n\n")[-1]
        self.assertTrue(ultimo.startswith("Falta"), saida.stdout)
        self.assertIn("kit-update settings", ultimo)
        verify = run(self.antigo, "verify")
        self.assertEqual(verify.returncode, 1)
        self.assertIn("K-05", verify.stderr)
        self.assertIn("SessionStart", verify.stderr)

    def test_settings_fundido_preserva_o_que_e_do_projeto(self):
        caminho = self.antigo / ".claude/settings.json"
        dados = json.loads(ler(caminho))
        dados["permissions"] = {"allow": ["Bash(ls)"]}
        proprio = {"matcher": "Write", "hooks": [{"type": "command", "command": "meu-hook"}]}
        dados["hooks"]["PreToolUse"].append(proprio)
        caminho.write_text(json.dumps(dados), encoding="utf-8")
        fundido = json.loads(kit_update(self.antigo, "settings").stdout)
        self.assertEqual(fundido["permissions"], {"allow": ["Bash(ls)"]})
        self.assertIn(proprio, fundido["hooks"]["PreToolUse"])
        for evento, grupos in install.wiring().items():
            for grupo in grupos:
                for hook in grupo["hooks"]:
                    presentes = [h for g in fundido["hooks"][evento] for h in g["hooks"]
                                 if h["command"] == hook["command"]]
                    self.assertEqual(presentes, [hook], (evento, hook["command"]))

    def test_ligacao_antiga_do_mesmo_comando_e_trocada_e_nao_duplicada(self):
        caminho = self.antigo / ".claude/settings.json"
        dados = json.loads(ler(caminho))
        dados["hooks"]["SessionStart"] = [
            {"matcher": "startup", "hooks": [{"type": "command", "command": START, "timeout": 5}]}]
        caminho.write_text(json.dumps(dados), encoding="utf-8")
        self.assertIn("trocar", section(kit_update(self.antigo, "plan").stdout, "Ligações das proteções"))
        fundido = json.loads(kit_update(self.antigo, "settings").stdout)
        self.assertEqual(fundido["hooks"]["SessionStart"], install.wiring()["SessionStart"])

    def test_settings_invalido_e_recusado_antes_de_qualquer_gravacao(self):
        (self.antigo / ".claude/settings.json").write_text("{ isto não é json", encoding="utf-8")
        antes = tree(self.antigo)
        for subcomando in ("plan", "apply", "settings"):
            with self.subTest(subcomando=subcomando):
                saida = kit_update(self.antigo, subcomando)
                self.assertEqual(saida.returncode, 1)
                self.assertIn("settings.json", saida.stderr)
                self.assertNotIn("Traceback", saida.stderr)
                self.assertEqual(tree(self.antigo), antes)

    def test_gitignore_ganha_so_as_linhas_que_faltam(self):
        caminho = self.antigo / ".gitignore"
        antes = ler(caminho) + "meu-arquivo.log\n"
        caminho.write_text(antes, encoding="utf-8")
        self.assertIn("node_modules/", section(kit_update(self.antigo, "plan").stdout, ".gitignore"))
        self.assertEqual(kit_update(self.antigo, "apply").returncode, 0)
        depois = ler(caminho)
        self.assertTrue(depois.startswith(antes))
        linhas = depois.splitlines()
        for linha in ler(KIT / "templates/gitignore").splitlines():
            if linha.strip() and not linha.startswith("#"):
                self.assertEqual(linhas.count(linha), 1, linha)
        self.assertEqual(linhas.count("meu-arquivo.log"), 1)

    def test_agents_antigo_intacto_e_migrado_mantendo_titulo_e_proposito(self):
        antes = ler(self.antigo / "AGENTS.md")
        self.assertEqual(kit_update(self.antigo, "apply").returncode, 0)
        depois = ler(self.antigo / "AGENTS.md")
        self.assertEqual(depois.splitlines()[0], antes.splitlines()[0])
        self.assertIn("Permitir que pacientes marquem consultas sem telefonar.", depois)
        self.assertIn(_kit.IMPORT_LINE, depois)
        self.assertTrue(_kit.imports_protocol(depois))
        self.assertIn("## Regras deste projeto", depois)
        self.assertNotIn("Como uma mudança anda", depois)

    def test_agents_antigo_alterado_nao_e_tocado_e_a_saida_diz_o_que_falta(self):
        caminho = self.antigo / "AGENTS.md"
        caminho.write_text(ler(caminho).replace("## Perfil", "- R-99: regra do projeto.\n\n## Perfil"),
                           encoding="utf-8")
        self.assertIn("alterado", section(kit_update(self.antigo, "plan").stdout, "AGENTS.md"))
        antes = ler(caminho)
        saida = kit_update(self.antigo, "apply")
        self.assertEqual(saida.returncode, 0, saida.stderr)
        self.assertEqual(ler(caminho), antes)
        falta = saida.stdout.strip().split("\n\n")[-1]
        self.assertTrue(falta.startswith("Falta"), saida.stdout)
        self.assertIn("AGENTS.md", falta)
        self.assertIn("kit-update agents", falta)
        self.settings_fundido()
        verify = run(self.antigo, "verify")
        self.assertEqual(verify.returncode, 1)
        self.assertIn("K-05", verify.stderr)
        self.assertIn(_kit.IMPORT_LINE, verify.stderr)
        self.assertIn(_kit.IMPORT_LINE, kit_update(self.antigo, "agents").stdout)

    def test_agents_com_a_linha_colada_sem_tirar_o_texto_antigo_estoura_a_k03(self):
        self.atualiza_tudo()
        antigo = ler(OLD_FIXTURES / "AGENTS.md")
        (self.antigo / "AGENTS.md").write_text(antigo + "\n" + _kit.IMPORT_LINE + "\n", encoding="utf-8")
        verify = run(self.antigo, "verify")
        self.assertEqual(verify.returncode, 1)
        self.assertIn("K-03", verify.stderr)

    def test_agents_ja_migrado_nao_e_tocado_de_novo(self):
        self.atualiza_tudo()
        caminho = self.antigo / "AGENTS.md"
        caminho.write_text(ler(caminho) + "\n- R-99: regra do projeto.\n", encoding="utf-8")
        antes = ler(caminho)
        self.assertNotIn("AGENTS.md", kit_update(self.antigo, "plan").stdout)
        kit_update(self.antigo, "apply")
        self.assertEqual(ler(caminho), antes)

    def test_arquivo_que_saiu_do_kit_e_removido_e_o_estranho_fica(self):
        self.atualiza_tudo()
        velho, estranho = self.antigo / "scripts/checks/velho", self.antigo / "scripts/checks/meu-script"
        velho.write_text("velho\n", encoding="utf-8")
        estranho.write_text("meu\n", encoding="utf-8")
        carimbo = self.antigo / _kit.STAMP
        carimbo.write_text(ler(carimbo) + '"scripts/checks/velho" = "0"\n', encoding="utf-8")
        plano = kit_update(self.antigo, "plan").stdout
        self.assertIn("scripts/checks/velho", section(plano, "Arquivos que saem"))
        self.assertIn("scripts/checks/meu-script", section(plano, "Arquivos que não são do kit"))
        self.assertEqual(kit_update(self.antigo, "apply").returncode, 0)
        self.assertFalse(velho.exists())
        self.assertEqual(ler(estranho), "meu\n")
        self.assertIn("meu-script", run(self.antigo, "verify").stderr)

    def test_carimbo_com_caminho_que_foge_do_projeto_nao_apaga_nada_fora(self):
        self.atualiza_tudo()
        fora = self.tmp / "fora.txt"
        fora.write_text("fora\n", encoding="utf-8")
        (self.tmp / "irmao").mkdir()
        carimbo = self.antigo / _kit.STAMP
        chaves = ["../fora.txt", "../../fora.txt", "scripts/checks/../../../fora.txt", str(fora),
                  "scripts/../../fora.txt"]
        carimbo.write_text(ler(carimbo) + "".join(f'"{c}" = "0"\n' for c in chaves), encoding="utf-8")
        for subcomando in ("plan", "apply"):
            with self.subTest(subcomando=subcomando):
                saida = kit_update(self.antigo, subcomando)
                self.assertEqual(saida.returncode, 0, saida.stderr)
                self.assertNotIn("Arquivos que saem", saida.stdout)
                self.assertNotIn("Arquivos que saíram", saida.stdout)
                self.assertIn("Entradas do carimbo ignoradas", saida.stdout)
                self.assertEqual(ler(fora), "fora\n")

    def test_link_simbolico_para_fora_nao_e_seguido_nem_na_remocao_nem_na_copia(self):
        self.atualiza_tudo()
        fora = self.tmp / "fora.txt"
        fora.write_text("fora\n", encoding="utf-8")
        velho = self.antigo / "scripts/checks/velho"
        velho.symlink_to(fora)
        carimbo = self.antigo / _kit.STAMP
        carimbo.write_text(ler(carimbo) + '"scripts/checks/velho" = "0"\n', encoding="utf-8")
        saida = kit_update(self.antigo, "apply")
        self.assertEqual(saida.returncode, 0, saida.stderr)
        self.assertNotIn("Arquivos que saíram", saida.stdout)
        self.assertEqual(ler(fora), "fora\n")
        # Destino do kit que é link para fora: recusado antes de gravar, sem tocar no alvo.
        alvo = self.antigo / "scripts/checks/start"
        alvo.unlink()
        alvo.symlink_to(fora)
        antes = ler(fora)
        saida = kit_update(self.antigo, "apply")
        self.assertEqual(saida.returncode, 1)
        self.assertIn("link simbólico", saida.stderr)
        self.assertEqual(ler(fora), antes)

    def test_projeto_antigo_com_readme_sem_secao_reprova_dizendo_o_que_falta(self):
        (self.antigo / "README.md").write_text(
            "# Agenda\n\n## Como rodar\n\nAinda não definido.\n\n## Como desligar\n\nNão se aplica.\n",
            encoding="utf-8")
        self.atualiza_tudo()
        verify = run(self.antigo, "verify")
        self.assertEqual(verify.returncode, 1)
        self.assertIn("F-base-4", verify.stderr)
        self.assertIn("Onde está publicado", verify.stderr)

    def test_falha_no_meio_da_gravacao_sai_com_3_e_nao_grava_o_carimbo(self):
        pasta = self.antigo / "scripts/checks"
        pasta.chmod(0o555)
        self.addCleanup(pasta.chmod, 0o755)
        saida = kit_update(self.antigo, "apply")
        self.assertEqual(saida.returncode, 3, saida.stderr)
        self.assertIn("git restore", saida.stderr)
        self.assertNotIn("Traceback", saida.stderr)
        self.assertFalse((self.antigo / _kit.STAMP).exists())

    def test_apos_o_apply_o_status_nao_diz_que_o_protocolo_nao_foi_carregado(self):
        self.assertEqual(kit_update(self.antigo, "apply").returncode, 0)
        saida = status(self.antigo, "--sem-rede", "--sessao", "abc")
        self.assertEqual(saida.returncode, 0, saida.stderr)
        protecoes = section(saida.stdout, "Proteções nesta cópia")
        self.assertIn("Protocolo nesta sessão: não sei", protecoes)
        self.assertNotIn("não carregado", protecoes)


class KitUpdateBordasTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name).resolve()

    def test_pasta_que_nao_e_projeto_sai_com_1(self):
        vazia = self.tmp / "vazia"
        vazia.mkdir()
        meio = self.tmp / "meio"
        meio.mkdir()
        (meio / "AGENTS.md").write_text("# x\n", encoding="utf-8")
        for pasta in (vazia, meio, self.tmp / "nao-existe"):
            for subcomando in ("plan", "apply", "settings", "agents"):
                with self.subTest(pasta=pasta.name, subcomando=subcomando):
                    saida = kit_update(pasta, subcomando)
                    self.assertEqual(saida.returncode, 1)
                    self.assertNotIn("Traceback", saida.stderr)
        self.assertEqual(list(vazia.iterdir()), [])

    def test_uso_errado_sai_com_2(self):
        self.assertEqual(kit_update(self.tmp, "inventa").returncode, 2)
        saida = subprocess.run([str(PLUGIN / "scripts/kit-update"), "plan"], capture_output=True, text=True)
        self.assertEqual(saida.returncode, 2)

    def test_projeto_em_dia_nao_tem_o_que_atualizar(self):
        novo = self.tmp / "novo"
        self.assertEqual(scaffold(novo, ANSWERS).returncode, 0)
        antes = tree(novo)
        self.assertEqual(kit_update(novo, "plan").stdout.strip(), "Nada muda.")
        self.assertEqual(kit_update(novo, "apply").stdout.strip(), "Nada muda.")
        self.assertEqual(tree(novo), antes)

    def test_novidades_estao_em_ordem_e_nao_passam_da_versao_do_plugin(self):
        dados = tomllib.loads(ler(KIT / "novidades.toml"))
        numeros = [tuple(int(p) for p in v["numero"].split(".")) for v in dados["versao"]]
        self.assertTrue(numeros)
        self.assertEqual(numeros, sorted(set(numeros)))
        self.assertGreater(numeros[0], (0, 2, 6))
        self.assertLessEqual(numeros[-1], tuple(int(p) for p in install.plugin_version().split(".")))
        for versao in dados["versao"]:
            self.assertTrue(versao["texto"].strip())
        self.assertNotIn("novidades.toml", [origem for origem, _, _, _ in install.KIT_FILES])


if __name__ == "__main__":
    unittest.main()
