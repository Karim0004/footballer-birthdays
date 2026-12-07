"""Download the birth dates of footballers from Wikidata, one file per country.

Asks the Wikidata query service for everybody whose occupation is "association football
player" and who is a citizen of the country, and keeps only birth dates that are known
to the day. A date known only to the year is stored on Wikidata as January 1, so
leaving those in would add fake January birthdays.

Writes data/<country>.csv with one row per player: the Wikidata id, the birth date, the
sex and the place of birth (both as Wikidata ids, empty if missing). For the United
Kingdom it also writes data/uk_places.csv, which says whether each place of birth is in
England, Scotland, Wales or Northern Ireland.

The query service stops a query after 60 seconds and can hand back only the rows it had
by then, so every answer is checked against a count of the same birth dates and asked
for again if rows are missing.

About 5 MB in all. A country that is already in data is skipped.

    python download.py
    python download.py japan     # one country again
    python download.py --check   # compare the files in data with Wikidata's counts today
"""

import csv
import http.client
import io
import pathlib
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

OUT = pathlib.Path(__file__).resolve().parent / "data"
API = "https://query.wikidata.org/sparql"
AGENT = "birth-month-research/0.1 (python script)"

# Dutch players are citizens of the Kingdom of the Netherlands (Q29999) on Wikidata, not of the country inside it
COUNTRIES = {
    "uk": "Q145", "germany": "Q183", "spain": "Q29", "france": "Q142", "italy": "Q38",
    "netherlands": "Q29999", "belgium": "Q31", "portugal": "Q45", "sweden": "Q34",
    "japan": "Q17",
}
HOME_NATIONS = {"Q21": "england", "Q22": "scotland", "Q25": "wales", "Q26": "northern ireland"}

# Without the hint the service starts from everybody who is a citizen of the country, which for
# France is too many people to get through in 60 seconds. With it the patterns run in the order
# written here, footballers first.
PLAYERS = """
SELECT ?p ?d ?sex ?place WHERE {{
  hint:Query hint:optimizer "None" .
  ?p wdt:P106 wd:Q937857 .
  ?p wdt:P27 wd:{country} .
  ?p p:P569/psv:P569 ?v .
  ?v wikibase:timePrecision "11"^^xsd:integer ; wikibase:timeValue ?d .
  OPTIONAL {{ ?p wdt:P21 ?sex }}
  OPTIONAL {{ ?p wdt:P19 ?place }}
}}
"""
# how many birth dates the rows above should hold
COUNT = """
SELECT (COUNT(*) AS ?n) WHERE {{
  hint:Query hint:optimizer "None" .
  ?p wdt:P106 wd:Q937857 .
  ?p wdt:P27 wd:{country} .
  ?p p:P569/psv:P569 ?v .
  ?v wikibase:timePrecision "11"^^xsd:integer .
}}
"""
PLACES = """
SELECT ?place ?nation WHERE {{
  VALUES ?place {{ {places} }}
  VALUES ?nation {{ wd:Q21 wd:Q22 wd:Q25 wd:Q26 }}
  ?place wdt:P131* ?nation .
}}
"""


def ask(query: str) -> list[dict]:
    """Run one query and return its rows.

    The service allows each client about a minute of query time per minute and answers
    429 when that is used up, so this waits and asks again. It does the same when the
    connection drops or the query runs over the 60 seconds.
    """
    url = API + "?" + urllib.parse.urlencode({"query": query})
    for attempt in range(6):
        try:
            req = urllib.request.Request(url, headers={"Accept": "text/csv", "User-Agent": AGENT})
            with urllib.request.urlopen(req, timeout=90) as r:
                text = r.read().decode("utf-8")
            rows = list(csv.DictReader(io.StringIO(text)))
            # a query that times out part-way still answers 200: the rows stop and an error message follows
            if any(None in r.values() or None in r for r in rows):
                raise TimeoutError("the answer was cut off")
            return rows
        except (urllib.error.URLError, http.client.HTTPException, ConnectionError, TimeoutError) as e:
            wait = 20 * (attempt + 1)
            if isinstance(e, urllib.error.HTTPError) and e.code == 429:
                wait = int(e.headers.get("Retry-After") or 30) + 2
            print(f"    {e!r}; trying again in {wait} s")
            time.sleep(wait)
    raise SystemExit("the query service did not answer")


def qid(uri: str) -> str:
    return uri.rsplit("/", 1)[-1] if uri else ""


def count(country: str) -> int:
    return int(ask(COUNT.format(country=country))[0]["n"])


def players(name: str, country: str) -> list[dict]:
    for attempt in range(4):
        got = ask(PLAYERS.format(country=country))
        dates, n = len({(r["p"], r["d"]) for r in got}), count(country)
        # the count can be a few higher than the rows: a player with the same date entered twice is one row
        if dates >= 0.99 * n:
            break
        print(f"  {name}: {dates:,} of {n:,} birth dates came back, asking again")
        time.sleep(10)
    else:
        raise SystemExit(f"could not get all of {name}")
    rows = {}
    for r in got:
        # a player with two dates or two places on Wikidata comes back twice; keep the first
        rows.setdefault(qid(r["p"]), {"id": qid(r["p"]), "born": r["d"][:10], "sex": qid(r["sex"]), "place": qid(r["place"])})
    return list(rows.values())


def uk_places(rows: list[dict]) -> None:
    """Which home nation each place of birth of a UK player is in."""
    places = sorted({r["place"] for r in rows if r["place"]})
    found = {}
    for i in range(0, len(places), 150):
        batch = " ".join("wd:" + p for p in places[i:i + 150])
        for r in ask(PLACES.format(places=batch)):
            found[qid(r["place"])] = HOME_NATIONS[qid(r["nation"])]
        print(f"  places {min(i + 150, len(places)):,} of {len(places):,}")
        time.sleep(1)
    with open(OUT / "uk_places.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["place", "nation"])
        w.writerows(sorted(found.items()))
    print(f"  {len(found):,} of {len(places):,} places are in one of the four nations")


def check() -> None:
    """Print how many players each file has next to the number of birth dates on Wikidata today."""
    for name, country in COUNTRIES.items():
        target = OUT / f"{name}.csv"
        if not target.exists():
            print(f"{name}: not downloaded")
            continue
        with open(target, encoding="utf-8") as f:
            on_disk = sum(1 for _ in f) - 1
        print(f"{name}: {on_disk:,} players on disk, {count(country):,} birth dates on Wikidata")
        time.sleep(1)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    if sys.argv[1:] == ["--check"]:
        return check()
    wanted = sys.argv[1:] or list(COUNTRIES)
    for name in wanted:
        target = OUT / f"{name}.csv"
        if target.exists() and not sys.argv[1:]:
            print(f"{name}: already downloaded")
            continue
        rows = players(name, COUNTRIES[name])
        with open(target, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=["id", "born", "sex", "place"])
            w.writeheader()
            w.writerows(rows)
        print(f"{name}: {len(rows):,} players, {target.stat().st_size / 1e6:.1f} MB")
        if name == "uk":
            uk_places(rows)
        time.sleep(2)


if __name__ == "__main__":
    main()
