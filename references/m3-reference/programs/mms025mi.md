# MMS025MI - Item alias API - lists the external item identities (customer and supplier item numbers, barcodes) that MITPOP maps to the internal ITNO

**Module:** Items & Product Data · **Type:** API

Source: https://summit-bi.com/resources/m3-reference/programs/mms025mi · Verified: no date shown on page (retrieved 2026-12-13)

## Tables vs APIs

This MI API program works over the tables below. For analytics at scale, land the raw tables — the SQL further down reads them directly, joined on their keys and CONO.

## Notes

The verified transaction is LstAlias, named in Infor's published M3 Cross-BOD mapping; the API exposes more than this one.

## Boilerplate SQL

Databricks SQL

Starting point for reading the tables behind MMS025MI from landed data — the backing tables joined on their keys and CONO. Set your Unity Catalog location, company, and filter values below.

```sql
-- ============================================================
-- Program: MMS025MI — Item alias API - lists the external item identities (customer and supplier item numbers, barcodes) that MITPOP maps to the internal ITNO
-- Purpose: Read the tables behind API program MMS025MI — auto-generated from program-table-map
-- Grain  : One row per MITPOP record
-- Tables : MITPOP
-- Notes  : Auto-generated skeleton for a prefixed physical M3 schema or a landing schema normalized to the prefixed names in this catalog. Raw Data Lake property names vary with the published object: map them through Data Catalog before running this SQL. Dates are numeric YYYYMMDD (0 = none, mapped to NULL); all curated status values are decoded inline; company-partitioned tables are joined on CONO to prevent cross-company fan-out. Audit columns (RGDT/RGTM/LMDT/CHNO/CHID) omitted — see the quirks guide.
-- ============================================================
SELECT
  h.MPCONO AS "Company",
  h.MPALWT AS "Alias category - what kind of external identity the alias is",
  h.MPALWQ AS "Alias qualifier - narrows the category, e.g. to a specific partner",
  h.MPPOPN AS "The alias number itself - the external item identity being mapped",
  h.MPITNO AS "Internal item number the alias resolves to"
FROM <catalog>.<schema>.MITPOP h
WHERE
  h.MPCONO = <company>
ORDER BY h.MPALWT;

```

## Backing Tables

### Primary table

- MITPOP Item aliases - one row per alias type, qualifier, and alias number, mapping external identities (customer or supplier item numbers, barcodes) to the internal ITNO; the lookup behind alias-based item search

Prefix: MP · master
