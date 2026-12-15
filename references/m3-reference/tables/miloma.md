# MILOMA - The lot master

**Prefix: LM · Data class: master · Module: Inventory & Warehouse · Scope: Company-partitioned (CONO)**

Source: https://summit-bi.com/resources/m3-reference/tables/miloma · Verified: September 2026

The lot master - one row per item and lot (batch) number, carrying the lot's identity and life-cycle dates; location balances and allocations reference it by BANO

## Fields

5 fields · 3 key

| Key | Field | Alias | Description | Type | Length | Flags |
|----|----|----|----|----|----|----|
| Key | LMCONO | CONO | Company | numeric |  |  |
| Key | LMITNO | ITNO | Item number | alphanumeric |  |  |
| Key | LMBANO | BANO | Lot (batch) number - unique per item, not global | alphanumeric |  |  |
|  | LMEXPI | EXPI | Expiration date of the lot | numeric |  | [YMD](/resources/m3-reference/quirks#dates "Numeric YYYYMMDD date — 0 means 'no date', wrap to NULL (see the quirks guide)") |
|  | LMMFDT | MFDT | Manufacturing date of the lot | numeric |  | [YMD](/resources/m3-reference/quirks#dates "Numeric YYYYMMDD date — 0 means 'no date', wrap to NULL (see the quirks guide)") |

Field provenance: hand-curated.

## Boilerplate SQL

Starting point for reading MILOMA on Databricks: numeric YYYYMMDD dates are converted, with 0 as NULL and the company (CONO) filter is in place.

```sql
-- ============================================================
-- Table  : MILOMA — The lot master - one row per item and lot (batch) number, carrying the lot's identity and life-cycle dates; location balances and allocations reference it by BANO
-- Purpose: Column-selected read of MILOMA — auto-generated from field metadata
-- Grain  : One row per company (CONO) + LMITNO + LMBANO
-- Notes  : Auto-generated skeleton for a prefixed physical M3 schema or a landing schema normalized to the prefixed names in this catalog. Raw Data Lake property names vary with the published object: map them through Data Catalog before running this SQL. Dates are numeric YYYYMMDD (0 = none, mapped to NULL). Audit columns (RGDT/RGTM/LMDT/CHNO/CHID) omitted — see the quirks guide.
-- ============================================================
SELECT
  m.LMCONO AS "Company",
  m.LMITNO AS "Item number",
  m.LMBANO AS "Lot (batch) number - unique per item, not global",
  CASE WHEN m.LMEXPI = 0 THEN NULL ELSE TO_DATE(CAST(CAST(m.LMEXPI AS BIGINT) AS STRING), 'yyyyMMdd') END AS "Expiration date of the lot",  -- YYYYMMDD, 0 → NULL
  CASE WHEN m.LMMFDT = 0 THEN NULL ELSE TO_DATE(CAST(CAST(m.LMMFDT AS BIGINT) AS STRING), 'yyyyMMdd') END AS "Manufacturing date of the lot"  -- YYYYMMDD, 0 → NULL
FROM <catalog>.<schema>.MILOMA m
WHERE
  m.LMCONO = <company>
  -- AND m.LMITNO = '<ITNO>'
  -- AND m.LMBANO = '<BANO>'
ORDER BY m.LMITNO;
```

## Relationships

Diagram of 1-hop neighbors — join details below. CSYTAB decode edges are highlighted; they’re the joins newcomers most often get wrong.

### Join details

- MILOMA→[MITMAS](/resources/m3-reference/tables/mitmas) · foreign key · N:1
  `-- Uses this catalog's prefixed M3 column names; map raw Data Lake properties through Data Catalog first. ON MILOMA.LMITNO = MITMAS.MMITNO AND MILOMA.LMCONO = MITMAS.MMCONO`
- [MITLOC](/resources/m3-reference/tables/mitloc)→MILOMA · foreign key · N:1
  `-- Uses this catalog's prefixed M3 column names; map raw Data Lake properties through Data Catalog first. ON MITLOC.MLBANO = MILOMA.LMBANO AND MITLOC.MLITNO = MILOMA.LMITNO AND MITLOC.MLCONO = MILOMA.LMCONO`
- [MITALO](/resources/m3-reference/tables/mitalo)→MILOMA · foreign key · N:1
  `-- Uses this catalog's prefixed M3 column names; map raw Data Lake properties through Data Catalog first. ON MITALO.MQBANO = MILOMA.LMBANO AND MITALO.MQITNO = MILOMA.LMITNO AND MITALO.MQCONO = MILOMA.LMCONO`

## Programs That Use This Table

- [MMS850MI — Stock movement API - moves stock between locations programmatically, writing the MITLOC balances and their MITTRA transactions](/resources/m3-reference/programs/mms850mi)
  API
