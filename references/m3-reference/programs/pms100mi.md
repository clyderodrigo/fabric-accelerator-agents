# PMS100MI - Manufacturing order API

**Module:** Manufacturing · **Type:** API

Source: https://summit-bi.com/resources/m3-reference/programs/pms100mi · Verified: no date shown on page (retrieved 2026-12-13)

Manufacturing order API - creates, deletes, and reads manufacturing orders programmatically

Tables vs APIs

This MI API program works over the tables below. For analytics at scale, land the raw tables — the SQL further down reads them directly, joined on their keys and CONO. [When to land tables vs call MI APIs →](https://summit-bi.com/resources/m3-reference/extract#tables-vs-apis)

Notes

Verified transactions include CrtMO, DltMO, SearchMO, and SelOrderHead, named in Infor's published M3 release notes; the API exposes more than these.

## Boilerplate SQL

Databricks SQL

Starting point for reading the tables behind PMS100MI from landed data — the backing tables joined on their keys and CONO. Set your Unity Catalog location, company, and filter values below.

```sql
-- ============================================================
-- Program: PMS100MI — Manufacturing order API - creates, deletes, and reads manufacturing orders programmatically
-- Purpose: Read the tables behind API program PMS100MI — auto-generated from program-table-map
-- Grain  : MWOHED × MWOMAT, MWOOPE — 1:N joins yield one row per line
-- Tables : MWOHED, MWOMAT, MWOOPE
-- Notes  : Auto-generated skeleton for a prefixed physical M3 schema or a landing schema normalized to the prefixed names in this catalog. Raw Data Lake property names vary with the published object: map them through Data Catalog before running this SQL. Dates are numeric YYYYMMDD (0 = none, mapped to NULL); all curated status values are decoded inline; company-partitioned tables are joined on CONO to prevent cross-company fan-out. Audit columns (RGDT/RGTM/LMDT/CHNO/CHID) omitted — see the quirks guide.
-- ============================================================
SELECT
  wo.VHCONO AS "Company",
  wo.VHFACI AS "Facility the order is manufactured in",
  wo.VHMFNO AS "Manufacturing order number",
  wo.VHWHST AS "Order status - the two-char ladder the order walks from creation through release, reporting, and completion",  -- status: decode wo.VHWHST against your configuration — see quirks guide #statuses
  wo.VHPRNO AS "Product being manufactured - joins to the item master on ITNO",
  m.VMMSEQ AS "Material sequence number within the order",
  m.VMMTNO AS "Component item consumed - joins to the item master on ITNO",
  m.VMREQT AS "Required quantity of the component for the order",
  mw.VOOPNO AS "Operation number within the order"
FROM <catalog>.<schema>.MWOHED wo
LEFT JOIN <catalog>.<schema>.MWOMAT m
  ON m.VMMFNO = wo.VHMFNO
 AND m.VMFACI = wo.VHFACI
 AND m.VMCONO = wo.VHCONO
LEFT JOIN <catalog>.<schema>.MWOOPE mw
  ON mw.VOMFNO = wo.VHMFNO
 AND mw.VOFACI = wo.VHFACI
 AND mw.VOCONO = wo.VHCONO
WHERE
  wo.VHCONO = <company>
ORDER BY wo.VHFACI;
```

## Backing Tables

How these tables connect — join details in the list below.

### Join details

- [MWOHED](https://summit-bi.com/resources/m3-reference/tables/mwohed) → [MWOMAT](https://summit-bi.com/resources/m3-reference/tables/mwomat) header line · 1:N

  ```sql
  -- Uses this catalog's prefixed M3 column names; map raw Data Lake properties through Data Catalog first.
  ON MWOHED.VHMFNO = MWOMAT.VMMFNO AND MWOHED.VHFACI = MWOMAT.VMFACI AND MWOHED.VHCONO = MWOMAT.VMCONO
  ```
- [MWOHED](https://summit-bi.com/resources/m3-reference/tables/mwohed) → [MWOOPE](https://summit-bi.com/resources/m3-reference/tables/mwoope) header line · 1:N

  ```sql
  -- Uses this catalog's prefixed M3 column names; map raw Data Lake properties through Data Catalog first.
  ON MWOHED.VHMFNO = MWOOPE.VOMFNO AND MWOHED.VHFACI = MWOOPE.VOFACI AND MWOHED.VHCONO = MWOOPE.VOCONO
  ```

### Primary table

- [MWOHED](https://summit-bi.com/resources/m3-reference/tables/mwohed) - The manufacturing order header - one row per order, carrying the product being made, its status ladder, ordered and completed quantities, and start/finish dates; the manufactured product number joins to the item master on ITNO · Prefix: VH · transaction

### Joined tables

- [MWOMAT](https://summit-bi.com/resources/m3-reference/tables/mwomat) - Manufacturing order materials - one row per component line on an order, with required and reported quantities; copied from the product structure at order creation and then consumed against, joined to its header by MFNO · Prefix: VM · transaction
- [MWOOPE](https://summit-bi.com/resources/m3-reference/tables/mwoope) - Manufacturing order operations - one row per operation step on an order with its work center; the grain for capacity and labor reporting, joined to its header by MFNO · Prefix: VO · transaction
