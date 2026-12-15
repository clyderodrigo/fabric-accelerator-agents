# FSLEDG - The accounts receivable ledger

**Prefix: ES · Data class: transaction · Module: Finance · Scope: Division-level, Company-partitioned (CONO)**

Source: https://summit-bi.com/resources/m3-reference/tables/fsledg · Verified: September 2026

The accounts receivable ledger - one row per customer invoice or payment transaction, carrying the payer, invoice number, due date, and amount; its voucher (division, fiscal year, series, number) can carry more than one such row, and joins it to the general ledger

## Fields

12 fields · 5 key

| Key | Field | Alias | Description | Type | Length | Flags |
|----|----|----|----|----|----|----|
| Key | ESCONO | CONO | Company | numeric |  |  |
| Key | ESDIVI | DIVI | Division | alphanumeric |  |  |
| Key | ESYEA4 | YEA4 | Fiscal year | numeric |  |  |
| Key | ESVSER | VSER | Voucher number series | alphanumeric |  |  |
| Key | ESVONO | VONO | Voucher number - the join back to the general ledger | numeric |  |  |
|  | ESJRNO | JRNO | Journal number | numeric |  |  |
|  | ESCUNO | CUNO | Customer the transaction belongs to | alphanumeric |  |  |
|  | ESPYNO | PYNO | Payer billed for the transaction | alphanumeric |  |  |
|  | ESCINO | CINO | Customer invoice number | alphanumeric |  |  |
|  | ESACDT | ACDT | Accounting date | numeric |  | [YMD](/resources/m3-reference/quirks#dates "Numeric YYYYMMDD date — 0 means 'no date', wrap to NULL (see the quirks guide)") |
|  | ESDUDT | DUDT | Due date - the basis of receivables aging | numeric |  | [YMD](/resources/m3-reference/quirks#dates "Numeric YYYYMMDD date — 0 means 'no date', wrap to NULL (see the quirks guide)") |
|  | ESCUAM | CUAM | Amount in transaction currency, signed | numeric |  |  |

Field provenance: hand-curated.

## Boilerplate SQL

Starting point for reading FSLEDG on Databricks: numeric YYYYMMDD dates are converted, with 0 as NULL and the company (CONO) filter is in place.

```sql
-- ============================================================
-- Table  : FSLEDG — The accounts receivable ledger - one row per customer invoice or payment transaction, carrying the payer, invoice number, due date, and amount; its voucher (division, fiscal year, series, number) can carry more than one such row, and joins it to the general ledger
-- Purpose: Column-selected read of FSLEDG — auto-generated from field metadata
-- Grain  : Transaction-grain — finer than company (CONO) + ESDIVI + ESYEA4 + ESVSER + ESVONO; the full row key is not yet cataloged (see the table description)
-- Notes  : Auto-generated skeleton for a prefixed physical M3 schema or a landing schema normalized to the prefixed names in this catalog. Raw Data Lake property names vary with the published object: map them through Data Catalog before running this SQL. Dates are numeric YYYYMMDD (0 = none, mapped to NULL). Audit columns (RGDT/RGTM/LMDT/CHNO/CHID) omitted — see the quirks guide.
-- ============================================================
SELECT
  f.ESCONO AS "Company",
  f.ESDIVI AS "Division",
  f.ESYEA4 AS "Fiscal year",
  f.ESVSER AS "Voucher number series",
  f.ESVONO AS "Voucher number - the join back to the general ledger",
  f.ESJRNO AS "Journal number",
  f.ESCUNO AS "Customer the transaction belongs to",
  f.ESPYNO AS "Payer billed for the transaction",
  f.ESCINO AS "Customer invoice number",
  CASE WHEN f.ESACDT = 0 THEN NULL ELSE TO_DATE(CAST(CAST(f.ESACDT AS BIGINT) AS STRING), 'yyyyMMdd') END AS "Accounting date",  -- YYYYMMDD, 0 → NULL
  CASE WHEN f.ESDUDT = 0 THEN NULL ELSE TO_DATE(CAST(CAST(f.ESDUDT AS BIGINT) AS STRING), 'yyyyMMdd') END AS "Due date - the basis of receivables aging",  -- YYYYMMDD, 0 → NULL
  f.ESCUAM AS "Amount in transaction currency, signed"
FROM <catalog>.<schema>.FSLEDG f
WHERE
  f.ESCONO = <company>
  -- AND f.ESDIVI = '<DIVI>'
  -- AND f.ESACDT >= <DATE_FROM>  -- yyyyMMdd numeric
  -- AND f.ESACDT <= <DATE_TO>  -- yyyyMMdd numeric
ORDER BY f.ESYEA4;
```

## Relationships

Diagram of 1-hop neighbors — join details below. CSYTAB decode edges are highlighted; they’re the joins newcomers most often get wrong.

### Join details

- FSLEDG→[FGLEDG](/resources/m3-reference/tables/fgledg) · foreign key · N:M
  `-- Uses this catalog's prefixed M3 column names; map raw Data Lake properties through Data Catalog first. ON FSLEDG.ESVONO = FGLEDG.EGVONO AND FSLEDG.ESDIVI = FGLEDG.EGDIVI AND FSLEDG.ESYEA4 = FGLEDG.EGYEA4 AND FSLEDG.ESVSER = FGLEDG.EGVSER AND FSLEDG.ESCONO = FGLEDG.EGCONO`
- FSLEDG→[OCUSMA](/resources/m3-reference/tables/ocusma) · foreign key · N:1
  `-- Uses this catalog's prefixed M3 column names; map raw Data Lake properties through Data Catalog first. ON FSLEDG.ESCUNO = OCUSMA.OKCUNO AND FSLEDG.ESCONO = OCUSMA.OKCONO`

## Programs That Use This Table

- [ARS200 — Accounts receivable display - the inquiry over the FSLEDG customer transactions](/resources/m3-reference/programs/ars200)
  Primary source · Interactive
