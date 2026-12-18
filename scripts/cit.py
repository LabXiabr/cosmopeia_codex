"""Aquisição histórica da CIT por ano do índice oficial."""
import argparse
import fcntl
import os
import re
import subprocess
import time
from datetime import datetime, timezone
from hashlib import sha256
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, unquote

from scripts.codex import BASE, ROOT, TERMS, fetch, norm, save
import json

INDEX = BASE.rsplit("/", 2)[0]
MONTHS = "janeiro fevereiro marco abril maio junho julho agosto setembro outubro novembro dezembro".split()
ERRORS = (OSError, ValueError, subprocess.SubprocessError, EOFError)


class Index(HTMLParser):
    def __init__(self, url):
        super().__init__()
        self.url = url
        self.sections = set()
        self.docs = {}
        self.unclassified = set()

    def handle_starttag(self, tag, attrs):
        if tag != "a":
            return
        link = urljoin(self.url + "/", dict(attrs).get("href") or "")
        link = link.split("#")[0].split("?")[0].rstrip("/")
        if not link.startswith(self.url + "/"):
            return
        tail = link[len(self.url)+1:].split("/")[0]
        slug = norm(unquote(tail))
        if not slug or "/" in slug or ".." in slug:
            return
        canonical = self.url + "/" + tail
        if slug in MONTHS or re.fullmatch(r"(?:0?[1-9]|1[012])[-_](" + "|".join(MONTHS) + ")", slug):
            self.sections.add(canonical)
            return
        if re.search("minuta|apresentacao|slide|rascunho", slug):
            return
        match = re.search(r"(?:^|[^a-z])(pauta|resumo|ata)s?(?:[^a-z]|$)", slug)
        if match:
            self.docs[canonical] = match[1]
        else:
            self.unclassified.add(canonical)


def digest(b):
    return sha256(b).hexdigest()


def retrieve(url):
    time.sleep(1)
    return fetch(url)


def acquire(home, url, refresh):
    cache = home / "checkpoint" / (digest(url.encode()) + ".json")
    if cache.exists() and not refresh:
        record = json.loads(cache.read_text())
        sha = record["sha256"]
        pdf = home / "raw" / (sha + ".pdf")
        text = home / "bronze" / (sha + ".json")
        if (record["url"] == url and pdf.exists() and text.exists()
                and digest(pdf.read_bytes()) == sha and digest(text.read_bytes()) == record["bronze"]):
            return record
    source = url
    data = retrieve(source)
    if not data.startswith(b"%PDF-"):
        source += "/@@download/file"
        data = retrieve(source)
    if not data.startswith(b"%PDF-"):
        raise ValueError("formato diferente de PDF")
    sha = digest(data)
    pdf = home / "raw" / (sha + ".pdf")
    save(pdf, data)
    out = subprocess.run(["pdftotext", "-layout", "-enc", "UTF-8", str(pdf), "-"],
                         check=True, capture_output=True, timeout=120).stdout.decode()
    pages = out.removesuffix("\f").split("\f")
    rows = [{"pagina": i, "texto": t, "marcadores": [w for w in TERMS if w in norm(t)]}
            for i, t in enumerate(pages, 1)]
    text = home / "bronze" / (sha + ".json")
    save(text, rows)
    record = dict(url=url, fonte=source, sha256=sha, bronze=digest(text.read_bytes()),
                  paginas=len(rows), sem_texto=sum(not t.strip() for t in pages),
                  capturado=datetime.now(timezone.utc).isoformat())
    save(cache, record)
    return record


def year_run(home, year, refresh=False):
    run = home / "runs" / str(year) / datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    log = []
    root = INDEX + "/" + str(year)
    todo = [root]
    docs = {}
    qc = dict(indices=0, meses=0, pauta=0, resumo=0, ata=0, erros=0, sem_texto=0,
              paginas=0, duplicados=0, outros_links=0, indices_mensais_sem_par=0)
    seen = set()
    for page in todo:
        try:
            data = retrieve(page)
            idx = Index(page)
            idx.feed(data.decode("utf-8", "replace"))
            save(home / "raw" / (digest(data) + ".html"), data)
            if page == root:
                todo.extend(sorted(idx.sections))
                qc["meses"] = len(idx.sections)
            elif not ("pauta" in idx.docs.values() and {"ata", "resumo"}.intersection(idx.docs.values())):
                qc["indices_mensais_sem_par"] += 1
            docs.update(idx.docs)
            qc["indices"] += 1
            qc["outros_links"] += len(idx.unclassified)
            log.append(dict(indice=page, sha256=digest(data), documentos=idx.docs,
                            outros=sorted(idx.unclassified)))
        except ERRORS as exc:
            qc["erros"] += 1
            log.append(dict(indice=page, erro=str(exc)))
        save(run / "manifesto.json", log)
    for url, kind in sorted(docs.items()):
        try:
            rec = acquire(home, url, refresh)
            log.append(dict(rec, tipo=kind))
            if rec["sha256"] in seen:
                qc["duplicados"] += 1
            else:
                seen.add(rec["sha256"])
                qc[kind] += 1
                qc["paginas"] += rec["paginas"]
                qc["sem_texto"] += rec["sem_texto"]
        except ERRORS as exc:
            qc["erros"] += 1
            log.append(dict(url=url, erro=str(exc)))
        save(run / "manifesto.json", log)
    qc["estado"] = "revisar" if (qc["erros"] or qc["sem_texto"] or not qc["pauta"]
        or not (qc["resumo"] or qc["ata"]) or qc["indices_mensais_sem_par"]
        or qc["outros_links"] or not qc["meses"]) else "coletado"
    save(run / "qc.json", qc)
    return qc


def previous(home):
    result = {}
    for folder in (home / "runs").glob("[0-9][0-9][0-9][0-9]"):
        completed = sorted(folder.glob("*/qc.json"))
        if completed:
            data = json.loads(completed[-1].read_bytes())
            fields = ("indices", "meses", "pauta", "resumo", "ata", "erros", "sem_texto",
                      "paginas", "duplicados", "outros_links", "indices_mensais_sem_par")
            row = {k: int(data[k]) for k in fields}
            row["estado"] = "coletado" if data["estado"] == "coletado" else "revisar"
            result[int(folder.name)] = row
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("anos", nargs="+", type=int, choices=range(2000, max(2026, datetime.now().year)+1))
    parser.add_argument("--atualizar", action="store_true")
    args = parser.parse_args()
    if not os.getenv("CODEX_DATA"):
        parser.error("Defina CODEX_DATA fora do Git e da publicação")
    base = Path(os.environ["CODEX_DATA"]).expanduser().resolve()
    if not base.is_dir() or base == ROOT or ROOT in base.parents or (base / "cit").is_symlink():
        parser.error("Verifique o diretório de trabalho")
    os.umask(0o077)
    home = base / "cit"
    home.mkdir(exist_ok=True)
    with (home / "execucao.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        report = previous(home)
        for year in sorted(set(args.anos), reverse=True):
            print("Consultando CIT", year, flush=True)
            report[year] = year_run(home, year, args.atualizar)
            print(report[year], flush=True)
            save(ROOT / "reports/latest/cit.json", report)
        return 2 if any(report[y]["estado"] == "revisar" for y in args.anos) else 0


if __name__ == "__main__":
    raise SystemExit(main())
