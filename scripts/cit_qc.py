"""Reconciliação local dos manifestos da CIT sem novas requisições."""
import json
import os
import re
from collections import Counter, defaultdict
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urljoin

from scripts.cit import ROOT, digest, norm, save


class Titles(HTMLParser):
    def __init__(self, page):
        super().__init__()
        self.page = page + "/"
        self.labels = defaultdict(list)
        self.link = None

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            attrs = dict(attrs)
            href = urljoin(self.page, attrs.get("href") or "").split("?")[0].split("#")[0]
            self.link = None
            if href.startswith(self.page):
                self.link = self.page + href[len(self.page):].split("/")[0]
                self.labels[self.link].append(attrs.get("title") or "")

    def handle_data(self, data):
        if self.link:
            self.labels[self.link].append(data)

    def handle_endtag(self, tag):
        if tag == "a":
            self.link = None


def normalized(s):
    return " ".join(re.findall("[a-z0-9]+", norm(s)))


def meeting(s):
    hits = re.findall(r"\b(\d{1,3})\s*(?:a|o)?\s*(?:reuniao )?(extraordinaria|ordinaria)\b",
                      normalized(s))
    return {(kind, int(n)) for n, kind in hits if int(n)}


def classify(s):
    s = normalized(s)
    if re.search(r"\b(minuta|rascunho|apresentacao|slides?)\b", s):
        return "apoio"
    if re.search(r"\b(pauta|ata|resumo|sumario executivo|memoria de reuniao)\b", s):
        return "candidato"
    return "outro"


def checked(path, sha):
    data = path.read_bytes()
    if digest(data) != sha:
        raise ValueError("hash divergente")
    return data


def reconcile(home, year, manifest):
    rows = json.loads(manifest.read_bytes())
    labels, others = {}, set()
    stats = Counter()
    details = []
    groups = defaultdict(lambda: defaultdict(list))
    seen = set()
    for r in rows:
        if "erro" in r:
            stats["erros_coleta"] += 1
        elif "indice" in r:
            page = r["indice"]
            parser = Titles(page)
            try:
                html = checked(home / "raw" / (r["sha256"] + ".html"), r["sha256"])
                parser.feed(html.decode("utf-8", "replace"))
                labels.update({k: " ".join(v) for k, v in parser.labels.items()})
            except (OSError, ValueError):
                stats["indices_invalidos"] += 1
            others.update(r["outros"])
    for url in sorted(others):
        title = labels.get(url, "")
        category = classify(title + " " + unquote(url.split("/")[-1]))
        stats["links_" + category] += 1
        details.append(dict(url=url, titulo=title, classe=category))
    for r in rows:
        if "tipo" not in r or "sha256" not in r or "erro" in r:
            continue
        sha = r["sha256"]
        if sha in seen:
            continue
        seen.add(sha)
        url = r["url"]
        title = labels.get(url, "")
        rec = dict(url=url, titulo=title, sha256=sha, documento=r["tipo"])
        details.append(rec)
        try:
            checked(home / "raw" / (sha + ".pdf"), sha)
            pages = json.loads(checked(home / "bronze" / (sha + ".json"), r["bronze"]))
            header = pages[0]["texto"][:450] if pages else ""
        except (ValueError, OSError, KeyError):
            stats["arquivos_invalidos"] += 1
            rec["classe"] = "invalido"
            continue
        evidence = {"cabecalho": meeting(header), "titulo": meeting(title),
                    "url": meeting(unquote(url.split("/")[-1]))}
        keys = set.union(*evidence.values())
        rec["evidencia"] = {key: sorted(values) for key, values in evidence.items()}
        if len(keys) != 1:
            rec["classe"] = "conflito" if keys else "sem_identificacao"
            stats[rec["classe"]] += 1
            continue
        kind, number = keys.pop()
        rec["classe"] = "identificado"
        rec["reuniao"] = f"{year}-{kind}-{number:02d}"
        groups[kind, number][r["tipo"]].append(sha)
        stats["identificados"] += 1
    review = []
    public = {}
    for kind in ("ordinaria", "extraordinaria"):
        count = dict(pares=0, sem_pauta=0, sem_registro=0, multiplos=0)
        for (typ, number), docs in sorted(groups.items()):
            if typ != kind:
                continue
            state = ("sem_pauta" if "pauta" not in docs else "pares"
                     if "resumo" in docs or "ata" in docs else "sem_registro")
            count[state] += 1
            count["multiplos"] += int(any(len(v) > 1 for v in docs.values()))
            review.append(dict(tipo=kind, numero=number, estado=state, documentos=docs))
        public[kind] = count
    save(manifest.parent / "reconciliacao.json", dict(reunioes=review, fontes=details))
    public["documentos"] = len(seen)
    public["qc"] = {k: stats[k] for k in (
        "identificados", "sem_identificacao", "conflito", "arquivos_invalidos", "indices_invalidos",
        "erros_coleta", "links_apoio", "links_candidato", "links_outro")}
    return public


def main():
    os.umask(0o077)
    home = Path(os.environ["CODEX_DATA"]).resolve() / "cit"
    if not home.is_dir() or ROOT in home.resolve().parents or home.is_symlink():
        raise SystemExit("Confira CODEX_DATA")
    reports = {}
    for folder in sorted((home / "runs").glob("[0-9][0-9][0-9][0-9]")):
        completed = sorted(folder.glob("*/qc.json"))
        if not completed:
            continue
        manifest = completed[-1].with_name("manifesto.json")
        reports[folder.name] = reconcile(home, folder.name, manifest)
        print(folder.name, reports[folder.name])
    if not reports:
        raise SystemExit("Nenhuma execução anual concluída")
    save(ROOT / "reports/latest/cit_reunioes.json", reports)


if __name__ == "__main__":
    main()
