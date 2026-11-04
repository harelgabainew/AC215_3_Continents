# Argument golden set v1 — readable cases

Derived from [v1.json](v1.json). Agent-authored semantic annotations, not economic truth labels. See [provenance and evaluation](README.md).

## ARG-001 — independent

> Inflation rose from January 2020 to January 2021. Unemployment fell from March 2020 to March 2021.

Expected limit: `within_limit`.

- **C1** [0, 48): Inflation rose from January 2020 to January 2021
  Scope: `asserted`; type: `historical_numeric`; negated: `false`; date context: `self`; subject context: `self`.
- **C2** [50, 97): Unemployment fell from March 2020 to March 2021
  Scope: `asserted`; type: `historical_numeric`; negated: `false`; date context: `self`; subject context: `self`.

No asserted directed links.

## ARG-002 — independent

> UNRATE rose from May 2019 to June 2019, and CPIAUCSL fell from July 2019 to August 2019.

Expected limit: `within_limit`.

- **C1** [0, 38): UNRATE rose from May 2019 to June 2019
  Scope: `asserted`; type: `historical_numeric`; negated: `false`; date context: `self`; subject context: `self`.
- **C2** [44, 87): CPIAUCSL fell from July 2019 to August 2019
  Scope: `asserted`; type: `historical_numeric`; negated: `false`; date context: `self`; subject context: `self`.

No asserted directed links.

## ARG-003 — independent

> In June 2022, inflation exceeded 8%. In July 2022, unemployment was below 4%.

Expected limit: `within_limit`.

- **C1** [0, 35): In June 2022, inflation exceeded 8%
  Scope: `asserted`; type: `historical_numeric`; negated: `false`; date context: `self`; subject context: `self`.
- **C2** [37, 76): In July 2022, unemployment was below 4%
  Scope: `asserted`; type: `historical_numeric`; negated: `false`; date context: `self`; subject context: `self`.

No asserted directed links.

## ARG-004 — independent

> The 10-year Treasury yield rose between January 3, 2022 and June 1, 2022; oil prices declined between June 1, 2022 and December 1, 2022.

Expected limit: `within_limit`.

- **C1** [0, 72): The 10-year Treasury yield rose between January 3, 2022 and June 1, 2022
  Scope: `asserted`; type: `historical_numeric`; negated: `false`; date context: `self`; subject context: `self`.
- **C2** [74, 135): oil prices declined between June 1, 2022 and December 1, 2022
  Scope: `asserted`; type: `historical_numeric`; negated: `false`; date context: `self`; subject context: `self`.

No asserted directed links.

## ARG-005 — independent

> GDP grew between the first and second quarter of 2021. Payroll employment increased from May 2021 to June 2021.

Expected limit: `within_limit`.

- **C1** [0, 53): GDP grew between the first and second quarter of 2021
  Scope: `asserted`; type: `historical_numeric`; negated: `false`; date context: `self`; subject context: `self`.
- **C2** [55, 110): Payroll employment increased from May 2021 to June 2021
  Scope: `asserted`; type: `historical_numeric`; negated: `false`; date context: `self`; subject context: `self`.

No asserted directed links.

## ARG-006 — inference

> Inflation rose from January 2020 to January 2021; therefore, unemployment rose from March 2020 to March 2021.

Expected limit: `within_limit`.

- **C1** [0, 48): Inflation rose from January 2020 to January 2021
  Scope: `asserted`; type: `historical_numeric`; negated: `false`; date context: `self`; subject context: `self`.
- **C2** [61, 108): unemployment rose from March 2020 to March 2021
  Scope: `asserted`; type: `historical_numeric`; negated: `false`; date context: `self`; subject context: `self`.

- **L1**: C1 → C2; `all_of`, `asserted_inference`, `unspecified`, `positive`.

## ARG-007 — inference

> UNRATE fell from May 2020 to June 2020. Thus, payroll employment rose from May 2020 to June 2020.

Expected limit: `within_limit`.

- **C1** [0, 38): UNRATE fell from May 2020 to June 2020
  Scope: `asserted`; type: `historical_numeric`; negated: `false`; date context: `self`; subject context: `self`.
- **C2** [46, 96): payroll employment rose from May 2020 to June 2020
  Scope: `asserted`; type: `historical_numeric`; negated: `false`; date context: `self`; subject context: `self`.

- **L1**: C1 → C2; `all_of`, `asserted_inference`, `unspecified`, `positive`.

## ARG-008 — inference

> Oil prices were higher in June 2022 than in June 2021; hence, inflation was higher in June 2022 than in June 2021.

Expected limit: `within_limit`.

- **C1** [0, 53): Oil prices were higher in June 2022 than in June 2021
  Scope: `asserted`; type: `historical_numeric`; negated: `false`; date context: `self`; subject context: `self`.
- **C2** [62, 113): inflation was higher in June 2022 than in June 2021
  Scope: `asserted`; type: `historical_numeric`; negated: `false`; date context: `self`; subject context: `self`.

- **L1**: C1 → C2; `all_of`, `asserted_inference`, `unspecified`, `positive`.

## ARG-009 — inference

> Real GDP increased from Q1 2021 to Q2 2021. On that basis, unemployment decreased from April 2021 to June 2021.

Expected limit: `within_limit`.

- **C1** [0, 42): Real GDP increased from Q1 2021 to Q2 2021
  Scope: `asserted`; type: `historical_numeric`; negated: `false`; date context: `self`; subject context: `self`.
- **C2** [59, 110): unemployment decreased from April 2021 to June 2021
  Scope: `asserted`; type: `historical_numeric`; negated: `false`; date context: `self`; subject context: `self`.

- **L1**: C1 → C2; `all_of`, `asserted_inference`, `unspecified`, `positive`.

## ARG-010 — inference

> Inflation will be lower in December 2027; I infer this from the fact that oil prices fell from June 2026 to September 2026.

Expected limit: `within_limit`.

- **C1** [0, 40): Inflation will be lower in December 2027
  Scope: `asserted`; type: `forecast`; negated: `false`; date context: `self`; subject context: `self`.
- **C2** [74, 122): oil prices fell from June 2026 to September 2026
  Scope: `asserted`; type: `historical_numeric`; negated: `false`; date context: `self`; subject context: `self`.

- **L1**: C2 → C1; `all_of`, `asserted_inference`, `predictive`, `positive`.

## ARG-011 — causal

> Unemployment rose from January 2020 to April 2020 because inflation increased from October 2019 to January 2020.

Expected limit: `within_limit`.

- **C1** [0, 49): Unemployment rose from January 2020 to April 2020
  Scope: `asserted`; type: `historical_numeric`; negated: `false`; date context: `self`; subject context: `self`.
- **C2** [58, 111): inflation increased from October 2019 to January 2020
  Scope: `asserted`; type: `historical_numeric`; negated: `false`; date context: `self`; subject context: `self`.

- **L1**: C2 → C1; `all_of`, `asserted_inference`, `causal`, `positive`.

## ARG-012 — causal

> Oil prices rose from January 2022 to March 2022, which caused inflation to rise from March 2022 to June 2022.

Expected limit: `within_limit`.

- **C1** [0, 47): Oil prices rose from January 2022 to March 2022
  Scope: `asserted`; type: `historical_numeric`; negated: `false`; date context: `self`; subject context: `self`.
- **C2** [62, 108): inflation to rise from March 2022 to June 2022
  Scope: `asserted`; type: `historical_numeric`; negated: `false`; date context: `self`; subject context: `self`.

- **L1**: C1 → C2; `all_of`, `asserted_inference`, `causal`, `positive`.

## ARG-013 — causal

> Inflation fell from June 2022 to December 2022 because unemployment rose from June 2022 to December 2022.

Expected limit: `within_limit`.

- **C1** [0, 46): Inflation fell from June 2022 to December 2022
  Scope: `asserted`; type: `historical_numeric`; negated: `false`; date context: `self`; subject context: `self`.
- **C2** [55, 104): unemployment rose from June 2022 to December 2022
  Scope: `asserted`; type: `historical_numeric`; negated: `false`; date context: `self`; subject context: `self`.

- **L1**: C2 → C1; `all_of`, `asserted_inference`, `causal`, `positive`.

## ARG-014 — causal

> Mortgage rates increased from January 2022 to October 2022, causing building permits to decrease from October 2022 to January 2023.

Expected limit: `within_limit`.

- **C1** [0, 58): Mortgage rates increased from January 2022 to October 2022
  Scope: `asserted`; type: `historical_numeric`; negated: `false`; date context: `self`; subject context: `self`.
- **C2** [68, 130): building permits to decrease from October 2022 to January 2023
  Scope: `asserted`; type: `historical_numeric`; negated: `false`; date context: `self`; subject context: `self`.

- **L1**: C1 → C2; `all_of`, `asserted_inference`, `causal`, `positive`.

## ARG-015 — causal

> Payroll employment rose from May 2021 to June 2021 as a result of real GDP increasing from Q1 2021 to Q2 2021.

Expected limit: `within_limit`.

- **C1** [0, 50): Payroll employment rose from May 2021 to June 2021
  Scope: `asserted`; type: `historical_numeric`; negated: `false`; date context: `self`; subject context: `self`.
- **C2** [66, 109): real GDP increasing from Q1 2021 to Q2 2021
  Scope: `asserted`; type: `historical_numeric`; negated: `false`; date context: `self`; subject context: `self`.

- **L1**: C2 → C1; `all_of`, `asserted_inference`, `causal`, `positive`.

## ARG-016 — joint

> Inflation rose from January 2021 to June 2021 and unemployment rose from January 2021 to June 2021; taken together, these facts imply real wages fell from June 2021 to December 2021.

Expected limit: `within_limit`.

- **C1** [0, 45): Inflation rose from January 2021 to June 2021
  Scope: `asserted`; type: `historical_numeric`; negated: `false`; date context: `self`; subject context: `self`.
- **C2** [50, 98): unemployment rose from January 2021 to June 2021
  Scope: `asserted`; type: `historical_numeric`; negated: `false`; date context: `self`; subject context: `self`.
- **C3** [134, 181): real wages fell from June 2021 to December 2021
  Scope: `asserted`; type: `historical_numeric`; negated: `false`; date context: `self`; subject context: `self`.

- **L1**: C1, C2 → C3; `all_of`, `asserted_inference`, `unspecified`, `positive`.

## ARG-017 — joint

> Oil prices fell from June 2022 to July 2022, and import prices fell from June 2022 to July 2022. Together, these support the conclusion that inflation fell from July 2022 to August 2022.

Expected limit: `within_limit`.

- **C1** [0, 43): Oil prices fell from June 2022 to July 2022
  Scope: `asserted`; type: `historical_numeric`; negated: `false`; date context: `self`; subject context: `self`.
- **C2** [49, 95): import prices fell from June 2022 to July 2022
  Scope: `asserted`; type: `historical_numeric`; negated: `false`; date context: `self`; subject context: `self`.
- **C3** [141, 185): inflation fell from July 2022 to August 2022
  Scope: `asserted`; type: `historical_numeric`; negated: `false`; date context: `self`; subject context: `self`.

- **L1**: C1, C2 → C3; `all_of`, `asserted_inference`, `unspecified`, `positive`.

## ARG-018 — joint

> Unemployment declined from January 2019 to March 2019 because both payroll employment rose from January 2019 to March 2019 and labor force participation fell from January 2019 to March 2019.

Expected limit: `within_limit`.

- **C1** [0, 53): Unemployment declined from January 2019 to March 2019
  Scope: `asserted`; type: `historical_numeric`; negated: `false`; date context: `self`; subject context: `self`.
- **C2** [67, 122): payroll employment rose from January 2019 to March 2019
  Scope: `asserted`; type: `historical_numeric`; negated: `false`; date context: `self`; subject context: `self`.
- **C3** [127, 189): labor force participation fell from January 2019 to March 2019
  Scope: `asserted`; type: `historical_numeric`; negated: `false`; date context: `self`; subject context: `self`.

- **L1**: C2, C3 → C1; `all_of`, `asserted_inference`, `causal`, `positive`.

## ARG-019 — joint

> Inflation was above 5% in May 2022. Wage growth was below 4% in May 2022. Combining those observations, real wage growth was negative in May 2022.

Expected limit: `within_limit`.

- **C1** [0, 34): Inflation was above 5% in May 2022
  Scope: `asserted`; type: `historical_numeric`; negated: `false`; date context: `self`; subject context: `self`.
- **C2** [36, 72): Wage growth was below 4% in May 2022
  Scope: `asserted`; type: `historical_numeric`; negated: `false`; date context: `self`; subject context: `self`.
- **C3** [104, 145): real wage growth was negative in May 2022
  Scope: `asserted`; type: `historical_numeric`; negated: `false`; date context: `self`; subject context: `self`.

- **L1**: C1, C2 → C3; `all_of`, `asserted_inference`, `unspecified`, `positive`.

## ARG-020 — joint

> Real GDP rose from Q1 2021 to Q2 2021 and retail sales rose from April 2021 to June 2021; both are premises for the conclusion that payroll employment rose from June 2021 to July 2021.

Expected limit: `within_limit`.

- **C1** [0, 37): Real GDP rose from Q1 2021 to Q2 2021
  Scope: `asserted`; type: `historical_numeric`; negated: `false`; date context: `self`; subject context: `self`.
- **C2** [42, 88): retail sales rose from April 2021 to June 2021
  Scope: `asserted`; type: `historical_numeric`; negated: `false`; date context: `self`; subject context: `self`.
- **C3** [132, 183): payroll employment rose from June 2021 to July 2021
  Scope: `asserted`; type: `historical_numeric`; negated: `false`; date context: `self`; subject context: `self`.

- **L1**: C1, C2 → C3; `all_of`, `asserted_inference`, `unspecified`, `positive`.

## ARG-021 — chains

> Oil prices rose from January 2021 to March 2021; therefore inflation rose from March 2021 to May 2021; therefore unemployment rose from May 2021 to July 2021.

Expected limit: `within_limit`.

- **C1** [0, 47): Oil prices rose from January 2021 to March 2021
  Scope: `asserted`; type: `historical_numeric`; negated: `false`; date context: `self`; subject context: `self`.
- **C2** [59, 101): inflation rose from March 2021 to May 2021
  Scope: `asserted`; type: `historical_numeric`; negated: `false`; date context: `self`; subject context: `self`.
- **C3** [113, 157): unemployment rose from May 2021 to July 2021
  Scope: `asserted`; type: `historical_numeric`; negated: `false`; date context: `self`; subject context: `self`.

- **L1**: C1 → C2; `all_of`, `asserted_inference`, `unspecified`, `positive`.
- **L2**: C2 → C3; `all_of`, `asserted_inference`, `unspecified`, `positive`.

## ARG-022 — chains

> Inflation rose from January 2022 to June 2022. This is my reason for concluding that unemployment rose from June 2022 to July 2022. The same inflation observation also supports the conclusion that real wages fell from June 2022 to July 2022.

Expected limit: `within_limit`.

- **C1** [0, 45): Inflation rose from January 2022 to June 2022
  Scope: `asserted`; type: `historical_numeric`; negated: `false`; date context: `self`; subject context: `self`.
- **C2** [85, 130): unemployment rose from June 2022 to July 2022
  Scope: `asserted`; type: `historical_numeric`; negated: `false`; date context: `self`; subject context: `self`.
- **C3** [197, 240): real wages fell from June 2022 to July 2022
  Scope: `asserted`; type: `historical_numeric`; negated: `false`; date context: `self`; subject context: `self`.

- **L1**: C1 → C2; `all_of`, `asserted_inference`, `unspecified`, `positive`.
- **L2**: C1 → C3; `all_of`, `asserted_inference`, `unspecified`, `positive`.

## ARG-023 — chains

> Building permits fell from June 2022 to August 2022 because mortgage rates rose from March 2022 to June 2022. Consequently, construction employment fell from August 2022 to October 2022.

Expected limit: `within_limit`.

- **C1** [0, 51): Building permits fell from June 2022 to August 2022
  Scope: `asserted`; type: `historical_numeric`; negated: `false`; date context: `self`; subject context: `self`.
- **C2** [60, 108): mortgage rates rose from March 2022 to June 2022
  Scope: `asserted`; type: `historical_numeric`; negated: `false`; date context: `self`; subject context: `self`.
- **C3** [124, 185): construction employment fell from August 2022 to October 2022
  Scope: `asserted`; type: `historical_numeric`; negated: `false`; date context: `self`; subject context: `self`.

- **L1**: C2 → C1; `all_of`, `asserted_inference`, `causal`, `positive`.
- **L2**: C1 → C3; `all_of`, `asserted_inference`, `unspecified`, `positive`.

## ARG-024 — chains

> UNRATE fell from May 2019 to June 2019; therefore PAYEMS rose from May 2019 to June 2019. CPIAUCSL rose from May 2019 to June 2019; therefore real wages fell from May 2019 to June 2019.

Expected limit: `within_limit`.

- **C1** [0, 38): UNRATE fell from May 2019 to June 2019
  Scope: `asserted`; type: `historical_numeric`; negated: `false`; date context: `self`; subject context: `self`.
- **C2** [50, 88): PAYEMS rose from May 2019 to June 2019
  Scope: `asserted`; type: `historical_numeric`; negated: `false`; date context: `self`; subject context: `self`.
- **C3** [90, 130): CPIAUCSL rose from May 2019 to June 2019
  Scope: `asserted`; type: `historical_numeric`; negated: `false`; date context: `self`; subject context: `self`.
- **C4** [142, 184): real wages fell from May 2019 to June 2019
  Scope: `asserted`; type: `historical_numeric`; negated: `false`; date context: `self`; subject context: `self`.

- **L1**: C1 → C2; `all_of`, `asserted_inference`, `unspecified`, `positive`.
- **L2**: C3 → C4; `all_of`, `asserted_inference`, `unspecified`, `positive`.

## ARG-025 — chains

> Inflation fell from June 2022 to July 2022; therefore real wages rose from July 2022 to August 2022; therefore retail sales rose from August 2022 to September 2022; therefore payroll employment rose from September 2022 to October 2022.

Expected limit: `within_limit`.

- **C1** [0, 42): Inflation fell from June 2022 to July 2022
  Scope: `asserted`; type: `historical_numeric`; negated: `false`; date context: `self`; subject context: `self`.
- **C2** [54, 99): real wages rose from July 2022 to August 2022
  Scope: `asserted`; type: `historical_numeric`; negated: `false`; date context: `self`; subject context: `self`.
- **C3** [111, 163): retail sales rose from August 2022 to September 2022
  Scope: `asserted`; type: `historical_numeric`; negated: `false`; date context: `self`; subject context: `self`.
- **C4** [175, 234): payroll employment rose from September 2022 to October 2022
  Scope: `asserted`; type: `historical_numeric`; negated: `false`; date context: `self`; subject context: `self`.

- **L1**: C1 → C2; `all_of`, `asserted_inference`, `unspecified`, `positive`.
- **L2**: C2 → C3; `all_of`, `asserted_inference`, `unspecified`, `positive`.
- **L3**: C3 → C4; `all_of`, `asserted_inference`, `unspecified`, `positive`.

## ARG-026 — conditional

> If inflation rises from January 2027 to June 2027, then unemployment will rise from June 2027 to December 2027.

Expected limit: `within_limit`.

- **C1** [3, 49): inflation rises from January 2027 to June 2027
  Scope: `hypothetical`; type: `forecast`; negated: `false`; date context: `self`; subject context: `self`.
- **C2** [56, 110): unemployment will rise from June 2027 to December 2027
  Scope: `hypothetical`; type: `forecast`; negated: `false`; date context: `self`; subject context: `self`.

- **L1**: C1 → C2; `all_of`, `conditional`, `unspecified`, `positive`.

## ARG-027 — conditional

> Unemployment would have fallen from May 2020 to June 2020 if payroll employment had risen from May 2020 to June 2020.

Expected limit: `within_limit`.

- **C1** [0, 57): Unemployment would have fallen from May 2020 to June 2020
  Scope: `hypothetical`; type: `historical_numeric`; negated: `false`; date context: `self`; subject context: `self`.
- **C2** [61, 116): payroll employment had risen from May 2020 to June 2020
  Scope: `hypothetical`; type: `historical_numeric`; negated: `false`; date context: `self`; subject context: `self`.

- **L1**: C2 → C1; `all_of`, `conditional`, `unspecified`, `positive`.

## ARG-028 — conditional

> If oil prices fell from June 2022 to July 2022 and import prices fell from June 2022 to July 2022, then inflation fell from July 2022 to August 2022.

Expected limit: `within_limit`.

- **C1** [3, 46): oil prices fell from June 2022 to July 2022
  Scope: `hypothetical`; type: `historical_numeric`; negated: `false`; date context: `self`; subject context: `self`.
- **C2** [51, 97): import prices fell from June 2022 to July 2022
  Scope: `hypothetical`; type: `historical_numeric`; negated: `false`; date context: `self`; subject context: `self`.
- **C3** [104, 148): inflation fell from July 2022 to August 2022
  Scope: `hypothetical`; type: `historical_numeric`; negated: `false`; date context: `self`; subject context: `self`.

- **L1**: C1, C2 → C3; `all_of`, `conditional`, `unspecified`, `positive`.

## ARG-029 — conditional

> If UNRATE rose from May 2020 to June 2020, then PAYEMS fell from May 2020 to June 2020. CPIAUCSL rose from May 2020 to June 2020.

Expected limit: `within_limit`.

- **C1** [3, 41): UNRATE rose from May 2020 to June 2020
  Scope: `hypothetical`; type: `historical_numeric`; negated: `false`; date context: `self`; subject context: `self`.
- **C2** [48, 86): PAYEMS fell from May 2020 to June 2020
  Scope: `hypothetical`; type: `historical_numeric`; negated: `false`; date context: `self`; subject context: `self`.
- **C3** [88, 128): CPIAUCSL rose from May 2020 to June 2020
  Scope: `asserted`; type: `historical_numeric`; negated: `false`; date context: `self`; subject context: `self`.

- **L1**: C1 → C2; `all_of`, `conditional`, `unspecified`, `positive`.

## ARG-030 — conditional

> If unemployment falls from January 2028 to February 2028, then wages will rise from February 2028 to March 2028; in that event, retail sales will rise from March 2028 to April 2028.

Expected limit: `within_limit`.

- **C1** [3, 56): unemployment falls from January 2028 to February 2028
  Scope: `hypothetical`; type: `forecast`; negated: `false`; date context: `self`; subject context: `self`.
- **C2** [63, 111): wages will rise from February 2028 to March 2028
  Scope: `hypothetical`; type: `forecast`; negated: `false`; date context: `self`; subject context: `self`.
- **C3** [128, 180): retail sales will rise from March 2028 to April 2028
  Scope: `hypothetical`; type: `forecast`; negated: `false`; date context: `self`; subject context: `self`.

- **L1**: C1 → C2; `all_of`, `conditional`, `unspecified`, `positive`.
- **L2**: C2 → C3; `all_of`, `conditional`, `unspecified`, `positive`.

## ARG-031 — negation_contrast

> Inflation rose from May 2021 to June 2021, but unemployment did not rise from May 2021 to June 2021.

Expected limit: `within_limit`.

- **C1** [0, 41): Inflation rose from May 2021 to June 2021
  Scope: `asserted`; type: `historical_numeric`; negated: `false`; date context: `self`; subject context: `self`.
- **C2** [47, 99): unemployment did not rise from May 2021 to June 2021
  Scope: `asserted`; type: `historical_numeric`; negated: `true`; date context: `self`; subject context: `self`.

- **L1**: C1 → C2; `all_of`, `contrast`, `unspecified`, `positive`.

## ARG-032 — negation_contrast

> Unemployment rose from May 2020 to June 2020, not because inflation rose from April 2020 to May 2020.

Expected limit: `within_limit`.

- **C1** [0, 44): Unemployment rose from May 2020 to June 2020
  Scope: `asserted`; type: `historical_numeric`; negated: `false`; date context: `self`; subject context: `self`.
- **C2** [58, 100): inflation rose from April 2020 to May 2020
  Scope: `asserted`; type: `historical_numeric`; negated: `false`; date context: `self`; subject context: `self`.

- **L1**: C2 → C1; `all_of`, `asserted_inference`, `causal`, `negative`.

## ARG-033 — negation_contrast

> Although real GDP grew from Q1 2021 to Q2 2021, unemployment rose from April 2021 to June 2021.

Expected limit: `within_limit`.

- **C1** [9, 46): real GDP grew from Q1 2021 to Q2 2021
  Scope: `asserted`; type: `historical_numeric`; negated: `false`; date context: `self`; subject context: `self`.
- **C2** [48, 94): unemployment rose from April 2021 to June 2021
  Scope: `asserted`; type: `historical_numeric`; negated: `false`; date context: `self`; subject context: `self`.

- **L1**: C1 → C2; `all_of`, `contrast`, `unspecified`, `positive`.

## ARG-034 — negation_contrast

> Inflation did not exceed 3% in June 2019; therefore unemployment was below 5% in July 2019.

Expected limit: `within_limit`.

- **C1** [0, 40): Inflation did not exceed 3% in June 2019
  Scope: `asserted`; type: `historical_numeric`; negated: `true`; date context: `self`; subject context: `self`.
- **C2** [52, 90): unemployment was below 5% in July 2019
  Scope: `asserted`; type: `historical_numeric`; negated: `false`; date context: `self`; subject context: `self`.

- **L1**: C1 → C2; `all_of`, `asserted_inference`, `unspecified`, `positive`.

## ARG-035 — negation_contrast

> Texas unemployment rose from May 2020 to June 2020, whereas California unemployment fell from May 2020 to June 2020.

Expected limit: `within_limit`.

- **C1** [0, 50): Texas unemployment rose from May 2020 to June 2020
  Scope: `asserted`; type: `historical_numeric`; negated: `false`; date context: `self`; subject context: `self`.
- **C2** [60, 115): California unemployment fell from May 2020 to June 2020
  Scope: `asserted`; type: `historical_numeric`; negated: `false`; date context: `self`; subject context: `self`.

- **L1**: C1 → C2; `all_of`, `contrast`, `unspecified`, `positive`.

## ARG-036 — context

> Inflation rose from January 2021 to June 2021; unemployment fell during the same period.

Expected limit: `within_limit`.

- **C1** [0, 45): Inflation rose from January 2021 to June 2021
  Scope: `asserted`; type: `historical_numeric`; negated: `false`; date context: `self`; subject context: `self`.
- **C2** [47, 87): unemployment fell during the same period
  Scope: `asserted`; type: `historical_numeric`; negated: `false`; date context: `C1`; subject context: `self`.

No asserted directed links.

## ARG-037 — context

> The U.S. unemployment rate rose from January 2020 to April 2020. It then fell from April 2020 to June 2020.

Expected limit: `within_limit`.

- **C1** [0, 63): The U.S. unemployment rate rose from January 2020 to April 2020
  Scope: `asserted`; type: `historical_numeric`; negated: `false`; date context: `self`; subject context: `self`.
- **C2** [65, 106): It then fell from April 2020 to June 2020
  Scope: `asserted`; type: `historical_numeric`; negated: `false`; date context: `self`; subject context: `C1`.

No asserted directed links.

## ARG-038 — context

> Between January 2021 and June 2021, inflation rose and unemployment fell.

Expected limit: `within_limit`.

- **C1** [36, 50): inflation rose
  Scope: `asserted`; type: `historical_numeric`; negated: `false`; date context: `argument`; subject context: `self`.
- **C2** [55, 72): unemployment fell
  Scope: `asserted`; type: `historical_numeric`; negated: `false`; date context: `argument`; subject context: `self`.

No asserted directed links.

## ARG-039 — context

> Inflation increased; therefore unemployment increased from May 2020 to June 2020.

Expected limit: `within_limit`.

- **C1** [0, 19): Inflation increased
  Scope: `asserted`; type: `historical_numeric`; negated: `false`; date context: `none`; subject context: `self`.
- **C2** [31, 80): unemployment increased from May 2020 to June 2020
  Scope: `asserted`; type: `historical_numeric`; negated: `false`; date context: `self`; subject context: `self`.

- **L1**: C1 → C2; `all_of`, `asserted_inference`, `unspecified`, `positive`.

## ARG-040 — context

> Inflation rose from January 2021 to June 2021. This caused unemployment to rise over the same interval.

Expected limit: `within_limit`.

- **C1** [0, 45): Inflation rose from January 2021 to June 2021
  Scope: `asserted`; type: `historical_numeric`; negated: `false`; date context: `self`; subject context: `self`.
- **C2** [59, 102): unemployment to rise over the same interval
  Scope: `asserted`; type: `historical_numeric`; negated: `false`; date context: `C1`; subject context: `self`.

- **L1**: C1 → C2; `all_of`, `asserted_inference`, `causal`, `positive`.

## ARG-041 — disjunction

> Either inflation rose from May 2020 to June 2020 or unemployment fell from May 2020 to June 2020.

Expected limit: `within_limit`.

- **C1** [7, 48): inflation rose from May 2020 to June 2020
  Scope: `alternative`; type: `historical_numeric`; negated: `false`; date context: `self`; subject context: `self`.
- **C2** [52, 96): unemployment fell from May 2020 to June 2020
  Scope: `alternative`; type: `historical_numeric`; negated: `false`; date context: `self`; subject context: `self`.

No asserted directed links.

Disjunction: C1, C2.

## ARG-042 — disjunction

> Oil prices fell from June 2022 to July 2022 or import prices fell from June 2022 to July 2022; either observation supports the conclusion that inflation fell from July 2022 to August 2022.

Expected limit: `within_limit`.

- **C1** [0, 43): Oil prices fell from June 2022 to July 2022
  Scope: `alternative`; type: `historical_numeric`; negated: `false`; date context: `self`; subject context: `self`.
- **C2** [47, 93): import prices fell from June 2022 to July 2022
  Scope: `alternative`; type: `historical_numeric`; negated: `false`; date context: `self`; subject context: `self`.
- **C3** [143, 187): inflation fell from July 2022 to August 2022
  Scope: `asserted`; type: `historical_numeric`; negated: `false`; date context: `self`; subject context: `self`.

- **L1**: C1, C2 → C3; `any_of`, `asserted_inference`, `unspecified`, `positive`.

Disjunction: C1, C2.

## ARG-043 — disjunction

> In June 2021, UNRATE was below 4% or PAYEMS was above 150 million. CPIAUCSL rose from May 2021 to June 2021.

Expected limit: `within_limit`.

- **C1** [14, 33): UNRATE was below 4%
  Scope: `alternative`; type: `historical_numeric`; negated: `false`; date context: `argument`; subject context: `self`.
- **C2** [37, 65): PAYEMS was above 150 million
  Scope: `alternative`; type: `historical_numeric`; negated: `false`; date context: `argument`; subject context: `self`.
- **C3** [67, 107): CPIAUCSL rose from May 2021 to June 2021
  Scope: `asserted`; type: `historical_numeric`; negated: `false`; date context: `self`; subject context: `self`.

No asserted directed links.

Disjunction: C1, C2.

## ARG-044 — disjunction

> Either real GDP will grow from Q1 2027 to Q2 2027 or unemployment will rise from April 2027 to June 2027.

Expected limit: `within_limit`.

- **C1** [7, 49): real GDP will grow from Q1 2027 to Q2 2027
  Scope: `alternative`; type: `forecast`; negated: `false`; date context: `self`; subject context: `self`.
- **C2** [53, 104): unemployment will rise from April 2027 to June 2027
  Scope: `alternative`; type: `forecast`; negated: `false`; date context: `self`; subject context: `self`.

No asserted directed links.

Disjunction: C1, C2.

## ARG-045 — disjunction

> Unemployment did not rise from May 2019 to June 2019, or payroll employment did not fall from May 2019 to June 2019.

Expected limit: `within_limit`.

- **C1** [0, 52): Unemployment did not rise from May 2019 to June 2019
  Scope: `alternative`; type: `historical_numeric`; negated: `true`; date context: `self`; subject context: `self`.
- **C2** [57, 115): payroll employment did not fall from May 2019 to June 2019
  Scope: `alternative`; type: `historical_numeric`; negated: `true`; date context: `self`; subject context: `self`.

No asserted directed links.

Disjunction: C1, C2.

## ARG-046 — limits_unicode

> UNRATE rose between January and June 2020.

Expected limit: `within_limit`.

- **C1** [0, 41): UNRATE rose between January and June 2020
  Scope: `asserted`; type: `historical_numeric`; negated: `false`; date context: `self`; subject context: `self`.

No asserted directed links.

## ARG-047 — limits_unicode

> “Inflation rose from May 2020 to June 2020”; therefore, “unemployment fell from June 2020 to July 2020”.

Expected limit: `within_limit`.

- **C1** [1, 42): Inflation rose from May 2020 to June 2020
  Scope: `asserted`; type: `historical_numeric`; negated: `false`; date context: `self`; subject context: `self`.
- **C2** [57, 102): unemployment fell from June 2020 to July 2020
  Scope: `asserted`; type: `historical_numeric`; negated: `false`; date context: `self`; subject context: `self`.

- **L1**: C1 → C2; `all_of`, `asserted_inference`, `unspecified`, `positive`.

## ARG-048 — limits_unicode

> WTI crude was about -$37.00 on April 20, 2020. UNRATE was exactly 104.20% in May 2020.

Expected limit: `within_limit`.

- **C1** [0, 45): WTI crude was about -$37.00 on April 20, 2020
  Scope: `asserted`; type: `historical_numeric`; negated: `false`; date context: `self`; subject context: `self`.
- **C2** [47, 85): UNRATE was exactly 104.20% in May 2020
  Scope: `asserted`; type: `historical_numeric`; negated: `false`; date context: `self`; subject context: `self`.

No asserted directed links.

## ARG-049 — limits_unicode

> Inflation rose from May 2020 to June 2020. Unemployment fell from May 2020 to June 2020. Payroll employment rose from May 2020 to June 2020. Retail sales rose from May 2020 to June 2020. Import prices fell from May 2020 to June 2020. Oil prices fell from May 2020 to June 2020.

Expected limit: `within_limit`.

- **C1** [0, 41): Inflation rose from May 2020 to June 2020
  Scope: `asserted`; type: `historical_numeric`; negated: `false`; date context: `self`; subject context: `self`.
- **C2** [43, 87): Unemployment fell from May 2020 to June 2020
  Scope: `asserted`; type: `historical_numeric`; negated: `false`; date context: `self`; subject context: `self`.
- **C3** [89, 139): Payroll employment rose from May 2020 to June 2020
  Scope: `asserted`; type: `historical_numeric`; negated: `false`; date context: `self`; subject context: `self`.
- **C4** [141, 185): Retail sales rose from May 2020 to June 2020
  Scope: `asserted`; type: `historical_numeric`; negated: `false`; date context: `self`; subject context: `self`.
- **C5** [187, 232): Import prices fell from May 2020 to June 2020
  Scope: `asserted`; type: `historical_numeric`; negated: `false`; date context: `self`; subject context: `self`.
- **C6** [234, 276): Oil prices fell from May 2020 to June 2020
  Scope: `asserted`; type: `historical_numeric`; negated: `false`; date context: `self`; subject context: `self`.

No asserted directed links.

## ARG-050 — limits_unicode

> Inflation rose from May 2020 to June 2020. Unemployment fell from May 2020 to June 2020. Payroll employment rose from May 2020 to June 2020. Retail sales rose from May 2020 to June 2020. Import prices fell from May 2020 to June 2020. Oil prices fell from May 2020 to June 2020. Industrial production rose from May 2020 to June 2020.

Expected limit: `overflow`.

- **C1** [0, 41): Inflation rose from May 2020 to June 2020
  Scope: `asserted`; type: `historical_numeric`; negated: `false`; date context: `self`; subject context: `self`.
- **C2** [43, 87): Unemployment fell from May 2020 to June 2020
  Scope: `asserted`; type: `historical_numeric`; negated: `false`; date context: `self`; subject context: `self`.
- **C3** [89, 139): Payroll employment rose from May 2020 to June 2020
  Scope: `asserted`; type: `historical_numeric`; negated: `false`; date context: `self`; subject context: `self`.
- **C4** [141, 185): Retail sales rose from May 2020 to June 2020
  Scope: `asserted`; type: `historical_numeric`; negated: `false`; date context: `self`; subject context: `self`.
- **C5** [187, 232): Import prices fell from May 2020 to June 2020
  Scope: `asserted`; type: `historical_numeric`; negated: `false`; date context: `self`; subject context: `self`.
- **C6** [234, 276): Oil prices fell from May 2020 to June 2020
  Scope: `asserted`; type: `historical_numeric`; negated: `false`; date context: `self`; subject context: `self`.
- **C7** [278, 331): Industrial production rose from May 2020 to June 2020
  Scope: `asserted`; type: `historical_numeric`; negated: `false`; date context: `self`; subject context: `self`.

No asserted directed links.
