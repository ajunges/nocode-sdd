"""Testes da base do kit (_lib.py)."""
import os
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
        self.p = make_project(Path(tmp.name).resolve())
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


if __name__ == "__main__":
    unittest.main()
