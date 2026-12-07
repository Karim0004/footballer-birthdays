# footballer-birthdays

Which months are professional footballers born in, and does that follow the date kids' teams are sorted by? This is the data and code behind the Stat Snacks video "Why footballers are born in January". It counts the birth months of footballers from Wikidata in ten countries and puts them next to how many babies were born in each month.

## Running it

Needs Python 3 with pandas:

```
pip install pandas
```

The data is already in the data folder, so this works right away:

```
python birth_months.py
```

download.py gets the footballers from Wikidata again and needs nothing but Python. It skips a country that is already in data, so name the country to download it again. With --check it prints how many players each file has next to Wikidata's count today.

```
python download.py
python download.py japan
python download.py --check
```

The query service is slow for France, 15 to 25 seconds a query.

## What it prints

```
Eight European countries, men born from 1990: 19,759 players, by month [2528, 2155, 2198, 1937, 1854, 1550, 1565, 1433, 1306, 1161, 1124, 948]
   most in month 1, fewest in month 12; per day the busiest month has 2.67 times the quietest
   germany: 3,077 men, January 425, December 120, 3.54 times; 7,658 women, 1.64 times
   spain: 3,401 men, January 420, December 156, 2.69 times; 1,314 women, 1.48 times
   france: 3,710 men, January 441, December 191, 2.31 times; 1,149 women, 1.66 times
   italy: 2,860 men, January 357, December 139, 2.57 times; 903 women, 1.96 times
   netherlands: 2,291 men, January 321, December 113, 2.84 times; 831 women, 1.80 times
   belgium: 1,243 men, January 176, December 66, 2.67 times; 456 women, 1.85 times
   portugal: 1,582 men, January 208, December 86, 2.42 times; 680 women, 1.54 times
   sweden: 1,595 men, January 180, December 77, 2.34 times; 1,104 women, 2.00 times
   all babies in the same countries and years (18,874 of the players have a year in Eurostat): [1644, 1514, 1659, 1617, 1697, 1642, 1746, 1701, 1698, 1675, 1567, 1598]
   babies: January has 1.03 times December; the busiest month has 1.15 times the quietest
   players: January has 2.67 times December, so 3.8 December players for every 10 January ones
   the first three months have 34.8% of the players, the last three 16.4%
The same countries, women born from 1990: 14,095 players, by month [1445, 1238, 1327, 1336, 1252, 1156, 1232, 1176, 1098, 996, 978, 861]
   most in month 1, fewest in month 12; per day the busiest month has 1.68 times the quietest
   women: January has 1.68 times December
Born in England, men born from 1960: 9,876 players, by month [964, 760, 784, 647, 632, 546, 527, 582, 1284, 1170, 1071, 909]
   most in month 9, fewest in month 7; per day the busiest month has 2.52 times the quietest
   all babies in the UK (7,521 of the players have a year in Eurostat): [818, 758, 846, 812, 854, 832, 863, 844, 842, 832, 783, 793]
   August has 0.45 times September; December is 5th of the 12 months, 1.10 times an average month
Japan, men born from 1970: 7,013 players, by month [395, 330, 333, 907, 835, 776, 727, 668, 615, 543, 444, 440]
   most in month 4, fewest in month 2; per day the busiest month has 2.81 times the quietest
   April has 2.72 times March
Germany, men born 1950 to 1978: 3,947 players, by month [317, 277, 295, 270, 232, 272, 286, 435, 439, 386, 388, 350]
   most in month 9, fewest in month 5; per day the busiest month has 1.96 times the quietest
Germany, men born 1990 to 2009: 3,074 players, by month [424, 366, 361, 294, 264, 226, 248, 217, 213, 170, 171, 120]
   most in month 1, fewest in month 12; per day the busiest month has 3.53 times the quietest
```

## How the numbers work

- A footballer here is anybody on Wikidata whose occupation is association football player and who is a citizen of the country. Only birth dates known to the day are used, because a date known only to the year is stored as 1 January and would add fake January birthdays.
- The eight countries are Germany, Spain, France, Italy, the Netherlands, Belgium, Portugal and Sweden, which sort youth teams by calendar year. It starts with players born in 1990 because Germany and Belgium counted from 1 August until 1997, and somebody born in 1990 was seven when that changed.
- "all babies" spreads each player over the twelve months the way babies were spread in the same country and year, so it adds up to the same total as the players. Eurostat's file stops at 2010, so players born after that are left out of that line and it's scaled back up.
- "per day" divides each month's count by the days in the month, so February isn't low just for being short.
- "Born in England" means a UK citizen whose place of birth is in England on Wikidata. Scotland, Wales and Northern Ireland have their own football associations and school dates, so they're left out. 368 of 3,289 places of birth couldn't be placed in one of the four nations.
- For Germany, a player born up to 1978 was 19 or older when the date moved, and one born from 1990 was seven or younger. The players in between had both dates and are left out.
- A player with two birth dates on Wikidata is counted once, with whichever date came back first. That's 1 to 4% of the players, depending on the country.

## What it can't tell you

- Why it happens. The data is only birthdays. The usual explanation in the research, where this is called the relative age effect, is that the oldest kids in an age group are bigger and get picked more.
- "Professional" is loose. Wikidata has whoever somebody wrote an item for, which includes semi-professionals, and it has more players from recent decades and from countries with busy editors.
- There are no births by month for Japan in the data, so its footballers aren't compared with all babies.

## Data

Footballers: the Wikidata query service (https://query.wikidata.org), downloaded 7 December 2026, 123,240 players in ten countries. CC0.

Births by month: Eurostat, table demo_fmonth, 1960 to 2010. Source: Eurostat. The file is one request:

```
curl -o data/eurostat_births_by_month.csv "https://ec.europa.eu/eurostat/api/dissemination/sdmx/2.1/data/demo_fmonth/A.NR..BE+DE+ES+FR+IT+NL+PT+SE+UK?format=SDMX-CSV&startPeriod=1960&endPeriod=2010"
```
