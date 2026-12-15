# FGLEDG - The general ledger

**Prefix: EG · Data class: transaction · Module: Finance · Scope: Division-level, Company-partitioned (CONO)**

Source: https://summit-bi.com/resources/m3-reference/tables/fgledg · Verified: September 2026

The general ledger - one row per voucher line, with the accounting date, accounting-dimension string, and amounts; the voucher is identified by division, fiscal year, voucher series, and voucher number, and carries one or more lines below that key; every subledger posting lands here

## Fields

16 fields · 5 key

| Key | Field | Alias | Description | Type | Length | Flags |
|----|----|----|----|----|----|----|
| Key | EGCONO | CONO | Company | numeric |  |  |
| Key | EGDIVI | DIVI | Division the voucher posted in | alphanumeric |  |  |
| Key | EGYEA4 | YEA4 | Fiscal year | numeric |  |  |
| Key | EGVSER | VSER | Voucher number series | alphanumeric |  |  |
| Key | EGVONO | VONO | Voucher number | numeric |  |  |
|  | EGJRNO | JRNO | Journal number | numeric |  |  |
|  | EGACDT | ACDT | Accounting date | numeric |  | [YMD](/resources/m3-reference/quirks#dates "Numeric YYYYMMDD date — 0 means 'no date', wrap to NULL (see the quirks guide)") |
|  | EGAIT1 | AIT1 | Accounting dimension 1 - the account, first of the seven accounting dimensions; dimensions 2–7 below carry the configurable analysis slices | alphanumeric |  |  |
|  | EGACAM | ACAM | Amount in local currency, signed | numeric |  |  |
|  | EGCUAM | CUAM | Amount in transaction currency, signed | numeric |  |  |
|  | EGAIT2 | AIT2 | Accounting dimension 2 - one of the six configurable analysis slices alongside the account (AIT1) | alphanumeric |  |  |
|  | EGAIT3 | AIT3 | Accounting dimension 3 - configurable analysis slice | alphanumeric |  |  |
|  | EGAIT4 | AIT4 | Accounting dimension 4 - configurable analysis slice | alphanumeric |  |  |
|  | EGAIT5 | AIT5 | Accounting dimension 5 - configurable analysis slice | alphanumeric |  |  |
|  | EGAIT6 | AIT6 | Accounting dimension 6 - configurable analysis slice | alphanumeric |  |  |
|  | EGAIT7 | AIT7 | Accounting dimension 7 - configurable analysis slice | alphanumeric |  |  |

Field provenance: hand-curated.

## Boilerplate SQL

Starting point for reading FGLEDG on Databricks: numeric YYYYMMDD dates are converted, with 0 as NULL and the company (CONO) filter is in place.

```sql
-- ============================================================
-- Table  : FGLEDG — The general ledger - one row per voucher line, with the accounting date, accounting-dimension string, and amounts; the voucher is identified by division, fiscal year, voucher series, and voucher number, and carries one or more lines below that key; every subledger posting lands here
-- Purpose: Column-selected read of FGLEDG — auto-generated from field metadata
-- Grain  : Transaction-grain — finer than company (CONO) + EGDIVI + EGYEA4 + EGVSER + EGVONO; the full row key is not yet cataloged (see the table description)
-- Notes  : Auto-generated skeleton for a prefixed physical M3 schema or a landing schema normalized to the prefixed names in this catalog. Raw Data Lake property names vary with the published object: map them through Data Catalog before running this SQL. Dates are numeric YYYYMMDD (0 = none, mapped to NULL). Audit columns (RGDT/RGTM/LMDT/CHNO/CHID) omitted — see the quirks guide.
-- ============================================================
SELECT
  f.EGCONO AS "Company",
  f.EGDIVI AS "Division the voucher posted in",
  f.EGYEA4 AS "Fiscal year",
  f.EGVSER AS "Voucher number series",
  f.EGVONO AS "Voucher number",
  f.EGJRNO AS "Journal number",
  CASE WHEN f.EGACDT = 0 THEN NULL ELSE TO_DATE(CAST(CAST(f.EGACDT AS BIGINT) AS STRING), 'yyyyMMdd') END AS "Accounting date",  -- YYYYMMDD, 0 → NULL
  f.EGAIT1 AS "Accounting dimension 1 - the account, first of the seven accounting dimensions; dimensions 2–7 below carry the configurable analysis slices",
  f.EGACAM AS "Amount in local currency, signed",
  f.EGCUAM AS "Amount in transaction currency, signed",
  f.EGAIT2 AS "Accounting dimension 2 - one of the six configurable analysis slices alongside the account (AIT1)",
  f.EGAIT3 AS "Accounting dimension 3 - configurable analysis slice",
  f.EGAIT4 AS "Accounting dimension 4 - configurable analysis slice",
  f.EGAIT5 AS "Accounting dimension 5 - configurable analysis slice",
  f.EGAIT6 AS "Accounting dimension 6 - configurable analysis slice",
  f.EGAIT7 AS "Accounting dimension 7 - configurable analysis slice"
FROM <catalog>.<schema>.FGLEDG f
WHERE
  f.EGCONO = <company>
  -- AND f.EGDIVI = '<DIVI>'
  -- AND f.EGACDT >= <DATE_FROM>  -- yyyyMMdd numeric
  -- AND f.EGACDT <= <DATE_TO>  -- yyyyMMdd numeric
ORDER BY f.EGYEA4;
```

## Relationships

Diagram of 1-hop neighbors — join details below. CSYTAB decode edges are highlighted; they’re the joins newcomers most often get wrong.

### Join details

- [FSLEDG](/resources/m3-reference/tables/fsledg)→FGLEDG · foreign key · N:M
  `-- Uses this catalog's prefixed M3 column names; map raw Data Lake properties through Data Catalog first. ON FSLEDG.ESVONO = FGLEDG.EGVONO AND FSLEDG.ESDIVI = FGLEDG.EGDIVI AND FSLEDG.ESYEA4 = FGLEDG.EGYEA4 AND FSLEDG.ESVSER = FGLEDG.EGVSER AND FSLEDG.ESCONO = FGLEDG.EGCONO`
- [FPLEDG](/resources/m3-reference/tables/fpledg)→FGLEDG · foreign key · N:M
  `-- Uses this catalog's prefixed M3 column names; map raw Data Lake properties through Data Catalog first. ON FPLEDG.EPVONO = FGLEDG.EGVONO AND FPLEDG.EPDIVI = FGLEDG.EGDIVI AND FPLEDG.EPYEA4 = FGLEDG.EGYEA4 AND FPLEDG.EPVSER = FGLEDG.EGVSER AND FPLEDG.EPCONO = FGLEDG.EGCONO`

## Programs That Use This Table

- [GLS200 — Voucher display - the general ledger inquiry over the FGLEDG voucher lines](/resources/m3-reference/programs/gls200)
  Primary source · Interactive
