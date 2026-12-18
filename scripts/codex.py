"""Diagnóstico local e coleta piloto de reunião pública da CIT."""
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlsplit
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
BASE = "https://www.gov.br/saude/pt-br/acesso-a-informacao/gestao-do-sus/articulacao-interfederativa/cit/pautas-de-reunioes-e-resumos/2024/fevereiro"
KINDS = ("pauta", "resumo", "ata")
TERMS = ("rnds", "saude digital", "maturidade", "pactuado", "listas de espera")


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        tmp.write(data if isinstance(data, bytes) else (json.dumps(
            data, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode())
    os.replace(tmp.name, path)


def norm(text):
    return unicodedata.normalize("NFKD", text.lower()).encode("ascii", "ignore").decode()


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = {}

    def handle_starttag(self, tag, attrs):
        href = dict(attrs).get("href")
        if tag != "a" or not href:
            return
        url = urljoin(BASE + "/", href).split("#")[0].split("?")[0]
        if not url.startswith(BASE + "/"):
            return
        slug = norm(url[len(BASE)+1:].split("/")[0])
        kind = re.match(r"(pauta|resumo|ata)(?:[-_.]|$)", slug)
        if kind and "minuta" not in slug:
            self.links[BASE + "/" + url[len(BASE)+1:].split("/")[0]] = kind[1]


def fetch(url):
    with urlopen(Request(url, headers={"User-Agent": "CosmopeiaCodex/0.1"}), timeout=45) as response:
        parts = urlsplit(response.url)
        if parts.scheme != "https" or parts.hostname != "www.gov.br":
            raise ValueError("redirecionamento fora da fonte")
        data = response.read(32 * 1024 * 1024 + 1)
        if len(data) > 32 * 1024 * 1024 or not data:
            raise ValueError("tamanho fora do limite")
        return data


def inventory():
    result = {}
    for base in ("/dados/abertos", "/srv/labx-public-parquet", "/mnt/sdb/suslake"):
        p = Path(base)
        if not p.is_dir():
            continue
        row = {"real": str(p.resolve()), "montado": p.is_mount(),
               "escrita": os.access(p, os.W_OK), "livre_GiB": shutil.disk_usage(p).free >> 30}
        found = []
        for root, dirs, _ in os.walk(p):
            depth = len(Path(root).relative_to(p).parts)
            for d in dirs:
                if re.search("cosmopeia|codex|^pes$|suslake|^bronze$|^silver$|^gold$", d, re.I):
                    found.append(str(Path(root) / d))
            if depth >= 1:
                dirs.clear()
        row["diretorios"] = sorted(found)
        result[base] = row
    return result


def pilot(home, qc):
    now = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    run = home / "runs" / now
    records = []
    counts = dict.fromkeys(KINDS, 0)
    qc.update(documentos=counts, erros=0, paginas=0, paginas_sem_texto=0, indice=False)
    try:
        html = fetch(BASE)
        digest = hashlib.sha256(html).hexdigest()
        save(home / "raw" / (digest + ".html"), html)
        links = Links()
        links.feed(html.decode("utf-8", "replace"))
        qc["indice"] = bool(links.links)
        save(run / "indice.json", {"url": BASE, "sha256": digest, "links": links.links})
        for url, kind in sorted(links.links.items()):
            rec = {"fonte": url, "tipo": kind}
            records.append(rec)
            try:
                data = fetch(url)
                if not data.startswith(b"%PDF-"):
                    rec["download"] = url + "/@@download/file"
                    data = fetch(rec["download"])
                if not data.startswith(b"%PDF-"):
                    raise ValueError("PDF não recuperado")
                sha = hashlib.sha256(data).hexdigest()
                rec["sha256"] = sha
                if any(x.get("sha256") == sha and x.get("paginas") for x in records[:-1]):
                    rec["duplicado"] = True
                    continue
                pdf = home / "raw" / (sha + ".pdf")
                save(pdf, data)
                txt = subprocess.run(["pdftotext", "-layout", "-enc", "UTF-8", str(pdf), "-"],
                                     capture_output=True, timeout=90, check=True).stdout.decode()
                pages = txt.split("\f")
                if pages[-1] == "":
                    pages.pop()
                if not pages:
                    raise ValueError("sem páginas")
                rows = [{"pagina": i, "texto": t, "marcadores": [w for w in TERMS if w in norm(t)]}
                        for i, t in enumerate(pages, 1)]
                save(run / "bronze" / (sha + ".json"), rows)
                rec["paginas"] = len(rows)
                qc["paginas"] += len(rows)
                qc["paginas_sem_texto"] += sum(not t.strip() for t in pages)
                counts[kind] += 1
            except (OSError, ValueError, subprocess.SubprocessError) as exc:
                rec["erro"] = str(exc)
                qc["erros"] += 1
    except (OSError, ValueError) as exc:
        records.append({"erro": str(exc)})
        qc["erros"] += 1
    save(run / "manifesto.json", records)
    return bool(counts["pauta"] and counts["resumo"] and not qc["erros"] and not qc["paginas_sem_texto"])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--cit", action="store_true")
    args = parser.parse_args()
    os.umask(0o077)
    home = Path(os.environ.get("CODEX_DATA", "~/.local/share/cosmopeia_codex")).expanduser().resolve()
    if home == ROOT or ROOT in home.parents:
        parser.error("Escolha uma raiz de trabalho fora do Git")
    save(home / "inventario.json", inventory())
    qc = {"versao": 1, "pdftotext": bool(shutil.which("pdftotext")), "piloto": "nao_executado"}
    if args.cit:
        qc["piloto"] = "cit_2024_02"
        qc["estado"] = "ok" if pilot(home, qc) else "revisar"
    save(ROOT / "reports/latest/qc.json", qc)
    print("Diagnóstico privado:", home / "inventario.json")
    print(json.dumps(qc, ensure_ascii=False, indent=2))
    return 2 if qc.get("estado") == "revisar" else 0


if __name__ == "__main__":
    sys.exit(main())
