"""Preview by default. Write only when new publisher-verified items are available."""
import argparse
import io
import json
import os
import re
import textwrap
from datetime import datetime
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile, ZIP_DEFLATED
from zoneinfo import ZoneInfo

from discover import discover, dedupe

ROOT = Path(__file__).resolve().parents[1]
DATA = "data/2027.json"
BOOK = "downloads/Outlooks-2027.xlsx"
SHEET = "xl/worksheets/sheet1.xml"
TABLE = "xl/tables/table1.xml"
RELS = "xl/worksheets/_rels/sheet1.xml.rels"
X = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
P = "{http://schemas.openxmlformats.org/package/2006/relationships}"
ET.register_namespace("x", X[1:-1])
ET.register_namespace("r", R[1:-1])


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def workbook(original, prior, additions, today):
    """Extend the existing Excel directory and its filters. Leave original rows and links intact."""
    with ZipFile(io.BytesIO(original)) as z:
        parts = {p:z.read(p) for p in z.namelist()}
    sheet, table, rels = (ET.fromstring(parts[name]) for name in (SHEET, TABLE, RELS))
    rows = sheet.find(X+"sheetData")
    hyperlinks = sheet.find(X+"hyperlinks")
    last = len(prior)+5
    require(len(rows) == last and table.get("ref") == f"B5:L{last}", "Refresh the Excel snapshot first")
    require(all(row.findtext(f"{X}c[@r='C{i}']/{X}v") == entry["title"]
                for i,(entry,row) in enumerate(zip(prior, list(rows)[5:]), 6)),
            "Existing spreadsheet rows do not match the library")
    sheet.find(f".//{X}c[@r='C3']/{X}v").text = today.strftime("Research as of %d %B %Y").replace("of 0", "of ")
    for n,e in enumerate(additions, last+1):
        # Reuse the two alternating row styles without copying formulas.
        styles = {cell.get("r")[0]: cell.get("s") for cell in rows[-2]}
        values = [e["publisher"], e["title"], e["label"], None, e["catalogue"], e["type"],
                  e["summary"], ", ".join(e["topics"]), "No", e["published"], e["added"]]
        line_count = max(len(textwrap.wrap(text or "", width)) for text,width in
                         zip(values, [25,31,12,12,20,13,55,22,12,14,14]))
        row = ET.SubElement(rows,X+"row", r=str(n), ht=str(max(45, 16*line_count+6)),customHeight="1")
        for col, value in zip("BCDEFGHIJKL", values):
            cell = ET.SubElement(row,X+"c",r=f"{col}{n}",s=styles[col])
            if value is not None:
                is_date = col in "KL"
                cell.set("t", "d" if is_date else "str")
                ET.SubElement(cell, X+"v").text = value+"T00:00:00.000Z" if is_date else value
        rel_id = f"dailyD{n}"
        require(all(rel.get("Id") != rel_id for rel in rels), "Duplicated Excel link")
        ET.SubElement(rels,P+"Relationship", Id=rel_id, Type=R[1:-1]+"/hyperlink",
                      TargetMode="External", Target=e["url"])
        ET.SubElement(hyperlinks,X+"hyperlink",{"ref":f"D{n}",R+"id":rel_id})
    for target in [table, table.find(X+"autoFilter")]:
        target.set("ref",f"B5:L{len(rows)}")
    for path, obj in ((SHEET,sheet),(TABLE,table),(RELS,rels)):
        parts[path] = ET.tostring(obj,encoding="utf-8",xml_declaration=True)
    stream = io.BytesIO()
    with ZipFile(stream,"w",ZIP_DEFLATED) as z:
        for path,raw in parts.items():
            z.writestr(path,raw)
    stream.seek(0)
    with ZipFile(stream) as z:
        require(z.testzip() is None,"Invalid workbook archive")
        out = ET.fromstring(z.read(SHEET))
        targets = {rel.get("Id"): rel.get("Target") for rel in ET.fromstring(z.read(RELS))}
        links = {e.get("ref"):targets[e.get(R+"id")] for e in out.iter(X+"hyperlink")}
        for i,e in enumerate(additions,last+1):
            require(links[f"D{i}"] == e["url"], "Broken Excel link")
            for col,field in (("C","title"),("K","published"),("L","added")):
                v = out.findtext(f".//{X}c[@r='{col}{i}']/{X}v")
                require(v.split("T00:00:00.000Z")[0] == e[field], "Excel fields do not match")
    return stream.getvalue()


def prepare(root, library, proposals, today):
    existing = library["entries"]
    new = dedupe(existing, proposals)
    if not new:
        return {}, []
    require(len(new) <= 12, "Unusual batch size. Review before publishing")
    require(library["year"] == 2027 and library["workbook"] == BOOK and library["updated"] <= today.isoformat(),
            "Check edition and library dates")
    high = max(e["sequence"] for e in existing)
    for i,entry in enumerate(new):
        entry["sequence"] = high + len(new) - i
    updated = {**library, "updated":today.isoformat(), "entries":existing+new}
    entries = updated["entries"]
    counts = {name:sum(e["catalogue"]==name for e in entries) for name in {e["catalogue"] for e in entries}}
    readme = (root/"README.md").read_text("utf8")
    readme = re.sub(r"The 2027 edition has \d+ entries across \d+ catalogues as of [^.]+\.",
                    f"The 2027 edition has {len(entries)} entries across {len(counts)} catalogues as of {today.day} {today:%B %Y}.", readme)
    readme = re.sub(r"brings together \d+ studies", f"brings together {counts['AI & industry']} studies", readme)
    readme = re.sub(r"(catalogue=etf-issuers\) includes )\d+ publications",
                    lambda m:m[1]+str(counts["ETF issuers"])+" publications",readme)
    files = {DATA:(json.dumps(updated,indent=2,ensure_ascii=False)+"\n").encode(),
             BOOK:workbook((root/BOOK).read_bytes(),existing,new,today),
             "README.md":readme.encode()}
    return files,new


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write",action="store_true",help="apply the batch locally without committing")
    args = parser.parse_args()
    today = datetime.now(ZoneInfo("Europe/Sofia")).date()
    library = json.loads((ROOT/DATA).read_text("utf8"))
    proposals, reached, details = discover(library["entries"], today)
    summary = [f"## {today} · 2027 outlooks", "",
               f"Read indexes for {reached} of {len(details)} publishers. Found {len(proposals)} candidates.",
               "", "Mode — "+("publish" if args.write else "preview"), ""]
    for e in proposals:
        # Keep publisher-supplied markup and text out of GitHub workflow commands.
        summary.append(f"- {e['publisher']} ({e['published']}) — "+re.sub(r"[^a-zA-Z0-9 ,.'-]"," ",e["title"]))
    summary.extend(["","### Publisher coverage",""]+["- "+s for s in details])
    report = "\n".join(summary)+"\n"
    print(report)
    if os.getenv("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"],"a",encoding="utf8") as file:
            file.write(report)
    require(reached * 3 >= len(details), "Too few publishers responded to trust this run")
    files,new = prepare(ROOT,library,proposals,today)
    if args.write:
        for name,content in files.items():
            (ROOT/name).write_bytes(content)
    if os.getenv("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"],"a",encoding="utf8") as file:
            print(f"count={len(new) if args.write else 0}",file=file)


if __name__ == "__main__":
    main()
