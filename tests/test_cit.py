from scripts import cit
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
from subprocess import CompletedProcess


class Historical(TestCase):
    def test_scope(self):
        index = cit.Index(cit.INDEX + "/2024")
        index.feed('<a href="marco"><a href="ata-minuta"><a href="apresentacao-pauta">'
                   '<a href="https://example.org/pauta"><a href="ata-03/@@download/file">')
        self.assertEqual(list(index.docs.values()), ["ata"])
        self.assertEqual(len(index.sections), 1)

    def test_resume(self):
        def data(url):
            if url.endswith("2024"):
                return b'<a href="fevereiro">'
            if url.endswith("fevereiro"):
                return b'<a href="pauta-2"><a href="resumo-executivo">'
            return b"%PDF-" + url.encode()
        with TemporaryDirectory() as tmp, patch.object(cit, "retrieve", data), patch.object(
                cit.subprocess, "run", return_value=CompletedProcess([], 0, b"RNDS\f")) as run:
            home = Path(tmp)
            qc = cit.year_run(home, 2024)
            self.assertEqual(qc["estado"], "coletado")
            self.assertEqual(qc, cit.year_run(home, 2024))
            self.assertEqual(run.call_count, 2)
            next((home / "raw").glob("*.pdf")).write_bytes(b"x")
            cit.year_run(home, 2024)
            self.assertEqual(run.call_count, 3)
            cit.year_run(home, 2024, True)
            self.assertEqual(run.call_count, 5)

    def test_missing(self):
        with TemporaryDirectory() as tmp, patch.object(cit, "retrieve", side_effect=OSError("local")):
            qc = cit.year_run(Path(tmp), 2024)
            self.assertEqual(qc["estado"], "revisar")
            self.assertNotIn("local", str(qc))

    def test_aggregate(self):
        with TemporaryDirectory() as tmp, patch.object(cit, "retrieve", return_value=b"<html>"):
            home = Path(tmp)
            cit.year_run(home, 2024)
            cit.year_run(home, 2023)
            self.assertEqual(sorted(cit.previous(home)), [2023, 2024])
