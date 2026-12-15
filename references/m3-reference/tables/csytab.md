# CSYTAB - The generic system code table

**Prefix: CT · Data class: codes · Module: Foundation · Scope: Division-level, Company-partitioned (CONO)**

Source: https://summit-bi.com/resources/m3-reference/tables/csytab · Verified: September 2026

The generic system code table - hundreds of logical code tables share this one physical table, separated by the STCO constant; a code field elsewhere decodes here by matching its value against STKY under the right STCO (M3's analog of JDE's UDC table)

## Notes
Language-dependent texts repeat per LNCD language code - filter to one language or names multiply. Division-level overrides repeat per DIVI; blank DIVI rows are the company-level defaults.

## Fields

8 fields · 5 key

| Key | Field | Alias | Description | Type | Length | Flags |
|----|----|----|----|----|----|----|
| Key | CTCONO | CONO | Company | numeric |  |  |
| Key | CTDIVI | DIVI | Division - blank rows hold the company-level defaults | alphanumeric |  |  |
| Key | CTSTCO | STCO | Constant naming the logical code table this row belongs to - the discriminator that splits CSYTAB into hundreds of code tables | alphanumeric |  |  |
| Key | CTSTKY | STKY | Code key - the value coded fields elsewhere match against | alphanumeric |  |  |
| Key | CTLNCD | LNCD | Language code - texts repeat per language; filter to one or names multiply | alphanumeric |  |  |
|  | CTTX40 | TX40 | Description (40 characters) - the text a decode join selects | alphanumeric | 40 |  |
|  | CTTX15 | TX15 | Short description (15 characters) | alphanumeric | 15 |  |
|  | CTPARM | PARM | Parameter string - some code tables pack extra attributes here, positionally | alphanumeric |  |  |

Field provenance: hand-curated.

## Boilerplate SQL

Starting point for reading CSYTAB on Databricks: the company (CONO) filter is in place.

```sql
-- ============================================================
-- Table  : CSYTAB — The generic system code table - hundreds of logical code tables share this one physical table, separated by the STCO constant; a code field elsewhere decodes here by matching its value against STKY under the right STCO (M3's analog of JDE's UDC table)
-- Purpose: Column-selected read of CSYTAB — auto-generated from field metadata
-- Grain  : One row per company (CONO) + CTDIVI + CTSTCO + CTSTKY + CTLNCD
-- Notes  : Auto-generated skeleton for a prefixed physical M3 schema or a landing schema normalized to the prefixed names in this catalog. Raw Data Lake property names vary with the published object: map them through Data Catalog before running this SQL. Audit columns (RGDT/RGTM/LMDT/CHNO/CHID) omitted — see the quirks guide.
-- ============================================================
SELECT
  ct.CTCONO AS "Company",
  ct.CTDIVI AS "Division - blank rows hold the company-level defaults",
  ct.CTSTCO AS "Constant naming the logical code table this row belongs to - the discriminator that splits CSYTAB into hundreds of code tables",
  ct.CTSTKY AS "Code key - the value coded fields elsewhere match against",
  ct.CTLNCD AS "Language code - texts repeat per language; filter to one or names multiply",
  ct.CTTX40 AS "Description (40 characters) - the text a decode join selects",
  ct.CTTX15 AS "Short description (15 characters)",
  ct.CTPARM AS "Parameter string - some code tables pack extra attributes here, positionally"
FROM <catalog>.<schema>.CSYTAB ct
WHERE
  ct.CTCONO = <company>
  -- AND ct.CTDIVI = '<DIVI>'
  -- AND ct.CTSTCO = '<STCO>'
  -- AND ct.CTSTKY = '<STKY>'
  -- AND ct.CTLNCD = '<LNCD>'
ORDER BY ct.CTSTCO;
```

## Relationships

Diagram of 1-hop neighbors — join details below. CSYTAB decode edges are highlighted; they’re the joins newcomers most often get wrong.

## Programs That Use This Table

- [CRS100 — Salesperson maintenance - 'Salesperson. Open', where the sales representatives assigned to customers, quotations, and order lines are defined; one of the basic-data programs a company sets up before customer orders can be entered and invoiced](/resources/m3-reference/programs/crs100)
  Primary source · Interactive
- [CRS175MI — Generic code-table API - GetGeneralCode reads CSYTAB code texts and parameters programmatically](/resources/m3-reference/programs/crs175mi)
  Primary source · API
