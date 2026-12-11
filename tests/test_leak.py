import ast
import unittest
from pathlib import Path

from leak import security
from leak.recover import recover_key
from leak.report import markdown
from leak.sim import SimServer, dudect_samples
from leak.stats import TTest, Welford, analyze

KEY = bytes.fromhex("51ce7a5e0f1d2c3b4a5968778695a4b3")
ROOT = Path(__file__).resolve().parents[1]
FORBIDDEN_MODULES = {"socket", "http", "urllib", "ftplib", "smtplib", "xmlrpc",
                     "requests", "pickle", "subprocess"}


class Stats(unittest.TestCase):
    def test_welford_matches_known(self):
        w = Welford()
        for x in (2.0, 4.0, 4.0, 4.0, 5.0, 5.0, 7.0, 9.0):
            w.add(x)
        self.assertAlmostEqual(w.mean, 5.0)
        self.assertAlmostEqual(w.var, 32.0 / 7.0)

    def test_ttest_zero_when_equal(self):
        tt = TTest()
        for _ in range(50):
            tt.add(0, 100.0)
            tt.add(1, 100.0)
        self.assertEqual(tt.t, 0.0)


class Detection(unittest.TestCase):
    def test_leaky_detected(self):
        v = analyze(dudect_samples(SimServer(KEY, leaky=True), 20000))
        self.assertNotEqual(v.level, "no leak detected")
        self.assertGreater(abs(v.t), 10.0)

    def test_fixed_not_detected(self):
        v = analyze(dudect_samples(SimServer(KEY, leaky=False), 20000))
        self.assertEqual(v.level, "no leak detected")

    def test_recover_demo_key(self):
        key, margins = recover_key(SimServer(KEY, leaky=True).time, reps=41)
        self.assertEqual(key, KEY)
        self.assertTrue(all(m != 0 for m in margins))


class Reports(unittest.TestCase):
    def test_report_redacts(self):
        v = analyze(dudect_samples(SimServer(KEY, leaky=True), 2000))
        md = markdown(v, "x@example.com /home/alice secret", None)
        self.assertNotIn("x@example.com", md)
        self.assertNotIn("/home/alice", md)


class Sandbox(unittest.TestCase):
    def test_path_traversal(self):
        ws = security.Workspace(Path("/tmp/wsPT"))
        for bad in ("../x", "/etc/passwd", "a/../../b", "c:\\x", "a\x00b"):
            with self.assertRaises(security.SecurityError):
                ws.path(bad)

    def test_name_rules(self):
        for bad in ("../x", "a b", "x;y", "a/b", "" , "."*300):
            with self.assertRaises(security.SecurityError):
                security.check_name(bad)

    def test_redaction(self):
        t = security.redact("mail a@b.co ip 8.8.8.8 key " + "a" * 40)
        self.assertIn("<redacted-email>", t)
        self.assertIn("<redacted-ip>", t)
        self.assertIn("<redacted-secret>", t)
        self.assertIn("10.0.2.5", security.redact("10.0.2.5"))


class NoDangerousCode(unittest.TestCase):
    def test_no_forbidden_imports_or_calls(self):
        for py in ROOT.rglob("*.py"):
            if "__pycache__" in py.parts:
                continue
            tree = ast.parse(py.read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for n in node.names:
                        self.assertNotIn(n.name.split(".")[0], FORBIDDEN_MODULES, f"{py}: {n.name}")
                elif isinstance(node, ast.ImportFrom) and node.module:
                    self.assertNotIn(node.module.split(".")[0], FORBIDDEN_MODULES, f"{py}: {node.module}")
                elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
                    self.assertNotIn(node.func.id, {"eval", "exec", "compile"}, f"{py}")


if __name__ == "__main__":
    unittest.main()
