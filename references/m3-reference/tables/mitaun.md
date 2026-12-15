# MITAUN - Alternate units of measure

**Prefix:** MU · **Data class:** master · **Module:** Items & Product Data · **Scope:** Company-partitioned (CONO) · **Parent:** MITMAS

Source: https://summit-bi.com/resources/m3-reference/tables/mitaun · Verified: September 2026

Alternate units of measure - one row per item, unit type, and alternate unit, carrying the conversion factor between the alternate unit and the item's basic unit; the table that answers 'how many eaches in a case'

## What the badges mean

- **Prefix: MU** - the table's 2-character physical-column prefix (e.g. MM on MITMAS) — every field alias on the table carries it. Join by matching aliases across tables, not full column names (see the quirks guide).
- **master (data class)** - what the table holds — master data, balances, transaction documents, code/reference tables, or history.
- **Shared across companies** - The table carries no CONO — rows aren't partitioned per company (see the quirks guide).
- **Division-level** - The table carries DIVI — rows are scoped below company to a division, one layer more granular than CONO alone (see the quirks guide).

In field listings, K marks a primary-key field.

## Parent & satellites

MITAUN is a satellite of MITMAS — many rows here per MITMAS row; join on ITNO plus the CONO (exact ON clause under Join details below).

## Fields

6 fields · 4 key

| Physical column | Alias | Key | Description |
|---|---|---|---|
| MUCONO | CONO | K | Company |
| MUITNO | ITNO | K | Item number |
| MUAUTP | AUTP | K | Alternate unit type - which contexts (quantity, price) the alternate unit applies to |
| MUALUN | ALUN | K | Alternate unit of measure |
| MUCOFA | COFA | | Conversion factor between the alternate unit and the item's basic unit |
| MUDMCF | DMCF | | Conversion form - whether quantities multiply or divide by the factor when converting |

Field provenance: hand-curated.

## Boilerplate SQL

Starting point for reading MITAUN on Databricks: the company (CONO) filter is in place. Set your Unity Catalog location, company, and filter values below; they're substituted into the SQL and the copy button.

```sql
-- ============================================================
-- Table  : MITAUN — Alternate units of measure - one row per item, unit type, and alternate unit, carrying the conversion factor between the alternate unit and the item's basic unit; the table that answers 'how many eaches in a case'
-- Purpose: Column-selected read of MITAUN — auto-generated from field metadata
-- Grain  : One row per company (CONO) + MUITNO + MUAUTP + MUALUN
-- Notes  : Auto-generated skeleton for a prefixed physical M3 schema or a landing schema normalized to the prefixed names in this catalog. Raw Data Lake property names vary with the published object: map them through Data Catalog before running this SQL. Audit columns (RGDT/RGTM/LMDT/CHNO/CHID) omitted — see the quirks guide.
-- ============================================================
SELECT
  m.MUCONO AS "Company",
  m.MUITNO AS "Item number",
  m.MUAUTP AS "Alternate unit type - which contexts (quantity, price) the alternate unit applies to",
  m.MUALUN AS "Alternate unit of measure",
  m.MUCOFA AS "Conversion factor between the alternate unit and the item's basic unit",
  m.MUDMCF AS "Conversion form - whether quantities multiply or divide by the factor when converting"
FROM <catalog>.<schema>.MITAUN m
WHERE
  m.MUCONO = <company>
  -- AND m.MUITNO = '<ITNO>'
ORDER BY m.MUITNO;
```

Verified September 2026

## Relationships

Diagram of 1-hop neighbors — join details below. CSYTAB decode edges are highlighted; they're the joins newcomers most often get wrong.

### Join details

Each join below uses this catalog's prefixed M3 column names; map raw Data Lake properties through Data Catalog first.

- **MITAUN → MITMAS** (foreign key · N:1): `ON MITAUN.MUITNO = MITMAS.MMITNO AND MITAUN.MUCONO = MITMAS.MMCONO`

## Programs That Use This Table

No program mappings populated for this table yet.

## More Items & Product Data tables

- **MITFAC** - The item/facility record - one row per item and facility, where costing lives; the approved cost the facility values the item at sits here, between the company-wide item master and the warehouse-level balances
- **MITMAS** - The item master - one row per item per company, carrying the item's identity, status, grouping codes, basic unit of measure, and physical attributes; every balance, order line, and stock movement joins back to it on ITNO
- **MITPOP** - Item aliases - one row per alias type, qualifier, and alias number, mapping external identities (customer or supplier item numbers, barcodes) to the internal ITNO; the lookup behind alias-based item search
