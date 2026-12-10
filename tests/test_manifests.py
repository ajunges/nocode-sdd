"""Testes de estrutura do repositório do plugin.

Rodam sem dependências externas (biblioteca padrão, Python 3.9+).
"""
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PLUGIN = ROOT / "plugins" / "nocode-sdd"
MARKETPLACE_JSON = ROOT / ".claude-plugin" / "marketplace.json"
PLUGIN_JSON = PLUGIN / ".claude-plugin" / "plugin.json"
KIT = PLUGIN / "kit"

# Limite a partir do qual o Claude Code corta skills reanexadas após compaction.
SKILL_MAX_BYTES = 20000
# Limite do `change/SKILL.md`, mais baixo que o geral. Depois de uma compactação o Claude Code reanexa só os
# primeiros 5.000 tokens de cada skill invocada, a partir do começo do arquivo. O `change` é o procedimento
# que mais dura numa sessão (dez passos, duas aprovações) e por isso o mais exposto a uma compactação; texto
# em português com acento roda perto de três a quatro bytes por token, então 20000 bytes já estouram a
# janela. O que vale do início ao fim fica no topo; o resto vai para arquivos de apoio lidos no passo.
CHANGE_SKILL_MAX_BYTES = 15000
# Especificação Agent Skills: letras minúsculas, números e hífens.
SKILL_NAME = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def frontmatter(path):
    """Lê o frontmatter YAML simples (chave: valor) de um SKILL.md.

    Devolve um dicionário vazio quando o frontmatter falta ou não é fechado.
    """
    lines = path.read_text(encoding="utf-8").splitlines()
    if not lines or lines[0].strip() != "---":
        return {}
    fields = {}
    for line in lines[1:]:
        if line.strip() == "---":
            return fields
        key, sep, value = line.partition(":")
        if sep:
            fields[key.strip()] = value.strip()
    return {}


class MarketplaceTest(unittest.TestCase):
    def setUp(self):
        self.marketplace = load(MARKETPLACE_JSON)
        self.entry = self.marketplace["plugins"][0]

    def test_lista_um_unico_plugin(self):
        self.assertEqual([p["name"] for p in self.marketplace["plugins"]], ["nocode-sdd"])

    def test_source_aponta_para_a_subpasta_do_plugin(self):
        self.assertEqual(self.entry["source"], "./plugins/nocode-sdd")
        self.assertTrue(PLUGIN_JSON.is_file())

    def test_autoriza_o_marketplace_de_onde_vem_o_superpowers(self):
        # O marketplace da dependência precisa estar na lista de permissão;
        # sem isso a instalação conclui e o plugin falha ao carregar (ADR 0001).
        plugin = load(PLUGIN_JSON)
        allowed = self.marketplace.get("allowCrossMarketplaceDependenciesOn", [])
        for dep in plugin["dependencies"]:
            self.assertIn(dep["marketplace"], allowed)

    def test_superpowers_vem_do_marketplace_embutido(self):
        # Único marketplace presente numa instalação nova do Claude Code (ADR 0001).
        plugin = load(PLUGIN_JSON)
        self.assertEqual(plugin["dependencies"][0]["marketplace"], "anthropic-plugin-directory")

    def test_entrada_nao_repete_a_versao(self):
        # A versão vive só no plugin.json. Declarada nos dois lugares, o
        # Claude Code usa a do plugin.json sem avisar e as duas divergem.
        self.assertNotIn("version", self.entry)


class PluginManifestTest(unittest.TestCase):
    def setUp(self):
        self.plugin = load(PLUGIN_JSON)

    def test_nome_bate_com_o_marketplace(self):
        self.assertEqual(self.plugin["name"], "nocode-sdd")

    def test_manifesto_declara_versao_semver(self):
        self.assertRegex(self.plugin.get("version", ""), r"^\d+\.\d+\.\d+$")

    def test_superpowers_e_a_unica_dependencia(self):
        names = [d["name"] if isinstance(d, dict) else d for d in self.plugin["dependencies"]]
        self.assertEqual(names, ["superpowers"])

    def test_dependencia_nao_usa_faixa_de_versao(self):
        # As tags do superpowers (vX.Y.Z) não seguem o formato que o Claude Code
        # exige para resolver faixas, então uma faixa faria a instalação falhar.
        for dep in self.plugin["dependencies"]:
            if isinstance(dep, dict):
                self.assertNotIn("version", dep)


class SkillsTest(unittest.TestCase):
    def setUp(self):
        self.skills = sorted((PLUGIN / "skills").glob("*/SKILL.md"))

    def test_existe_ao_menos_uma_skill(self):
        self.assertTrue(self.skills)

    def test_frontmatter_tem_nome_valido_igual_ao_da_pasta(self):
        for skill in self.skills:
            with self.subTest(skill=skill.parent.name):
                fields = frontmatter(skill)
                self.assertTrue(fields, "SKILL.md sem frontmatter")
                self.assertEqual(fields.get("name"), skill.parent.name)
                self.assertRegex(fields.get("name", ""), SKILL_NAME)

    def test_frontmatter_tem_descricao(self):
        for skill in self.skills:
            with self.subTest(skill=skill.parent.name):
                self.assertTrue(frontmatter(skill).get("description"))

    def test_skill_cabe_no_limite_de_tamanho(self):
        for skill in self.skills:
            with self.subTest(skill=skill.parent.name):
                self.assertLess(skill.stat().st_size, SKILL_MAX_BYTES)

    def test_skill_change_cabe_no_limite_proprio(self):
        skill = PLUGIN / "skills" / "change" / "SKILL.md"
        self.assertLess(skill.stat().st_size, CHANGE_SKILL_MAX_BYTES)

    def test_arquivos_de_apoio_das_skills_cabem_no_limite_geral(self):
        for apoio in sorted((PLUGIN / "skills").rglob("*.md")):
            with self.subTest(arquivo=str(apoio.relative_to(PLUGIN))):
                self.assertLess(apoio.stat().st_size, SKILL_MAX_BYTES)


class HooksTest(unittest.TestCase):
    def setUp(self):
        self.hooks = load(PLUGIN / "hooks" / "hooks.json")["hooks"]

    def test_liga_so_o_pretooluse_do_bash(self):
        self.assertEqual(list(self.hooks), ["PreToolUse"])
        grupos = self.hooks["PreToolUse"]
        self.assertEqual(len(grupos), 1)
        self.assertEqual(grupos[0]["matcher"], "Bash")
        self.assertEqual(len(grupos[0]["hooks"]), 1)

    def test_o_comando_e_o_filtro_em_sh(self):
        ligacao = self.hooks["PreToolUse"][0]["hooks"][0]
        self.assertEqual(ligacao["type"], "command")
        self.assertEqual(ligacao["command"], 'sh "${CLAUDE_PLUGIN_ROOT}/hooks/pre-bash"')
        self.assertTrue((PLUGIN / "hooks" / "pre-bash").is_file())

    def test_o_filtro_traz_o_aviso_de_licenca(self):
        head = "\n".join((PLUGIN / "hooks" / "pre-bash").read_text(encoding="utf-8").splitlines()[:3])
        self.assertIn("SPDX-License-Identifier: MIT", head)
        self.assertIn("Copyright (c) 2026 André Junges", head)


class KitLicenseTest(unittest.TestCase):
    def test_arquivos_copiados_do_kit_trazem_o_aviso_de_licenca(self):
        # Só entram as pastas e arquivos que já existem; os demais chegam em tarefas posteriores.
        copiados = [
            f for d in ("checks", "commands", "workflows") if (KIT / d).is_dir()
            for f in (KIT / d).iterdir() if f.is_file()
        ]
        template = KIT / "templates" / "pr.yml"
        if template.is_file():
            copiados.append(template)
        self.assertTrue(copiados)
        for path in sorted(copiados):
            with self.subTest(arquivo=path.name):
                head = "\n".join(path.read_text(encoding="utf-8").splitlines()[:3])
                self.assertIn("SPDX-License-Identifier: MIT", head)
                self.assertIn("Copyright (c) 2026 André Junges", head)


if __name__ == "__main__":
    unittest.main()
