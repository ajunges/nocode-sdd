"""Testes das conferências de estrutura do `verify`: K-02, K-03, K-08 e F-base-4."""
import sys
import tempfile
import unicodedata
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit_helpers import KIT, ROOT, git, init_git, make_project, run, scaffold  # noqa: E402
import _docs as docs  # noqa: E402

PROTOCOLO = "scripts/checks/protocol.md"
README_OK = "# R\n\n## Como rodar\n\nuv run x\n\n## Onde está publicado\n\nNo servidor.\n\n## Como desligar\n\nParar.\n"


def escreve(project, rel, texto):
    caminho = Path(project) / rel
    caminho.parent.mkdir(parents=True, exist_ok=True)
    caminho.write_text(texto, encoding="utf-8")
    return caminho


class DocsBase(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.p = make_project(tmp.name)

    def verify(self):
        return run(self.p, "verify")

    def assertReprova(self, *trechos):
        r = self.verify()
        self.assertEqual(r.returncode, 1, r.stderr)
        for trecho in trechos:
            self.assertIn(trecho, r.stderr)
        return r

    def assertConfere(self):
        r = self.verify()
        self.assertEqual((r.returncode, r.stdout, r.stderr), (0, "", ""))


class FonteUnicaTest(DocsBase):
    def test_projeto_de_partida_confere(self):
        self.assertConfere()

    def test_claude_md_com_texto_proprio_reprova(self):
        escreve(self.p, "CLAUDE.md", "@AGENTS.md\n\nSempre responda em inglês.\n")
        self.assertReprova("projeto: K-02 (fonte única): ", "CLAUDE.md")

    def test_claude_md_com_linhas_em_branco_e_crlf_confere(self):
        (self.p / "CLAUDE.md").write_bytes(b"\r\n@AGENTS.md\r\n\r\n")
        self.assertConfere()

    def test_claude_md_com_marca_de_ordem_de_bytes_e_so_o_import_confere(self):
        (self.p / "CLAUDE.md").write_bytes(b"\xef\xbb\xbf@AGENTS.md\n")
        self.assertConfere()

    def test_claude_md_ausente_ou_sem_agents_reprova(self):
        (self.p / "CLAUDE.md").unlink()
        self.assertReprova("K-02 (fonte única): ", "CLAUDE.md")
        escreve(self.p, "CLAUDE.md", "@AGENTS.md\n")
        (self.p / "AGENTS.md").unlink()
        r = self.verify()
        self.assertEqual(r.returncode, 1)
        self.assertIn("K-02 (fonte única): ", r.stderr)
        self.assertIn("AGENTS.md não existe", r.stderr)

    def test_claude_md_que_nao_e_utf8_vira_frase(self):
        (self.p / "CLAUDE.md").write_bytes(b"\xff\xfe@AGENTS.md\n")
        r = self.assertReprova("K-02 (fonte única): ")
        self.assertNotIn("Traceback", r.stderr)


class OrcamentoTest(DocsBase):
    def medidas(self):
        protocolo = (self.p / PROTOCOLO).read_bytes()
        return len(protocolo.splitlines()), len(protocolo)

    def agents_com(self, linhas, bytes_total=None):
        """AGENTS.md com a linha de import e `linhas` no total, com `bytes_total` bytes se pedido."""
        corpo = ["@scripts/checks/protocol.md"] + ["x"] * (linhas - 1)
        texto = "\n".join(corpo) + "\n"
        if bytes_total is not None:
            falta = bytes_total - len(texto.encode("utf-8"))
            self.assertGreaterEqual(falta, 0)
            texto = texto.replace("x\n", "x" * (falta + 1) + "\n", 1) if linhas > 1 else texto
        escreve(self.p, "AGENTS.md", texto)

    def test_limite_de_linhas_200_confere_e_201_reprova_dizendo_os_numeros(self):
        linhas, tamanho = self.medidas()
        self.agents_com(200 - linhas)
        self.assertConfere()
        self.agents_com(201 - linhas)
        total_bytes = len((self.p / "AGENTS.md").read_bytes()) + tamanho
        r = self.assertReprova("projeto: K-03 (instruções dentro do orçamento): ")
        self.assertIn("201 linhas", r.stderr)
        self.assertIn(f"{total_bytes} bytes", r.stderr)
        self.assertIn("200 linhas", r.stderr)
        self.assertIn("16000 bytes", r.stderr)
        self.assertIn(f"{200 - linhas} linhas", r.stderr)
        self.assertIn("Encurte o AGENTS.md", r.stderr)

    def test_limite_de_bytes_16000_confere_e_16001_reprova(self):
        linhas, tamanho = self.medidas()
        self.agents_com(3, 16000 - tamanho)
        self.assertEqual(len((self.p / "AGENTS.md").read_bytes()) + tamanho, 16000)
        self.assertConfere()
        self.agents_com(3, 16001 - tamanho)
        r = self.assertReprova("K-03 (instruções dentro do orçamento): ")
        self.assertIn("16001 bytes", r.stderr)

    def test_protocolo_repetido_dentro_do_agents_estoura_o_limite(self):
        protocolo = (self.p / PROTOCOLO).read_text(encoding="utf-8")
        escreve(self.p, "AGENTS.md", "# P\n\n@scripts/checks/protocol.md\n\n" + protocolo + "\n" + protocolo)
        r = self.assertReprova("K-03 (instruções dentro do orçamento): ")
        self.assertIn("Encurte o AGENTS.md", r.stderr)

    def test_projeto_antigo_sem_protocolo_mede_so_o_agents(self):
        (self.p / PROTOCOLO).unlink()
        escreve(self.p, "AGENTS.md", "x\n" * 200)
        r = self.verify()
        self.assertNotIn("K-03", r.stderr)
        escreve(self.p, "AGENTS.md", "x\n" * 201)
        r = self.verify()
        self.assertIn("K-03 (instruções dentro do orçamento): ", r.stderr)
        self.assertIn("201 linhas", r.stderr)


class SecoesTest(DocsBase):
    def test_readme_sem_secao_reprova_com_o_titulo_na_frase(self):
        for titulo in ("Como rodar", "Onde está publicado", "Como desligar"):
            with self.subTest(titulo=titulo):
                escreve(self.p, "README.md", README_OK.replace(f"## {titulo}", "## Outra coisa"))
                self.assertReprova("projeto: F-base-4 (como rodar e como desligar): ", f"README.md", f"{titulo}")

    def test_readme_com_secao_vazia_reprova(self):
        escreve(self.p, "README.md", README_OK.replace("uv run x", "").replace("Parar.", "\n"))
        r = self.assertReprova("F-base-4 (como rodar e como desligar): ")
        self.assertIn("Como rodar", r.stderr)
        self.assertIn("Como desligar", r.stderr)
        self.assertNotIn("Onde está publicado", r.stderr)

    def test_readme_ausente_reprova(self):
        (self.p / "README.md").unlink()
        self.assertReprova("F-base-4 (como rodar e como desligar): README.md não existe")

    def test_titulo_com_outras_maiusculas_ou_outro_nivel_conta(self):
        escreve(self.p, "README.md",
                "# COMO RODAR\nx\n### onde está publicado ###\nx\n#### Como Desligar\nx\n")
        self.assertConfere()

    def test_titulo_dentro_de_bloco_de_codigo_nao_conta(self):
        escreve(self.p, "README.md",
                "# R\n\n## Como rodar\n\nx\n\n## Onde está publicado\n\n```\n## Como desligar\n```\n\n## Como desligar\n\n")
        self.assertReprova("F-base-4 (como rodar e como desligar): ", "Como desligar")

    def test_subtitulo_com_texto_sob_o_titulo_exigido_conta_como_conteudo(self):
        escreve(self.p, "README.md", README_OK.replace("uv run x", "### Instalação\n\nuv sync"))
        self.assertConfere()

    def test_so_subtitulos_sem_texto_reprova(self):
        escreve(self.p, "README.md", README_OK.replace("uv run x", "### Instalação\n\n#### Passo\n"))
        r = self.assertReprova("F-base-4 (como rodar e como desligar): ", "Como rodar")
        self.assertNotIn("Onde está publicado", r.stderr)

    def test_titulo_de_mesmo_nivel_ou_acima_logo_em_seguida_reprova(self):
        escreve(self.p, "README.md", README_OK.replace("uv run x\n", ""))
        self.assertReprova("Como rodar")
        escreve(self.p, "README.md", README_OK.replace("## Como rodar\n\nuv run x", "## Como rodar\n\n# Outro\n\nuv run x"))
        self.assertReprova("Como rodar")

    def test_titulo_ignora_o_que_vem_antes_da_primeira_letra_e_a_pontuacao_do_fim(self):
        escreve(self.p, "README.md",
                "# R\n\n## \U0001F680 Como rodar\n\nx\n\n## Onde está publicado\n\nx\n\n## Como desligar:\n\nx\n")
        self.assertConfere()
        escreve(self.p, "README.md",
                "# R\n\n## \u2605 Como rodar  \n\nx\n\n## Onde está publicado!\n\nx\n\n## --- Como desligar ?!\n\nx\n")
        self.assertConfere()

    def test_titulo_e_comparado_em_forma_normalizada(self):
        decomposto = unicodedata.normalize("NFD", "Onde está publicado")
        self.assertNotEqual(decomposto, "Onde está publicado")
        escreve(self.p, "README.md", README_OK.replace("Onde está publicado", decomposto))
        self.assertConfere()

    def test_titulo_que_so_parece_com_o_exigido_continua_reprovando(self):
        escreve(self.p, "README.md", README_OK.replace("## Como rodar", "## Como rodar o projeto"))
        self.assertReprova("Como rodar")

    def test_subtitulo_mais_fundo_nao_encerra_a_secao_de_nivel_acima(self):
        escreve(self.p, "README.md", "# Como rodar\n\n## Passo\n\nx\n\n# Onde está publicado\n\nx\n\n# Como desligar\n\nx\n")
        self.assertConfere()

    def test_bloco_de_codigo_e_conteudo_da_secao(self):
        escreve(self.p, "README.md", README_OK.replace("uv run x", "```\nuv run x\n```"))
        self.assertConfere()

    def test_product_md_sem_secao_reprova(self):
        escreve(self.p, "docs/product.md", "# O produto\n\n## Propósito\n\nx\n\n## Para quem\n\nx\n")
        self.assertReprova("projeto: K-08 (documentação em pé): ", "docs/product.md", "O que o produto nunca faz")

    def test_product_md_ausente_reprova(self):
        (self.p / "docs/product.md").unlink()
        self.assertReprova("K-08 (documentação em pé): docs/product.md não existe")

    def test_documento_que_nao_e_utf8_vira_frase(self):
        (self.p / "README.md").write_bytes(b"\xff\xfe# x\n")
        r = self.assertReprova("F-base-4 (como rodar e como desligar): ")
        self.assertNotIn("Traceback", r.stderr)


class LinksTest(DocsBase):
    def test_link_interno_quebrado_reprova_com_arquivo_e_linha(self):
        escreve(self.p, "docs/guia.md", "# Guia\n\nTexto\n[veja](nada.md)\n")
        self.assertReprova("projeto: K-08 (documentação em pé): docs/guia.md:4 ", "nada.md")
        r = self.verify()
        self.assertIn("que não existe nesta cópia. Corrija o link ou tire a citação.\n", r.stderr)
        self.assertNotIn("crie o arquivo", r.stderr)

    def test_link_e_resolvido_a_partir_da_pasta_do_arquivo(self):
        escreve(self.p, "docs/outro.md", "# O\n")
        escreve(self.p, "docs/guia.md", "[a](outro.md) [b](../README.md) [c](./outro.md) [d](../docs/)\n")
        self.assertConfere()

    def test_link_com_ancora_para_arquivo_que_existe_passa(self):
        escreve(self.p, "docs/outro.md", "# O\n")
        escreve(self.p, "docs/guia.md", "[a](outro.md#secao) [b](../README.md#como-rodar)\n")
        self.assertConfere()

    def test_link_com_ancora_para_arquivo_que_nao_existe_reprova(self):
        escreve(self.p, "docs/guia.md", "[a](outro.md#secao)\n")
        self.assertReprova("docs/guia.md:1 ", "outro.md")

    def test_link_para_fora_da_copia_reprova(self):
        escreve(self.p, "docs/guia.md", "[a](../../x)\n")
        self.assertReprova("docs/guia.md:1 ", "../../x")

    def test_alvo_com_byte_nulo_vira_problema_sem_traceback(self):
        escreve(self.p, "docs/guia.md", "[x](a%00b.md)\n")
        r = self.assertReprova("K-08 (documentação em pé): docs/guia.md:1 ")
        self.assertNotIn("Traceback", r.stderr)

    def test_link_para_pasta_que_existe_passa(self):
        escreve(self.p, "README.md", README_OK + "\n[scripts](scripts/checks)\n")
        self.assertConfere()

    def test_endereco_ancora_pura_e_bloco_de_codigo_sao_ignorados(self):
        escreve(self.p, "docs/guia.md", "\n".join([
            "[a](https://example.com/x) [b](mailto:a@b.c) [c](#secao) [d](/abs/x.md)",
            "[e](http://example.com) [f]()",
            "```",
            "[g](nada.md) `scripts/nada`",
            "```",
            "~~~~",
            "[h](nada.md)",
            "~~~~",
            "`[i](nada.md)`",
            "![imagem](nada.png)",
            "[j](com espaco.md) [k](<com colchete.md>)",
        ]) + "\n")
        self.assertConfere()

    def test_bloco_cercado_com_mais_crases_so_fecha_com_o_mesmo_tamanho(self):
        escreve(self.p, "docs/guia.md", "````\n```\n[g](nada.md)\n```\n````\n")
        self.assertConfere()

    def test_comando_citado_que_nao_existe_reprova(self):
        escreve(self.p, "docs/guia.md", "Rode\n`scripts/deploy --agora` para publicar.\n")
        self.assertReprova("projeto: K-08 (documentação em pé): docs/guia.md:2 ", "scripts/deploy")
        r = self.verify()
        self.assertIn("`scripts/deploy`, que não existe. Corrija o nome ou tire a citação.\n", r.stderr)
        self.assertNotIn("crie o arquivo", r.stderr)

    def test_comando_citado_que_existe_passa_com_argumentos(self):
        escreve(self.p, "docs/guia.md", "Rode `scripts/check --rapido` ou `scripts/checks/verify --entrega`.\n")
        self.assertConfere()

    def test_trecho_que_nao_comeca_por_scripts_e_ignorado(self):
        escreve(self.p, "docs/guia.md", "Use `uv run scripts/nada` e `meus/scripts/nada`.\n")
        self.assertConfere()

    def test_documento_dentro_de_changes_nao_e_conferido(self):
        escreve(self.p, "changes/0001-x/design.md", "[a](nada.md) `scripts/nada`\n")
        escreve(self.p, "changes/archive/2026-01-01-x/design.md", "[a](nada.md)\n")
        self.assertConfere()

    def test_md_de_pasta_fora_da_raiz_e_de_docs_nao_e_conferido(self):
        escreve(self.p, "src/notas.md", "[a](nada.md)\n")
        self.assertConfere()

    def test_documento_removido_do_disco_nao_quebra(self):
        escreve(self.p, "docs/velho.md", "x\n")
        git(self.p, "add", "-A")
        git(self.p, "commit", "-m", "velho")
        (self.p / "docs/velho.md").unlink()
        self.assertConfere()


class ProjetoGeradoTest(unittest.TestCase):
    def gera(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        dest = Path(tmp.name).resolve() / "projeto"
        r = scaffold(dest, ROOT / "tests" / "fixtures" / "scaffold" / "answers.json")
        self.assertEqual(r.returncode, 0, r.stderr)
        init_git(dest)
        return dest

    def test_projeto_recem_gerado_passa_nas_conferencias(self):
        dest = self.gera()
        self.assertEqual(docs.problems(dest), [])

    def test_protocolo_do_kit_so_cita_comando_que_o_projeto_gerado_tem(self):
        dest = self.gera()
        self.assertEqual(docs.document_problems(dest, "scripts/checks/protocol.md"), [])

    def test_protocolo_do_kit_cabe_no_teto_de_10000_bytes(self):
        self.assertLessEqual(len((KIT / "checks" / "protocol.md").read_bytes()), 10000)


if __name__ == "__main__":
    unittest.main()
