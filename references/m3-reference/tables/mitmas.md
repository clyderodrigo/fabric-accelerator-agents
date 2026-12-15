# MITMAS - The item master

**Prefix:** MM · **Data class:** master · **Module:** Items & Product Data · **Scope:** Company-partitioned (CONO)

Source: https://summit-bi.com/resources/m3-reference/tables/mitmas · Verified: September 2026

The item master - one row per item per company, carrying the item's identity, status, grouping codes, basic unit of measure, and physical attributes; every balance, order line, and stock movement joins back to it on ITNO

## What the badges mean

- **Prefix: MM** - the table's 2-character physical-column prefix (e.g. MM on MITMAS) — every field alias on the table carries it. Join by matching aliases across tables, not full column names (see the quirks guide).
- **master (data class)** - what the table holds — master data, balances, transaction documents, code/reference tables, or history.
- **Shared across companies** - The table carries no CONO — rows aren't partitioned per company (see the quirks guide).
- **Division-level** - The table carries DIVI — rows are scoped below company to a division, one layer more granular than CONO alone (see the quirks guide).

In field listings, K marks a primary-key field.

## Parent & satellites

MITMAS is the parent master for MITFAC, MITAUN, MITPOP, and MITBAL — each carries many rows per MITMAS row at its own grain.

## Fields

14 fields · 2 key

| Physical column | Alias | Key | Description |
|---|---|---|---|
| MMCONO | CONO | K | Company |
| MMITNO | ITNO | K | Item number - the natural key every balance, order line, and movement joins on |
| MMSTAT | STAT | | Item status - a two-char lifecycle ladder from created through released to discontinued (flag: Status) |
| MMITDS | ITDS | | Item name (short description) |
| MMFUDS | FUDS | | Item description (full) |
| MMITTY | ITTY | | Item type - the code that controls how the item behaves across modules |
| MMITGR | ITGR | | Item group - the primary reporting and posting bucket for the item |
| MMITCL | ITCL | | Product group - a second classification slice alongside the item group |
| MMBUAR | BUAR | | Business area - the broadest reporting classification on the item |
| MMUNMS | UNMS | | Basic unit of measure - the unit balances and movements are stored in |
| MMNEWE | NEWE | | Net weight of one basic unit |
| MMGRWE | GRWE | | Gross weight of one basic unit |
| MMVOL3 | VOL3 | | Volume of one basic unit - with weight, the basis for load and freight math |
| MMRESP | RESP | | Responsible - the user accountable for the item's master data |

Field provenance: hand-curated.

## Boilerplate SQL

Starting point for reading MITMAS on Databricks: verified status ladders are decoded and the company (CONO) filter is in place. Set your Unity Catalog location, company, and filter values below; they're substituted into the SQL and the copy button.

```sql
-- ============================================================
-- Table  : MITMAS — The item master - one row per item per company, carrying the item's identity, status, grouping codes, basic unit of measure, and physical attributes; every balance, order line, and stock movement joins back to it on ITNO
-- Purpose: Column-selected read of MITMAS — auto-generated from field metadata
-- Grain  : One row per company (CONO) + MMITNO
-- Notes  : Auto-generated skeleton for a prefixed physical M3 schema or a landing schema normalized to the prefixed names in this catalog. Raw Data Lake property names vary with the published object: map them through Data Catalog before running this SQL. All curated status values are decoded inline. Audit columns (RGDT/RGTM/LMDT/CHNO/CHID) omitted — see the quirks guide.
-- ============================================================
SELECT
  im.MMCONO AS "Company",
  im.MMITNO AS "Item number - the natural key every balance, order line, and movement joins on",
  CASE im.MMSTAT WHEN '00' THEN 'Created, basic data incomplete' WHEN '05' THEN 'Basic data specified' WHEN '10' THEN 'Preliminarily released: purchasable, not usable' WHEN '15' THEN 'To be replaced by another item' WHEN '20' THEN 'Released' WHEN '30' THEN 'Alternate items exist' WHEN '50' THEN 'Use then discontinue' WHEN '80' THEN 'Discontinued: stock transactions still permitted' WHEN '90' THEN 'Discontinued: set manually' WHEN '99' THEN 'Discontinued through item-number change' ELSE im.MMSTAT END AS "Item status - a two-char lifecycle ladder from created through released to discontinued",  -- status: ITEM_STAT (all 10 curated values)
  im.MMITDS AS "Item name (short description)",
  im.MMFUDS AS "Item description (full)",
  im.MMITTY AS "Item type - the code that controls how the item behaves across modules",
  im.MMITGR AS "Item group - the primary reporting and posting bucket for the item",
  im.MMITCL AS "Product group - a second classification slice alongside the item group",
  im.MMBUAR AS "Business area - the broadest reporting classification on the item",
  im.MMUNMS AS "Basic unit of measure - the unit balances and movements are stored in",
  im.MMNEWE AS "Net weight of one basic unit",
  im.MMGRWE AS "Gross weight of one basic unit",
  im.MMVOL3 AS "Volume of one basic unit - with weight, the basis for load and freight math",
  im.MMRESP AS "Responsible - the user accountable for the item's master data"
FROM <catalog>.<schema>.MITMAS im
WHERE
  im.MMCONO = <company>
  -- AND im.MMITNO = '<ITNO>'
ORDER BY im.MMITNO;
```

Verified September 2026

## Relationships

Diagram of 1-hop neighbors — join details below. CSYTAB decode edges are highlighted; they're the joins newcomers most often get wrong.

### Join details

Each join below uses this catalog's prefixed M3 column names; map raw Data Lake properties through Data Catalog first.

- **MITBAL → MITMAS** (foreign key · N:1): `ON MITBAL.MBITNO = MITMAS.MMITNO AND MITBAL.MBCONO = MITMAS.MMCONO`
- **MITLOC → MITMAS** (foreign key · N:1): `ON MITLOC.MLITNO = MITMAS.MMITNO AND MITLOC.MLCONO = MITMAS.MMCONO`
- **MITTRA → MITMAS** (foreign key · N:1): `ON MITTRA.MTITNO = MITMAS.MMITNO AND MITTRA.MTCONO = MITMAS.MMCONO`
- **OOLINE → MITMAS** (foreign key · N:1): `ON OOLINE.OBITNO = MITMAS.MMITNO AND OOLINE.OBCONO = MITMAS.MMCONO`
- **MPLINE → MITMAS** (foreign key · N:1): `ON MPLINE.IBITNO = MITMAS.MMITNO AND MPLINE.IBCONO = MITMAS.MMCONO`
- **MITFAC → MITMAS** (foreign key · N:1): `ON MITFAC.M9ITNO = MITMAS.MMITNO AND MITFAC.M9CONO = MITMAS.MMCONO`
- **MITAUN → MITMAS** (foreign key · N:1): `ON MITAUN.MUITNO = MITMAS.MMITNO AND MITAUN.MUCONO = MITMAS.MMCONO`
- **MITPOP → MITMAS** (foreign key · N:1): `ON MITPOP.MPITNO = MITMAS.MMITNO AND MITPOP.MPCONO = MITMAS.MMCONO`
- **MILOMA → MITMAS** (foreign key · N:1): `ON MILOMA.LMITNO = MITMAS.MMITNO AND MILOMA.LMCONO = MITMAS.MMCONO`
- **MITALO → MITMAS** (foreign key · N:1): `ON MITALO.MQITNO = MITMAS.MMITNO AND MITALO.MQCONO = MITMAS.MMCONO`
- **ODLINE → MITMAS** (foreign key · N:1): `ON ODLINE.UBITNO = MITMAS.MMITNO AND ODLINE.UBCONO = MITMAS.MMCONO`
- **MITPLO → MITMAS** (foreign key · N:1): `ON MITPLO.MOITNO = MITMAS.MMITNO AND MITPLO.MOCONO = MITMAS.MMCONO`

## Programs That Use This Table

- **MMS001** - Item master maintenance - where items are created and their MITMAS attributes managed. Primary source · Interactive
- **MMS002** - Item/warehouse maintenance - connects items to warehouses and manages the MITBAL planning parameters. Interactive
- **MMS200MI** - Item API - reads and maintains items and their warehouse connections programmatically. Primary source · API

## More Items & Product Data tables

- **MITPOP** - Item aliases - one row per alias type, qualifier, and alias number, mapping external identities (customer or supplier item numbers, barcodes) to the internal ITNO; the lookup behind alias-based item search
- **MITAUN** - Alternate units of measure - one row per item, unit type, and alternate unit, carrying the conversion factor between the alternate unit and the item's basic unit; the table that answers 'how many eaches in a case'
- **MITFAC** - The item/facility record - one row per item and facility, where costing lives; the approved cost the facility values the item at sits here, between the company-wide item master and the warehouse-level balances
