# MWOMAT - Manufacturing order materials

**Prefix:** VM · **Data class:** transaction · **Module:** Manufacturing · **Scope:** Company-partitioned (CONO) · **Header:** MWOHED

Source: https://summit-bi.com/resources/m3-reference/tables/mwomat · Verified: September 2026

Manufacturing order materials - one row per component line on an order, with required and reported quantities; copied from the product structure at order creation and then consumed against, joined to its header by MFNO

## Header & line

MWOMAT lines join back to their header MWOHED — and the CONO — so a line never fans out across companies.

## Fields

8 fields · 4 key

| Physical column | Alias | Key | Description |
|---|---|---|---|
| VMCONO | CONO | K | Company |
| VMFACI | FACI | K | Facility |
| VMMFNO | MFNO | K | Manufacturing order number |
| VMMSEQ | MSEQ | K | Material sequence number within the order |
| VMMTNO | MTNO |  | Component item consumed - joins to the item master on ITNO |
| VMREQT | REQT |  | Required quantity of the component for the order |
| VMRPQT | RPQT |  | Reported (issued) quantity of the component so far |
| VMWHLO | WHLO |  | Warehouse the component is issued from |

Field provenance: hand-curated.

## Boilerplate SQL

Starting point for reading MWOMAT on Databricks: the company (CONO) filter is in place.

```sql
-- ============================================================
-- Table  : MWOMAT — Manufacturing order materials - one row per component line on an order, with required and reported quantities; copied from the product structure at order creation and then consumed against, joined to its header by MFNO
-- Purpose: Column-selected read of MWOMAT — auto-generated from field metadata
-- Grain  : One row per company (CONO) + VMFACI + VMMFNO + VMMSEQ
-- Notes  : Auto-generated skeleton for a prefixed physical M3 schema or a landing schema normalized to the prefixed names in this catalog. Raw Data Lake property names vary with the published object: map them through Data Catalog before running this SQL. Audit columns (RGDT/RGTM/LMDT/CHNO/CHID) omitted — see the quirks guide.
-- ============================================================
SELECT
  m.VMCONO AS "Company",
  m.VMFACI AS "Facility",
  m.VMMFNO AS "Manufacturing order number",
  m.VMMSEQ AS "Material sequence number within the order",
  m.VMMTNO AS "Component item consumed - joins to the item master on ITNO",
  m.VMREQT AS "Required quantity of the component for the order",
  m.VMRPQT AS "Reported (issued) quantity of the component so far",
  m.VMWHLO AS "Warehouse the component is issued from"
FROM <catalog>.<schema>.MWOMAT m
WHERE
  m.VMCONO = <company>
  -- AND m.VMFACI = '<FACI>'
  -- AND m.VMMFNO = '<MFNO>'
ORDER BY m.VMFACI;
```

## Relationships

Diagram of 1-hop neighbors — join details below. CSYTAB decode edges are highlighted; they’re the joins newcomers most often get wrong.

### Join details

- MWOHED → MWOMAT header line · 1:N
  `-- Uses this catalog's prefixed M3 column names; map raw Data Lake properties through Data Catalog first. ON MWOHED.VHMFNO = MWOMAT.VMMFNO AND MWOHED.VHFACI = MWOMAT.VMFACI AND MWOHED.VHCONO = MWOMAT.VMCONO`

## Programs That Use This Table

- **PMS100** - Manufacturing order maintenance - where MWOHED orders are opened, rescheduled, and managed through their status ladder (Interactive)
- **PMS100MI** - Manufacturing order API - creates, deletes, and reads manufacturing orders programmatically (API)
