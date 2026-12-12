# Additional argument edge cases

See [edge-v1.json](edge-v1.json) for authoritative annotations and [the experiment](https://github.com/harelgabainew/AC215_3_Continents/blob/0dc571633e6d042c8a032e385db939a6a3936d94/experiments/harel/argument-decomposition-v2-2026-11-04/README.md) for provenance and scores. These agent-authored examples are not independently reviewed.

## EDGE-001 — zero / development

> (empty input)

Expected statements: 0; limit: `within_limit`.


## EDGE-002 — zero / development

> Hello!

Expected statements: 0; limit: `within_limit`.


## EDGE-003 — zero / development

> Thanks for your help.

Expected statements: 0; limit: `within_limit`.


## EDGE-004 — zero / development

> UNRATE

Expected statements: 0; limit: `within_limit`.


## EDGE-005 — zero / development

> January 2020 and June 2020

Expected statements: 0; limit: `within_limit`.


## EDGE-006 — zero / development

> Please explain what inflation means.

Expected statements: 0; limit: `within_limit`.


## EDGE-007 — zero / reserved

> Can you check the unemployment rate?

Expected statements: 0; limit: `within_limit`.


## EDGE-008 — zero / reserved

> What happened to GDP in 2021?

Expected statements: 0; limit: `within_limit`.


## EDGE-009 — zero / reserved

> ...

Expected statements: 0; limit: `within_limit`.


## EDGE-010 — zero / reserved

> Show me a chart of PAYEMS.

Expected statements: 0; limit: `within_limit`.


## EDGE-011 — one / development

> UNRATE rose from January 2019 to June 2019.

Expected statements: 1; limit: `within_limit`.

- **C1**: UNRATE rose from January 2019 to June 2019
  Scope `asserted`; negated `False`; date context `self`; subject context `self`.

## EDGE-012 — one / development

> PAYEMS fell between March 2020 and April 2020.

Expected statements: 1; limit: `within_limit`.

- **C1**: PAYEMS fell between March 2020 and April 2020
  Scope `asserted`; negated `False`; date context `self`; subject context `self`.

## EDGE-013 — one / development

> CPIAUCSL increased from January 2018 to December 2018.

Expected statements: 1; limit: `within_limit`.

- **C1**: CPIAUCSL increased from January 2018 to December 2018
  Scope `asserted`; negated `False`; date context `self`; subject context `self`.

## EDGE-014 — one / development

> UNRATE was unchanged between May 2017 and June 2017.

Expected statements: 1; limit: `within_limit`.

- **C1**: UNRATE was unchanged between May 2017 and June 2017
  Scope `asserted`; negated `False`; date context `self`; subject context `self`.

## EDGE-015 — one / development

> UNRATE did not rise from January 2020 to February 2020.

Expected statements: 1; limit: `within_limit`.

- **C1**: UNRATE did not rise from January 2020 to February 2020
  Scope `asserted`; negated `True`; date context `self`; subject context `self`.

## EDGE-016 — one / development

> “FEDFUNDS rose from July 2021 to August 2021.”

Expected statements: 1; limit: `within_limit`.

- **C1**: FEDFUNDS rose from July 2021 to August 2021
  Scope `asserted`; negated `False`; date context `self`; subject context `self`.

## EDGE-017 — one / reserved

> GDPC1 increased between Q1 2018 and Q2 2018.

Expected statements: 1; limit: `within_limit`.

- **C1**: GDPC1 increased between Q1 2018 and Q2 2018
  Scope `asserted`; negated `False`; date context `self`; subject context `self`.

## EDGE-018 — one / reserved

> The UNRATE reading in November 2020 was lower than the reading in October 2020.

Expected statements: 1; limit: `within_limit`.

- **C1**: The UNRATE reading in November 2020 was lower than the reading in October 2020
  Scope `asserted`; negated `False`; date context `self`; subject context `self`.

## EDGE-019 — one / reserved

> DCOILWTICO rose between January 3, 2022 and January 4, 2022.

Expected statements: 1; limit: `within_limit`.

- **C1**: DCOILWTICO rose between January 3, 2022 and January 4, 2022
  Scope `asserted`; negated `False`; date context `self`; subject context `self`.

## EDGE-020 — one / reserved

> Between January 2016 and February 2016, PAYEMS decreased.

Expected statements: 1; limit: `within_limit`.

- **C1**: Between January 2016 and February 2016, PAYEMS decreased
  Scope `asserted`; negated `False`; date context `self`; subject context `self`.

## EDGE-021 — two / development

> UNRATE rose from January 2010 to February 2010. PAYEMS fell from March 2010 to April 2010.

Expected statements: 2; limit: `within_limit`.

- **C1**: UNRATE rose from January 2010 to February 2010
  Scope `asserted`; negated `False`; date context `self`; subject context `self`.
- **C2**: PAYEMS fell from March 2010 to April 2010
  Scope `asserted`; negated `False`; date context `self`; subject context `self`.

## EDGE-022 — two / development

> UNRATE rose from January 2011 to February 2011; therefore PAYEMS fell from March 2011 to April 2011.

Expected statements: 2; limit: `within_limit`.

- **C1**: UNRATE rose from January 2011 to February 2011
  Scope `asserted`; negated `False`; date context `self`; subject context `self`.
- **C2**: PAYEMS fell from March 2011 to April 2011
  Scope `asserted`; negated `False`; date context `self`; subject context `self`.
- **L1**: C1 → C2; `all_of`, `asserted_inference`, `unspecified`, `positive`.

## EDGE-023 — two / development

> PAYEMS fell from March 2012 to April 2012 because UNRATE rose from January 2012 to February 2012.

Expected statements: 2; limit: `within_limit`.

- **C1**: PAYEMS fell from March 2012 to April 2012
  Scope `asserted`; negated `False`; date context `self`; subject context `self`.
- **C2**: UNRATE rose from January 2012 to February 2012
  Scope `asserted`; negated `False`; date context `self`; subject context `self`.
- **L1**: C2 → C1; `all_of`, `asserted_inference`, `causal`, `positive`.

## EDGE-024 — two / development

> If UNRATE rose from January 2013 to February 2013, then PAYEMS fell from March 2013 to April 2013.

Expected statements: 2; limit: `within_limit`.

- **C1**: UNRATE rose from January 2013 to February 2013
  Scope `hypothetical`; negated `False`; date context `self`; subject context `self`.
- **C2**: PAYEMS fell from March 2013 to April 2013
  Scope `hypothetical`; negated `False`; date context `self`; subject context `self`.
- **L1**: C1 → C2; `all_of`, `conditional`, `unspecified`, `positive`.

## EDGE-025 — two / development

> Either UNRATE rose from January 2014 to February 2014 or PAYEMS fell from March 2014 to April 2014.

Expected statements: 2; limit: `within_limit`.

- **C1**: UNRATE rose from January 2014 to February 2014
  Scope `alternative`; negated `False`; date context `self`; subject context `self`.
- **C2**: PAYEMS fell from March 2014 to April 2014
  Scope `alternative`; negated `False`; date context `self`; subject context `self`.

## EDGE-026 — two / development

> UNRATE rose from January 2015 to February 2015 and PAYEMS fell during the same period.

Expected statements: 2; limit: `within_limit`.

- **C1**: UNRATE rose from January 2015 to February 2015
  Scope `asserted`; negated `False`; date context `self`; subject context `self`.
- **C2**: PAYEMS fell during the same period
  Scope `asserted`; negated `False`; date context `C1`; subject context `self`.

## EDGE-027 — two / reserved

> UNRATE rose from January 2016 to February 2016, but UNRATE did not fall from March 2016 to April 2016.

Expected statements: 2; limit: `within_limit`.

- **C1**: UNRATE rose from January 2016 to February 2016
  Scope `asserted`; negated `False`; date context `self`; subject context `self`.
- **C2**: UNRATE did not fall from March 2016 to April 2016
  Scope `asserted`; negated `True`; date context `self`; subject context `self`.
- **L1**: C1 → C2; `all_of`, `contrast`, `unspecified`, `positive`.

## EDGE-028 — two / reserved

> PAYEMS fell from March 2017 to April 2017, not because UNRATE rose from January 2017 to February 2017.

Expected statements: 2; limit: `within_limit`.

- **C1**: PAYEMS fell from March 2017 to April 2017
  Scope `asserted`; negated `False`; date context `self`; subject context `self`.
- **C2**: UNRATE rose from January 2017 to February 2017
  Scope `asserted`; negated `False`; date context `self`; subject context `self`.
- **L1**: C2 → C1; `all_of`, `asserted_inference`, `causal`, `negative`.

## EDGE-029 — two / reserved

> UNRATE rose from January 2018 to February 2018. It fell from March 2018 to April 2018.

Expected statements: 2; limit: `within_limit`.

- **C1**: UNRATE rose from January 2018 to February 2018
  Scope `asserted`; negated `False`; date context `self`; subject context `self`.
- **C2**: It fell from March 2018 to April 2018
  Scope `asserted`; negated `False`; date context `self`; subject context `C1`.

## EDGE-030 — two / reserved

> UNRATE rose from January 2019 to February 2019; hence PAYEMS fell from March 2019 to April 2019.

Expected statements: 2; limit: `within_limit`.

- **C1**: UNRATE rose from January 2019 to February 2019
  Scope `asserted`; negated `False`; date context `self`; subject context `self`.
- **C2**: PAYEMS fell from March 2019 to April 2019
  Scope `asserted`; negated `False`; date context `self`; subject context `self`.
- **L1**: C1 → C2; `all_of`, `asserted_inference`, `unspecified`, `positive`.

## EDGE-031 — three / development

> CPIAUCSL rose from January 2000 to February 2000. UNRATE fell from March 2000 to April 2000. PAYEMS rose from May 2000 to June 2000.

Expected statements: 3; limit: `within_limit`.

- **C1**: CPIAUCSL rose from January 2000 to February 2000
  Scope `asserted`; negated `False`; date context `self`; subject context `self`.
- **C2**: UNRATE fell from March 2000 to April 2000
  Scope `asserted`; negated `False`; date context `self`; subject context `self`.
- **C3**: PAYEMS rose from May 2000 to June 2000
  Scope `asserted`; negated `False`; date context `self`; subject context `self`.

## EDGE-032 — three / development

> CPIAUCSL rose from January 2001 to February 2001; therefore UNRATE fell from March 2001 to April 2001; therefore PAYEMS rose from May 2001 to June 2001.

Expected statements: 3; limit: `within_limit`.

- **C1**: CPIAUCSL rose from January 2001 to February 2001
  Scope `asserted`; negated `False`; date context `self`; subject context `self`.
- **C2**: UNRATE fell from March 2001 to April 2001
  Scope `asserted`; negated `False`; date context `self`; subject context `self`.
- **C3**: PAYEMS rose from May 2001 to June 2001
  Scope `asserted`; negated `False`; date context `self`; subject context `self`.
- **L1**: C1 → C2; `all_of`, `asserted_inference`, `unspecified`, `positive`.
- **L2**: C2 → C3; `all_of`, `asserted_inference`, `unspecified`, `positive`.

## EDGE-033 — three / development

> CPIAUCSL rose from January 2002 to February 2002 and UNRATE fell from March 2002 to April 2002; together these support the conclusion that PAYEMS rose from May 2002 to June 2002.

Expected statements: 3; limit: `within_limit`.

- **C1**: CPIAUCSL rose from January 2002 to February 2002
  Scope `asserted`; negated `False`; date context `self`; subject context `self`.
- **C2**: UNRATE fell from March 2002 to April 2002
  Scope `asserted`; negated `False`; date context `self`; subject context `self`.
- **C3**: PAYEMS rose from May 2002 to June 2002
  Scope `asserted`; negated `False`; date context `self`; subject context `self`.
- **L1**: C1, C2 → C3; `all_of`, `asserted_inference`, `unspecified`, `positive`.

## EDGE-034 — three / development

> CPIAUCSL rose from January 2003 to February 2003 or UNRATE fell from March 2003 to April 2003; either observation supports the conclusion that PAYEMS rose from May 2003 to June 2003.

Expected statements: 3; limit: `within_limit`.

- **C1**: CPIAUCSL rose from January 2003 to February 2003
  Scope `alternative`; negated `False`; date context `self`; subject context `self`.
- **C2**: UNRATE fell from March 2003 to April 2003
  Scope `alternative`; negated `False`; date context `self`; subject context `self`.
- **C3**: PAYEMS rose from May 2003 to June 2003
  Scope `asserted`; negated `False`; date context `self`; subject context `self`.
- **L1**: C1, C2 → C3; `any_of`, `asserted_inference`, `unspecified`, `positive`.

## EDGE-035 — three / development

> If CPIAUCSL rose from January 2004 to February 2004 and UNRATE fell from March 2004 to April 2004, then PAYEMS rose from May 2004 to June 2004.

Expected statements: 3; limit: `within_limit`.

- **C1**: CPIAUCSL rose from January 2004 to February 2004
  Scope `hypothetical`; negated `False`; date context `self`; subject context `self`.
- **C2**: UNRATE fell from March 2004 to April 2004
  Scope `hypothetical`; negated `False`; date context `self`; subject context `self`.
- **C3**: PAYEMS rose from May 2004 to June 2004
  Scope `hypothetical`; negated `False`; date context `self`; subject context `self`.
- **L1**: C1, C2 → C3; `all_of`, `conditional`, `unspecified`, `positive`.

## EDGE-036 — three / development

> CPIAUCSL rose from January 2005 to February 2005 because UNRATE fell from March 2005 to April 2005. PAYEMS rose from May 2005 to June 2005.

Expected statements: 3; limit: `within_limit`.

- **C1**: CPIAUCSL rose from January 2005 to February 2005
  Scope `asserted`; negated `False`; date context `self`; subject context `self`.
- **C2**: UNRATE fell from March 2005 to April 2005
  Scope `asserted`; negated `False`; date context `self`; subject context `self`.
- **C3**: PAYEMS rose from May 2005 to June 2005
  Scope `asserted`; negated `False`; date context `self`; subject context `self`.
- **L1**: C2 → C1; `all_of`, `asserted_inference`, `causal`, `positive`.

## EDGE-037 — three / reserved

> CPIAUCSL rose from January 2006 to February 2006. UNRATE fell from March 2006 to April 2006. PAYEMS rose from May 2006 to June 2006.

Expected statements: 3; limit: `within_limit`.

- **C1**: CPIAUCSL rose from January 2006 to February 2006
  Scope `asserted`; negated `False`; date context `self`; subject context `self`.
- **C2**: UNRATE fell from March 2006 to April 2006
  Scope `asserted`; negated `False`; date context `self`; subject context `self`.
- **C3**: PAYEMS rose from May 2006 to June 2006
  Scope `asserted`; negated `False`; date context `self`; subject context `self`.

## EDGE-038 — three / reserved

> CPIAUCSL rose from January 2007 to February 2007; therefore UNRATE fell from March 2007 to April 2007; therefore PAYEMS rose from May 2007 to June 2007.

Expected statements: 3; limit: `within_limit`.

- **C1**: CPIAUCSL rose from January 2007 to February 2007
  Scope `asserted`; negated `False`; date context `self`; subject context `self`.
- **C2**: UNRATE fell from March 2007 to April 2007
  Scope `asserted`; negated `False`; date context `self`; subject context `self`.
- **C3**: PAYEMS rose from May 2007 to June 2007
  Scope `asserted`; negated `False`; date context `self`; subject context `self`.
- **L1**: C1 → C2; `all_of`, `asserted_inference`, `unspecified`, `positive`.
- **L2**: C2 → C3; `all_of`, `asserted_inference`, `unspecified`, `positive`.

## EDGE-039 — three / reserved

> CPIAUCSL rose from January 2008 to February 2008 and UNRATE fell from March 2008 to April 2008; together these support the conclusion that PAYEMS rose from May 2008 to June 2008.

Expected statements: 3; limit: `within_limit`.

- **C1**: CPIAUCSL rose from January 2008 to February 2008
  Scope `asserted`; negated `False`; date context `self`; subject context `self`.
- **C2**: UNRATE fell from March 2008 to April 2008
  Scope `asserted`; negated `False`; date context `self`; subject context `self`.
- **C3**: PAYEMS rose from May 2008 to June 2008
  Scope `asserted`; negated `False`; date context `self`; subject context `self`.
- **L1**: C1, C2 → C3; `all_of`, `asserted_inference`, `unspecified`, `positive`.

## EDGE-040 — three / reserved

> CPIAUCSL rose from January 2009 to February 2009 or UNRATE fell from March 2009 to April 2009; either observation supports the conclusion that PAYEMS rose from May 2009 to June 2009.

Expected statements: 3; limit: `within_limit`.

- **C1**: CPIAUCSL rose from January 2009 to February 2009
  Scope `alternative`; negated `False`; date context `self`; subject context `self`.
- **C2**: UNRATE fell from March 2009 to April 2009
  Scope `alternative`; negated `False`; date context `self`; subject context `self`.
- **C3**: PAYEMS rose from May 2009 to June 2009
  Scope `asserted`; negated `False`; date context `self`; subject context `self`.
- **L1**: C1, C2 → C3; `any_of`, `asserted_inference`, `unspecified`, `positive`.

## EDGE-041 — hard / development

> UNRATE rose from January 2019 to February 2019. UNRATE rose from January 2019 to February 2019.

Expected statements: 2; limit: `within_limit`.

- **C1**: UNRATE rose from January 2019 to February 2019
  Scope `asserted`; negated `False`; date context `self`; subject context `self`.
- **C2**: UNRATE rose from January 2019 to February 2019
  Scope `asserted`; negated `False`; date context `self`; subject context `self`.

## EDGE-042 — hard / development

> UNRATE rose, and PAYEMS fell.

Expected statements: 2; limit: `within_limit`.

- **C1**: UNRATE rose
  Scope `asserted`; negated `False`; date context `none`; subject context `self`.
- **C2**: PAYEMS fell
  Scope `asserted`; negated `False`; date context `none`; subject context `self`.

## EDGE-043 — hard / development

> From January 2021 to February 2021, UNRATE rose and PAYEMS fell.

Expected statements: 2; limit: `within_limit`.

- **C1**: UNRATE rose
  Scope `asserted`; negated `False`; date context `argument`; subject context `self`.
- **C2**: PAYEMS fell
  Scope `asserted`; negated `False`; date context `argument`; subject context `self`.

## EDGE-044 — hard / development

> UNRATE rose from January 2018 to February 2018 and fell from March 2018 to April 2018.

Expected statements: 2; limit: `within_limit`.

- **C1**: UNRATE rose from January 2018 to February 2018
  Scope `asserted`; negated `False`; date context `self`; subject context `self`.
- **C2**: fell from March 2018 to April 2018
  Scope `asserted`; negated `False`; date context `self`; subject context `C1`.

## EDGE-045 — hard / development

> UNRATE was below FEDFUNDS in June 2018.

Expected statements: 1; limit: `within_limit`.

- **C1**: UNRATE was below FEDFUNDS in June 2018
  Scope `asserted`; negated `False`; date context `self`; subject context `self`.

## EDGE-046 — hard / development

> UNRATE did not rise from January 2019 to February 2019, or PAYEMS did not fall from March 2019 to April 2019.

Expected statements: 2; limit: `within_limit`.

- **C1**: UNRATE did not rise from January 2019 to February 2019
  Scope `alternative`; negated `True`; date context `self`; subject context `self`.
- **C2**: PAYEMS did not fall from March 2019 to April 2019
  Scope `alternative`; negated `True`; date context `self`; subject context `self`.

## EDGE-047 — hard / reserved

> UNRATE rose last month compared with the month before.

Expected statements: 1; limit: `within_limit`.

- **C1**: UNRATE rose last month compared with the month before
  Scope `asserted`; negated `False`; date context `self`; subject context `self`.

## EDGE-048 — hard / reserved

> UNRATE will rise from January 2028 to February 2028; I infer this from PAYEMS falling from March 2026 to April 2026.

Expected statements: 2; limit: `within_limit`.

- **C1**: UNRATE will rise from January 2028 to February 2028
  Scope `asserted`; negated `False`; date context `self`; subject context `self`.
- **C2**: PAYEMS falling from March 2026 to April 2026
  Scope `asserted`; negated `False`; date context `self`; subject context `self`.
- **L1**: C2 → C1; `all_of`, `asserted_inference`, `predictive`, `positive`.

## EDGE-049 — hard / reserved

> UNRATE rose from January 2014 to February 2014. PAYEMS rose from January 2014 to February 2014. CPIAUCSL rose from January 2014 to February 2014. FEDFUNDS rose from January 2014 to February 2014. HOUST rose from January 2014 to February 2014. INDPRO rose from January 2014 to February 2014.

Expected statements: 6; limit: `within_limit`.

- **C1**: UNRATE rose from January 2014 to February 2014
  Scope `asserted`; negated `False`; date context `self`; subject context `self`.
- **C2**: PAYEMS rose from January 2014 to February 2014
  Scope `asserted`; negated `False`; date context `self`; subject context `self`.
- **C3**: CPIAUCSL rose from January 2014 to February 2014
  Scope `asserted`; negated `False`; date context `self`; subject context `self`.
- **C4**: FEDFUNDS rose from January 2014 to February 2014
  Scope `asserted`; negated `False`; date context `self`; subject context `self`.
- **C5**: HOUST rose from January 2014 to February 2014
  Scope `asserted`; negated `False`; date context `self`; subject context `self`.
- **C6**: INDPRO rose from January 2014 to February 2014
  Scope `asserted`; negated `False`; date context `self`; subject context `self`.

## EDGE-050 — hard / reserved

> UNRATE rose from January 2014 to February 2014. PAYEMS rose from January 2014 to February 2014. CPIAUCSL rose from January 2014 to February 2014. FEDFUNDS rose from January 2014 to February 2014. HOUST rose from January 2014 to February 2014. INDPRO rose from January 2014 to February 2014. CIVPART rose from January 2014 to February 2014.

Expected statements: 7; limit: `overflow`.

- **C1**: UNRATE rose from January 2014 to February 2014
  Scope `asserted`; negated `False`; date context `self`; subject context `self`.
- **C2**: PAYEMS rose from January 2014 to February 2014
  Scope `asserted`; negated `False`; date context `self`; subject context `self`.
- **C3**: CPIAUCSL rose from January 2014 to February 2014
  Scope `asserted`; negated `False`; date context `self`; subject context `self`.
- **C4**: FEDFUNDS rose from January 2014 to February 2014
  Scope `asserted`; negated `False`; date context `self`; subject context `self`.
- **C5**: HOUST rose from January 2014 to February 2014
  Scope `asserted`; negated `False`; date context `self`; subject context `self`.
- **C6**: INDPRO rose from January 2014 to February 2014
  Scope `asserted`; negated `False`; date context `self`; subject context `self`.
- **C7**: CIVPART rose from January 2014 to February 2014
  Scope `asserted`; negated `False`; date context `self`; subject context `self`.

Grounding references are in the JSON. EDGE-018 has a [separate date-role correction](edge-reference-corrections-v1.json), authored before schema-population outcomes; original graph labels and dataset bytes are unchanged.
