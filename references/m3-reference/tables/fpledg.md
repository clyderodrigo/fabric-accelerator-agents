# FPLEDG - The accounts payable ledger

**Prefix: EP · Data class: transaction · Module: Finance · Scope: Division-level, Company-partitioned (CONO)**

Source: https://summit-bi.com/resources/m3-reference/tables/fpledg · Verified: September 2026

The accounts payable ledger - one row per supplier invoice or payment transaction, mirroring the receivable ledger on the payable side; its voucher (division, fiscal year, series, number) can carry more than one such row, and joins it to the general ledger

## Fields

11 fields · 5 key

| Key | Field | Alias | Description | Type | Length | Flags |
|----|----|----|----|----|----|----|
| Key | EPCONO | CONO | Company | numeric |  |  |
| Key | EPDIVI | DIVI | Division | alphanumeric |  |  |
| Key | EPYEA4 | YEA4 | Fiscal year | numeric |  |  |
| Key | EPVSER | VSER | Voucher number series | alphanumeric |  |  |
| Key | EPVONO | VONO | Voucher number - the join back to the general ledger | numeric |  |  |
|  | EPJRNO | JRNO | Journal number | numeric |  |  |
|  | EPSUNO | SUNO | Supplier the transaction belongs to | alphanumeric |  |  |
|  | EPSINO | SINO | Supplier invoice number | alphanumeric |  |  |
|  | EPACDT | ACDT | Accounting date | numeric |  | [YMD](/resources/m3-reference/quirks#dates "Numeric YYYYMMDD date — 0 means 'no date', wrap to NULL (see the quirks guide)") |
|  | EPDUDT | DUDT | Due date - the basis of payables aging | numeric |  | [YMD](/resources/m3-reference/quirks#dates "Numeric YYYYMMDD date — 0 means 'no date', wrap to NULL (see the quirks guide)") |
|  | EPCUAM | CUAM | Amount in transaction currency, signed | numeric |  |  |

Field provenance: hand-curated.

## Boilerplate SQL

Starting point for reading FPLEDG on Databricks: numeric YYYYMMDD dates are converted, with 0 as NULL and the company (CONO) filter is in place.

```sql
-- ============================================================
-- Table  : FPLEDG — The accounts payable ledger - one row per supplier invoice or payment transaction, mirroring the receivable ledger on the payable side; its voucher (division, fiscal year, series, number) can carry more than one such row, and joins it to the general ledger
-- Purpose: Column-selected read of FPLEDG — auto-generated from field metadata
-- Grain  : Transaction-grain — finer than company (CONO) + EPDIVI + EPYEA4 + EPVSER + EPVONO; the full row key is not yet cataloged (see the table description)
-- Notes  : Auto-generated skeleton for a prefixed physical M3 schema or a landing schema normalized to the prefixed names in this catalog. Raw Data Lake property names vary with the published object: map them through Data Catalog before running this SQL. Dates are numeric YYYYMMDD (0 = none, mapped to NULL). Audit columns (RGDT/RGTM/LMDT/CHNO/CHID) omitted — see the quirks guide.
-- ============================================================
SELECT
  f.EPCONO AS "Company",
  f.EPDIVI AS "Division",
  f.EPYEA4 AS "Fiscal year",
  f.EPVSER AS "Voucher number series",
  f.EPVONO AS "Voucher number - the join back to the general ledger",
  f.EPJRNO AS "Journal number",
  f.EPSUNO AS "Supplier the transaction belongs to",
  f.EPSINO AS "Supplier invoice number",
  CASE WHEN f.EPACDT = 0 THEN NULL ELSE TO_DATE(CAST(CAST(f.EPACDT AS BIGINT) AS STRING), 'yyyyMMdd') END AS "Accounting date",  -- YYYYMMDD, 0 → NULL
  CASE WHEN f.EPDUDT = 0 THEN NULL ELSE TO_DATE(CAST(CAST(f.EPDUDT AS BIGINT) AS STRING), 'yyyyMMdd') END AS "Due date - the basis of payables aging",  -- YYYYMMDD, 0 → NULL
  f.EPCUAM AS "Amount in transaction currency, signed"
FROM <catalog>.<schema>.FPLEDG f
WHERE
  f.EPCONO = <company>
  -- AND f.EPDIVI = '<DIVI>'
  -- AND f.EPACDT >= <DATE_FROM>  -- yyyyMMdd numeric
  -- AND f.EPACDT <= <DATE_TO>  -- yyyyMMdd numeric
ORDER BY f.EPYEA4;
```

## Relationships

Diagram of 1-hop neighbors — join details below. CSYTAB decode edges are highlighted; they’re the joins newcomers most often get wrong.

### Join details

- FPLEDG→[FGLEDG](/resources/m3-reference/tables/fgledg) · foreign key · N:M
  `-- Uses this catalog's prefixed M3 column names; map raw Data Lake properties through Data Catalog first. ON FPLEDG.EPVONO = FGLEDG.EGVONO AND FPLEDG.EPDIVI = FGLEDG.EGDIVI AND FPLEDG.EPYEA4 = FGLEDG.EGYEA4 AND FPLEDG.EPVSER = FGLEDG.EGVSER AND FPLEDG.EPCONO = FGLEDG.EGCONO`
- FPLEDG→[CIDMAS](/resources/m3-reference/tables/cidmas) · foreign key · N:1
  `-- Uses this catalog's prefixed M3 column names; map raw Data Lake properties through Data Catalog first. ON FPLEDG.EPSUNO = CIDMAS.IDSUNO AND FPLEDG.EPCONO = CIDMAS.IDCONO`

## Programs That Use This Table

- [APS200 — Accounts payable display - the inquiry over the FPLEDG supplier transactions](/resources/m3-reference/programs/aps200)
  Primary source · Interactive
