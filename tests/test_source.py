"""Offline smoke tests; do not require a model or external services."""
import ast
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load_function(path, name):
    tree = ast.parse((ROOT / path).read_text(encoding="utf-8"))
    function = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == name)
    namespace = {}
    exec(compile(ast.Module(body=[function], type_ignores=[]), path, "exec"), namespace)
    return namespace[name]


class TestChunking(unittest.TestCase):
    def test_overlap(self):
        chunk_text = load_function("app/embed_documents.py", "chunk_text")
        self.assertEqual(list(chunk_text("a b c d e", 3, 1)), ["a b c", "c d e"])

    def test_invalid_overlap(self):
        chunk_text = load_function("app/embed_documents.py", "chunk_text")
        with self.assertRaises(ValueError):
            list(chunk_text("a b", 2, 2))

    def test_empty(self):
        self.assertEqual(list(load_function("app/embed_documents.py", "chunk_text")("", 3, 1)), [])

    def test_frontend_assets(self):
        self.assertTrue((ROOT / "templates/index.html").is_file())
        self.assertTrue((ROOT / "static/script.js").is_file())
