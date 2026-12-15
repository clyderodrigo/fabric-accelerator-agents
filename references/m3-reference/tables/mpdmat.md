# MPDMAT - Product structure materials

**Prefix:** PM · **Data class:** master · **Module:** Manufacturing · **Scope:** Company-partitioned (CONO) · **Header:** MPDHED

Source: https://summit-bi.com/resources/m3-reference/tables/mpdmat · Verified: September 2026

Product structure materials - one row per component in a product structure, with the quantity consumed per unit produced; the design-time counterpart of MWOMAT, joined to its header by PRNO + STRT

**Notes:** Operations live in MPDOPE, whose column prefix is not yet verified - it joins the catalog in a later wave.

## Header & line

MPDMAT lines join back to their header MPDHED — and the CONO — so a line never fans out across companies.

## Fields

7 fields · 5 key

| Physical column | Alias | Key | Description |
|---|---|---|---|
| PMCONO | CONO | K | Company |
| PMFACI | FACI | K | Facility |
| PMPRNO | PRNO | K | Product the structure builds |
| PMSTRT | STRT | K | Structure type |
| PMMSEQ | MSEQ | K | Material sequence number within the structure |
| PMMTNO | MTNO |  | Component item - joins to the item master on ITNO |
| PMCNQT | CNQT |  | Quantity of the component consumed per unit produced |

Field provenance: hand-curated.

## Boilerplate SQL

Starting point for reading MPDMAT on Databricks: the company (CONO) filter is in place.

```sql
-- ============================================================
-- Table  : MPDMAT — Product structure materials - one row per component in a product structure, with the quantity consumed per unit produced; the design-time counterpart of MWOMAT, joined to its header by PRNO + STRT
-- Purpose: Column-selected read of MPDMAT — auto-generated from field metadata
-- Grain  : One row per company (CONO) + PMFACI + PMPRNO + PMSTRT + PMMSEQ
-- Notes  : Auto-generated skeleton for a prefixed physical M3 schema or a landing schema normalized to the prefixed names in this catalog. Raw Data Lake property names vary with the published object: map them through Data Catalog before running this SQL. Audit columns (RGDT/RGTM/LMDT/CHNO/CHID) omitted — see the quirks guide.
-- ============================================================
SELECT
  m.PMCONO AS "Company",
  m.PMFACI AS "Facility",
  m.PMPRNO AS "Product the structure builds",
  m.PMSTRT AS "Structure type",
  m.PMMSEQ AS "Material sequence number within the structure",
  m.PMMTNO AS "Component item - joins to the item master on ITNO",
  m.PMCNQT AS "Quantity of the component consumed per unit produced"
FROM <catalog>.<schema>.MPDMAT m
WHERE
  m.PMCONO = <company>
  -- AND m.PMFACI = '<FACI>'
ORDER BY m.PMFACI;
```

## Relationships

Diagram of 1-hop neighbors — join details below. CSYTAB decode edges are highlighted; they’re the joins newcomers most often get wrong.

### Join details

- MPDHED → MPDMAT header line · 1:N
  `-- Uses this catalog's prefixed M3 column names; map raw Data Lake properties through Data Catalog first. ON MPDHED.PHPRNO = MPDMAT.PMPRNO AND MPDHED.PHFACI = MPDMAT.PMFACI AND MPDHED.PHSTRT = MPDMAT.PMSTRT AND MPDHED.PHCONO = MPDMAT.PMCONO`

## Programs That Use This Table

- **PDS002** - Product structure materials and operations - connects components to a structure, writing the MPDMAT lines under their MPDHED header (Primary source; Interactive)
