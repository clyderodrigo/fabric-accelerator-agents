# CMNDIV - The division master

**Prefix: CC · Data class: master · Module: Foundation · Scope: Division-level, Company-partitioned (CONO)**

Source: https://summit-bi.com/resources/m3-reference/tables/cmndiv · Verified: September 2026

The division master - one row per division within a company; the DIVI that financial and divisional tables carry resolves here

## Fields

3 fields · 2 key

| Key | Field | Alias | Description | Type | Length | Flags |
|----|----|----|----|----|----|----|
| Key | CCCONO | CONO | Company | numeric |  |  |
| Key | CCDIVI | DIVI | Division - the code divisional and financial tables carry | alphanumeric |  |  |
|  | CCTX40 | TX40 | Division name | alphanumeric |  |  |

Field provenance: hand-curated.

## Boilerplate SQL

Starting point for reading CMNDIV on Databricks: the company (CONO) filter is in place.

```sql
-- ============================================================
-- Table  : CMNDIV — The division master - one row per division within a company; the DIVI that financial and divisional tables carry resolves here
-- Purpose: Column-selected read of CMNDIV — auto-generated from field metadata
-- Grain  : One row per company (CONO) + CCDIVI
-- Notes  : Auto-generated skeleton for a prefixed physical M3 schema or a landing schema normalized to the prefixed names in this catalog. Raw Data Lake property names vary with the published object: map them through Data Catalog before running this SQL. Audit columns (RGDT/RGTM/LMDT/CHNO/CHID) omitted — see the quirks guide.
-- ============================================================
SELECT
  c.CCCONO AS "Company",
  c.CCDIVI AS "Division - the code divisional and financial tables carry",
  c.CCTX40 AS "Division name"
FROM <catalog>.<schema>.CMNDIV c
WHERE
  c.CCCONO = <company>
  -- AND c.CCDIVI = '<DIVI>'
ORDER BY c.CCCONO;
```

## Relationships

Diagram of 1-hop neighbors — join details below. CSYTAB decode edges are highlighted; they’re the joins newcomers most often get wrong.

### Join details

- [CFACIL](/resources/m3-reference/tables/cfacil)→CMNDIV · foreign key · N:1
  `-- Uses this catalog's prefixed M3 column names; map raw Data Lake properties through Data Catalog first. ON CFACIL.CFDIVI = CMNDIV.CCDIVI AND CFACIL.CFCONO = CMNDIV.CCCONO`

## Programs That Use This Table

- [MNS100 — Company - connect division: where the CMNDIV divisions under a company are created and maintained](/resources/m3-reference/programs/mns100)
  Primary source · Interactive
