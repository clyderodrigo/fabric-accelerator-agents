# Infor M3 Reference - Extracted Knowledge

Extracted from the Summit Analytics M3 reference: https://summit-bi.com/resources/m3-reference
Last verified on the source: September 2026. Extracted into this folder on 2026-12-13.

The source is a reference for landing Infor M3 data from the Infor Data Lake into a lakehouse. It covers 33 tables, 36 programs, 9 modules and 11 quirks. Table and program names, keys and extraction behaviour are authoritative only at source. The source itself says to verify before building on any claim.

## Contents

| Area | File |
|---|---|
| Scope, feeds, verification and sources | [README.md](README.md) (this file) |
| Quirks: 11 encoding and modelling traps, with Databricks SQL | [quirks.md](quirks.md) |
| Getting M3 into a lakehouse: Data Lake, Compass, incremental MERGE | [extraction.md](extraction.md) |
| Module map (9 functional areas) | [modules.md](modules.md) |
| Table catalogue (A-Z, 33 tables) | [tables/index.md](tables/index.md) |
| Program catalogue (A-Z, 36 programs) | [programs/index.md](programs/index.md) |

## Status

| Part | State |
|---|---|
| Overview, scope, sources | Extracted (this file) |
| Quirks (11) | Extracted, [quirks.md](quirks.md) |
| Extraction guide | Extracted, [extraction.md](extraction.md) |
| Modules (9) | Extracted, [modules.md](modules.md) |
| Table catalogue (33) | Extracted, [tables/index.md](tables/index.md) |
| Table detail pages (33) | Extracted to [tables/](tables/), one file per table, via curl |
| Program catalogue (36) | Extracted, [programs/index.md](programs/index.md) |
| Program detail pages (36) | Extracted to [programs/](programs/), one file per program, via curl |

Notes on the detail pages:

- Table field tables are not all in the same format. The 22 files for MITAUN through OOLINE, except the group A set, use Physical column | Alias | Key | Description and drop the site's Type, Length and Flags. The 11 group A files (CFACIL through MITALO) keep the site's own order (Key | Field | Alias | Description | Type | Length | Flags). Re-running the extraction on the 22 files would bring them to the same format if needed.
- Program pages have no field tables or read/write roles. They carry the description, Tables vs APIs, Boilerplate SQL and backing-table join details.
- Source pages show "Verified September 2026" on the table pages. Most program pages show no verification date and are marked that way.

## Scope

- **Scope:** the supply-chain core through to the finance ledgers it posts into: items, inventory, customer orders, deliveries, purchasing, manufacturing, planning and finance, plus the generic code-table foundation every module points back to. It leads with the objects an analyst reaches for most, not a full metadata dump.
- **Feeds:** the business-problem grid on the source draws on this reference for Inventory & Working Capital, Demand Planning & Forecasting, Customer Service & Fulfillment, Procurement & Supply, and Manufacturing & Production.
- **Two program kinds:** M3 exposes the same data through *interactive* programs (the names functional users know, e.g. MMS001, OIS100) and *MI API* programs (how integrators reach it, e.g. MMS200MI). The reference documents both on one axis, cross-linked, alongside the tables they read and write.
- **Verification:** field names, keys and structural facts are curated against Infor documentation. Status-ladder values ship only when verified, and every description is original wording.
- **Built for analytics:** relationships focus on the joins you will actually write: header/line pairs, shared-alias foreign keys, the CONO equality every cross-table join needs, and the CSYTAB decode hop.

## Frequently referenced tables

| Table | What it is |
|---|---|
| MITMAS | Item master, one row per item per company. Every balance, order line and movement joins back on ITNO. |
| MITBAL | Item/warehouse record: planning policy plus warehouse on-hand and allocated balances. |
| OOLINE | Customer order line, joined to its header by ORNO. |
| OOHEAD | Customer order header, with lowest and highest line status. |
| MITTRA | Stock transaction ledger, one row per inventory movement. |
| MPLINE | Purchase order line, joined to its header by PUNO. |
| OCUSMA | Customer master. |
| MITLOC | Location-level balance (item, warehouse, location, lot, receipt). Finest stock grain. |
| MPHEAD | Purchase order header. |
| CIDMAS | Supplier master, joined on SUNO. |

## Frequently used programs

| Program | Type | What it does |
|---|---|---|
| OIS100 | Interactive | Customer order entry. Writes OOHEAD/OOLINE. |
| MMS001 | Interactive | Item master maintenance. |
| OIS300 | Interactive | Customer order overview. |
| PPS200 | Interactive | Purchase order maintenance. Writes MPHEAD/MPLINE. |
| MMS200MI | MI API | Item API. |
| OIS100MI | MI API | Customer order API. |

## Modules

Nine functional areas, each with its tables and programs. See [modules.md](modules.md).

Items & Product Data, Inventory & Warehouse, Customer Orders, Deliveries, Purchasing, Manufacturing, Planning, Finance, Foundation.

## Sources and further reading

The source lists 26 references, grouped by provenance. Verify against these before building on a claim.

**Infor official**

- Infor Documentation, M3: https://docs.infor.com/
- Infor Data Fabric: https://www.infor.com/platform/data-insights/data-fabric
- Infor Data Fabric User Guide, variation handling: https://docs.infor.com/inforos/latest/en-us/useradminlib_cloud/datafabrug/gve1631199565990.html
- Infor Data Fabric User Guide, infor.include table function: https://docs.infor.com/inforos/latest/en-us/useradminlib_cloud/datafabrug/jzs1664797459181.html
- Infor Data Fabric, Stream Pipelines supported destinations: https://docs.infor.com/inforos/latest/en-us/useradminlib_cloud/datafabrug/qff1678808808540.html
- Infor Data Fabric, Stream Pipelines PostgreSQL destination: https://docs.infor.com/inforos/latest/en-us/useradminlib_cloud/datafabrug/nhc1678809334572.html
- Infor Data Fabric, Compass query processing: https://docs.infor.com/inforos/latest/en-us/useradminlib_cloud/datafabrug/vpn1631199571417.html
- Infor Data Fabric, Compass transactional mode: https://docs.infor.com/inforos/latest/en-us/useradminlib_cloud/datafabrug/fgd5690331933683.html
- Infor Data Fabric, Compass analytical mode: https://docs.infor.com/inforos/latest/en-us/useradminlib_cloud/datafabrug/kml4600878826951.html
- Infor Data Fabric, Configuring Compass query processing modes: https://docs.infor.com/inforos/latest/en-us/useradminlib_cloud/datafabrug/dxi5650745834563.html
- M3, Data Lake Publisher administration tasks: https://docs.infor.com/m3core/latest/en-us/useradminlib_cloud/m3cecoreag_cloud/zzc1562840394086.html
- M3 BE, Status: Customer Order Line: https://docs.infor.com/m3udi/16.x/en-us/m3beud/slsmgmths/snu1567548879451.html
- M3 BE, Status: Customer Order (header): https://docs.infor.com/m3udi/16.x/en-us/m3beud/slsmgmths/uzv1567548865138.html
- M3 BE, Item Status: https://docs.infor.com/m3udi/16.x/en-us/m3beud/manexechs/okj1567540475599.html
- M3 BE, Purchase Order: https://docs.infor.com/m3udi/16.x/en-us/m3beud/prochs/mhs1567542862206.html
- M3 BE, Goods Receiving Flow for Purchase Orders: https://docs.infor.com/m3udi/16.x/en-us/m3beud/prochs/pps350.html
- M3 BE, Create, Release, and Display Purchase Order: https://docs.infor.com/m3udi/16.x/en-us/m3beud/prochs/pps600.html
- M3 BE, Dispatch Handling: https://docs.infor.com/m3udi/16.x/en-us/m3beud/scexechs/nvv1567528610705.html
- M3 BE, Create Agreements with Supplier: https://docs.infor.com/m3udi/16.x/en-us/m3beud/prochs/pps535.html
- M3 BE, Display Stock Transaction History (MWS070): https://docs.infor.com/m3udi/16.x/en-us/m3beud/scexechs/mws070.html
- M3 BE, Display Item per Location: https://docs.infor.com/m3udi/16.x/en-us/m3beud/scexechs/ftg1567529067759.html
- M3 BE, Stock and Inventory Information: https://docs.infor.com/m3udi/16.x/en-us/m3beud/scexechs/mwp1567529581688.html
- M3 BE, Material Plan (MMS080): https://docs.infor.com/m3udi/16.x/en-us/m3beud/scplanhs/mms080.html
- Infor M3 Cross-BOD mapping (2023), PDF: https://d3bql97l1ytoxn.cloudfront.net/app_resources/421560/documentation/1376640_1696498390550_en-US.pdf

**Third-party / partner**

- Databricks, Infor Nexus & Databricks: https://www.databricks.com/blog/infor-nexus-databricks-data-intelligent-future-supply-chains
- Omnata, Infor Data Lake connector: https://docs.omnata.com/omnata-product-documentation/omnata-sync-for-snowflake/apps/infor_data_lake

## Legal

Maintained by Summit Analytics. The source states it is not affiliated with or endorsed by Infor. Infor, Infor M3 and Infor CloudSuite are trademarks of Infor and/or its affiliates. Reuse of the source content is governed by the source's Terms of Use (`/terms#using-the-content`).
