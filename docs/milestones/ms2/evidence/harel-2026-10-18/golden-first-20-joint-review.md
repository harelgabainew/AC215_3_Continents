# Joint review: first 20 golden claims

Status: **Joint label review completed: 20/20 existing labels confirmed.**
Reviewers: Harel and Martin together. Review date: October 18, 2026.

Completion is recorded from Martin's explicit confirmation that the team went
over all 20 questions and found them correct. No revised labels were supplied.
Observation values, acquisition dates and item-specific rationales were not
provided in that confirmation; those blanks remain unfilled rather than
invented. This is joint review with existing labels visible, not independent
annotation or evidence of live raw-text application accuracy.

These are the first 20 records from `golden_dataset/golden_claims.jsonl`, in their original order. Claim text, IDs, current labels and matching check specifications are copied unchanged. Existing labels are visible. This is a joint review of previously evaluated, team-authored material; it is not independent annotation or an untouched benchmark.

The original preparation copied the interpretation and check specifications
below without fetching live data or rerunning evaluation. The subsequent joint
decision is to keep each label. A correct dataset check does not imply that the
live application can parse the original sentence; the separate full-dataset
evaluation in the [completion plan](../../completion-plan-2026-10-18.md)
records application results.

Check notation: `a` is the reference side and `b` is the side the claim describes; `higher` means b > a, `lower` means b < a, and `same` means b = a. Each side lists a series ID and period. Other fields retain the dataset's existing definitions; see the [golden dataset README](../../../../../golden_dataset/README.md).

## Source snapshot

- Checkout commit: `b9d7e40cbcada8be918e561dbe6fff688d6000f5`
- Golden claims SHA-256: `2aacd2ea5cf61738ccca2a61bc83cad43af6f5a42c022ba5c0e5671f58a0af5a`
- Checks SHA-256: `1d8a3c07c92cb2fe18ed04a25cc853890f9974451155c9f07e08acf82cd46420`
- Original dataset and check files are unchanged.

## 01. unrate-2007-vs-2009

The unemployment rate was higher in October 2009 than in October 2007.

**Current dataset label:** `SUPPORTED`

Series reference: [UNRATE](https://fred.stlouisfed.org/series/UNRATE).

**Existing check specification:**

```json
{
  "id": "unrate-2007-vs-2009",
  "kind": "compare",
  "op": "higher",
  "readings": [
    {
      "a": [
        "UNRATE",
        "2007-10"
      ],
      "b": [
        "UNRATE",
        "2009-10"
      ]
    }
  ]
}
```

- Evidence values, source and acquisition date: __________
- Joint decision (keep label / revise label / unresolved): **Keep label (joint confirmation)**
- Agreed label, if revised: __________
- Reason, ambiguity or application limitation: __________

## 02. unrate-2019-vs-2020-feb

The unemployment rate was higher in February 2020 than in February 2019.

**Current dataset label:** `REFUTED`

Series reference: [UNRATE](https://fred.stlouisfed.org/series/UNRATE).

**Existing check specification:**

```json
{
  "id": "unrate-2019-vs-2020-feb",
  "kind": "compare",
  "op": "higher",
  "readings": [
    {
      "a": [
        "UNRATE",
        "2019-02"
      ],
      "b": [
        "UNRATE",
        "2020-02"
      ]
    }
  ]
}
```

- Evidence values, source and acquisition date: __________
- Joint decision (keep label / revise label / unresolved): **Keep label (joint confirmation)**
- Agreed label, if revised: __________
- Reason, ambiguity or application limitation: __________

## 03. unrate-2022-vs-2023-jan

The unemployment rate was higher in January 2023 than in January 2022.

**Current dataset label:** `REFUTED`

Series reference: [UNRATE](https://fred.stlouisfed.org/series/UNRATE).

**Existing check specification:**

```json
{
  "id": "unrate-2022-vs-2023-jan",
  "kind": "compare",
  "op": "higher",
  "readings": [
    {
      "a": [
        "UNRATE",
        "2022-01"
      ],
      "b": [
        "UNRATE",
        "2023-01"
      ]
    }
  ]
}
```

- Evidence values, source and acquisition date: __________
- Joint decision (keep label / revise label / unresolved): **Keep label (joint confirmation)**
- Agreed label, if revised: __________
- Reason, ambiguity or application limitation: __________

## 04. unrate-apr-mar-2020-higher

The unemployment rate was higher in April 2020 than in March 2020.

**Current dataset label:** `SUPPORTED`

Series reference: [UNRATE](https://fred.stlouisfed.org/series/UNRATE).

**Existing check specification:**

```json
{
  "id": "unrate-apr-mar-2020-higher",
  "kind": "compare",
  "op": "higher",
  "readings": [
    {
      "a": [
        "UNRATE",
        "2020-03"
      ],
      "b": [
        "UNRATE",
        "2020-04"
      ]
    }
  ]
}
```

- Evidence values, source and acquisition date: __________
- Joint decision (keep label / revise label / unresolved): **Keep label (joint confirmation)**
- Agreed label, if revised: __________
- Reason, ambiguity or application limitation: __________

## 05. unrate-apr-mar-2020-lower

Unemployment fell from March 2020 to April 2020.

**Current dataset label:** `REFUTED`

Series reference: [UNRATE](https://fred.stlouisfed.org/series/UNRATE).

**Existing check specification:**

```json
{
  "id": "unrate-apr-mar-2020-lower",
  "kind": "compare",
  "op": "lower",
  "readings": [
    {
      "a": [
        "UNRATE",
        "2020-03"
      ],
      "b": [
        "UNRATE",
        "2020-04"
      ]
    }
  ]
}
```

- Evidence values, source and acquisition date: __________
- Joint decision (keep label / revise label / unresolved): **Keep label (joint confirmation)**
- Agreed label, if revised: __________
- Reason, ambiguity or application limitation: __________

## 06. civpart-2020-vs-2023

The labor force participation rate was higher in February 2020 than in February 2023.

**Current dataset label:** `SUPPORTED`

Series reference: [CIVPART](https://fred.stlouisfed.org/series/CIVPART).

**Existing check specification:**

```json
{
  "id": "civpart-2020-vs-2023",
  "kind": "compare",
  "op": "higher",
  "readings": [
    {
      "a": [
        "CIVPART",
        "2023-02"
      ],
      "b": [
        "CIVPART",
        "2020-02"
      ]
    }
  ]
}
```

- Evidence values, source and acquisition date: __________
- Joint decision (keep label / revise label / unresolved): **Keep label (joint confirmation)**
- Agreed label, if revised: __________
- Reason, ambiguity or application limitation: __________

## 07. emratio-covid

The employment-population ratio rose between February 2020 and April 2020.

**Current dataset label:** `REFUTED`

Series reference: [EMRATIO](https://fred.stlouisfed.org/series/EMRATIO).

**Existing check specification:**

```json
{
  "id": "emratio-covid",
  "kind": "compare",
  "op": "higher",
  "readings": [
    {
      "a": [
        "EMRATIO",
        "2020-02"
      ],
      "b": [
        "EMRATIO",
        "2020-04"
      ]
    }
  ]
}
```

- Evidence values, source and acquisition date: __________
- Joint decision (keep label / revise label / unresolved): **Keep label (joint confirmation)**
- Agreed label, if revised: __________
- Reason, ambiguity or application limitation: __________

## 08. u6-2019-vs-2022

The U-6 unemployment rate, which adds marginally attached and involuntary part-time workers, was lower in December 2022 than in December 2019.

**Current dataset label:** `SUPPORTED`

Series reference: [U6RATE](https://fred.stlouisfed.org/series/U6RATE).

**Existing check specification:**

```json
{
  "id": "u6-2019-vs-2022",
  "kind": "compare",
  "op": "lower",
  "readings": [
    {
      "a": [
        "U6RATE",
        "2019-12"
      ],
      "b": [
        "U6RATE",
        "2022-12"
      ]
    }
  ]
}
```

- Evidence values, source and acquisition date: __________
- Joint decision (keep label / revise label / unresolved): **Keep label (joint confirmation)**
- Agreed label, if revised: __________
- Reason, ambiguity or application limitation: __________

## 09. jolts-2022-vs-2024

There were more job openings in December 2024 than in December 2022.

**Current dataset label:** `REFUTED`

Series reference: [JTSJOL](https://fred.stlouisfed.org/series/JTSJOL).

**Existing check specification:**

```json
{
  "id": "jolts-2022-vs-2024",
  "kind": "compare",
  "op": "higher",
  "readings": [
    {
      "a": [
        "JTSJOL",
        "2022-12"
      ],
      "b": [
        "JTSJOL",
        "2024-12"
      ]
    }
  ]
}
```

- Evidence values, source and acquisition date: __________
- Joint decision (keep label / revise label / unresolved): **Keep label (joint confirmation)**
- Agreed label, if revised: __________
- Reason, ambiguity or application limitation: __________

## 10. payems-2020-vs-2021

Nonfarm payroll employment rose between January 2020 and January 2021.

**Current dataset label:** `REFUTED`

Series reference: [PAYEMS](https://fred.stlouisfed.org/series/PAYEMS).

**Existing check specification:**

```json
{
  "id": "payems-2020-vs-2021",
  "kind": "compare",
  "op": "higher",
  "readings": [
    {
      "a": [
        "PAYEMS",
        "2020-01"
      ],
      "b": [
        "PAYEMS",
        "2021-01"
      ]
    }
  ]
}
```

- Evidence values, source and acquisition date: __________
- Joint decision (keep label / revise label / unresolved): **Keep label (joint confirmation)**
- Agreed label, if revised: __________
- Reason, ambiguity or application limitation: __________

## 11. ccsa-covid

Continued unemployment claims were lower in the week ending May 9, 2020 than in the week ending March 14, 2020.

**Current dataset label:** `REFUTED`

Series reference: [CCSA](https://fred.stlouisfed.org/series/CCSA).

**Existing check specification:**

```json
{
  "id": "ccsa-covid",
  "kind": "compare",
  "op": "lower",
  "readings": [
    {
      "a": [
        "CCSA",
        "2020-03-14"
      ],
      "b": [
        "CCSA",
        "2020-05-09"
      ]
    }
  ]
}
```

- Evidence values, source and acquisition date: __________
- Joint decision (keep label / revise label / unresolved): **Keep label (joint confirmation)**
- Agreed label, if revised: __________
- Reason, ambiguity or application limitation: __________

## 12. eggs-2022-vs-2023

Egg prices were higher in December 2023 than in December 2022.

**Current dataset label:** `REFUTED`

Series reference: [APU0000708111](https://fred.stlouisfed.org/series/APU0000708111).

**Existing check specification:**

```json
{
  "id": "eggs-2022-vs-2023",
  "kind": "compare",
  "op": "higher",
  "readings": [
    {
      "a": [
        "APU0000708111",
        "2022-12"
      ],
      "b": [
        "APU0000708111",
        "2023-12"
      ]
    }
  ]
}
```

- Evidence values, source and acquisition date: __________
- Joint decision (keep label / revise label / unresolved): **Keep label (joint confirmation)**
- Agreed label, if revised: __________
- Reason, ambiguity or application limitation: __________

## 13. shelter-2023-vs-2024

Shelter prices fell between June 2023 and June 2024.

**Current dataset label:** `REFUTED`

Series reference: [CUSR0000SAH1](https://fred.stlouisfed.org/series/CUSR0000SAH1).

**Existing check specification:**

```json
{
  "id": "shelter-2023-vs-2024",
  "kind": "compare",
  "op": "lower",
  "readings": [
    {
      "a": [
        "CUSR0000SAH1",
        "2023-06"
      ],
      "b": [
        "CUSR0000SAH1",
        "2024-06"
      ]
    }
  ]
}
```

- Evidence values, source and acquisition date: __________
- Joint decision (keep label / revise label / unresolved): **Keep label (joint confirmation)**
- Agreed label, if revised: __________
- Reason, ambiguity or application limitation: __________

## 14. fedfunds-2007-vs-2023

The effective federal funds rate was higher in August 2023 than in August 2007.

**Current dataset label:** `SUPPORTED`

Series reference: [FEDFUNDS](https://fred.stlouisfed.org/series/FEDFUNDS).

**Existing check specification:**

```json
{
  "id": "fedfunds-2007-vs-2023",
  "kind": "compare",
  "op": "higher",
  "readings": [
    {
      "a": [
        "FEDFUNDS",
        "2007-08"
      ],
      "b": [
        "FEDFUNDS",
        "2023-08"
      ]
    }
  ]
}
```

- Evidence values, source and acquisition date: __________
- Joint decision (keep label / revise label / unresolved): **Keep label (joint confirmation)**
- Agreed label, if revised: __________
- Reason, ambiguity or application limitation: __________

## 15. fedfunds-2020

The federal funds rate was higher in April 2020 than in January 2020.

**Current dataset label:** `REFUTED`

Series reference: [FEDFUNDS](https://fred.stlouisfed.org/series/FEDFUNDS).

**Existing check specification:**

```json
{
  "id": "fedfunds-2020",
  "kind": "compare",
  "op": "higher",
  "readings": [
    {
      "a": [
        "FEDFUNDS",
        "2020-01"
      ],
      "b": [
        "FEDFUNDS",
        "2020-04"
      ]
    }
  ]
}
```

- Evidence values, source and acquisition date: __________
- Joint decision (keep label / revise label / unresolved): **Keep label (joint confirmation)**
- Agreed label, if revised: __________
- Reason, ambiguity or application limitation: __________

## 16. fedfunds-2022

The federal funds rate was lower in December 2022 than in January 2022.

**Current dataset label:** `REFUTED`

Series reference: [FEDFUNDS](https://fred.stlouisfed.org/series/FEDFUNDS).

**Existing check specification:**

```json
{
  "id": "fedfunds-2022",
  "kind": "compare",
  "op": "lower",
  "readings": [
    {
      "a": [
        "FEDFUNDS",
        "2022-01"
      ],
      "b": [
        "FEDFUNDS",
        "2022-12"
      ]
    }
  ]
}
```

- Evidence values, source and acquisition date: __________
- Joint decision (keep label / revise label / unresolved): **Keep label (joint confirmation)**
- Agreed label, if revised: __________
- Reason, ambiguity or application limitation: __________

## 17. dgs2-2022-vs-2023

The 2-year Treasury yield was higher on March 8, 2023 than on March 8, 2022.

**Current dataset label:** `SUPPORTED`

Series reference: [DGS2](https://fred.stlouisfed.org/series/DGS2).

**Existing check specification:**

```json
{
  "id": "dgs2-2022-vs-2023",
  "kind": "compare",
  "op": "higher",
  "readings": [
    {
      "a": [
        "DGS2",
        "2022-03-08"
      ],
      "b": [
        "DGS2",
        "2023-03-08"
      ]
    }
  ]
}
```

- Evidence values, source and acquisition date: __________
- Joint decision (keep label / revise label / unresolved): **Keep label (joint confirmation)**
- Agreed label, if revised: __________
- Reason, ambiguity or application limitation: __________

## 18. dgs30-2022-vs-2023

The 30-year Treasury yield was lower on October 19, 2023 than on October 19, 2022.

**Current dataset label:** `REFUTED`

Series reference: [DGS30](https://fred.stlouisfed.org/series/DGS30).

**Existing check specification:**

```json
{
  "id": "dgs30-2022-vs-2023",
  "kind": "compare",
  "op": "lower",
  "readings": [
    {
      "a": [
        "DGS30",
        "2022-10-19"
      ],
      "b": [
        "DGS30",
        "2023-10-19"
      ]
    }
  ]
}
```

- Evidence values, source and acquisition date: __________
- Joint decision (keep label / revise label / unresolved): **Keep label (joint confirmation)**
- Agreed label, if revised: __________
- Reason, ambiguity or application limitation: __________

## 19. mortgage30-2021-vs-2023

The average 30-year fixed mortgage rate was higher in the week of October 26, 2023 than in the week of January 7, 2021.

**Current dataset label:** `SUPPORTED`

Series reference: [MORTGAGE30US](https://fred.stlouisfed.org/series/MORTGAGE30US).

**Existing check specification:**

```json
{
  "id": "mortgage30-2021-vs-2023",
  "kind": "compare",
  "op": "higher",
  "readings": [
    {
      "a": [
        "MORTGAGE30US",
        "2021-01-07"
      ],
      "b": [
        "MORTGAGE30US",
        "2023-10-26"
      ]
    }
  ]
}
```

- Evidence values, source and acquisition date: __________
- Joint decision (keep label / revise label / unresolved): **Keep label (joint confirmation)**
- Agreed label, if revised: __________
- Reason, ambiguity or application limitation: __________

## 20. mortgage15-2023-vs-2024

The average 15-year fixed mortgage rate rose between the weeks of October 26, 2023 and January 4, 2024.

**Current dataset label:** `REFUTED`

Series reference: [MORTGAGE15US](https://fred.stlouisfed.org/series/MORTGAGE15US).

**Existing check specification:**

```json
{
  "id": "mortgage15-2023-vs-2024",
  "kind": "compare",
  "op": "higher",
  "readings": [
    {
      "a": [
        "MORTGAGE15US",
        "2023-10-26"
      ],
      "b": [
        "MORTGAGE15US",
        "2024-01-04"
      ]
    }
  ]
}
```

- Evidence values, source and acquisition date: __________
- Joint decision (keep label / revise label / unresolved): **Keep label (joint confirmation)**
- Agreed label, if revised: __________
- Reason, ambiguity or application limitation: __________
