# MPDHED - The product structure header

**Prefix:** PH · **Data class:** master · **Module:** Manufacturing · **Scope:** Company-partitioned (CONO)

Source: https://summit-bi.com/resources/m3-reference/tables/mpdhed · Verified: September 2026

The product structure header - one row per product and structure type per facility, the design-time recipe that manufacturing orders are created from

## What the badges mean

- **Prefix: MM** - the table's 2-character physical-column prefix (e.g. MM on MITMAS) — every field alias on the table carries it. Join by matching aliases across tables, not full column names (see the quirks guide).
- **master (data class)** - what the table holds — master data, balances, transaction documents, code/reference tables, or history.
- **Shared across companies** - The table carries no CONO — rows aren't partitioned per company (see the quirks guide).
- **Division-level** - The table carries DIVI — rows are scoped below company to a division, one layer more granular than CONO alone (see the quirks guide).

In field listings, K marks a primary-key field.

## Header & line

MPDHED is the header for its lines in MPDMAT.

## Fields

4 fields · 4 key

| Physical column | Alias | Key | Description |
|---|---|---|---|
| PHCONO | CONO | K | Company |
| PHFACI | FACI | K | Facility the structure is defined for |
| PHPRNO | PRNO | K | Product the structure builds - joins to the item master on ITNO |
| PHSTRT | STRT | K | Structure type - distinguishes parallel recipes for the same product |

Field provenance: hand-curated.

## Boilerplate SQL

Starting point for reading MPDHED on Databricks: the company (CONO) filter is in place. Set your Unity Catalog location, company, and filter values below; they're substituted into the SQL and the copy button.

```sql
-- ============================================================
-- Table  : MPDHED — The product structure header - one row per product and structure type per facility, the design-time recipe that manufacturing orders are created from
-- Purpose: Column-selected read of MPDHED — auto-generated from field metadata
-- Grain  : One row per company (CONO) + PHFACI + PHPRNO + PHSTRT
-- Notes  : Auto-generated skeleton for a prefixed physical M3 schema or a landing schema normalized to the prefixed names in this catalog. Raw Data Lake property names vary with the published object: map them through Data Catalog before running this SQL. Audit columns (RGDT/RGTM/LMDT/CHNO/CHID) omitted — see the quirks guide.
-- ============================================================
SELECT
  m.PHCONO AS "Company",
  m.PHFACI AS "Facility the structure is defined for",
  m.PHPRNO AS "Product the structure builds - joins to the item master on ITNO",
  m.PHSTRT AS "Structure type - distinguishes parallel recipes for the same product"
FROM <catalog>.<schema>.MPDHED m
WHERE
  m.PHCONO = <company>
  -- AND m.PHFACI = '<FACI>'
ORDER BY m.PHFACI;
```

Verified September 2026

## Relationships

Diagram of 1-hop neighbors — join details below. CSYTAB decode edges are highlighted; they're the joins newcomers most often get wrong.

### Join details

Each join below uses this catalog's prefixed M3 column names; map raw Data Lake properties through Data Catalog first.

- **MPDHED → MPDMAT** (header line · 1:N): `ON MPDHED.PHPRNO = MPDMAT.PMPRNO AND MPDHED.PHFACI = MPDMAT.PMFACI AND MPDHED.PHSTRT = MPDMAT.PMSTRT AND MPDHED.PHCONO = MPDMAT.PMCONO`

## Programs That Use This Table

- **PDS001** - Product structure maintenance - where the MPDHED design-time recipes are opened and created. Primary source · Interactive
- **PDS002** - Product structure materials and operations - connects components to a structure, writing the MPDMAT lines under their MPDHED header. Interactive

## More Manufacturing tables

- **MPDMAT** - Product structure materials - one row per component in a product structure, with the quantity consumed per unit produced; the design-time counterpart of MWOMAT, joined to its header by PRNO + STRT
- **MWOHED** - The manufacturing order header - one row per order, carrying the product being made, its status ladder, ordered and completed quantities, and start/finish dates; the manufactured product number joins to the item master on ITNO
- **MWOMAT** - Manufacturing order materials - one row per component line on an order, with required and reported quantities; copied from the product structure at order creation and then consumed against, joined to its header by MFNO
- **MWOOPE** - Manufacturing order operations - one row per operation step on an order with its work center; the grain for capacity and labor reporting, joined to its header by MFNO
