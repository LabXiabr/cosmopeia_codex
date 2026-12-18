import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from subprocess import CompletedProcess
from scripts import codex as c

HTML = ('<a href="' + c.BASE + '/pauta-da-2a">Pauta</a>'
        '<a href="resumo-executivo">Resumo</a>'
        '<a href="ata-minuta">Minuta</a>'
        '<a href="https://example.org/ata-2">Outro</a>').encode()


class Tests(unittest.TestCase):
    def test_scope(self):
        links = c.Links()
        links.feed(HTML.decode())
        self.assertEqual(sorted(links.links.values()), ["pauta", "resumo"])

    def test_missing(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(c, "fetch", return_value=b"<html>"):
            self.assertFalse(c.pilot(Path(folder), {}))

    def test_run(self):
        def response(url):
            if url == c.BASE:
                return HTML
            return b"%PDF-" + url.encode() if url.endswith("/file") else b"<html>"
        with tempfile.TemporaryDirectory() as folder, patch.object(c, "fetch", response), patch.object(
                c.subprocess, "run", return_value=CompletedProcess([], 0, "Saúde digital\f".encode())):
            qc = {}
            for _ in range(2):
                self.assertTrue(c.pilot(Path(folder), qc))
            self.assertEqual(qc["paginas"], 2)
            self.assertNotIn(folder, str(qc))
            self.assertEqual(len(list(Path(folder).glob("raw/*.pdf"))), 2)
            self.assertEqual(len(list(Path(folder).glob("runs/*/manifesto.json"))), 2)

    def test_failure(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(c, "fetch", side_effect=OSError("privado")):
            qc = {}
            self.assertFalse(c.pilot(Path(folder), qc))
            self.assertNotIn("privado", str(qc))
