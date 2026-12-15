# MWOOPE - Manufacturing order operations

**Prefix:** VO · **Data class:** transaction · **Module:** Manufacturing · **Scope:** Company-partitioned (CONO) · **Header:** MWOHED

Source: https://summit-bi.com/resources/m3-reference/tables/mwoope · Verified: September 2026

Manufacturing order operations - one row per operation step on an order with its work center; the grain for capacity and labor reporting, joined to its header by MFNO

## Header & line

MWOOPE lines join back to their header MWOHED — and the CONO — so a line never fans out across companies.

## Fields

5 fields · 4 key

| Physical column | Alias | Key | Description |
|---|---|---|---|
| VOCONO | CONO | K | Company |
| VOFACI | FACI | K | Facility |
| VOMFNO | MFNO | K | Manufacturing order number |
| VOOPNO | OPNO | K | Operation number within the order |
| VOPLGR | PLGR |  | Work center the operation runs at |

Field provenance: hand-curated.

## Boilerplate SQL

Starting point for reading MWOOPE on Databricks: the company (CONO) filter is in place.

```sql
-- ============================================================
-- Table  : MWOOPE — Manufacturing order operations - one row per operation step on an order with its work center; the grain for capacity and labor reporting, joined to its header by MFNO
-- Purpose: Column-selected read of MWOOPE — auto-generated from field metadata
-- Grain  : One row per company (CONO) + VOFACI + VOMFNO + VOOPNO
-- Notes  : Auto-generated skeleton for a prefixed physical M3 schema or a landing schema normalized to the prefixed names in this catalog. Raw Data Lake property names vary with the published object: map them through Data Catalog before running this SQL. Audit columns (RGDT/RGTM/LMDT/CHNO/CHID) omitted — see the quirks guide.
-- ============================================================
SELECT
  m.VOCONO AS "Company",
  m.VOFACI AS "Facility",
  m.VOMFNO AS "Manufacturing order number",
  m.VOOPNO AS "Operation number within the order",
  m.VOPLGR AS "Work center the operation runs at"
FROM <catalog>.<schema>.MWOOPE m
WHERE
  m.VOCONO = <company>
  -- AND m.VOFACI = '<FACI>'
  -- AND m.VOMFNO = '<MFNO>'
ORDER BY m.VOFACI;
```

## Relationships

Diagram of 1-hop neighbors — join details below. CSYTAB decode edges are highlighted; they’re the joins newcomers most often get wrong.

### Join details

- MWOHED → MWOOPE header line · 1:N
  `-- Uses this catalog's prefixed M3 column names; map raw Data Lake properties through Data Catalog first. ON MWOHED.VHMFNO = MWOOPE.VOMFNO AND MWOHED.VHFACI = MWOOPE.VOFACI AND MWOHED.VHCONO = MWOOPE.VOCONO`

## Programs That Use This Table

- **PMS100** - Manufacturing order maintenance - where MWOHED orders are opened, rescheduled, and managed through their status ladder (Interactive)
- **PMS100MI** - Manufacturing order API - creates, deletes, and reads manufacturing orders programmatically (API)
