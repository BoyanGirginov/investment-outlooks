"""Read official public research pages and propose dated 2027 outlooks. No writes."""
import html
import json
import re
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlsplit
from urllib.request import build_opener, HTTPRedirectHandler, Request
from urllib.robotparser import RobotFileParser
from urllib.error import HTTPError
from xml.etree import ElementTree as ET

AGENT = "OutlooksLibrary/1.0 (+https://github.com/BoyanGirginov/investment-outlooks)"
WINDOW = 14
MAX_BYTES = 10_000_000
QUALIFIER = re.compile(r"\b(?:outlooks?|forecasts?|predictions?|projections?|year ahead|year in review and preview|big ideas|investment strateg(?:y|ies)|market perspectives|investment views|market views|investment themes|market themes|market expectations|midyear|mid year)\b")
EXCLUDE = re.compile(r"\b(?:earnings call|webinar|webcast|event|register|registration|fund prospectus|redemption|coupon|conference|sponsor|press release|careers?|legal|awards?|job|subscribe|save the date|replay|on demand|transcript|prospectus|weekly|daily)\b")
TOPICS = {
    "Equities": r"equities|equity|stocks?|shares|s p 500",
    "Credit": r"credit|loans?|high yield|clo|corporate bonds?",
    "Rates": r"bonds?|fixed income|rates|yields|treasuries|monetary policy",
    "Macro": r"economy|economic|macroeconomic|inflation|gdp|growth",
    "FX": r"currency|currencies|foreign exchange|fx|dollar",
    "Private markets": r"private (?:equity|markets?|capital|credit)|alternatives|buyouts",
    "AI": r"ai|artificial intelligence|agentic",
    "Technology": r"technology|software|tech|semiconductors?|chips",
    "Venture": r"venture|startups?|start ups",
    "Real assets": r"property|infrastructure|real estate|real assets|offices?|industrial leasing",
    "Geopolitics": r"regulatory|legislative|geopolitic(?:al|s)|global policy",
    "Energy": r"oil|gas|electricity|energy|power",
    "Commodities": r"commodities|commodity|gold|copper|metals",
    "Emerging markets": r"emerging markets",
    "Digital assets": r"digital assets|crypto|bitcoin|stablecoins",
    "Asia": r"asian?|india|china|japan",
    "Europe": r"european?|europe|euro (?:area|zone)|uk|britain",
    "Hedge funds": r"hedge funds?",
    "US": r"united states|us|u s|america",
}
DATES = {"article:published_time", "og:published_time", "publishdate", "datepublished",
         "publicationdate", "content_publishedat", "pwcreleasedate", "parsely-pub-date",
         "article:published", "date_published", "publish-date", "publication_date", "pubdate"}


def sources():
    groups = []
    for line in Path(__file__).with_name("sources.txt").read_text("utf8").splitlines():
        if line.startswith("["):
            catalogue = line[1:-1]
        elif line and not line.startswith("#"):
            publisher, host, paths = line.split(" | ")
            if not re.fullmatch(r"[a-z0-9.-]+\.[a-z]{2,}", host):
                raise ValueError(f"Check source host for {publisher}")
            groups.append((publisher, catalogue, host, paths.split()))
    return groups


def clean(text):
    return " ".join(html.unescape(text).split())


def words(text):
    return re.sub("[^a-z0-9]+", " ", text.lower()).strip()


def key(url):
    u = urlsplit(url)
    # Treat a mirrored article under another English locale as one publication.
    path = re.sub(r"^/en-(?:gb|uk|ca|us|au|int|axj|sg)/", "/", u.path.lower())
    return u.netloc.lower().removeprefix("www.") + path.rstrip("/")


def allowed(url, host):
    """No off-site redirects, credentials, explicit ports or non-web schemes."""
    try:
        u = urlsplit(url)
        return (u.scheme == "https" and u.netloc == host and len(url) <= 500
                and not re.search(r'[\s\\<>"\x00-\x1f]', url))
    except ValueError:
        return False


class SameHost(HTTPRedirectHandler):
    def __init__(self, host):
        self.host = host

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not allowed(newurl, self.host):
            raise ValueError("outside approved publisher")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


class Reader:
    def __init__(self, host):
        self.host = host
        self.opener = build_opener(SameHost(host))
        self.robots = RobotFileParser()
        self.delay = 0.6
        self.last = 0
        try:
            _, policy = self.read("https://" + host + "/robots.txt", robots=True)
        except HTTPError as error:
            if error.code not in (404, 410):
                raise
            policy = ""
        self.robots.parse(policy.splitlines())
        self.delay = max(self.delay, self.robots.crawl_delay(AGENT) or 0)
        if self.delay > 30:
            raise ValueError("long crawl delay")

    def read(self, url, robots=False):
        if not allowed(url, self.host) or (not robots and not self.robots.can_fetch(AGENT, url)):
            raise ValueError("access restricted")
        time.sleep(max(0, self.last + self.delay - time.monotonic()))
        self.last = time.monotonic()
        with self.opener.open(Request(url, headers={"User-Agent": AGENT}), timeout=10) as r:
            if not allowed(r.url, self.host) or r.status != 200:
                raise ValueError("unexpected response")
            data = r.read(MAX_BYTES + 1)
            if len(data) > MAX_BYTES or b"\0" in data or data.startswith(b"%PDF"):
                raise ValueError("not a supported text page")
            return r.url, data.decode("utf-8-sig", "replace")


class Page(HTMLParser):
    def __init__(self, text):
        super().__init__()
        self.meta, self.links, self.tags, self.structured = {}, [], {}, []
        self.canonical = self.lang = ""
        self.active = None
        self.feed(text)
        self.close()

    def handle_starttag(self, tag, attrs):
        a = {k: v or "" for k, v in attrs}
        if tag == "a" and a.get("href"):
            self.links.append([a["href"], ""])
            self.active = "a"
        if tag == "html":
            self.lang = a.get("lang", "").lower()
        if tag == "meta":
            field = (a.get("property") or a.get("name") or a.get("itemprop") or "").lower()
            if field and a.get("content"):
                self.meta.setdefault(field, clean(a["content"]))
        if tag == "link" and a.get("rel", "").lower() == "canonical":
            self.canonical = a.get("href", "")
        if tag in ("title", "h1") and not self.tags.get(tag):
            self.active = tag
        if tag == "script" and a.get("type") == "application/ld+json":
            self.active = tag

    def handle_data(self, data):
        if self.active == "a":
            self.links[-1][1] += " " + data
        elif self.active == "script":
            try:
                payload = json.loads(data)
            except (ValueError, RecursionError):
                return
            for obj in payload if isinstance(payload, list) else [payload]:
                if not isinstance(obj, dict):
                    continue
                for item in [obj] + (obj["@graph"] if isinstance(obj.get("@graph"), list) else []):
                    if isinstance(item, dict) and isinstance(item.get("datePublished"), str):
                        self.structured.append(item["datePublished"])
        elif self.active:
            self.tags[self.active] = self.tags.get(self.active, "") + data

    def handle_endtag(self, tag):
        if tag == self.active:
            self.active = None

    def published(self):
        # Never substitute sitemap lastmod, a date mentioned in the body, or today's date.
        values = [v for k, v in self.meta.items() if k in DATES] + self.structured
        days = {date.fromisoformat(v[:10]) for v in values if re.match(r"^\d{4}-\d\d-\d\d(?:\b|T)", v)}
        return next(iter(days)) if len(days) == 1 else None


def relevant(text):
    t = words(text)
    return bool(re.search(r"\b2027\b", t) and QUALIFIER.search(t) and not EXCLUDE.search(t))


def candidates(base, text, host):
    if re.search(r"<(?:\w+:)?urlset\b", text[:1000]):
        if "<!DOCTYPE" in text.upper():
            raise ValueError("unexpected document type")
        links = [(elem.text, "") for elem in ET.fromstring(text).findall("{*}url/{*}loc") if elem.text]
        if not links:
            return  # A valid sitemap may have no recent publications.
    else:
        links = Page(text).links
    if not links:
        raise ValueError("no index links")
    for href, label in links:
        try:
            u = urlsplit(urljoin(base, href.strip()))
        except ValueError:
            continue
        url = u._replace(query="", fragment="").geturl()
        if (allowed(url, host) and len(url) <= 250 and not u.query and
                not re.search(r"\.(?:pdf|zip|xml|jpg|png|mp[34])$|^/(?:fr|it|de|es|ja|zh|pt|nl)(?:/|-)", u.path, re.I)
                and not EXCLUDE.search(words(u.path)) and (relevant(u.path) or relevant(label))):
            yield url


def identify(publisher, catalogue, host, url, text, today):
    page = Page(text)
    canonical = urljoin(url, page.canonical or url)
    if (not allowed(canonical, host) or key(canonical) != key(url) or urlsplit(canonical).query
            or len(canonical) > 250 or urlsplit(canonical).fragment):
        return
    if page.lang and not page.lang.startswith("en"):
        return
    titles = [page.tags.get("h1"), page.meta.get("og:title"), page.tags.get("title")]
    title = next((clean(t.split("|")[0]) for t in titles if t and relevant(t.split("|")[0])), "")
    if (not 10 <= len(title) <= 155 or not title[0].isalnum()
            or re.search(r'[<>\ufffd\x00-\x1f\u202a-\u202e\u2066-\u2069]', title)):
        return
    published = page.published()
    if not published or not today - timedelta(days=WINDOW-1) <= published <= today:
        return
    desc = page.meta.get("description") or page.meta.get("og:description") or ""
    if len(desc) < 35 or re.search(r"(?i)register now|please log in|access denied|sign up to|subscribe to|webinar|for professional investors only", desc):
        return
    if re.search(r"\b20(?:[3-9]\d|2[89])\b", title):
        return
    lower = words(title)
    if catalogue == "AI & industry" and not re.search(r"\b(ai|artificial intelligence)\b", words(title+" "+desc)):
        return
    if catalogue == "Public forecasts" and not re.search(r"economic|growth|gdp|inflation|monetary", words(title+" "+desc)):
        return
    topics = []
    for line in (lower, words(desc)):
        for name, pattern in TOPICS.items():
            if name not in topics and re.search(r"\b(?:"+pattern+r")\b", line):
                topics.append(name)
    if not topics and not re.search(r"\b(investment|market|markets|portfolio|financial|asset allocation)\b", lower):
        return
    topics = topics[:4] or ["Multi-asset"]
    # Generate a factual catalogue note, never copy a synopsis or invent a return forecast.
    labels = {"AI":"AI", "US":"the US", "FX":"currencies", "Macro":"the economy",
              "Multi-asset":"asset allocation", "Rates":"interest rates and bonds",
              "Asia":"Asia", "Europe":"Europe"}
    names = [labels.get(t, t.lower()) for t in topics]
    focus = ", ".join(names[:-1])+" and "+names[-1] if len(names)>1 else names[0]
    kind = ("Projection" if catalogue == "Public forecasts" else
            "Thematic" if catalogue in ("Venture & technology","AI & industry") or "outlook" not in lower else "Outlook")
    summary = f"This {published.strftime('%B %Y')} publication examines the outlook for {focus} in 2027."
    if "institutional" in urlsplit(url).path or "professional investors" in text.lower():
        summary += " The publisher may restrict access to professional investors."
    return dict(publisher=publisher, title=title, catalogue=catalogue, type=kind, topics=topics,
                summary=summary, format="Web", url=canonical, label="Web",
                shortlist=False, added=today.isoformat(), published=published.isoformat())


def known(entries):
    return {key(item["url"]) for e in entries for item in (e, e.get("additional")) if item}


def title_key(entry):
    return (words(entry["publisher"]), tuple(sorted(words(entry["title"]).split())))


def dedupe(entries, proposed):
    urls = known(entries)
    titles = {title_key(e) for e in entries}
    result = []
    for e in sorted(proposed, key=lambda x:(x["published"], x["publisher"], x["url"]), reverse=True):
        if key(e["url"]) in urls or title_key(e) in titles:
            continue
        urls.add(key(e["url"]))
        titles.add(title_key(e))
        result.append(e)
    return result


def error_name(err):
    if isinstance(err, HTTPError):
        return f"HTTP {err.code}"
    return str(err) if type(err) is ValueError and str(err) in ("access restricted","no index links","long crawl delay") else type(err).__name__


def scan(source, seen, today):
    publisher, group, host, paths = source
    errors, found, links = set(), [], {}
    reached = False
    try:
        reader = Reader(host)
    except Exception as exc:
        return False, [error_name(exc)], [], 0
    for path in paths:
        try:
            url, raw = reader.read("https://"+host+path)
            for article in candidates(url, raw, host):
                if key(article) not in seen:
                    links.setdefault(key(article), article)
            reached = True
        except Exception as exc:
            errors.add(error_name(exc))
            if isinstance(exc, HTTPError) and exc.code == 429:
                return reached, sorted(errors), [], 0
    # Cap requests per host and rotate larger sets to avoid starving later links.
    links = list(links.values())
    limit = 8 if reader.delay <= 5 else 2
    if len(links)>limit:
        start = (today.toordinal()*limit) % len(links)
        links = (links[start:]+links[:start])[:limit]
    checked = 0
    for link in links:
        try:
            final, raw = reader.read(link)
            if key(final) != key(link) or key(final) in seen:
                continue
            entry = identify(publisher, group, host, final, raw, today)
            checked += 1
            if entry:
                found.append(entry)
        except Exception as exc:
            errors.add(error_name(exc))
            if isinstance(exc, HTTPError) and exc.code == 429:
                break
    return reached, sorted(errors), found, checked


def discover(entries, today):
    sites = sources()
    seen = known(entries)
    with ThreadPoolExecutor(max_workers=10) as pool:
        results = list(pool.map(lambda s: scan(s, seen, today), sites))
    accepted, details = [], []
    for (publisher, _, host, _), (ok, errors, items, count) in zip(sites, results):
        accepted.extend(items)
        status = "read" if ok else "unavailable"
        details.append(f"{publisher} ({host}) — {status}, {count} candidate pages read" +
                       (", "+", ".join(errors) if errors else ""))
    return dedupe(entries, accepted), sum(r[0] for r in results), details
