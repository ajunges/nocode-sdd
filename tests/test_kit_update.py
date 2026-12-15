"""Testes do `kit-update`: leva o kit novo a um projeto já criado por uma versão anterior."""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit_helpers import (  # noqa: E402
    ANSWERS, KIT, OLD_CHECKS, OLD_FIXTURES, PLUGIN, git, init_git, install, kit_update, make_old_project, run,
    scaffold, section, status, tree,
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

    @unittest.skipIf(os.geteuid() == 0, "root lê qualquer arquivo; o chmod não provoca a falha")
    def test_falha_depois_das_copias_sai_com_3_nao_grava_o_carimbo_e_o_apply_seguinte_conclui(self):
        gitignore = self.antigo / ".gitignore"
        gitignore.chmod(0o444)
        self.addCleanup(gitignore.chmod, 0o644)
        saida = kit_update(self.antigo, "apply")
        self.assertEqual(saida.returncode, 3, saida.stderr)
        self.assertIn("git restore", saida.stderr)
        self.assertNotIn("Traceback", saida.stderr)
        self.assertTrue((self.antigo / "scripts/checks/start").is_file(), "as cópias já tinham sido feitas")
        self.assertFalse((self.antigo / _kit.STAMP).exists())
        gitignore.chmod(0o644)
        self.atualiza_tudo()
        self.assertEqual(kit_update(self.antigo, "plan").stdout.strip(), "Nada muda.")

    def test_apos_o_apply_o_status_nao_diz_que_o_protocolo_nao_foi_carregado(self):
        self.assertEqual(kit_update(self.antigo, "apply").returncode, 0)
        saida = status(self.antigo, "--sem-rede", "--sessao", "abc")
        self.assertEqual(saida.returncode, 0, saida.stderr)
        protecoes = section(saida.stdout, "Proteções nesta cópia")
        self.assertIn("Protocolo nesta sessão: não sei", protecoes)
        self.assertNotIn("não carregado", protecoes)


    # --- correção, rodada 1 ---

    def carimba(self, *linhas):
        carimbo = self.antigo / _kit.STAMP
        carimbo.write_text(ler(carimbo) + "".join(f"{linha}\n" for linha in linhas), encoding="utf-8")

    def versao_do_carimbo(self, versao):
        carimbo = self.antigo / _kit.STAMP
        linhas = ler(carimbo).split("\n")
        linhas = [f'versao = "{versao}"' if linha.startswith("versao = ") else linha for linha in linhas]
        carimbo.write_text("\n".join(linhas), encoding="utf-8")

    def test_carimbo_plantado_nao_apaga_arquivo_da_classe_modelo(self):
        self.atualiza_tudo()
        plantados = ["AGENTS.md", ".claude/settings.json", ".env.example", "scripts/checks/KIT.toml"]
        self.carimba(*(f'"{caminho}" = "0"' for caminho in plantados))
        for subcomando in ("plan", "apply"):
            with self.subTest(subcomando=subcomando):
                saida = kit_update(self.antigo, subcomando)
                self.assertEqual(saida.returncode, 0, saida.stderr)
                self.assertNotIn("Arquivos que sa", saida.stdout)
                ignoradas = section(saida.stdout, "Entradas do carimbo ignoradas")
                for caminho in plantados:
                    self.assertTrue((self.antigo / caminho).is_file(), caminho)
                    self.assertIn(caminho, ignoradas)

    def test_blocos_saem_na_ordem_do_brief(self):
        self.atualiza_tudo()
        self.versao_do_carimbo("0.2.6")
        (self.antigo / "scripts/checks/start").unlink()
        with (self.antigo / "scripts/checks/verify").open("a", encoding="utf-8") as arquivo:
            arquivo.write("# do projeto\n")
        (self.antigo / "scripts/checks/velho").write_text("velho\n", encoding="utf-8")
        (self.antigo / "scripts/checks/meu-script").write_text("meu\n", encoding="utf-8")
        self.carimba('"scripts/checks/velho" = "0"', '"../fora.txt" = "0"')
        caminho = self.antigo / ".claude/settings.json"
        dados = json.loads(ler(caminho))
        dados["hooks"]["SessionStart"][0]["hooks"][0]["timeout"] = 5
        caminho.write_text(json.dumps(dados), encoding="utf-8")
        gitignore = self.antigo / ".gitignore"
        gitignore.write_text("meu-arquivo.log\n", encoding="utf-8")
        (self.antigo / "AGENTS.md").write_text("# Projeto\n\nEscrito à mão.\n", encoding="utf-8")
        esperados = {
            "plan": ["Versões", "O que esta atualização traz", "Arquivos novos", "Arquivos que mudam",
                     "Arquivos que saem", "Alterados à mão", "Arquivos que não são do kit",
                     "Entradas do carimbo ignoradas", "Ligações das proteções", ".gitignore", "AGENTS.md"],
            "apply": ["Versões", "O que esta atualização traz", "Arquivos novos", "Arquivos que mudaram",
                      "Arquivos que saíram", "Alterados à mão", "Arquivos que não são do kit",
                      "Entradas do carimbo ignoradas", ".gitignore", "Falta"],
        }
        for subcomando, titulos in esperados.items():
            with self.subTest(subcomando=subcomando):
                saida = kit_update(self.antigo, subcomando)
                self.assertEqual(saida.returncode, 0, saida.stderr)
                primeiras = [bloco.split("\n")[0] for bloco in saida.stdout.strip().split("\n\n")]
                self.assertEqual(len(primeiras), len(titulos), primeiras)
                for primeira, titulo in zip(primeiras, titulos):
                    self.assertTrue(primeira.startswith(titulo), (primeira, titulo))

    def test_arquivo_que_saiu_e_foi_alterado_a_mao_aparece_com_a_marca_de_remocao(self):
        self.atualiza_tudo()
        velho, igual = self.antigo / "scripts/checks/velho", self.antigo / "scripts/checks/igual"
        velho.write_text("alterado pelo projeto\n", encoding="utf-8")
        igual.write_text("como o kit deixou\n", encoding="utf-8")
        resumo = hashlib.sha256(igual.read_bytes()).hexdigest()
        self.carimba('"scripts/checks/velho" = "0"', f'"scripts/checks/igual" = "{resumo}"')
        plano = section(kit_update(self.antigo, "plan").stdout, "Alterados à mão")
        self.assertIn("- scripts/checks/velho (será removido)", plano)
        self.assertNotIn("igual", plano)
        saida = kit_update(self.antigo, "apply")
        self.assertEqual(saida.returncode, 0, saida.stderr)
        self.assertIn("- scripts/checks/velho (foi removido)", section(saida.stdout, "Alterados à mão"))
        self.assertFalse(velho.exists())
        self.assertFalse(igual.exists())

    def test_projeto_com_kit_mais_novo_que_o_plugin_nao_e_tocado(self):
        self.atualiza_tudo()
        for versao in ("9.9.9", "0.10.0"):  # a segunda só é maior comparando número a número
            self.versao_do_carimbo(versao)
            antes = tree(self.antigo)
            for subcomando in ("plan", "apply", "settings", "agents"):
                with self.subTest(versao=versao, subcomando=subcomando):
                    saida = kit_update(self.antigo, subcomando)
                    self.assertEqual(saida.returncode, 1, saida.stdout)
                    self.assertIn(f"Este projeto já está no kit da versão {versao}, mais nova que a do NoCode SDD "
                                  f"instalado ({install.plugin_version()}). Atualize o plugin antes de atualizar "
                                  "o projeto.", saida.stderr)
                    self.assertEqual(tree(self.antigo), antes)

    def test_leitura_que_falha_sai_com_1_dizendo_qual_arquivo_e_nao_grava(self):
        ilegiveis = {".gitignore": b"\xff\xfe", "AGENTS.md": b"\xff\xfe", _kit.STAMP: b"\xff\xfe",
                     ".claude/settings.json": b"\xff\xfe"}
        self.atualiza_tudo()
        for nome, conteudo in ilegiveis.items():
            caminho = self.antigo / nome
            original = caminho.read_bytes()
            caminho.write_bytes(conteudo)
            antes = tree(self.antigo)
            for subcomando in ("plan", "apply"):
                with self.subTest(arquivo=nome, subcomando=subcomando):
                    saida = kit_update(self.antigo, subcomando)
                    self.assertEqual(saida.returncode, 1, saida.stderr)
                    self.assertIn(Path(nome).name, saida.stderr)
                    self.assertNotIn("Traceback", saida.stderr)
                    self.assertNotIn("Falha ao gravar", saida.stderr)
                    self.assertEqual(tree(self.antigo), antes)
            caminho.write_bytes(original)

    def test_gitignore_ilegivel_num_projeto_antigo_nao_grava_nada(self):
        (self.antigo / ".gitignore").write_bytes(b"\xff\xfe")
        antes = tree(self.antigo)
        saida = kit_update(self.antigo, "apply")
        self.assertEqual(saida.returncode, 1, saida.stderr)
        self.assertIn(".gitignore", saida.stderr)
        self.assertEqual(tree(self.antigo), antes)

    def test_grupos_repetidos_da_mesma_ligacao_viram_um_so(self):
        caminho = self.antigo / ".claude/settings.json"
        dados = json.loads(ler(caminho))
        proprio = {"type": "command", "command": "meu-hook"}
        dados["hooks"]["SessionStart"] = [
            {"matcher": "startup", "hooks": [{"type": "command", "command": START, "timeout": 5}]},
            {"matcher": "x", "hooks": [proprio]},
            {"matcher": "resume", "hooks": [{"type": "command", "command": START}, proprio]},
        ]
        caminho.write_text(json.dumps(dados), encoding="utf-8")
        fundido = json.loads(kit_update(self.antigo, "settings").stdout)
        grupos = fundido["hooks"]["SessionStart"]
        comandos = [hook["command"] for grupo in grupos for hook in grupo["hooks"]]
        self.assertEqual(comandos.count(START), 1)
        self.assertEqual(grupos[0], install.wiring()["SessionStart"][0])
        self.assertEqual(comandos.count("meu-hook"), 2)
        self.settings_fundido()
        self.assertEqual(kit_update(self.antigo, "apply").returncode, 0)
        self.assertEqual(kit_update(self.antigo, "plan").stdout.strip(), "Nada muda.")

    # --- correção, rodada 2 ---

    def instantaneo(self, raiz=None):
        """Caminho -> (tamanho, mtime, modo) de tudo, sem `.git` e sem abrir nenhum arquivo."""
        raiz = Path(raiz or self.antigo)
        resultado = {}
        for pasta, nomes, arquivos in os.walk(raiz):
            nomes[:] = [nome for nome in nomes if nome != ".git"]
            for nome in arquivos:
                caminho = Path(pasta) / nome
                info = caminho.lstat()
                resultado[caminho.relative_to(raiz).as_posix()] = (info.st_size, info.st_mtime_ns, info.st_mode)
        return resultado

    @unittest.skipIf(os.geteuid() == 0, "root lê qualquer arquivo; o chmod não provoca a falha")
    def test_arquivo_que_sai_e_ilegivel_sai_com_1_dizendo_qual_e_nao_grava(self):
        self.atualiza_tudo()
        velho = self.antigo / "scripts/checks/velho"
        velho.write_text("velho\n", encoding="utf-8")
        self.carimba('"scripts/checks/velho" = "0"')
        velho.chmod(0)
        self.addCleanup(velho.chmod, 0o644)
        antes = self.instantaneo()
        for subcomando in ("plan", "apply"):
            with self.subTest(subcomando=subcomando):
                saida = kit_update(self.antigo, subcomando)
                self.assertEqual(saida.returncode, 1, saida.stderr)
                self.assertIn("scripts/checks/velho", saida.stderr)
                self.assertNotIn("Traceback", saida.stderr)
                self.assertNotIn("Falha ao gravar", saida.stderr)
                self.assertEqual(self.instantaneo(), antes)

    def test_settings_que_e_link_para_fora_nao_e_lido_nem_impresso(self):
        self.atualiza_tudo()
        fora = self.tmp / "fora.json"
        fora.write_text('{"env": {"CHAVE": "SEGREDO-DE-FORA-123"}}', encoding="utf-8")
        (self.antigo / ".claude/settings.json").unlink()
        (self.antigo / ".claude/settings.json").symlink_to(fora)
        antes = self.instantaneo()
        for subcomando in ("plan", "apply", "settings", "agents"):
            with self.subTest(subcomando=subcomando):
                saida = kit_update(self.antigo, subcomando)
                self.assertEqual(saida.returncode, 1, saida.stdout)
                self.assertIn("link simbólico", saida.stderr)
                self.assertIn(".claude/settings.json", saida.stderr)
                self.assertNotIn("SEGREDO-DE-FORA", saida.stdout + saida.stderr)
                self.assertEqual(self.instantaneo(), antes)
        self.assertIn("SEGREDO-DE-FORA-123", ler(fora))

    def test_destino_do_kit_que_e_link_para_dentro_do_projeto_nao_e_sobrescrito(self):
        self.atualiza_tudo()
        alvo = self.antigo / "docs/product.md"
        conteudo = ler(alvo)
        start = self.antigo / "scripts/checks/start"
        start.unlink()
        start.symlink_to(alvo)
        for subcomando in ("plan", "apply", "settings", "agents"):
            with self.subTest(subcomando=subcomando):
                saida = kit_update(self.antigo, subcomando)
                self.assertEqual(saida.returncode, 1, saida.stdout)
                self.assertIn("scripts/checks/start", saida.stderr)
                self.assertIn("link simbólico", saida.stderr)
                self.assertEqual(ler(alvo), conteudo)

    def test_pasta_do_kit_que_e_link_e_recusada(self):
        self.atualiza_tudo()
        (self.antigo / ".githooks").rename(self.antigo / "githooks-real")
        (self.antigo / ".githooks").symlink_to("githooks-real")
        antes = self.instantaneo()
        for subcomando in ("plan", "apply"):
            with self.subTest(subcomando=subcomando):
                saida = kit_update(self.antigo, subcomando)
                self.assertEqual(saida.returncode, 1, saida.stdout)
                self.assertIn(".githooks/pre-commit", saida.stderr)
                self.assertIn("link simbólico", saida.stderr)
                self.assertEqual(self.instantaneo(), antes)

    def test_carimbo_gitignore_e_agents_que_sao_link_sao_recusados(self):
        self.atualiza_tudo()
        for nome in (_kit.STAMP, ".gitignore", "AGENTS.md"):
            caminho = self.antigo / nome
            copia = self.antigo / "docs" / "copia-de-teste"
            copia.write_bytes(caminho.read_bytes())
            caminho.unlink()
            caminho.symlink_to(copia)
            for subcomando in ("plan", "apply", "settings", "agents"):
                with self.subTest(arquivo=nome, subcomando=subcomando):
                    saida = kit_update(self.antigo, subcomando)
                    self.assertEqual(saida.returncode, 1, saida.stdout)
                    self.assertIn(nome, saida.stderr)
                    self.assertIn("link simbólico", saida.stderr)
            caminho.unlink()
            caminho.write_bytes(copia.read_bytes())
            copia.unlink()
        self.assertEqual(kit_update(self.antigo, "plan").stdout.strip(), "Nada muda.")

    def test_carimbo_com_outra_caixa_nao_apaga_o_destino_do_kit(self):
        self.atualiza_tudo()
        self.carimba('"scripts/checks/GUARD" = "0"', '"Scripts/Checks/stop" = "0"', '"agents.md" = "0"')
        guard = self.antigo / "scripts/checks/guard"
        antes = guard.read_bytes()
        for subcomando in ("plan", "apply"):
            with self.subTest(subcomando=subcomando):
                saida = kit_update(self.antigo, subcomando)
                self.assertEqual(saida.returncode, 0, saida.stderr)
                self.assertNotIn("Arquivos que sa", saida.stdout)
                ignoradas = section(saida.stdout, "Entradas do carimbo ignoradas")
                for entrada in ("scripts/checks/GUARD", "Scripts/Checks/stop", "agents.md"):
                    self.assertIn(entrada, ignoradas)
                self.assertEqual(guard.read_bytes(), antes)
                self.assertTrue((self.antigo / "scripts/checks/stop").is_file())
        self.assertEqual(install.plan(self.antigo)["saem"], [])

    def test_carimbo_com_link_no_meio_do_caminho_nao_apaga_atraves_do_link(self):
        self.atualiza_tudo()
        real = self.antigo / "scripts/checks/real"
        real.mkdir()
        vitima = real / "victim"
        vitima.write_text("do projeto\n", encoding="utf-8")
        (self.antigo / "scripts/checks/sub").symlink_to(real, target_is_directory=True)
        self.carimba('"scripts/checks/sub/victim" = "0"')
        for subcomando in ("plan", "apply"):
            with self.subTest(subcomando=subcomando):
                saida = kit_update(self.antigo, subcomando)
                self.assertEqual(saida.returncode, 0, saida.stderr)
                self.assertNotIn("Arquivos que sa", saida.stdout)
                self.assertIn("scripts/checks/sub/victim", section(saida.stdout, "Entradas do carimbo ignoradas"))
                self.assertEqual(vitima.read_text(encoding="utf-8"), "do projeto\n")
        self.assertEqual(install.plan(self.antigo)["saem"], [])

    def test_projeto_0_2_6_intacto_nao_tem_alterados_a_mao(self):
        with tempfile.TemporaryDirectory() as outro:
            intacto = make_old_project(outro, alter_verify=False)
            for subcomando in ("plan", "apply"):
                with self.subTest(subcomando=subcomando):
                    saida = kit_update(intacto, subcomando)
                    self.assertEqual(saida.returncode, 0, saida.stderr)
                    self.assertNotIn("Alterados à mão", saida.stdout)
                    self.assertTrue(section(saida.stdout, "Arquivos que mudam" if subcomando == "plan"
                                            else "Arquivos que mudaram"))

    def test_projeto_0_2_6_so_conta_como_alterado_o_arquivo_que_o_projeto_mexeu(self):
        saida = kit_update(self.antigo, "plan").stdout
        self.assertEqual(section(saida, "Alterados à mão").strip().split("\n")[1:], ["- scripts/checks/verify"])
        (self.antigo / "scripts/checks/guard").write_text("#!/bin/sh\necho meu\n", encoding="utf-8")
        saida = kit_update(self.antigo, "plan").stdout
        self.assertEqual(section(saida, "Alterados à mão").strip().split("\n")[1:],
                         ["- scripts/checks/guard", "- scripts/checks/verify"])

    def test_tabela_dos_kits_antigos_tem_os_arquivos_da_0_2_6_e_so_caminhos_do_kit(self):
        destinos = {dest for _, dest, _, classe in install.KIT_FILES if classe == "kit"}
        self.assertTrue(set(install.OLD_KIT_HASHES) <= destinos)
        for arquivo in OLD_CHECKS.iterdir():
            with self.subTest(arquivo=arquivo.name):
                resumo = hashlib.sha256(arquivo.read_bytes()).hexdigest()
                self.assertIn(resumo, install.OLD_KIT_HASHES[f"scripts/checks/{arquivo.name}"])

    def test_apply_so_roda_numa_branch_kit(self):
        frase = ("A atualização só é aplicada na cópia da atualização, numa branch que começa por kit/. "
                 "Nada foi gravado.")
        for nome in ("main", "feature/x", "kit-x", "kitty/x", "claude/kit/x"):
            git(self.antigo, "switch", "-q", "-C", nome)
            antes = self.instantaneo()
            with self.subTest(branch=nome):
                saida = kit_update(self.antigo, "apply")
                self.assertEqual(saida.returncode, 1, saida.stdout)
                self.assertIn(frase, saida.stderr)
                self.assertEqual(self.instantaneo(), antes)
                for subcomando in ("plan", "settings", "agents"):
                    self.assertEqual(kit_update(self.antigo, subcomando).returncode, 0, subcomando)
        git(self.antigo, "switch", "-q", "--detach")
        with self.subTest(branch="detached"):
            saida = kit_update(self.antigo, "apply")
            self.assertEqual(saida.returncode, 1, saida.stdout)
            self.assertIn(frase, saida.stderr)
        git(self.antigo, "switch", "-q", "-C", "kit/0.2.13")
        self.assertEqual(kit_update(self.antigo, "apply").returncode, 0)

    def test_apply_fora_de_um_repositorio_git_nao_grava(self):
        novo = self.tmp / "sem-git"
        shutil.copytree(self.antigo, novo, ignore=shutil.ignore_patterns(".git"))
        antes = self.instantaneo(novo)
        saida = kit_update(novo, "apply")
        self.assertEqual(saida.returncode, 1, saida.stdout)
        self.assertIn("começa por kit/", saida.stderr)
        self.assertEqual(self.instantaneo(novo), antes)

    def test_settings_com_aninhamento_enorme_e_json_invalido_sem_traceback(self):
        (self.antigo / ".claude/settings.json").write_text("[" * 200000, encoding="utf-8")
        antes = self.instantaneo()
        for subcomando in ("plan", "apply", "settings"):
            with self.subTest(subcomando=subcomando):
                saida = kit_update(self.antigo, subcomando)
                self.assertEqual(saida.returncode, 1, saida.stderr)
                self.assertIn("settings.json", saida.stderr)
                self.assertNotIn("Traceback", saida.stderr)
                self.assertEqual(self.instantaneo(), antes)
        # Aninhamento que o parser aceita mas o resto do processamento não aguenta: também sem traceback.
        fundo = 500
        (self.antigo / ".claude/settings.json").write_text(
            '{"x": ' + "[" * fundo + "]" * fundo + ', "hooks": {}}', encoding="utf-8")
        for subcomando in ("plan", "settings"):
            with self.subTest(subcomando=subcomando, fundo=fundo):
                saida = kit_update(self.antigo, subcomando)
                self.assertNotIn("Traceback", saida.stderr)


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
        init_git(novo)
        git(novo, "switch", "-c", "kit/atualizacao")
        antes = tree(novo)
        self.assertEqual(kit_update(novo, "plan").stdout.strip(), "Nada muda.")
        self.assertEqual(kit_update(novo, "apply").stdout.strip(), "Nada muda.")
        self.assertEqual(tree(novo), antes)

    # --- D1: a versão do carimbo é a do plugin que gravou por último ---

    def projeto_em_dia(self, versao="0.2.9"):
        """Um projeto gerado hoje, na branch da atualização, com o carimbo de uma versão anterior do plugin."""
        novo = self.tmp / "novo"
        self.assertEqual(scaffold(novo, ANSWERS).returncode, 0)
        init_git(novo)
        git(novo, "switch", "-c", "kit/atualizacao")
        self.troca_carimbo(novo, f'versao = "{install.plugin_version()}"', f'versao = "{versao}"')
        return novo

    def troca_carimbo(self, projeto, velho, novo):
        carimbo = projeto / _kit.STAMP
        texto = ler(carimbo)
        self.assertIn(velho, texto)
        carimbo.write_text(texto.replace(velho, novo, 1), encoding="utf-8")

    def test_so_a_versao_do_plugin_ter_mudado_nao_gera_atualizacao(self):
        novo = self.projeto_em_dia()
        antes = tree(novo)
        plano = install.plan(novo)
        self.assertTrue(plano["nada"], plano)
        self.assertFalse(plano["carimbo"])
        self.assertEqual(plano["de"], "0.2.9")
        self.assertEqual(kit_update(novo, "plan").stdout.strip(), "Nada muda.")
        saida = kit_update(novo, "apply")
        self.assertEqual(saida.returncode, 0, saida.stderr)
        self.assertEqual(saida.stdout.strip(), "Nada muda.")
        self.assertEqual(tree(novo), antes)
        self.assertIn('versao = "0.2.9"', ler(novo / _kit.STAMP))

    def test_carimbo_que_difere_em_outra_coisa_alem_da_versao_continua_sendo_mudanca(self):
        carimbo = _kit.STAMP
        casos = {
            "hash": lambda p: self.troca_carimbo(p, '"scripts/checks/guard" = "', '"scripts/checks/guard" = "0'),
            "executaveis": lambda p: self.troca_carimbo(p, '"scripts/checks/guard", ', ""),
            "ligacoes": lambda p: self.troca_carimbo(p, "ligacoes = '{", "ligacoes = '{\"X\":[],"),
            "comentario": lambda p: self.troca_carimbo(p, "# Carimbo do kit.", "# Carimbo editado."),
        }
        for nome, muda in casos.items():
            with self.subTest(desvio=nome):
                shutil.rmtree(self.tmp / "novo", ignore_errors=True)
                novo = self.projeto_em_dia()
                muda(novo)
                plano = install.plan(novo)
                self.assertTrue(plano["carimbo"], plano)
                self.assertFalse(plano["nada"])
                saida = kit_update(novo, "apply")
                self.assertEqual(saida.returncode, 0, saida.stderr)
                self.assertEqual(ler(novo / carimbo), install.expected_stamp())

    def test_arquivo_do_kit_que_muda_regrava_o_carimbo_com_a_versao_nova(self):
        """O kit do plugin mudou: o arquivo do projeto e o hash do carimbo são os da versão anterior."""
        novo = self.projeto_em_dia()
        guard = novo / "scripts/checks/guard"
        guard.write_text("# versão anterior\n", encoding="utf-8")
        antigo = hashlib.sha256(guard.read_bytes()).hexdigest()
        linha = next(l for l in ler(novo / _kit.STAMP).split("\n") if l.startswith('"scripts/checks/guard" = '))
        self.troca_carimbo(novo, linha, f'"scripts/checks/guard" = "{antigo}"')
        plano = install.plan(novo)
        self.assertIn("scripts/checks/guard", plano["mudam"])
        self.assertNotIn("scripts/checks/guard", plano["alterados_a_mao"])
        self.assertTrue(plano["carimbo"])
        self.assertFalse(plano["nada"])
        self.assertEqual(kit_update(novo, "apply").returncode, 0)
        self.assertEqual(ler(novo / _kit.STAMP), install.expected_stamp())

    def test_sem_carimbo_ou_com_carimbo_ilegivel_nada_muda_de_comportamento(self):
        novo = self.projeto_em_dia()
        (novo / _kit.STAMP).unlink()
        plano = install.plan(novo)
        self.assertTrue(plano["carimbo"])
        self.assertFalse(plano["nada"])
        self.assertIsNone(plano["de"])
        (novo / _kit.STAMP).write_bytes(b"\xff\xfe")
        saida = kit_update(novo, "plan")
        self.assertEqual(saida.returncode, 1, saida.stdout)
        self.assertNotIn("Traceback", saida.stderr)
        self.assertIn(f"Não consegui ler {_kit.STAMP}", saida.stderr)

    def test_versao_sem_forma_de_versao_no_carimbo_continua_contando_como_diferenca(self):
        for versao in ("", "banana", "0.3", "0.2.18.1"):
            with self.subTest(versao=versao):
                shutil.rmtree(self.tmp / "novo", ignore_errors=True)
                novo = self.projeto_em_dia()
                self.troca_carimbo(novo, 'versao = "0.2.9"', f"versao = {json.dumps(versao)}")
                plano = install.plan(novo)
                self.assertTrue(plano["carimbo"], plano)
                self.assertFalse(plano["nada"])
                saida = kit_update(novo, "apply")
                self.assertEqual(saida.returncode, 0, saida.stderr)
                self.assertEqual(ler(novo / _kit.STAMP), install.expected_stamp())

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
