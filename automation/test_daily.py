"""Offline checks for the scheduled publisher. No network or repository writes."""
import io
import json
import unittest
from datetime import date
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from discover import allowed, candidates, dedupe, identify, key, known, sources
from refresh import BOOK, DATA, ROOT, SHEET, TABLE, X, prepare

TODAY = date(2026,12,21)
HOST = "publisher.example"
URL = "https://publisher.example/insights/2027-outlook"
TITLE = "2027 fixed income outlook"
PUBLISHED = '<meta property="article:published_time" content="2026-12-19T13:15:00Z">'


def article(title=TITLE, published=PUBLISHED, extra=""):
    page = f"""<html lang="en"><head>{published}{extra}
        <meta name="description" content="The report discusses bond yields and the credit cycle.">
        </head><body><h1>{title}</h1></body></html>"""
    return identify("Example Research","Asset managers",HOST,URL,page,TODAY)


class Tests(unittest.TestCase):
    def test_publisher_list(self):
        sites = sources()
        self.assertEqual(len(sites),len(set(h for _,_,h,_ in sites)))
        for _, _, host, paths in sites:
            for path in paths:
                self.assertTrue(path.startswith("/") and allowed("https://"+host+path,host))

    def test_read_only_official_articles(self):
        for url in ("http://publisher.example/a", "https://publisher.example@other.example/a",
                    "https://publisher.example:8080/a", "https://other.example/a", "file:///test"):
            self.assertFalse(allowed(url,HOST))
        for custom in ('<html lang="fr">','<link rel="canonical" href="https://other.example/2027-outlook">'):
            self.assertIsNone(article(extra=custom))
        content = f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"><url><loc>{URL}</loc></url></urlset>'
        self.assertEqual(list(candidates(URL,content,HOST)),[URL])
        links = '<a href="/abc">2027 markets outlook</a><a href="//other.example/2027-outlook">Outlook</a>'
        self.assertEqual(list(candidates(URL,links,HOST)),["https://publisher.example/abc"])

    def test_title_and_date(self):
        entry = article()
        self.assertEqual(entry["published"],"2026-12-19")
        self.assertEqual(entry["added"],"2026-12-21")
        self.assertIn("Rates",entry["topics"])
        for bad in ["2026 outlook", "2030 predictions for 2027", "2027 forecast webinar",
                    "2027 fund results", "=2027 outlook", "Global forecast 20270"]:
            self.assertIsNone(article(title=bad))
        for bad in ["",PUBLISHED.replace("published","modified"),PUBLISHED.replace("19T","25T"),
                    PUBLISHED.replace("12-19","09-15"),PUBLISHED.replace("12-19","12-07")]:
            self.assertIsNone(article(published=bad))
        ld = '<script type="application/ld+json">{"@graph":[{"datePublished":"2026-12-18"}]}</script>'
        self.assertIsNone(article(extra=ld))
        self.assertEqual(article(published=ld)["published"],"2026-12-18")

    def test_deduplication(self):
        item = article()
        self.assertEqual(key(URL),key(URL.upper()+"/?utm_source=x#view"))
        self.assertEqual(key(URL),key(URL.replace("/insights","/en-ca/insights")))
        self.assertEqual(dedupe([item],[dict(item,url=URL+"-copy")]),[])
        self.assertIn(key(URL),known([{"url":"https://other.example","additional":{"url":URL}}]))
        self.assertEqual(dedupe([], [item,item]),[item])

    def test_append_export_and_repeat(self):
        library = json.loads((ROOT/DATA).read_text("utf8"))
        today = max(TODAY, date.fromisoformat(library["updated"]))
        result, batch = prepare(ROOT,library,[dict(article(), added=today.isoformat())],today)
        self.assertEqual(set(result),{DATA,BOOK,"README.md"})
        updated = json.loads(result[DATA])
        self.assertEqual(updated["entries"][:-1],library["entries"])
        self.assertEqual(prepare(ROOT,updated,batch,today),({},[]))
        last = len(updated["entries"])+5
        with ZipFile(io.BytesIO(result[BOOK])) as z:
            sheet = ET.fromstring(z.read(SHEET))
            self.assertEqual(len(sheet.find(X+"sheetData")),last)
            self.assertEqual(sheet.find(".//"+X+"pane").get("topLeftCell"),"C6")
            self.assertEqual(ET.fromstring(z.read(TABLE)).find(X+"autoFilter").get("ref"),f"B5:L{last}")
            self.assertEqual(sheet.findtext(f".//{X}c[@r='C{last}']/{X}v"),TITLE)


if __name__ == "__main__":
    unittest.main()
