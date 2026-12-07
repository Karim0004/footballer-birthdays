"""Which months professional footballers are born in, and whether that follows the date youth teams are sorted by.

Reads the files in data (one row per player from Wikidata, written by download.py) and
Eurostat's births by month, and prints the counts for each month.

The video's charts are of men. The women are counted and printed too.

Four groups of players:

- eight European countries that sort youth teams by calendar year, players born from 1990
- players born in England from 1960, where youth teams follow the school year (1 September)
- Japan from 1970, where they follow the school year too (it starts in April)
- Germany before and after 1997, when the date moved from 1 August to 1 January

    python birth_months.py
"""

import pathlib

import pandas as pd

DATA = pathlib.Path(__file__).resolve().parent / "data"
MEN, WOMEN = "Q6581097", "Q6581072"
POOL = {"germany": "DE", "spain": "ES", "france": "FR", "italy": "IT", "netherlands": "NL",
        "belgium": "BE", "portugal": "PT", "sweden": "SE"}
POOL_FROM, ENGLAND_FROM, JAPAN_FROM = 1990, 1960, 1970
# a German player born up to 1978 was 19 or older when the date moved, one born from 1990 was 7 or younger
GERMANY_OLD, GERMANY_NEW = (1950, 1978), (1990, 2009)
DAYS = [31, 28.25, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]


def load(name: str) -> pd.DataFrame:
    df = pd.read_csv(DATA / f"{name}.csv")
    born = pd.to_datetime(df.born, errors="coerce")  # a few dates are before 1677, which pandas can't hold
    df["year"], df["month"], df["day"] = born.dt.year, born.dt.month, born.dt.day
    df["country"] = name
    return df.dropna(subset=["year"])


def months(df: pd.DataFrame) -> list[int]:
    return df.month.value_counts().reindex(range(1, 13), fill_value=0).astype(int).tolist()


def babies() -> pd.DataFrame:
    """Eurostat's live births: one row per country and year, one column per month."""
    df = pd.read_csv(DATA / "eurostat_births_by_month.csv")
    df = df[df.month.str.match(r"M\d\d$")]
    df["m"] = df.month.str[1:].astype(int)
    return df.pivot_table(index=["geo", "TIME_PERIOD"], columns="m", values="OBS_VALUE")


def expected(players: pd.DataFrame, births: pd.DataFrame, geo: dict[str, str]) -> tuple[list[float], int]:
    """How many of these players each month would have if they were born like all babies.

    Each player is spread over the months in the proportions of the babies born in the
    same country and year. Players from a year Eurostat doesn't have are left out; the
    second value says how many players were used.
    """
    out, used = pd.Series(0.0, index=range(1, 13)), 0
    for (country, year), n in players.groupby(["country", "year"]).size().items():
        key = (geo[country], int(year))
        if key in births.index and births.loc[key].notna().all():
            out += n * births.loc[key] / births.loc[key].sum()
            used += n
    return [round(v * len(players) / used, 1) for v in out], used


def describe(name: str, counts: list[int]) -> None:
    total = sum(counts)
    rate = [c / d for c, d in zip(counts, DAYS)]
    print(f"{name}: {total:,} players, by month {counts}")
    print(f"   most in month {counts.index(max(counts)) + 1}, fewest in month {counts.index(min(counts)) + 1};"
          f" per day the busiest month has {max(rate) / min(rate):.2f} times the quietest")


def main() -> None:
    births = babies()
    pool = pd.concat([load(c) for c in POOL])
    pool = pool[pool.year >= POOL_FROM]
    men, women = pool[pool.sex == MEN], pool[pool.sex == WOMEN]
    pm, pw = months(men), months(women)
    describe(f"Eight European countries, men born from {POOL_FROM}", pm)
    for c in POOL:
        cm, cw = months(men[men.country == c]), months(women[women.country == c])
        print(f"   {c}: {sum(cm):,} men, January {cm[0]}, December {cm[11]}, {cm[0] / cm[11]:.2f} times;"
              f" {sum(cw):,} women, {cw[0] / cw[11]:.2f} times")
    exp, used = expected(men, births, POOL)
    print(f"   all babies in the same countries and years ({used:,} of the players have a year in Eurostat):"
          f" {[round(v) for v in exp]}")
    print(f"   babies: January has {exp[0] / exp[11]:.2f} times December; the busiest month has {max(exp) / min(exp):.2f} times the quietest")
    print(f"   players: January has {pm[0] / pm[11]:.2f} times December, so {10 * pm[11] / pm[0]:.1f} December players for every 10 January ones")
    print(f"   the first three months have {sum(pm[:3]) / sum(pm):.1%} of the players, the last three {sum(pm[9:]) / sum(pm):.1%}")
    describe(f"The same countries, women born from {POOL_FROM}", pw)
    print(f"   women: January has {pw[0] / pw[11]:.2f} times December")

    uk = load("uk").merge(pd.read_csv(DATA / "uk_places.csv"), on="place", how="left")
    eng = uk[(uk.nation == "england") & (uk.sex == MEN) & (uk.year >= ENGLAND_FROM)].assign(country="uk")
    em = months(eng)
    describe(f"Born in England, men born from {ENGLAND_FROM}", em)
    eng_exp, used = expected(eng, births, {"uk": "UK"})
    print(f"   all babies in the UK ({used:,} of the players have a year in Eurostat): {[round(v) for v in eng_exp]}")
    print(f"   August has {em[7] / em[8]:.2f} times September; December is {sorted(em, reverse=True).index(em[11]) + 1}th of the 12 months,"
          f" {em[11] / (sum(em) / 12):.2f} times an average month")

    japan = load("japan")
    jp = japan[(japan.sex == MEN) & (japan.year >= JAPAN_FROM)]
    jm = months(jp)
    describe(f"Japan, men born from {JAPAN_FROM}", jm)
    print(f"   April has {jm[3] / jm[2]:.2f} times March")

    germany = load("germany")
    germany = germany[germany.sex == MEN]
    old = months(germany[germany.year.between(*GERMANY_OLD)])
    new = months(germany[germany.year.between(*GERMANY_NEW)])
    describe(f"Germany, men born {GERMANY_OLD[0]} to {GERMANY_OLD[1]}", old)
    describe(f"Germany, men born {GERMANY_NEW[0]} to {GERMANY_NEW[1]}", new)


if __name__ == "__main__":
    main()
