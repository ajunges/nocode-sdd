"""Testes da base do kit (_lib.py)."""
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit_helpers import KIT, add_change, add_worktree, git, make_project  # noqa: E402

sys.path.insert(0, str(KIT / "checks"))
import _lib as lib  # noqa: E402


class KitLibTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp_dir = Path(tmp.name).resolve()
        self.p = make_project(self.tmp_dir)
        self.fora = Path(tmp.name).resolve() / "fora"
        self.fora.mkdir()

    def test_arquivo_na_pasta_principal(self):
        self.assertEqual(lib.copy_root(self.p / "README.md"), self.p)

    def test_arquivo_em_copia_isolada_pertence_a_copia(self):
        wt = add_worktree(self.p, "change/0002-x")
        self.assertEqual(lib.copy_root(wt / "README.md"), wt)

    def test_arquivo_que_ainda_nao_existe(self):
        self.assertEqual(lib.copy_root(self.p / "novo" / "dir" / "a.txt"), self.p)

    def test_fora_de_repositorio(self):
        self.assertIsNone(lib.copy_root(self.fora / "a.txt"))

    def test_mudanca_ativa_vem_da_branch(self):
        wt = add_worktree(self.p, "change/0002-x")
        self.assertEqual(lib.active_change(wt), "0002-x")
        self.assertIsNone(lib.active_change(self.p))  # main

    def test_mudanca_ativa_no_ci_vem_de_github_head_ref(self):
        git(self.p, "checkout", "--detach")
        with mock.patch.dict(os.environ, {"GITHUB_HEAD_REF": "change/0003-y"}):
            self.assertEqual(lib.active_change(self.p), "0003-y")

    def test_head_destacado_sem_github_head_ref(self):
        git(self.p, "checkout", "--detach")
        env = {k: v for k, v in os.environ.items() if k != "GITHUB_HEAD_REF"}
        with mock.patch.dict(os.environ, env, clear=True):
            self.assertIsNone(lib.current_branch(self.p))

    def test_pasta_da_mudanca_aberta_e_arquivada(self):
        aberta = add_change(self.p, "0002-x")
        self.assertEqual(lib.change_dir(self.p, "0002-x"), aberta)
        arquivada = self.p / "changes" / "archive" / "2026-12-04-0001-a"
        arquivada.mkdir(parents=True)
        self.assertEqual(lib.change_dir(self.p, "0001-a"), arquivada)
        self.assertIsNone(lib.change_dir(self.p, "0009-nao-existe"))
        self.assertEqual(lib.all_change_dirs(self.p), [aberta, arquivada])

    def test_id_da_mudanca_a_partir_da_pasta(self):
        self.assertEqual(lib.change_id_of(self.p / "changes" / "0002-x"), "0002-x")
        arquivada = self.p / "changes" / "archive" / "2026-12-04-0001-a"
        self.assertEqual(lib.change_id_of(arquivada), "0001-a")

    def test_sha256_de_arquivo(self):
        f = self.p / "a.txt"
        f.write_bytes(b"abc")
        self.assertEqual(
            lib.sha256_of(f),
            "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad",
        )

    def test_git_do_kit_ignora_o_repositorio_herdado_do_ambiente(self):
        outro = make_project(self.tmp_dir / "outro", branch="change/0009-outro")
        herdado = {"GIT_DIR": str(outro / ".git"), "GIT_WORK_TREE": str(outro),
                   "GIT_INDEX_FILE": str(outro / ".git" / "index")}
        with mock.patch.dict(os.environ, herdado):
            self.assertEqual(lib.copy_root(self.p), self.p)
            self.assertEqual(lib.current_branch(self.p), "main")

    def test_tag_com_o_nome_da_branch_nao_esconde_a_mudanca_ativa(self):
        git(self.p, "checkout", "-b", "change/0002-x")
        git(self.p, "tag", "change/0002-x")
        self.assertEqual(lib.active_change(self.p), "0002-x")

    def test_referencia_que_nao_e_branch_nao_tem_nome(self):
        git(self.p, "checkout", "--detach")
        with mock.patch.dict(os.environ):
            os.environ.pop("GITHUB_HEAD_REF", None)
            self.assertIsNone(lib.current_branch(self.p))

    def test_variaveis_limpas_cobrem_as_que_o_git_declara(self):
        declaradas = git(self.p, "rev-parse", "--local-env-vars").stdout.split()
        # As de configuração (GIT_CONFIG_PARAMETERS, GIT_CONFIG_COUNT...) ficam: é por elas que a
        # área protegida do aplicativo entrega o proxy e o safe.directory.
        esperadas = {v for v in declaradas if not v.startswith("GIT_CONFIG_")}
        self.assertLessEqual(esperadas, set(lib.GIT_LOCAL_VARS))
        self.assertFalse({v for v in lib.GIT_LOCAL_VARS if v.startswith("GIT_CONFIG_")})

    def test_git_do_kit_e_publico_e_nao_le_a_entrada_padrao(self):
        self.assertFalse(hasattr(lib, "_git"))
        self.assertEqual(lib.git_output(self.p, "symbolic-ref", "-q", "HEAD"), "refs/heads/main")
        with mock.patch("subprocess.run") as run:
            run.return_value.returncode, run.return_value.stdout = 0, ""
            lib.git_output(self.p, "status")
        self.assertEqual(run.call_args.kwargs["stdin"], subprocess.DEVNULL)

    def test_variaveis_de_configuracao_do_git_sobrevivem(self):
        config = {"GIT_CONFIG_PARAMETERS": "'a.b=c'", "GIT_CONFIG_COUNT": "1",
                  "GIT_CONFIG_KEY_0": "a.b", "GIT_CONFIG_VALUE_0": "c"}
        with mock.patch.dict(os.environ, config):
            for env in (lib.git_env(), lib.network_env()):
                for nome, valor in config.items():
                    self.assertEqual(env.get(nome), valor, nome)

    def test_git_env_tira_as_variaveis_locais_e_pode_manter_o_indice(self):
        herdado = {"GIT_DIR": "/x", "GIT_INDEX_FILE": "/y", "FICA": "1"}
        with mock.patch.dict(os.environ, herdado):
            env = lib.git_env()
            self.assertNotIn("GIT_DIR", env)
            self.assertNotIn("GIT_INDEX_FILE", env)
            self.assertEqual(env["FICA"], "1")
            com_indice = lib.git_env(keep_index=True)
            self.assertNotIn("GIT_DIR", com_indice)
            self.assertEqual(com_indice["GIT_INDEX_FILE"], "/y")

    def test_main_folder_e_a_primeira_da_lista_de_copias(self):
        wt = add_worktree(self.p, "change/0002-x")
        self.assertEqual(lib.main_folder(wt), self.p)
        self.assertIsNone(lib.main_folder(self.fora))

    def test_git_de_rede_nao_chama_programa_de_senha(self):
        marca = self.tmp_dir / "marca"
        askpass = self.tmp_dir / "askpass"
        askpass.write_text(f"#!/bin/sh\ntouch '{marca}'\necho x\n", encoding="utf-8")
        askpass.chmod(0o755)
        herdado = {"GIT_ASKPASS": str(askpass), "SSH_ASKPASS": str(askpass)}
        with mock.patch.dict(os.environ, herdado):
            env = lib.network_env()
        resultado = subprocess.run(
            ["git", "credential", "fill"], input="protocol=https\nhost=exemplo.invalid\n",
            env=env, capture_output=True, text=True, timeout=30,
        )
        self.assertNotEqual(resultado.returncode, 0)
        self.assertFalse(marca.exists())


class SessionLogTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.p = make_project(Path(tmp.name).resolve())

    def test_registro_fica_na_pasta_comum_do_git_inclusive_a_partir_de_uma_copia(self):
        esperado = self.p / ".git" / "nocode-sdd" / "sessions" / "abc-1_X"
        self.assertEqual(lib.session_log(self.p, "abc-1_X"), esperado)
        self.assertEqual(lib.session_log(add_worktree(self.p, "change/0002-x"), "abc-1_X"), esperado)

    def test_id_com_algo_alem_de_letras_numeros_hifen_e_sublinhado_nao_tem_registro(self):
        for id_ in ("", "../x", "a/b", "a b", "abc\n", "á", None, 7):
            with self.subTest(id=id_):
                self.assertIsNone(lib.session_log(self.p, id_))

    def test_instructions_loaded_sem_registro_e_none(self):
        self.assertIsNone(lib.instructions_loaded(self.p, "nao-existe"))
        self.assertIsNone(lib.instructions_loaded(self.p, "../x"))

    def test_instructions_loaded_so_conta_o_protocolo_de_uma_copia_do_repositorio(self):
        wt = add_worktree(self.p, "change/0002-x")
        registro = lib.session_log(self.p, "s1")
        registro.parent.mkdir(parents=True)
        registro.write_text(f"{self.p / 'AGENTS.md'}\n{self.p.parent / 'outro' / 'scripts/checks/protocol.md'}\n",
                            encoding="utf-8")
        self.assertIs(lib.instructions_loaded(self.p, "s1"), False)
        with registro.open("a", encoding="utf-8") as f:
            f.write(f"{wt / 'scripts/checks/protocol.md'}\n")
        self.assertIs(lib.instructions_loaded(self.p, "s1"), True)

    def test_parse_records_aceita_texto_e_recusa_o_que_nao_e_toml(self):
        self.assertEqual(lib.parse_records(""), [])
        with self.assertRaises(lib.ApprovalsError):
            lib.parse_records("isto = [não é toml")
        with self.assertRaises(lib.ApprovalsError):
            lib.parse_records('[[registro]]\ntipo = "gate1"\n')


class ProjectFilesTest(unittest.TestCase):
    def test_nome_com_espaco_nas_pontas_e_preservado(self):
        saida = subprocess.CompletedProcess([], 0, stdout=b" a.txt\0b.txt \0c.txt\0", stderr=b"")
        with mock.patch.object(lib.subprocess, "run", return_value=saida):
            self.assertEqual(lib.project_files("/x"), [" a.txt", "b.txt ", "c.txt"])

    def test_nome_que_nao_e_utf8_vira_texto_sem_erro_e_volta_aos_bytes_originais(self):
        saida = subprocess.CompletedProcess([], 0, stdout=b"ruim-\xff.txt\0ok.txt\0", stderr=b"")
        with mock.patch.object(lib.subprocess, "run", return_value=saida):
            nomes = lib.project_files("/x")
        self.assertEqual(len(nomes), 2)
        self.assertIn(b"ruim-\xff.txt", [os.fsencode(n) for n in nomes])

    def test_git_que_falha_levanta_oserror(self):
        saida = subprocess.CompletedProcess([], 128, stdout=b"", stderr=b"x")
        with mock.patch.object(lib.subprocess, "run", return_value=saida):
            with self.assertRaises(OSError):
                lib.project_files("/x")


if __name__ == "__main__":
    unittest.main()
