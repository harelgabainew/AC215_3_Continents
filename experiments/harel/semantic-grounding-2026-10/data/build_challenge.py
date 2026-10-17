"""Materialize an independently agent-authored, evaluation-only challenge set.

Do not import this file from training or use its examples to tune models.
Series labels are metadata interpretations, not verified factual verdicts.
"""

from collections import Counter
from hashlib import sha256
import json
from pathlib import Path


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
CATALOG_PATH = ROOT / "configs/fred_catalog.json"
catalog = {row["id"]: row for row in json.loads(CATALOG_PATH.read_text(encoding="utf-8"))["series"]}
rows = []


def answer(family, sid, a, b, operator, text, tags=(), geography="United States", aggregation="point", reference_date="2026-10-17", transformation="absolute_change"):
    metadata = catalog[sid]
    rows.append({
        "id": f"challenge-{len(rows) + 1:03d}", "text": text, "split": "challenge",
        "family": family, "tags": list(tags),
        "source": {"kind": "agent_authored_independent_challenge", "metadata_source": "configs/fred_catalog.json", "urls": [f"https://fred.stlouisfed.org/series/{sid}"]},
        "reference_date": reference_date, "time_zone": "UTC", "relevant_series_ids": [sid], "status": "answerable",
        "spec": {"series_id": sid, "period_a": a, "period_b": b, "operator": operator, "transformation": transformation, "aggregation": aggregation, "geography": geography, "frequency": metadata["frequency"], "seasonal_adjustment": metadata["seasonal_adjustment"], "unit": metadata["units"]},
        "reason": "The named measure, adjustment, geography and comparison periods identify one catalog series. Factual support must be computed from fetched observations; no verdict is authored here.",
    })


def abstain(family, status, text, ids, reason, tags=(), urls=(), reference_date="2026-10-17"):
    assert all(sid in catalog for sid in ids), ids
    rows.append({
        "id": f"challenge-{len(rows) + 1:03d}", "text": text, "split": "challenge",
        "family": family, "tags": list(tags),
        "source": {"kind": "agent_authored_independent_challenge", "metadata_source": "configs/fred_catalog.json", "urls": list(urls) or [f"https://fred.stlouisfed.org/series/{sid}" for sid in ids]},
        "reference_date": reference_date, "time_zone": "UTC", "relevant_series_ids": list(ids), "status": status, "spec": None, "reason": reason,
    })


# These sentences were authored independently of the training/development templates.
# Monthly labels are the first of the month; quarterly labels are quarter starts.
answer("labor-rate", "UNRATE", "2024-01-01", "2024-02-01", "higher", "After seasonal adjustment, the share of the U.S. civilian labor force without a job was higher in February 2024 than in January 2024.", ["rate_vs_count", "paraphrase"])
answer("labor-rate", "UNRATENSA", "2024-01-01", "2024-02-01", "lower", "The unadjusted U.S. unemployment rate declined between January and February 2024.", ["seasonal_adjustment"])
answer("labor-level", "UNEMPLOY", "2024-01-01", "2024-02-01", "higher", "There were more unemployed people in the United States in February 2024 than in January, using seasonally adjusted headcounts.", ["rate_vs_count", "implicit_year"])
answer("labor-broad", "U6RATE", "2024-01-01", "2024-02-01", "lower", "The seasonally adjusted U.S. U-6 labor underutilization rate fell from January 2024 to February 2024.", ["population_definition"])
answer("labor-age", "LNS14000024", "2024-01-01", "2024-02-01", "higher", "For Americans aged 20 and over, the seasonally adjusted unemployment rate was higher in February 2024 than January 2024.", ["age_qualifier"])
answer("labor-payroll", "PAYEMS", "2024-01-01", "2024-02-01", "higher", "U.S. nonfarm establishments carried more employees on their payrolls in February 2024 than January 2024, after seasonal adjustment.", ["payroll_vs_household"])
answer("labor-payroll", "PAYNSA", "2024-01-01", "2024-02-01", "lower", "Without seasonal adjustment, total U.S. nonfarm payroll employment was lower in February 2024 than in January 2024.", ["seasonal_adjustment"])
answer("labor-household", "CE16OV", "2024-01-01", "2024-02-01", "higher", "The household survey's seasonally adjusted count of employed Americans rose between January 2024 and February 2024.", ["payroll_vs_household"])
answer("labor-participation", "CIVPART", "2024-01-01", "2024-02-01", "unchanged", "The seasonally adjusted U.S. labor-force participation rate was the same in January 2024 and February 2024.", ["labor_denominator", "equality"])
answer("labor-population", "EMRATIO", "2024-01-01", "2024-02-01", "lower", "A smaller percentage of the U.S. civilian noninstitutional population was employed in February 2024 than January 2024 on a seasonally adjusted basis.", ["labor_denominator"])
answer("labor-vacancies", "JTSJOL", "2024-01-01", "2024-02-01", "higher", "The seasonally adjusted number of U.S. nonfarm job openings was larger in February 2024 than in January 2024.", ["rate_vs_count"])
answer("labor-vacancies", "JTSJOR", "2024-01-01", "2024-02-01", "lower", "The U.S. nonfarm job-openings rate, seasonally adjusted, moved down from January to February 2024.", ["rate_vs_count", "implicit_year"])
answer("labor-quits", "JTSQUL", "2024-01-01", "2024-02-01", "higher", "More U.S. nonfarm workers quit in February 2024 than in January 2024, in the seasonally adjusted JOLTS count.", ["rate_vs_count"])
answer("labor-quits", "JTSQUR", "2024-01-01", "2024-02-01", "unchanged", "The seasonally adjusted quits rate for U.S. nonfarm jobs held steady from January 2024 to February 2024.", ["rate_vs_count", "equality"])
answer("earnings-hourly", "CES0500000003", "2024-01-01", "2024-02-01", "higher", "Average hourly pay in dollars for all U.S. private-sector payroll employees increased from January 2024 to February 2024 after seasonal adjustment.", ["hourly_vs_weekly", "nominal_vs_real"])
answer("earnings-production", "AHETPI", "2024-01-01", "2024-02-01", "lower", "Production and nonsupervisory workers on U.S. private payrolls earned less per hour in February 2024 than January 2024, measured in seasonally adjusted current dollars.", ["population_definition", "nominal_vs_real"])
answer("earnings-weekly", "CES0500000011", "2024-01-01", "2024-02-01", "higher", "After seasonal adjustment, average weekly dollar earnings of all U.S. private payroll employees were higher in February 2024 than January 2024.", ["hourly_vs_weekly"])
answer("hours-weekly", "AWHAETP", "2024-01-01", "2024-02-01", "lower", "The average workweek for all U.S. private-sector employees shortened from January 2024 to February 2024 on a seasonally adjusted basis.", ["hours_vs_earnings"])
answer("compensation-real", "COMPRNFB", "2024-01-01", "2024-04-01", "higher", "Inflation-adjusted hourly compensation for all workers in the U.S. nonfarm business sector increased from the first to the second quarter of 2024, using seasonally adjusted data.", ["quarterly", "nominal_vs_real"])
answer("prices-headline", "CPIAUCSL", "2024-01-01", "2024-02-01", "higher", "The seasonally adjusted all-items price index for urban U.S. consumers stood higher in February 2024 than January 2024.", ["level_vs_growth", "cpi_vs_pce"])
answer("prices-headline", "CPIAUCNS", "2024-01-01", "2024-02-01", "lower", "The all-items CPI-U index before seasonal adjustment was lower in February 2024 than in January 2024.", ["seasonal_adjustment", "level_vs_growth"])
answer("prices-core", "CPILFESL", "2024-01-01", "2024-02-01", "higher", "Leaving food and energy out, the seasonally adjusted U.S. urban consumer price index rose from January 2024 to February 2024.", ["core_vs_headline"])
answer("prices-core", "CPILFENS", "2024-01-01", "2024-02-01", "lower", "The U.S. CPI-U level excluding food and energy, without seasonal adjustment, fell between January 2024 and February 2024.", ["core_vs_headline", "seasonal_adjustment"])
answer("prices-pce", "PCEPI", "2024-01-01", "2024-02-01", "higher", "The seasonally adjusted U.S. personal-consumption-expenditures price index climbed from January 2024 to February 2024.", ["cpi_vs_pce", "level_vs_growth"])
answer("prices-pce-core", "PCEPILFE", "2024-01-01", "2024-02-01", "higher", "The seasonally adjusted PCE price index excluding food and energy was higher in February 2024 than January 2024.", ["cpi_vs_pce", "core_vs_headline"])
answer("output-nominal", "GDP", "2024-01-01", "2024-04-01", "higher", "U.S. GDP measured in current dollars at a seasonally adjusted annual rate was greater in 2024 Q2 than 2024 Q1.", ["nominal_vs_real", "quarterly"])
answer("output-real", "GDPC1", "2024-01-01", "2024-04-01", "lower", "The inflation-adjusted level of U.S. GDP at a seasonally adjusted annual rate decreased between the first and second quarters of 2024.", ["nominal_vs_real", "quarterly"])
answer("output-growth", "A191RL1Q225SBEA", "2024-01-01", "2024-04-01", "higher", "The annualized quarter-to-quarter growth rate of seasonally adjusted U.S. real GDP was higher in 2024 Q2 than in 2024 Q1.", ["level_vs_growth", "quarterly"])
answer("output-potential", "GDPPOT", "2024-01-01", "2024-04-01", "higher", "The CBO estimate of real potential U.S. GDP was larger in the second quarter of 2024 than in the first quarter.", ["potential_vs_actual", "quarterly"])
answer("production-total", "INDPRO", "2024-01-01", "2024-02-01", "lower", "U.S. total industrial production, in the seasonally adjusted index, was weaker in February 2024 than January 2024.", ["manufacturing_vs_total"])
answer("production-manufacturing", "IPMAN", "2024-01-01", "2024-02-01", "higher", "The seasonally adjusted U.S. manufacturing production index increased between January and February 2024.", ["manufacturing_vs_total", "implicit_year"])
answer("retail-total", "RSAFS", "2024-01-01", "2024-02-01", "higher", "Seasonally adjusted dollar sales at U.S. retailers and food-service businesses were higher in February 2024 than in January 2024.", ["nominal_vs_real", "scope_qualifier"])
answer("retail-excluding-foodservice", "RSXFS", "2024-01-01", "2024-02-01", "lower", "U.S. retail-trade sales excluding food services, seasonally adjusted in current dollars, declined from January to February 2024.", ["scope_qualifier", "implicit_year"])
answer("retail-real", "RRSFS", "2024-01-01", "2024-02-01", "higher", "After adjusting for consumer prices and seasonality, U.S. retail and food-service sales increased from January 2024 to February 2024.", ["nominal_vs_real"])
answer("spending-monthly", "PCE", "2024-01-01", "2024-02-01", "higher", "Monthly U.S. personal consumption expenditures in current dollars at a seasonally adjusted annual rate were higher in February 2024 than January 2024.", ["monthly_vs_quarterly", "nominal_vs_real"])
answer("spending-quarterly", "PCEC", "2024-01-01", "2024-04-01", "lower", "Quarterly U.S. personal consumption expenditures in current dollars, at a seasonally adjusted annual rate, fell from 2024 Q1 to 2024 Q2.", ["monthly_vs_quarterly", "quarterly"])
answer("spending-real", "PCECC96", "2024-01-01", "2024-04-01", "higher", "U.S. real personal consumption expenditures at a seasonally adjusted annual rate grew between 2024 Q1 and 2024 Q2.", ["nominal_vs_real", "quarterly"])
answer("income-nominal", "DSPI", "2024-01-01", "2024-02-01", "higher", "The seasonally adjusted annual-rate level of U.S. disposable personal income in current dollars increased from January 2024 to February 2024.", ["nominal_vs_real"])
answer("income-real", "DSPIC96", "2024-01-01", "2024-02-01", "lower", "U.S. disposable personal income after inflation adjustment, at a seasonally adjusted annual rate, was lower in February 2024 than January 2024.", ["nominal_vs_real"])
answer("income-transfers", "W875RX1", "2024-01-01", "2024-02-01", "higher", "Excluding current transfer receipts, U.S. real personal income at a seasonally adjusted annual rate rose from January 2024 to February 2024.", ["scope_qualifier"])
answer("housing-starts", "HOUST", "2024-01-01", "2024-02-01", "higher", "Construction starts for all privately owned U.S. housing units rose from January 2024 to February 2024, measured at a seasonally adjusted annual rate.", ["starts_vs_permits"])
answer("housing-permits", "PERMIT", "2024-01-01", "2024-02-01", "lower", "The seasonally adjusted annual rate of U.S. private housing units authorized by building permits fell between January 2024 and February 2024.", ["starts_vs_permits"])
answer("housing-price-index", "CSUSHPISA", "2024-01-01", "2024-02-01", "higher", "The seasonally adjusted Case-Shiller national U.S. home-price index was higher in February 2024 than in January 2024.", ["index_vs_median", "seasonal_adjustment"])
answer("housing-price-index", "CSUSHPINSA", "2024-01-01", "2024-02-01", "lower", "Before seasonal adjustment, the Case-Shiller U.S. national home-price index declined from January 2024 to February 2024.", ["index_vs_median", "seasonal_adjustment"])
answer("housing-median", "MSPUS", "2024-01-01", "2024-04-01", "higher", "The median transaction price of new houses sold in the United States, unadjusted, was greater in 2024 Q2 than 2024 Q1.", ["index_vs_median", "quarterly"])
answer("treasury-long", "DGS30", "2024-01-10", "2024-01-11", "higher", "The daily market yield on the 30-year constant-maturity U.S. Treasury was higher on 11 January 2024 than on 10 January 2024.", ["written_daily_date", "maturity"])
answer("treasury-ten", "DGS10", "2024-01-10", "2024-01-11", "lower", "The 10-year U.S. Treasury constant-maturity yield slipped from January 10, 2024 to January 11, 2024.", ["written_daily_date", "maturity"])
answer("treasury-two", "DGS2", "2024-01-10", "2024-01-11", "higher", "On January 11, 2024, the two-year constant-maturity Treasury yield exceeded its January 10, 2024 reading.", ["word_number", "reversed_order"])
answer("treasury-five", "DGS5", "2024-01-10", "2024-01-11", "lower", "Between 2024-01-10 and 2024-01-11, the daily five-year U.S. Treasury constant-maturity market yield moved lower.", ["word_number", "sentence_order"])
answer("treasury-monthly", "GS10", "2024-01-01", "2024-02-01", "higher", "The monthly average ten-year U.S. Treasury constant-maturity yield was higher in February 2024 than January 2024.", ["daily_vs_monthly", "word_number"])
answer("policy-rate-daily", "DFF", "2024-01-10", "2024-01-11", "unchanged", "The effective federal funds rate recorded for January 11, 2024 matched the daily rate for January 10, 2024.", ["daily_vs_monthly", "equality"])
answer("policy-rate-monthly", "FEDFUNDS", "2024-01-01", "2024-02-01", "unchanged", "The monthly average effective U.S. federal funds rate was unchanged between January and February 2024.", ["daily_vs_monthly", "implicit_year", "equality"])
answer("yield-spread", "T10Y2Y", "2024-01-10", "2024-01-11", "higher", "The U.S. ten-year Treasury yield minus the two-year yield was higher on January 11, 2024 than January 10, 2024.", ["spread_vs_level", "negative_values"])
answer("mortgage", "MORTGAGE30US", "2024-01-04", "2024-01-11", "lower", "The U.S. average 30-year fixed mortgage rate for the week ending January 11, 2024 was below the rate for the week ending January 4, 2024.", ["weekly_point", "mortgage_vs_treasury"])
answer("unemployment-insurance", "ICSA", "2024-01-06", "2024-01-13", "higher", "Seasonally adjusted new U.S. unemployment-insurance claims were higher for the week ending January 13, 2024 than for the week ending January 6, 2024.", ["weekly_point", "initial_vs_continued"])
answer("unemployment-insurance", "ICNSA", "2024-01-06", "2024-01-13", "lower", "Without seasonal adjustment, initial U.S. jobless benefit claims fell from the week ending January 6, 2024 to the week ending January 13, 2024.", ["weekly_point", "seasonal_adjustment"])
answer("unemployment-insurance-continuing", "CCSA", "2024-01-06", "2024-01-13", "higher", "The seasonally adjusted number of continued U.S. unemployment-insurance claims rose between the weeks ending January 6 and January 13, 2024.", ["weekly_point", "initial_vs_continued"])
answer("state-unemployment", "CAUR", "2024-01-01", "2024-02-01", "higher", "California's seasonally adjusted unemployment rate was higher in February 2024 than January 2024.", ["geography"], geography="California")
answer("state-unemployment", "NYUR", "2024-01-01", "2024-02-01", "lower", "New York state's seasonally adjusted jobless rate declined from January 2024 to February 2024.", ["geography"], geography="New York")
answer("state-unemployment", "TXUR", "2024-01-01", "2024-02-01", "unchanged", "Texas recorded the same seasonally adjusted unemployment rate in January 2024 and February 2024.", ["geography", "equality"], geography="Texas")
answer("energy-wti", "DCOILWTICO", "2024-01-10", "2024-01-11", "higher", "A barrel of WTI crude at Cushing cost more U.S. dollars on January 11, 2024 than on January 10, 2024.", ["benchmark", "daily"])
answer("energy-brent", "DCOILBRENTEU", "2024-01-10", "2024-01-11", "lower", "The Brent Europe crude-oil spot price in dollars per barrel fell from January 10 to January 11, 2024.", ["benchmark", "daily", "implicit_year"], geography="Europe")
answer("exchange-rate", "DEXUSEU", "2024-01-10", "2024-01-11", "higher", "One euro bought more U.S. dollars on January 11, 2024 than on January 10, 2024.", ["exchange_quote_direction", "daily"], geography="United States / Euro Area")
answer("exchange-index", "DTWEXBGS", "2024-01-10", "2024-01-11", "lower", "The nominal broad trade-weighted U.S. dollar index declined from January 10, 2024 to January 11, 2024.", ["index_vs_exchange_pair", "daily"])
answer("trade", "BOPGSTB", "2024-01-01", "2024-02-01", "lower", "The seasonally adjusted U.S. goods-and-services trade balance in dollars became more negative between January 2024 and February 2024.", ["negative_values", "deficit_direction"])
answer("money", "M2SL", "2024-01-01", "2024-02-01", "higher", "The seasonally adjusted U.S. M2 money stock was larger in February 2024 than January 2024.", ["money_definition"])
answer("money-base", "BOGMBASE", "2024-01-01", "2024-02-01", "lower", "The total U.S. monetary base, without seasonal adjustment, contracted from January 2024 to February 2024.", ["money_definition"])
answer("relative-month", "UNRATE", "2024-01-01", "2024-02-01", "higher", "The U.S. seasonally adjusted unemployment rate rose from January 2024 to last month.", ["relative_date"], reference_date="2024-03-15")
answer("relative-daily", "DGS30", "2024-01-10", "2024-01-11", "lower", "The U.S. 30-year Treasury yield was lower today than yesterday.", ["relative_date", "daily"], reference_date="2024-01-11")
answer("annual-average", "UNRATE", "2022-01-01", "2023-01-01", "higher", "The average of all twelve monthly seasonally adjusted U.S. unemployment rates was higher in 2023 than in 2022.", ["annual_aggregation"], aggregation="annual_mean")
answer("annual-average", "PAYEMS", "2022-01-01", "2023-01-01", "lower", "Averaging the twelve seasonally adjusted monthly readings, U.S. total nonfarm payroll employment was lower in 2023 than 2022.", ["annual_aggregation"], aggregation="annual_mean")
answer("annual-average", "CPIAUCSL", "2022-01-01", "2023-01-01", "higher", "The arithmetic mean of the twelve monthly seasonally adjusted U.S. headline CPI index readings increased from 2022 to 2023.", ["annual_aggregation", "level_vs_growth"], aggregation="annual_mean")

# Missing choices are explicit evaluation labels, not forced single-series answers.
abstain("ambiguous-labor", "ambiguous", "U.S. unemployment increased between January and February 2024.", ["UNRATE", "UNRATENSA", "UNEMPLOY"], "Rate versus unemployed count and seasonal adjustment are unspecified.", ["rate_vs_count", "seasonal_adjustment"])
abstain("ambiguous-prices", "ambiguous", "Inflation was lower in February 2024 than January 2024.", ["CPIAUCSL", "CPIAUCNS", "PCEPI", "PCEPILFE"], "The price measure and month-over-month versus year-over-year transformation are unspecified.", ["cpi_vs_pce", "level_vs_growth"])
abstain("ambiguous-prices", "ambiguous", "U.S. prices fell during 2024.", ["CPIAUCSL", "CPIAUCNS", "PCEPI"], "A price index, adjustment and endpoint or average comparison must be specified.", ["missing_period", "level_vs_growth"])
abstain("ambiguous-output", "ambiguous", "The American economy got bigger from 2023 to 2024.", ["GDP", "GDPC1"], "Nominal versus real output and annual aggregation are unspecified.", ["nominal_vs_real", "annual_aggregation"])
abstain("ambiguous-wages", "ambiguous", "American workers earned more in February 2024 than January 2024.", ["CES0500000003", "CES0500000011", "AHETPI", "COMPRNFB"], "Population, hourly versus weekly earnings and inflation adjustment are unspecified.", ["population_definition", "nominal_vs_real"])
abstain("ambiguous-housing", "ambiguous", "U.S. house prices were higher in February 2024 than January 2024.", ["CSUSHPISA", "CSUSHPINSA", "MSPUS"], "Price index versus median transaction price and seasonal adjustment are unspecified; the median series is quarterly.", ["index_vs_median", "frequency"])
abstain("ambiguous-rates", "ambiguous", "Interest rates declined from January 2024 to February 2024.", ["FEDFUNDS", "GS10", "MORTGAGE30US"], "The instrument, maturity and observation frequency are missing.", ["maturity", "frequency"])
abstain("ambiguous-oil", "ambiguous", "Oil cost less on January 11, 2024 than January 10, 2024.", ["DCOILWTICO", "DCOILBRENTEU"], "WTI and Brent are distinct benchmarks; no benchmark was specified.", ["benchmark"])
abstain("ambiguous-currency", "ambiguous", "The dollar was stronger on January 11, 2024 than January 10, 2024.", ["DEXUSEU", "DTWEXBGS"], "The counter-currency or dollar index must be specified; quotation direction matters.", ["exchange_quote_direction"])
abstain("ambiguous-employment", "ambiguous", "The U.S. had more jobs in February 2024 than January 2024.", ["PAYEMS", "PAYNSA", "CE16OV"], "Payroll jobs versus employed people and seasonal adjustment are unspecified.", ["payroll_vs_household"])
abstain("ambiguous-relative-week", "ambiguous", "The 30-year U.S. Treasury yield rose last week.", ["DGS30"], "The resolved week still lacks an endpoint or average and a comparison baseline.", ["relative_date", "aggregation"])
abstain("ambiguous-relative-current", "ambiguous", "The seasonally adjusted U.S. unemployment rate is higher today than yesterday.", ["UNRATE"], "UNRATE is monthly and cannot establish day-to-day unemployment changes.", ["frequency", "relative_date"])
abstain("ambiguous-endpoint", "ambiguous", "Seasonally adjusted U.S. nonfarm payroll employment increased in 2024.", ["PAYEMS"], "A baseline and annual-average versus endpoint interpretation are missing.", ["missing_period", "aggregation"])
abstain("ambiguous-units", "ambiguous", "The seasonally adjusted U.S. unemployment rate increased by 10 from January 2024 to February 2024.", ["UNRATE"], "The number has no change unit; percentage points and relative percentage change must not be silently conflated.", ["percent_vs_percentage_points"])
abstain("ambiguous-comparison", "ambiguous", "The U.S. seasonally adjusted CPI index was higher in February 2024.", ["CPIAUCSL"], "Higher than which comparison period is not specified.", ["missing_period"])
abstain("ambiguous-latest", "ambiguous", "The latest U.S. seasonally adjusted unemployment rate is lower than the previous release.", ["UNRATE"], "Release chronology and revision vintage are not identified by observation dates alone.", ["vintage", "relative_date"])
abstain("ambiguous-geography", "ambiguous", "Our state's unemployment rate fell from January 2024 to February 2024.", ["CAUR", "NYUR", "TXUR"], "The user's state is not identified.", ["geography"])
abstain("ambiguous-adjustment", "ambiguous", "The U.S. headline consumer price index rose from January 2024 to February 2024.", ["CPIAUCSL", "CPIAUCNS"], "Both adjusted and unadjusted headline CPI are cataloged and the adjustment choice is unstated.", ["seasonal_adjustment"])
abstain("ambiguous-temporal", "ambiguous", "The daily U.S. 10-year Treasury yield was lower in January 2024 than February 2024.", ["DGS10", "GS10"], "Comparing whole months for a daily series needs an aggregation; a monthly average series is a separate explicit interpretation.", ["daily_vs_monthly", "aggregation"])
abstain("ambiguous-market", "ambiguous", "The stock market fell between January 10 and January 11, 2024.", ["SP500", "NASDAQCOM"], "A market index or portfolio must be selected.", ["benchmark"])

# Observational time series cannot establish causal, counterfactual or normative claims.
abstain("causal-unemployment", "unsupported_inference", "Higher U.S. interest rates caused the unemployment rate to rise in 2024.", ["FEDFUNDS", "UNRATE"], "Co-movement of aggregate series does not identify a causal effect.", ["causal", "multi_series"])
abstain("causal-inflation", "unsupported_inference", "The Federal Reserve's rate hikes made U.S. CPI inflation fall in 2023.", ["FEDFUNDS", "CPIAUCSL"], "The claim attributes causation and needs a causal design beyond two time series.", ["causal", "multi_series", "level_vs_growth"])
abstain("causal-housing", "unsupported_inference", "U.S. home construction slowed in 2024 because mortgage rates were too high.", ["HOUST", "MORTGAGE30US"], "A mechanism and causal attribution cannot be verified by comparing observed series alone.", ["causal", "multi_series"])
abstain("counterfactual", "unsupported_inference", "Without the 2020 stimulus, U.S. unemployment would have stayed above 10 percent in 2021.", ["UNRATE"], "The unobserved counterfactual requires an identified model, not a historical lookup.", ["counterfactual"])
abstain("normative", "unsupported_inference", "The U.S. unemployment rate was morally unacceptable in February 2024.", ["UNRATE"], "Moral acceptability is a normative judgment, not a series calculation.", ["normative"])
abstain("forecast", "unsupported_inference", "The U.S. seasonally adjusted unemployment rate will fall next month.", ["UNRATE"], "A future prediction is not a verifiable observation comparison.", ["forecast", "relative_date"])
abstain("individual-inference", "unsupported_inference", "The rise in average U.S. hourly earnings proves that every worker got a raise in 2024.", ["CES0500000003"], "An aggregate mean cannot establish a universal individual-level statement.", ["ecological_inference"])
abstain("causal-real-income", "unsupported_inference", "Rising consumer prices are the sole reason U.S. real disposable income declined in February 2024.", ["CPIAUCSL", "DSPIC96"], "Exclusive causation cannot be inferred from the aggregate observations.", ["causal", "multi_series"])
abstain("normative-policy", "unsupported_inference", "A 5 percent federal funds rate is the best possible policy for American households.", ["FEDFUNDS"], "An optimal-policy judgment requires objectives and a model of outcomes.", ["normative"])
abstain("causal-vacancies", "unsupported_inference", "More job openings caused Americans to quit their jobs more often in 2024.", ["JTSJOL", "JTSQUR"], "JOLTS counts and rates alone do not identify the effect of vacancies on quits.", ["causal", "multi_series"])

# Out of coverage includes missing catalog topics, missing observations and vintages.
abstain("coverage-future", "out_of_coverage", "The seasonally adjusted U.S. unemployment rate was higher in February 2035 than January 2035.", ["UNRATE"], "Both observation periods are in the future relative to the fixed reference date.", ["future_observation"])
abstain("coverage-weekend", "out_of_coverage", "The U.S. 30-year Treasury yield increased from Friday January 12, 2024 to Saturday January 13, 2024.", ["DGS30"], "The Saturday observation is not published; do not substitute Friday or the next business day.", ["missing_observation", "no_nearest_date"])
abstain("coverage-holiday", "out_of_coverage", "The U.S. 10-year Treasury yield was higher on January 1, 2024 than December 29, 2023.", ["DGS10"], "The requested U.S. New Year holiday observation is missing; no nearest-date substitution is valid.", ["missing_observation", "holiday"])
abstain("coverage-history", "out_of_coverage", "The U.S. unemployment rate in January 1900 was higher than in January 1899.", ["UNRATE"], "UNRATE begins in 1948, so the requested periods precede series coverage.", ["historical_coverage"])
abstain("coverage-vintage", "out_of_coverage", "Using only the figures known on March 1, 2024, U.S. nonfarm payrolls rose from January 2024 to February 2024.", ["PAYEMS"], "The specified as-known vintage requires release-aware evidence, and February payrolls had not yet been released on that date.", ["vintage", "release_lag"])
abstain("coverage-geography", "out_of_coverage", "Vermont's seasonally adjusted unemployment rate was higher in February 2024 than January 2024.", [], "The pinned 1,000-series catalog does not contain VTUR; a U.S. or other-state series is not a substitute.", ["geography", "catalog_absent"], urls=["https://fred.stlouisfed.org/series/VTUR"])
abstain("coverage-age", "out_of_coverage", "The seasonally adjusted U.S. unemployment rate for 16-to-19-year-olds increased from January 2024 to February 2024.", [], "The exact teenage unemployment series LNS14000012 is absent from the pinned catalog; the 20-and-over series is incompatible.", ["age_qualifier", "catalog_absent"], urls=["https://fred.stlouisfed.org/series/LNS14000012"])
abstain("coverage-private-data", "out_of_coverage", "My company's employee count increased from January 2024 to February 2024.", [], "No company identity or private employment dataset is available in the FRED catalog.", ["private_data", "geography"])
abstain("coverage-topic", "out_of_coverage", "The average exam score in my Harvard class was higher in February 2024 than January 2024.", [], "Classroom assessment data are outside this economic series catalog.", ["non_economic", "private_data"])
abstain("coverage-series-frequency", "out_of_coverage", "The seasonally adjusted U.S. CPI index measured on January 10, 2024 was below its January 11, 2024 reading.", ["CPIAUCSL"], "The CPI has monthly observations, not the requested daily measurements.", ["frequency", "missing_observation"])

if __name__ == "__main__":
    assert len(rows) == 112, len(rows)
    assert len({row["text"] for row in rows}) == len(rows)
    for row in rows:
        if row["status"] == "answerable":
            assert row["spec"]["period_a"] < row["spec"]["period_b"]
    payload = "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows)
    target = HERE / "challenge.jsonl"
    target.write_text(payload, encoding="utf-8", newline="\n")
    manifest = {
        "dataset": "semantic-grounding-independent-challenge-v1",
        "frozen_on": "2026-10-17",
        "authorship": "Independently agent-authored, not human-reviewed and not naturally occurring claims.",
        "purpose": "Evaluation only; never train, select hyperparameters or tune thresholds on these rows.",
        "status_counts": dict(Counter(row["status"] for row in rows)),
        "total": len(rows),
        "unique_answerable_series": len({row["spec"]["series_id"] for row in rows if row["spec"]}),
        "challenge_sha256": sha256(target.read_bytes()).hexdigest(),
        "catalog_sha256": sha256(CATALOG_PATH.read_bytes()).hexdigest(),
        "ground_truth_limit": "Series and specification labels are independently authored interpretations. Verdicts are deliberately omitted and require live or frozen FRED observations. Nonanswerable classes are experimental policy labels, not production eligibility labels.",
        "official_methodology_urls": ["https://fred.stlouisfed.org/docs/api/fred/series.html", "https://fred.stlouisfed.org/docs/api/fred/series_observations.html", "https://www.bls.gov/cps/definitions.htm"],
    }
    (HERE / "challenge.manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(manifest, indent=2))
