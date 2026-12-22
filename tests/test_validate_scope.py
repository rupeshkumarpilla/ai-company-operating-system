"""validate.repo_files: scans what git would commit, skips gitignored folders."""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import validate  # noqa: E402


class TestRepoFiles(unittest.TestCase):
    def test_skips_ignored_keeps_untracked(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            subprocess.run(["git", "init", "-q"], cwd=root, check=True)
            (root / ".gitignore").write_text(".venv/\n")
            (root / ".venv").mkdir()
            (root / ".venv" / "lib.py").write_text("x = 1\n")
            (root / "new.md").write_text("# new\n")
            old = validate.ROOT
            validate.ROOT = root
            try:
                names = {p.relative_to(root).as_posix() for p in validate.repo_files()}
            finally:
                validate.ROOT = old
            self.assertIn("new.md", names)
            self.assertNotIn(".venv/lib.py", names)



class TestCompanyIsolation(unittest.TestCase):
    def test_flags_hard_coded_company_path(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            subprocess.run(["git", "init", "-q"], cwd=root, check=True)
            (root / "skills" / "x" / "s").mkdir(parents=True)
            (root / "skills" / "x" / "s" / "run.py").write_text("P = 'companies/acme/data.csv'\n")
            (root / "skills" / "x" / "s" / "ok.md").write_text("see companies/_template/\n")
            old_root, old_err = validate.ROOT, list(validate.ERRORS)
            validate.ROOT = root
            try:
                validate.check_company_isolation()
                new = validate.ERRORS[len(old_err):]
            finally:
                validate.ROOT = old_root
                del validate.ERRORS[len(old_err):]
            self.assertEqual(len(new), 1)
            self.assertIn("companies/acme/", str(new[0]))


if __name__ == "__main__":
    unittest.main()
