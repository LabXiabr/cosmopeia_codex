from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from scripts.cit_qc import classify, digest, meeting, reconcile, save


class Pairing(TestCase):
    def test_ordinals(self):
        self.assertEqual(meeting("1ª REUNIÃO EXTRAORDINÁRIA"), {("extraordinaria", 1)})
        self.assertEqual(meeting("pauta-da-01a-reuniao-ordinaria"), {("ordinaria", 1)})
        self.assertEqual(classify("Apresentação para pauta"), "apoio")
        self.assertEqual(classify("Resumo Executivo da CIT"), "candidato")

    def test_separate(self):
        with TemporaryDirectory() as tmp:
            home = Path(tmp)
            rows = []
            for i, (num, typ, doc) in enumerate([(1, "ordinária", "pauta"),
                    (1, "extraordinária", "resumo"), (2, "ordinária", "resumo"),
                    (2, "ordinária", "pauta"), (3, "ordinária", "ata")]):
                sha = digest(bytes([i]))
                save(home / "raw" / (sha + ".pdf"), bytes([i]))
                path = home / "bronze" / (sha + ".json")
                save(path, [{"texto": f"{num}ª Reunião {typ}"}])
                rows.append(dict(tipo=doc, sha256=sha, bronze=digest(path.read_bytes()),
                                 url="https://www.gov.br/" + ("ata-4a-reuniao-ordinaria" if i == 4 else doc)))
            file = home / "manifesto.json"
            save(file, rows)
            report = reconcile(home, 2026, file)
            self.assertEqual(report["ordinaria"]["pares"], 1)
            self.assertEqual(report["ordinaria"]["sem_registro"], 1)
            self.assertEqual(report["extraordinaria"]["sem_pauta"], 1)
            self.assertEqual(report["qc"]["conflito"], 1)
            self.assertNotIn("https", str(report))
