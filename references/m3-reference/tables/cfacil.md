# CFACIL - The facility master

**Prefix: CF · Data class: master · Module: Foundation · Scope: Division-level, Company-partitioned (CONO)**

Source: https://summit-bi.com/resources/m3-reference/tables/cfacil · Verified: September 2026

The facility master - one row per facility (the costing/manufacturing level between division and warehouse), with its name and division; warehouses and orders reference it by FACI

## Fields

4 fields · 2 key

| Key | Field | Alias | Description | Type | Length | Flags |
|----|----|----|----|----|----|----|
| Key | CFCONO | CONO | Company | numeric |  |  |
| Key | CFFACI | FACI | Facility - the code warehouses and orders carry | alphanumeric |  |  |
|  | CFFACN | FACN | Facility name | alphanumeric |  |  |
|  | CFDIVI | DIVI | Division the facility belongs to | alphanumeric |  |  |

Field provenance: hand-curated.

## Boilerplate SQL

Starting point for reading CFACIL on Databricks: the company (CONO) filter is in place.

```sql
-- ============================================================
-- Table  : CFACIL — The facility master - one row per facility (the costing/manufacturing level between division and warehouse), with its name and division; warehouses and orders reference it by FACI
-- Purpose: Column-selected read of CFACIL — auto-generated from field metadata
-- Grain  : One row per company (CONO) + CFFACI
-- Notes  : Auto-generated skeleton for a prefixed physical M3 schema or a landing schema normalized to the prefixed names in this catalog. Raw Data Lake property names vary with the published object: map them through Data Catalog before running this SQL. Audit columns (RGDT/RGTM/LMDT/CHNO/CHID) omitted — see the quirks guide.
-- ============================================================
SELECT
  c.CFCONO AS "Company",
  c.CFFACI AS "Facility - the code warehouses and orders carry",
  c.CFFACN AS "Facility name",
  c.CFDIVI AS "Division the facility belongs to"
FROM <catalog>.<schema>.CFACIL c
WHERE
  c.CFCONO = <company>
  -- AND c.CFDIVI = '<DIVI>'
  -- AND c.CFFACI = '<FACI>'
ORDER BY c.CFFACI;
```

## Relationships

Diagram of 1-hop neighbors — join details below. CSYTAB decode edges are highlighted; they’re the joins newcomers most often get wrong.

### Join details

- [MITFAC](/resources/m3-reference/tables/mitfac)→CFACIL · foreign key · N:1
  `-- Uses this catalog's prefixed M3 column names; map raw Data Lake properties through Data Catalog first. ON MITFAC.M9FACI = CFACIL.CFFACI AND MITFAC.M9CONO = CFACIL.CFCONO`
- [MWOHED](/resources/m3-reference/tables/mwohed)→CFACIL · foreign key · N:1
  `-- Uses this catalog's prefixed M3 column names; map raw Data Lake properties through Data Catalog first. ON MWOHED.VHFACI = CFACIL.CFFACI AND MWOHED.VHCONO = CFACIL.CFCONO`
- [MITWHL](/resources/m3-reference/tables/mitwhl)→CFACIL · foreign key · N:1
  `-- Uses this catalog's prefixed M3 column names; map raw Data Lake properties through Data Catalog first. ON MITWHL.MWFACI = CFACIL.CFFACI AND MITWHL.MWCONO = CFACIL.CFCONO`
- [OOHEAD](/resources/m3-reference/tables/oohead)→CFACIL · foreign key · N:1
  `-- Uses this catalog's prefixed M3 column names; map raw Data Lake properties through Data Catalog first. ON OOHEAD.OAFACI = CFACIL.CFFACI AND OOHEAD.OACONO = CFACIL.CFCONO`
- CFACIL→[CMNDIV](/resources/m3-reference/tables/cmndiv) · foreign key · N:1
  `-- Uses this catalog's prefixed M3 column names; map raw Data Lake properties through Data Catalog first. ON CFACIL.CFDIVI = CMNDIV.CCDIVI AND CFACIL.CFCONO = CMNDIV.CCCONO`

## Programs That Use This Table

- [CRS008 — Facility maintenance - where the CFACIL facilities are opened and configured](/resources/m3-reference/programs/crs008)
  Primary source · Interactive
