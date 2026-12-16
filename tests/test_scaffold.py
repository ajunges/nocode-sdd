"""Testes do `scaffold`: gera a árvore mínima de um projeto novo."""
import json
import re
import shutil
import subprocess
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path

from kit_helpers import (
    KIT, SCAFFOLD, add_origin, add_worktree, git, init_git, pretool, profile_cli, push_from_clone, run, save_profile,
    install, scaffold, start_hook, stop_hook, tree,
)

FIXTURES = Path(__file__).resolve().parent / "fixtures" / "scaffold"
ANSWERS = FIXTURES / "answers.json"

MODELOS = {
    "AGENTS.md": ("templates/AGENTS.md", False),
    "CLAUDE.md": ("templates/CLAUDE.md", False),
    "README.md": ("templates/README.md", False),
    ".gitignore": ("templates/gitignore", False),
    ".env.example": ("templates/env.example", False),
    "docs/product.md": ("templates/product.md", False),
    ".claude/settings.json": ("templates/settings.json", False),
    ".github/workflows/pr.yml": ("templates/pr.yml", False),
}
# Caminho gerado -> caminho no fixture. Só um difere: o sandbox do desenvolvedor
# nega ler arquivos chamados .env.*, então o fixture não leva o ponto.
FIXTURE_DE = {rel: rel for rel in MODELOS}
PERFIL = "docs/profile.toml"  # gravado pelo módulo `_profile`, não por um modelo
CARIMBO = "scripts/checks/KIT.toml"  # gravado pelo gerador, a partir de `_install`
FIXTURE_DE[".env.example"] = "env.example"
COPIADOS = {
    "scripts/check": ("commands/check", True),
    "scripts/test": ("commands/test", True),
    "scripts/accept": ("commands/accept", True),
    "scripts/build": ("commands/build", True),
    "scripts/checks/_kit.py": ("checks/_kit.py", False),
    "scripts/checks/_lib.py": ("checks/_lib.py", False),
    "scripts/checks/protocol.md": ("checks/protocol.md", False),
    "scripts/checks/_scan.py": ("checks/_scan.py", False),
    "scripts/checks/_profile.py": ("checks/_profile.py", False),
    "scripts/checks/_docs.py": ("checks/_docs.py", False),
    "scripts/checks/_runtime.py": ("checks/_runtime.py", False),
    "scripts/checks/_packages.py": ("checks/_packages.py", False),
    "scripts/checks/_verify.py": ("checks/_verify.py", False),
    "scripts/status": ("commands/status", True),
    "scripts/checks/questions.toml": ("checks/questions.toml", False),
    "scripts/checks/rules.toml": ("checks/rules.toml", False),
    **{f"scripts/checks/{n}": (f"checks/{n}", True)
       for n in ("guard", "pretool", "stop", "start", "loaded", "approve", "freeze", "archive", "verify", "profile",
                 "precommit")},
    ".github/workflows/secrets.yml": ("workflows/secrets.yml", False),
    ".githooks/pre-commit": ("githooks/pre-commit", True),
}
# Cópia pura (classe `kit`) fora de scripts/checks/: destinos listados um a um.
KIT_FORA_DE_CHECKS = {".github/workflows/secrets.yml", ".githooks/pre-commit", "scripts/status"}


class ScaffoldTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name).resolve()
        self.dest = self.tmp / "projeto"

    def answers(self, **mudancas):
        dados = json.loads(ANSWERS.read_text(encoding="utf-8"))
        for chave, valor in mudancas.items():
            if valor is None:
                dados.pop(chave, None)
            else:
                dados[chave] = valor
        arquivo = self.tmp / "answers.json"
        arquivo.write_text(json.dumps(dados, ensure_ascii=False), encoding="utf-8")
        return arquivo

    def gera(self):
        r = scaffold(self.dest, ANSWERS)
        self.assertEqual(r.returncode, 0, r.stderr)
        return r

    def test_gera_a_arvore_esperada(self):
        r = self.gera()
        gerada = tree(self.dest)
        self.assertEqual(set(gerada), set(MODELOS) | set(COPIADOS) | {PERFIL, CARIMBO})
        for rel in MODELOS:
            with self.subTest(modelo=rel):
                self.assertEqual(gerada[rel][0], (FIXTURES / "expected" / FIXTURE_DE[rel]).read_bytes())
                self.assertFalse(gerada[rel][1])
        for rel, (origem, executavel) in COPIADOS.items():
            with self.subTest(copiado=rel):
                self.assertEqual(gerada[rel][0], (KIT / origem).read_bytes())
                self.assertEqual(gerada[rel][1], executavel)
        self.assertEqual(r.stdout.splitlines(), sorted(gerada))

    def test_projeto_gerado_traz_o_carimbo_esperado(self):
        self.gera()
        self.assertEqual((self.dest / CARIMBO).read_text(encoding="utf-8"), install.expected_stamp())

    def test_agents_gerado_importa_o_protocolo_e_nao_o_repete(self):
        self.gera()
        texto = (self.dest / "AGENTS.md").read_text(encoding="utf-8")
        self.assertTrue(texto.startswith("# Agenda da Clínica\n\nPermitir que pacientes"))
        self.assertIn("\n@scripts/checks/protocol.md\n", texto)
        self.assertNotIn("Como uma mudança anda", texto)
        self.assertNotIn("R-01", texto)

    def test_duas_execucoes_dao_o_mesmo_resultado(self):
        outro = self.tmp / "outro"
        self.gera()
        self.assertEqual(scaffold(outro, ANSWERS).returncode, 0)
        self.assertEqual(tree(self.dest), tree(outro))

    def test_cria_o_destino_que_nao_existe_e_aceita_so_ds_store(self):
        self.dest.mkdir()
        (self.dest / ".DS_Store").write_bytes(b"x")
        self.gera()
        self.assertIn("README.md", tree(self.dest))

    def test_aceita_a_pasta_claude_sem_arquivos_que_o_aplicativo_cria(self):
        # O aplicativo Desktop cria .claude/.cc-writes, vazia, ao abrir a sessão.
        (self.dest / ".claude" / ".cc-writes").mkdir(parents=True)
        self.gera()
        self.assertEqual(set(tree(self.dest)), set(MODELOS) | set(COPIADOS) | {PERFIL, CARIMBO})
        self.assertTrue((self.dest / ".claude" / ".cc-writes").is_dir())
        self.assertEqual([p.name for p in self.tmp.iterdir() if p.name.startswith(".")], [])

    def test_recusa_pasta_claude_com_arquivo_e_nao_a_altera(self):
        (self.dest / ".claude").mkdir(parents=True)
        (self.dest / ".claude" / "settings.json").write_text("{}", encoding="utf-8")
        r = scaffold(self.dest, ANSWERS)
        self.assertEqual(r.returncode, 1)
        self.assertIn(".claude", r.stderr)
        self.assertEqual(set(tree(self.dest)), {".claude/settings.json"})
        self.assertEqual((self.dest / ".claude" / "settings.json").read_text(encoding="utf-8"), "{}")

    def test_recusa_pasta_com_conteudo_e_nao_a_altera(self):
        self.dest.mkdir()
        (self.dest / "meu.txt").write_text("meu", encoding="utf-8")
        r = scaffold(self.dest, ANSWERS)
        self.assertEqual(r.returncode, 1)
        self.assertIn("meu.txt", r.stderr)
        self.assertEqual(sorted(p.name for p in self.dest.iterdir()), ["meu.txt"])
        self.assertEqual((self.dest / "meu.txt").read_text(encoding="utf-8"), "meu")
        self.assertEqual([p.name for p in self.tmp.iterdir() if p.name.startswith(".")], [])

    def test_recusa_resposta_faltando(self):
        self.dest.mkdir()
        for chave in ("nome", "proposito", "publico", "nunca_faz", "entrega"):
            with self.subTest(chave=chave):
                r = scaffold(self.dest, self.answers(**{chave: None}))
                self.assertEqual(r.returncode, 2)
                self.assertIn(chave, r.stderr)
                self.assertEqual(list(self.dest.iterdir()), [])

    def test_recusa_resposta_vazia_ou_que_nao_e_texto(self):
        for valor in ("   ", 3):
            with self.subTest(valor=valor):
                r = scaffold(self.dest, self.answers(nome=valor))
                self.assertEqual(r.returncode, 2)
                self.assertIn("nome", r.stderr)
                self.assertFalse(self.dest.exists())

    def test_recusa_entrega_que_nao_e_github(self):
        r = scaffold(self.dest, self.answers(entrega="local"))
        self.assertEqual(r.returncode, 2)
        self.assertIn("entrega", r.stderr)
        self.assertFalse(self.dest.exists())

    def test_recusa_data_mal_formada(self):
        for valor in ("04/12/2026", "2026-13-40", "2026-1-4"):
            with self.subTest(valor=valor):
                r = scaffold(self.dest, self.answers(data=valor))
                self.assertEqual(r.returncode, 2)
                self.assertIn("data", r.stderr)
                self.assertFalse(self.dest.exists())

    def test_data_padrao_e_hoje(self):
        r = scaffold(self.dest, self.answers(data=None))
        self.assertEqual(r.returncode, 0, r.stderr)
        perfil = tomllib.loads((self.dest / "docs/profile.toml").read_text(encoding="utf-8"))
        self.assertRegex(perfil["decidido_em"].isoformat(), r"^\d{4}-\d{2}-\d{2}$")

    def test_resposta_com_marcador_entra_como_texto(self):
        self.assertEqual(scaffold(self.dest, self.answers(nome="  {{nome}} {{data}}  ")).returncode, 0)
        titulo = (self.dest / "README.md").read_text(encoding="utf-8").splitlines()[0]
        self.assertEqual(titulo, "# {{nome}} {{data}}")

    def test_perfil_gerado_traz_as_respostas_e_e_valido(self):
        self.gera()
        init_git(self.dest)
        perfil = tomllib.loads((self.dest / PERFIL).read_text(encoding="utf-8"))
        self.assertEqual(perfil["atributos"], json.loads(ANSWERS.read_text(encoding="utf-8"))["atributos"])
        self.assertEqual((perfil["estagio"], perfil["dados_reais"]), ("rascunho", False))
        self.assertEqual(perfil["entrega"], "github")
        self.assertEqual(profile_cli(self.dest, "check").returncode, 0)

    def test_perfil_gerado_e_igual_ao_esperado(self):
        self.gera()
        self.assertEqual((self.dest / PERFIL).read_bytes(), (FIXTURES / "expected" / PERFIL).read_bytes())

    def test_recusa_atributo_faltando_sobrando_ou_com_valor_errado(self):
        base = json.loads(ANSWERS.read_text(encoding="utf-8"))["atributos"]
        casos = (({"interface": None}, "interface"), ({"cor": "azul"}, "cor"),
                 ({"interface": "sim"}, "interface"), ({"audiencia": "todos"}, "audiencia"))
        for mudanca, nome in casos:
            with self.subTest(mudanca=mudanca):
                atributos = dict(base)
                for chave, valor in mudanca.items():
                    if valor is None:
                        atributos.pop(chave)
                    else:
                        atributos[chave] = valor
                r = scaffold(self.dest, self.answers(atributos=atributos))
                self.assertEqual(r.returncode, 2, r.stderr)
                self.assertIn(nome, r.stderr)
                self.assertFalse(self.dest.exists())

    def test_preview_e_gerador_aceitam_e_recusam_os_mesmos_arquivos(self):
        base = json.loads(ANSWERS.read_text(encoding="utf-8"))["atributos"]

        def sem(**mudancas):
            atributos = dict(base)
            for chave, valor in mudancas.items():
                if valor is None:
                    atributos.pop(chave, None)
                else:
                    atributos[chave] = valor
            return atributos

        casos = {
            "fixture": (base, True),
            "3b falta com a condicao valendo": (sem(alto_risco=None), False),
            "3b invalida com a condicao falsa": (sem(dados_pessoais=False, alto_risco="talvez"), False),
            "3b falta com a condicao falsa": (sem(dados_pessoais=False, alto_risco=None), True),
            "3b verdadeira com a condicao falsa": (sem(dados_pessoais=False, alto_risco=True), True),
            "chave sobrando": (sem(cor="azul"), False),
            "chave do perfil que nao e atributo": (sem(estagio="piloto"), False),
            "resposta que nao e condicional falta": (sem(interface=None), False),
        }
        for nome, (atributos, aceito) in casos.items():
            with self.subTest(nome):
                arquivo = self.answers(atributos=atributos)
                destino = self.tmp / ("d" + str(abs(hash(nome))))
                preview = subprocess.run([str(KIT / "checks" / "profile"), "diff", "--novo", "--answers", str(arquivo)],
                                         capture_output=True, text=True, cwd=self.tmp)
                gerado = scaffold(destino, arquivo)
                self.assertEqual(preview.returncode == 0, gerado.returncode == 0, (preview.stderr, gerado.stderr))
                self.assertEqual(gerado.returncode == 0, aceito, (preview.stderr, gerado.stderr))
                if not aceito:
                    self.assertFalse(destino.exists())
                    continue
                render = subprocess.run([str(KIT / "checks" / "profile"), "render", "--novo", "--answers", str(arquivo),
                                         "--data", "2026-12-04"], capture_output=True, text=True, cwd=self.tmp)
                self.assertEqual(render.returncode, 0, render.stderr)
                self.assertEqual((destino / PERFIL).read_text(encoding="utf-8"), render.stdout)

    def test_gerador_recusa_a_3b_que_falta_e_nomeia_a_pergunta(self):
        base = json.loads(ANSWERS.read_text(encoding="utf-8"))["atributos"]
        del base["alto_risco"]
        r = scaffold(self.dest, self.answers(atributos=base))
        self.assertEqual(r.returncode, 2, r.stderr)
        self.assertIn("3b", r.stderr)
        self.assertFalse(self.dest.exists())

    def test_recusa_respostas_sem_atributos(self):
        for valor in (None, "tudo", ["a"]):
            with self.subTest(valor=valor):
                r = scaffold(self.dest, self.answers(atributos=valor))
                self.assertEqual(r.returncode, 2, r.stderr)
                self.assertIn("atributos", r.stderr)
                self.assertFalse(self.dest.exists())

    def test_gerar_nao_deixa_pycache_no_plugin(self):
        antes = set(SCAFFOLD.parent.parent.rglob("__pycache__"))
        self.gera()
        self.assertEqual(set(SCAFFOLD.parent.parent.rglob("__pycache__")), antes)
        self.assertEqual(antes, set())

    def test_pr_yml_tem_os_cinco_passos_em_ordem(self):
        self.gera()
        texto = (self.dest / ".github/workflows/pr.yml").read_text(encoding="utf-8")
        self.assertEqual(
            re.findall(r"run: (.+)", texto),
            ["scripts/check", "scripts/test", "scripts/accept", "scripts/build",
             "scripts/checks/verify --entrega"])

    def secrets_yml(self):
        self.gera()
        return (self.dest / ".github/workflows/secrets.yml").read_text(encoding="utf-8")

    def test_projeto_gerado_traz_a_varredura_de_segredos_do_ci(self):
        texto = self.secrets_yml()
        self.assertEqual(texto.encode("utf-8"), (KIT / "workflows/secrets.yml").read_bytes())
        carimbo = tomllib.loads((self.dest / CARIMBO).read_text(encoding="utf-8"))
        self.assertIn(".github/workflows/secrets.yml", json.dumps(carimbo))
        self.assertIn("name: segredos", texto)

    def test_varredura_do_ci_tem_versao_e_hash_fixos_e_confere_antes_de_rodar(self):
        texto = self.secrets_yml()
        env = texto.split("\njobs:")[0]
        self.assertRegex(env, r"GITLEAKS_VERSION: \"?\d+\.\d+\.\d+\"?")
        self.assertRegex(env, r"GITLEAKS_SHA256: \"?[0-9a-f]{64}\"?")
        self.assertEqual(len(re.findall(r"\d+\.\d+\.\d+", texto.split("\njobs:")[1])), 0)
        self.assertLess(texto.index("sha256sum -c"), texto.index("gitleaks\" git"))

    def test_ci_deste_repositorio_testa_com_o_mesmo_gitleaks_do_kit(self):
        # O teste do hook de commit com o gitleaks de verdade só vale se a ferramenta do CI daqui for
        # a que o fluxo de segredos do kit leva aos projetos.
        kit = (KIT / "workflows/secrets.yml").read_text(encoding="utf-8")
        ci = (KIT.parents[2] / ".github/workflows/ci.yml").read_text(encoding="utf-8")
        for chave in ("GITLEAKS_VERSION", "GITLEAKS_SHA256"):
            valor = re.search(rf'{chave}: "([^"]+)"', kit).group(1)
            self.assertIn(f'{chave}: "{valor}"', ci)

    def test_varredura_do_ci_so_le_e_nao_usa_action_de_terceiro(self):
        texto = self.secrets_yml()
        self.assertIn("contents: read", texto)
        usos = re.findall(r"uses: (\S+)", texto)
        self.assertTrue(usos)
        for uso in usos:
            self.assertTrue(uso.startswith("actions/checkout@"), uso)
        blocos = re.findall(r"run: \|\n((?:[ ]{10,}.*\n|\n)+)|run: (.+)", texto)
        self.assertTrue(blocos)
        for bloco in blocos:
            self.assertNotIn("${{", "".join(bloco))

    def test_varredura_do_ci_nao_obedece_a_arquivos_do_pull_request(self):
        texto = self.secrets_yml()
        for trecho in ("--config", "persist-credentials: false", "fetch-depth: 0", "--exit-code 1",
                       "--log-opts", "--retry 3", "--retry-all-errors", "--max-time 120", "useDefault = true",
                       "$RUNNER_TEMP/gitleaks.toml"):
            self.assertIn(trecho, texto)
        self.assertNotIn("--gitleaks-ignore-path", texto)
        self.assertIsNone(re.search(r"\s-i\s", texto))
        self.assertIn("rm -f .gitleaksignore", texto)
        self.assertLess(texto.index("rm -f .gitleaksignore"), texto.index("gitleaks\" git"))
        self.assertLess(texto.index("sha256sum -c"), texto.index("tar "))
        self.assertLess(texto.index("sha256sum -c"), texto.index("gitleaks\" git"))
        for linha in texto.splitlines():
            if linha.strip().startswith(("curl ", "tar ")) or "-o " in linha:
                self.assertIn("$RUNNER_TEMP", linha, linha)
        self.assertIn('"$RUNNER_TEMP/gitleaks" git', texto)

    def test_varredura_do_ci_nao_mostra_o_valor_e_diz_onde_esta_o_achado(self):
        texto = self.secrets_yml()
        linha = next(l for l in texto.splitlines() if 'gitleaks" git' in l)
        for opcao in ("--redact", "-v", "--no-color"):
            self.assertRegex(linha, rf"\s{opcao}(\s|$)", opcao)

    def test_recusa_destino_que_e_um_arquivo(self):
        self.dest.write_text("x", encoding="utf-8")
        r = scaffold(self.dest, ANSWERS)
        self.assertEqual(r.returncode, 1)
        self.assertEqual(self.dest.read_text(encoding="utf-8"), "x")

    def test_recusa_arquivo_oculto_que_nao_e_ds_store(self):
        self.dest.mkdir()
        (self.dest / ".keep").write_text("", encoding="utf-8")
        r = scaffold(self.dest, ANSWERS)
        self.assertEqual(r.returncode, 1)
        self.assertIn(".keep", r.stderr)
        self.assertEqual([p.name for p in self.dest.iterdir()], [".keep"])

    def test_destino_com_espaco_no_caminho(self):
        self.dest = self.tmp / "minha pasta" / "meu projeto"
        self.gera()
        self.assertIn("README.md", tree(self.dest))

    def test_nome_com_quebra_de_linha_e_recusado(self):
        for valor in ("Agenda\nda Clínica", "Agenda\r\nda Clínica"):
            with self.subTest(valor=valor):
                r = scaffold(self.dest, self.answers(nome=valor))
                self.assertEqual(r.returncode, 2)
                self.assertIn("nome", r.stderr)
                self.assertFalse(self.dest.exists())

    def test_outras_respostas_podem_ter_varias_linhas(self):
        self.assertEqual(scaffold(self.dest, self.answers(nunca_faz="Um.\nDois.")).returncode, 0)
        self.assertIn("Um.\nDois.", (self.dest / "docs/product.md").read_text(encoding="utf-8"))

    def test_falha_no_meio_da_geracao_nao_deixa_rastro(self):
        plugin = self.tmp / "plugin"
        (plugin / "scripts").mkdir(parents=True)
        shutil.copy2(SCAFFOLD, plugin / "scripts" / "scaffold")
        shutil.copy2(SCAFFOLD.parent / "_install.py", plugin / "scripts" / "_install.py")
        shutil.copytree(SCAFFOLD.parent.parent / ".claude-plugin", plugin / ".claude-plugin")
        shutil.copytree(KIT, plugin / "kit")
        (plugin / "kit" / "checks" / "verify").unlink()
        copia = str(plugin / "scripts" / "scaffold")
        for existe in (False, True):
            with self.subTest(destino_existe=existe):
                dest = self.tmp / f"filho{int(existe)}" / "projeto"
                if existe:
                    dest.mkdir(parents=True)
                r = subprocess.run([copia, "--dest", str(dest), "--answers", str(ANSWERS)],
                                   capture_output=True, text=True)
                self.assertEqual(r.returncode, 3, r.stderr)
                self.assertIn("Não foi possível gerar o projeto:", r.stderr)
                self.assertIn(f"Nada foi criado em {dest}.", r.stderr)
                if existe:
                    self.assertEqual(list(dest.iterdir()), [])
                else:
                    self.assertFalse(dest.exists())
                self.assertEqual(list(dest.parent.iterdir()), [dest] if existe else [])

    def test_kit_files_cobre_todo_arquivo_do_kit(self):
        fontes = [origem for origem, _, _, _ in install.KIT_FILES]
        existentes = {
            f.relative_to(KIT).as_posix()
            for d in ("checks", "commands", "githooks", "templates", "workflows") for f in (KIT / d).rglob("*")
            if f.is_file() and "__pycache__" not in f.parts
        }
        self.assertEqual(len(fontes), len(set(fontes)))
        self.assertEqual(set(fontes), existentes)
        self.assertEqual({classe for _, _, _, classe in install.KIT_FILES}, {"kit", "modelo"})
        for origem, destino, _, classe in install.KIT_FILES:
            copia_pura = destino.startswith("scripts/checks/") or destino in KIT_FORA_DE_CHECKS
            self.assertEqual(classe == "kit", copia_pura, destino)

    def test_projeto_gerado_passa_no_proprio_check_com_o_aviso_da_k09(self):
        self.gera()
        init_git(self.dest)
        r = subprocess.run(["scripts/check"], cwd=self.dest, capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("AVISO: K-09", r.stderr)

    def test_mudar_o_estagio_muda_o_resultado_do_guard(self):
        self.gera()
        init_git(self.dest)
        self.assertEqual(stop_hook(self.dest).stdout.strip(), "")
        save_profile(self.dest, profile_cli(self.dest, "render", "--set", "estagio=piloto").stdout)
        bloqueio = json.loads(stop_hook(self.dest).stdout)
        self.assertEqual(bloqueio["decision"], "block")
        self.assertIn("K-09", bloqueio["reason"])
        save_profile(self.dest, profile_cli(self.dest, "render", "--set", "estagio=rascunho").stdout)
        self.assertEqual(stop_hook(self.dest).stdout.strip(), "")

    def test_o_guard_le_o_estagio_da_copia_em_que_a_sessao_esta(self):
        self.gera()
        init_git(self.dest)
        copia = add_worktree(self.dest, "change/0001-exemplo")
        save_profile(copia, profile_cli(copia, "render", "--set", "estagio=piloto").stdout)
        bloqueio = json.loads(stop_hook(self.dest, cwd=copia).stdout)
        self.assertEqual(bloqueio["decision"], "block")
        self.assertIn("K-09", bloqueio["reason"])
        self.assertEqual(stop_hook(self.dest).stdout.strip(), "")

    def test_entrega_no_ci_reprova_em_piloto_com_comando_nao_configurado(self):
        self.gera()
        init_git(self.dest)
        self.assertEqual(run(self.dest, "verify", "--entrega").returncode, 0)
        save_profile(self.dest, profile_cli(self.dest, "render", "--set", "estagio=piloto").stdout)
        r = run(self.dest, "verify", "--entrega")
        self.assertEqual(r.returncode, 1)
        self.assertIn("K-09", r.stderr)

    def test_outros_esqueletos_avisam_e_saem_com_zero(self):
        self.gera()
        init_git(self.dest)
        for nome, aviso in (("test", "ainda não roda testes"),
                            ("accept", "ainda não roda os testes de aceite"),
                            ("build", "ainda não constrói o projeto")):
            with self.subTest(comando=nome):
                r = subprocess.run([f"scripts/{nome}"], cwd=self.dest, capture_output=True, text=True)
                self.assertEqual(r.returncode, 0)
                self.assertEqual(r.stdout, "")
                self.assertIn(aviso, r.stderr)
                self.assertTrue(r.stderr.startswith(f"AVISO: scripts/{nome} "))

    def test_encerramento_do_projeto_gerado_passa_sem_saida(self):
        self.gera()
        init_git(self.dest)
        r = stop_hook(self.dest)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout.strip(), "")

    def test_protocolo_gerado_traz_as_doze_regras_e_o_protocolo(self):
        self.gera()
        texto = (self.dest / "scripts/checks/protocol.md").read_text(encoding="utf-8")
        for n in range(1, 13):
            self.assertIn(f"R-{n:02d}", texto)
        self.assertNotIn("Termine toda resposta", texto)
        for trecho in ("change/<id>", "origin/main", "congelamento do aceite",
                       "scripts/checks/approve", "Não existe atalho", "Devolva o controle"):
            self.assertIn(trecho, texto)

    def test_protocolo_gerado_traz_a_trilha_leve_com_o_que_ela_dispensa_e_quando_volta(self):
        self.gera()
        texto = (self.dest / "scripts/checks/protocol.md").read_text(encoding="utf-8")
        self.assertIn("\n### Trilha leve: ajustes e correções\n", texto)
        secao = texto.split("\n### Trilha leve: ajustes e correções\n", 1)[1].split("\n### ", 1)[0]
        for trecho in ("`light/<AAAA-MM-DD>-<nome-curto>`", "ok do dono", "gates", "revisor",
                       "comportamento aprovado", "dependência nova", "arquivo de regras",
                       "no lugar do identificador e da branch `change/<id>`"):
            self.assertIn(trecho, secao)
        # A trilha feature continua sem atalho.
        self.assertIn("Não existe atalho nesta trilha", texto)

    def test_protocolo_gerado_explica_o_perfil(self):
        self.gera()
        texto = (self.dest / "scripts/checks/protocol.md").read_text(encoding="utf-8")
        for trecho in ("docs/profile.toml", "scripts/checks/profile rules", "/nocode-sdd:profile"):
            self.assertIn(trecho, texto)

    def test_protocolo_gerado_deixa_ligar_os_hooks_quando_o_guard_de_encerramento_pedir(self):
        self.gera()
        texto = (self.dest / "scripts/checks/protocol.md").read_text(encoding="utf-8")
        linha = next(l for l in texto.splitlines() if "troque `core.hooksPath`" in l)
        for trecho in ("guard de encerramento", "K-10", "git config core.hooksPath .githooks",
                       "num comando só para isso", "dono"):
            self.assertIn(trecho, linha)
        self.assertLessEqual(len(texto.encode("utf-8")), 10000)

    def test_settings_json_liga_os_quatro_guards(self):
        self.gera()
        hooks = json.loads((self.dest / ".claude/settings.json").read_text(encoding="utf-8"))["hooks"]
        self.assertEqual(hooks["PreToolUse"][0]["matcher"], "Read|Edit|Write|NotebookEdit|Grep|Bash")
        self.assertIn("guard pretool", hooks["PreToolUse"][0]["hooks"][0]["command"])
        self.assertIn("guard stop", hooks["Stop"][0]["hooks"][0]["command"])
        inicio = hooks["SessionStart"][0]
        self.assertEqual(inicio["matcher"], "startup|resume")
        self.assertIn("guard start", inicio["hooks"][0]["command"])
        self.assertEqual(inicio["hooks"][0]["timeout"], 20)
        self.assertNotIn("async", inicio["hooks"][0])
        carga = hooks["InstructionsLoaded"][0]
        self.assertNotIn("matcher", carga)
        self.assertIn("guard loaded", carga["hooks"][0]["command"])

    def test_status_do_projeto_gerado_roda_e_o_protocolo_o_cita(self):
        self.gera()
        init_git(self.dest)
        r = subprocess.run(["scripts/status", "--sem-rede"], cwd=self.dest, capture_output=True, text=True)
        self.assertEqual((r.returncode, r.stderr), (0, ""), r.stderr)
        for titulo in ("Projeto", "Pasta principal", "Proteções nesta cópia", "Mudanças em andamento",
                       "Verificações agora", "Adiamentos", "Próximo passo"):
            self.assertIn(f"\n{titulo}\n" if titulo != "Projeto" else "Projeto\n", r.stdout)
        self.assertIn("fundação", r.stdout)
        texto = (self.dest / "scripts/checks/protocol.md").read_text(encoding="utf-8")
        self.assertIn("- `scripts/status`:", texto)

    def test_inicio_de_sessao_do_projeto_gerado_avanca_a_main(self):
        self.gera()
        init_git(self.dest)
        enviado = push_from_clone(add_origin(self.dest))
        r = start_hook(self.dest)
        self.assertEqual((r.returncode, r.stdout, r.stderr), (0, "", ""))
        self.assertEqual(git(self.dest, "rev-parse", "HEAD").stdout.strip(), enviado)

    def test_guards_do_projeto_gerado_respondem(self):
        self.gera()
        init_git(self.dest)
        self.assertEqual(pretool(self.dest, "Read", {"file_path": str(self.dest / ".env")})[0], "deny")


if __name__ == "__main__":
    unittest.main()
