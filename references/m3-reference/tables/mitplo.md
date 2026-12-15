# MITPLO - The material plan

**Prefix:** MO · **Data class:** transaction · **Module:** Planning · **Scope:** Company-partitioned (CONO)

Source: https://summit-bi.com/resources/m3-reference/tables/mitplo · Verified: September 2026

The material plan - one row per planned transaction (demand or supply) per item and warehouse, ordered by planning date; the table behind M3's material plan view and the starting point for supply/demand pegging analysis

## What the badges mean

- **Prefix: MM** - the table's 2-character physical-column prefix (e.g. MM on MITMAS) — every field alias on the table carries it. Join by matching aliases across tables, not full column names (see the quirks guide).
- **transaction (data class)** - what the table holds — master data, balances, transaction documents, code/reference tables, or history.
- **Shared across companies** - The table carries no CONO — rows aren't partitioned per company (see the quirks guide).
- **Division-level** - The table carries DIVI — rows are scoped below company to a division, one layer more granular than CONO alone (see the quirks guide).

In field listings, K marks a primary-key field.

## Fields

8 fields · 4 key

| Physical column | Alias | Key | Description |
|---|---|---|---|
| MOCONO | CONO | K | Company |
| MOWHLO | WHLO | K | Warehouse |
| MOITNO | ITNO | K | Item number |
| MOPLDT | PLDT | K | Planning date the transaction is scheduled on (flag: YMD) |
| MOORCA | ORCA | | Order category of the planned transaction (customer order, purchase order, manufacturing order…) |
| MORIDN | RIDN | | Order number behind the planned transaction |
| MORIDL | RIDL | | Order line number behind the planned transaction |
| MOTRQT | TRQT | | Planned quantity, signed by direction (demand negative, supply positive) |

Field provenance: hand-curated.

## Boilerplate SQL

Starting point for reading MITPLO on Databricks: numeric YYYYMMDD dates are converted, with 0 as NULL and the company (CONO) filter is in place. Set your Unity Catalog location, company, and filter values below; they're substituted into the SQL and the copy button.

```sql
-- ============================================================
-- Table  : MITPLO — The material plan - one row per planned transaction (demand or supply) per item and warehouse, ordered by planning date; the table behind M3's material plan view and the starting point for supply/demand pegging analysis
-- Purpose: Column-selected read of MITPLO — auto-generated from field metadata
-- Grain  : Transaction-grain — finer than company (CONO) + MOWHLO + MOITNO + MOPLDT; the full row key is not yet cataloged (see the table description)
-- Notes  : Auto-generated skeleton for a prefixed physical M3 schema or a landing schema normalized to the prefixed names in this catalog. Raw Data Lake property names vary with the published object: map them through Data Catalog before running this SQL. Dates are numeric YYYYMMDD (0 = none, mapped to NULL). Audit columns (RGDT/RGTM/LMDT/CHNO/CHID) omitted — see the quirks guide.
-- ============================================================
SELECT
  m.MOCONO AS "Company",
  m.MOWHLO AS "Warehouse",
  m.MOITNO AS "Item number",
  CASE WHEN m.MOPLDT = 0 THEN NULL ELSE TO_DATE(CAST(CAST(m.MOPLDT AS BIGINT) AS STRING), 'yyyyMMdd') END AS "Planning date the transaction is scheduled on",  -- YYYYMMDD, 0 → NULL
  m.MOORCA AS "Order category of the planned transaction (customer order, purchase order, manufacturing order…)",
  m.MORIDN AS "Order number behind the planned transaction",
  m.MORIDL AS "Order line number behind the planned transaction",
  m.MOTRQT AS "Planned quantity, signed by direction (demand negative, supply positive)"
FROM <catalog>.<schema>.MITPLO m
WHERE
  m.MOCONO = <company>
  -- AND m.MOWHLO = '<WHLO>'
  -- AND m.MOITNO = '<ITNO>'
  -- AND m.MOPLDT >= <DATE_FROM>  -- yyyyMMdd numeric
  -- AND m.MOPLDT <= <DATE_TO>  -- yyyyMMdd numeric
ORDER BY m.MOWHLO;
```

Verified September 2026

## Relationships

Diagram of 1-hop neighbors — join details below. CSYTAB decode edges are highlighted; they're the joins newcomers most often get wrong.

### Join details

Each join below uses this catalog's prefixed M3 column names; map raw Data Lake properties through Data Catalog first.

- **MITPLO → MITMAS** (foreign key · N:1): `ON MITPLO.MOITNO = MITMAS.MMITNO AND MITPLO.MOCONO = MITMAS.MMCONO`
- **MITPLO → MITWHL** (foreign key · N:1): `ON MITPLO.MOWHLO = MITWHL.MWWHLO AND MITPLO.MOCONO = MITWHL.MWCONO`

## Programs That Use This Table

- **MMS080** - Material plan - the per-item, per-warehouse view over MITPLO where planners work supply and demand. Primary source · Interactive
