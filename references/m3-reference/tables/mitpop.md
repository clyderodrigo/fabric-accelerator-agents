# MITPOP - Item aliases

**Prefix:** MP · **Data class:** master · **Module:** Items & Product Data · **Scope:** Company-partitioned (CONO) · **Parent:** MITMAS

Source: https://summit-bi.com/resources/m3-reference/tables/mitpop · Verified: September 2026

Item aliases - one row per alias type, qualifier, and alias number, mapping external identities (customer or supplier item numbers, barcodes) to the internal ITNO; the lookup behind alias-based item search

## What the badges mean

- **Prefix: MM** - the table's 2-character physical-column prefix (e.g. MM on MITMAS) — every field alias on the table carries it. Join by matching aliases across tables, not full column names (see the quirks guide).
- **master (data class)** - what the table holds — master data, balances, transaction documents, code/reference tables, or history.
- **Shared across companies** - The table carries no CONO — rows aren't partitioned per company (see the quirks guide).
- **Division-level** - The table carries DIVI — rows are scoped below company to a division, one layer more granular than CONO alone (see the quirks guide).

In field listings, K marks a primary-key field.

## Parent & satellites

MITPOP is a satellite of MITMAS — many rows here per MITMAS row; join on ITNO plus the CONO (exact ON clause under Join details below).

## Fields

5 fields · 4 key

| Physical column | Alias | Key | Description |
|---|---|---|---|
| MPCONO | CONO | K | Company |
| MPALWT | ALWT | K | Alias category - what kind of external identity the alias is |
| MPALWQ | ALWQ | K | Alias qualifier - narrows the category, e.g. to a specific partner |
| MPPOPN | POPN | K | The alias number itself - the external item identity being mapped |
| MPITNO | ITNO | | Internal item number the alias resolves to |

Field provenance: hand-curated.

## Boilerplate SQL

Starting point for reading MITPOP on Databricks: the company (CONO) filter is in place. Set your Unity Catalog location, company, and filter values below; they're substituted into the SQL and the copy button.

```sql
-- ============================================================
-- Table  : MITPOP — Item aliases - one row per alias type, qualifier, and alias number, mapping external identities (customer or supplier item numbers, barcodes) to the internal ITNO; the lookup behind alias-based item search
-- Purpose: Column-selected read of MITPOP — auto-generated from field metadata
-- Grain  : One row per company (CONO) + MPALWT + MPALWQ + MPPOPN
-- Notes  : Auto-generated skeleton for a prefixed physical M3 schema or a landing schema normalized to the prefixed names in this catalog. Raw Data Lake property names vary with the published object: map them through Data Catalog before running this SQL. Audit columns (RGDT/RGTM/LMDT/CHNO/CHID) omitted — see the quirks guide.
-- ============================================================
SELECT
  m.MPCONO AS "Company",
  m.MPALWT AS "Alias category - what kind of external identity the alias is",
  m.MPALWQ AS "Alias qualifier - narrows the category, e.g. to a specific partner",
  m.MPPOPN AS "The alias number itself - the external item identity being mapped",
  m.MPITNO AS "Internal item number the alias resolves to"
FROM <catalog>.<schema>.MITPOP m
WHERE
  m.MPCONO = <company>
ORDER BY m.MPALWT;
```

Verified September 2026

## Relationships

Diagram of 1-hop neighbors — join details below. CSYTAB decode edges are highlighted; they're the joins newcomers most often get wrong.

### Join details

Each join below uses this catalog's prefixed M3 column names; map raw Data Lake properties through Data Catalog first.

- **MITPOP → MITMAS** (foreign key · N:1): `ON MITPOP.MPITNO = MITMAS.MMITNO AND MITPOP.MPCONO = MITMAS.MMCONO`

## Programs That Use This Table

- **MMS025MI** - Item alias API - lists the external item identities (customer and supplier item numbers, barcodes) that MITPOP maps to the internal ITNO. Primary source · API

## More Items & Product Data tables

- **MITAUN** - Alternate units of measure - one row per item, unit type, and alternate unit, carrying the conversion factor between the alternate unit and the item's basic unit; the table that answers 'how many eaches in a case'
- **MITFAC** - The item/facility record - one row per item and facility, where costing lives; the approved cost the facility values the item at sits here, between the company-wide item master and the warehouse-level balances
- **MITMAS** - The item master - one row per item per company, carrying the item's identity, status, grouping codes, basic unit of measure, and physical attributes; every balance, order line, and stock movement joins back to it on ITNO
