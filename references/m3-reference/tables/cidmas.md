# CIDMAS - The supplier master

**Prefix: ID · Data class: master · Module: Purchasing · Scope: Company-partitioned (CONO)**

Source: https://summit-bi.com/resources/m3-reference/tables/cidmas · Verified: September 2026

The supplier master - one row per supplier per company with identity, status, and name; purchasing and supplier-ledger records join back to it on SUNO

## Fields

4 fields · 2 key

| Key | Field | Alias | Description | Type | Length | Flags |
|----|----|----|----|----|----|----|
| Key | IDCONO | CONO | Company | numeric |  |  |
| Key | IDSUNO | SUNO | Supplier number - the natural key purchase orders join on | alphanumeric |  |  |
|  | IDSTAT | STAT | Supplier status - whether the supplier is active for new business | alphanumeric |  | [Status](/resources/m3-reference/quirks#statuses "Two-char status ladder (generally '00'…'99') with unverified rungs — decode against your configuration (see the quirks guide)") |
|  | IDSUNM | SUNM | Supplier name | alphanumeric |  |  |

Field provenance: hand-curated.

## Boilerplate SQL

Starting point for reading CIDMAS on Databricks: the company (CONO) filter is in place.

```sql
-- ============================================================
-- Table  : CIDMAS — The supplier master - one row per supplier per company with identity, status, and name; purchasing and supplier-ledger records join back to it on SUNO
-- Purpose: Column-selected read of CIDMAS — auto-generated from field metadata
-- Grain  : One row per company (CONO) + IDSUNO
-- Notes  : Auto-generated skeleton for a prefixed physical M3 schema or a landing schema normalized to the prefixed names in this catalog. Raw Data Lake property names vary with the published object: map them through Data Catalog before running this SQL. Audit columns (RGDT/RGTM/LMDT/CHNO/CHID) omitted — see the quirks guide.
-- ============================================================
SELECT
  s.IDCONO AS "Company",
  s.IDSUNO AS "Supplier number - the natural key purchase orders join on",
  s.IDSTAT AS "Supplier status - whether the supplier is active for new business",  -- status: decode s.IDSTAT against your configuration — see quirks guide #statuses
  s.IDSUNM AS "Supplier name"
FROM <catalog>.<schema>.CIDMAS s
WHERE
  s.IDCONO = <company>
  -- AND s.IDSUNO = '<SUNO>'
ORDER BY s.IDSUNO;
```

## Relationships

Diagram of 1-hop neighbors — join details below. CSYTAB decode edges are highlighted; they’re the joins newcomers most often get wrong.

### Join details

- [MITBAL](/resources/m3-reference/tables/mitbal)→CIDMAS · foreign key · N:1
  `-- Uses this catalog's prefixed M3 column names; map raw Data Lake properties through Data Catalog first. ON MITBAL.MBSUNO = CIDMAS.IDSUNO AND MITBAL.MBCONO = CIDMAS.IDCONO`
- [MPHEAD](/resources/m3-reference/tables/mphead)→CIDMAS · foreign key · N:1
  `-- Uses this catalog's prefixed M3 column names; map raw Data Lake properties through Data Catalog first. ON MPHEAD.IASUNO = CIDMAS.IDSUNO AND MPHEAD.IACONO = CIDMAS.IDCONO`
- [MPAGRH](/resources/m3-reference/tables/mpagrh)→CIDMAS · foreign key · N:1
  `-- Uses this catalog's prefixed M3 column names; map raw Data Lake properties through Data Catalog first. ON MPAGRH.AHSUNO = CIDMAS.IDSUNO AND MPAGRH.AHCONO = CIDMAS.IDCONO`
- [FPLEDG](/resources/m3-reference/tables/fpledg)→CIDMAS · foreign key · N:1
  `-- Uses this catalog's prefixed M3 column names; map raw Data Lake properties through Data Catalog first. ON FPLEDG.EPSUNO = CIDMAS.IDSUNO AND FPLEDG.EPCONO = CIDMAS.IDCONO`

## Programs That Use This Table

- [CRS620 — Supplier maintenance - where suppliers are created and their CIDMAS identity managed](/resources/m3-reference/programs/crs620)
  Primary source · Interactive
- [PPS200 — Purchase order maintenance - creates and maintains purchase orders, writing the MPHEAD/MPLINE pair](/resources/m3-reference/programs/pps200)
  Interactive
