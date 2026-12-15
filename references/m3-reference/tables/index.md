# Infor M3 Tables - A-Z Catalogue

Source: https://summit-bi.com/resources/m3-reference/tables · 33 tables

**Badges**

- **Prefix:** the table's 2-character physical-column prefix (e.g. `MM` on `MITMAS`). Every field alias on the table carries it. Join by matching aliases across tables, not full column names (see [quirks](../quirks.md#1-column-prefixes--aliases)).
- **Data class:** master data, balances, transaction documents, code/reference tables, or history.
- **Shared across companies:** the table carries no `CONO`, so rows are not partitioned per company.
- **Division-level:** the table carries `DIVI`, so rows are scoped below company to a division.
- In field listings, **K** marks a primary-key field.

## C

| Table | Prefix | Class | Module | Description |
|---|---|---|---|---|
| [CFACIL](cfacil.md) | CF | master | foundation | The facility master: one row per facility (the costing/manufacturing level between division and warehouse), with its name and division. Warehouses and orders reference it by FACI. |
| [CIDMAS](cidmas.md) | ID | master | purchasing | The supplier master: one row per supplier per company with identity, status and name. Purchasing and supplier-ledger records join back on SUNO. |
| [CMNDIV](cmndiv.md) | CC | master | foundation | The division master: one row per division within a company. The DIVI that financial and divisional tables carry resolves here. |
| [CSYTAB](csytab.md) | CT | codes | foundation | The generic system code table. Hundreds of logical code tables share this one physical table, separated by the STCO constant. A code field elsewhere decodes here by matching its value against STKY under the right STCO (the source describes this as M3's analogue of JDE's UDC table). |

## F

| Table | Prefix | Class | Module | Description |
|---|---|---|---|---|
| [FGLEDG](fgledg.md) | EG | transaction | finance | The general ledger: one row per voucher line, with the accounting date, accounting-dimension string and amounts. The voucher is identified by division, fiscal year, voucher series and voucher number. Every subledger posting lands here. |
| [FPLEDG](fpledg.md) | EP | transaction | finance | The accounts payable ledger: one row per supplier invoice or payment transaction. Mirrors the receivable ledger on the payable side and joins to the general ledger through its voucher. |
| [FSLEDG](fsledg.md) | ES | transaction | finance | The accounts receivable ledger: one row per customer invoice or payment transaction, carrying the payer, invoice number, due date and amount. Joins to the general ledger through its voucher. |

## M

| Table | Prefix | Class | Module | Description |
|---|---|---|---|---|
| [MHDISH](mhdish.md) | OQ | transaction | deliveries | The delivery header: one row per delivery (inbound or outbound, discriminated by INOU), identified by the delivery index DLIX. The key is CONO + INOU + DLIX, because inbound and outbound deliveries share the number space. |
| [MHDISL](mhdisl.md) | UR | transaction | deliveries | The delivery line: one row per order line placed on a delivery, keyed by the delivery index and the order reference. Joined to its header by DLIX. |
| [MILOMA](miloma.md) | LM | master | inventory | The lot master: one row per item and lot (batch) number, carrying the lot's identity and life-cycle dates. Location balances and allocations reference it by BANO. |
| [MITALO](mitalo.md) | MQ | transaction | inventory | Allocations: one row per item, location and lot allocated to a specific order line. The bridge between order lines and MITLOC balances. |
| [MITAUN](mitaun.md) | MU | master | items | Alternate units of measure: one row per item, unit type and alternate unit, with the conversion factor to the item's basic unit. |
| [MITBAL](mitbal.md) | MB | balance | inventory | The item/warehouse record: one row per item and warehouse, pairing planning policy (safety stock, reorder point, lead time, main supplier) with warehouse-level on-hand and allocated balances. |
| [MITFAC](mitfac.md) | M9 | master | items | The item/facility record: one row per item and facility, where costing lives. The approved cost the facility values the item at sits here. |
| [MITLOC](mitloc.md) | ML | balance | inventory | The location-level balance: one row per item, warehouse, location, lot and receipt, holding physical on-hand at the finest grain M3 tracks. Warehouse-level figures in MITBAL are the roll-up of these rows. |
| [MITMAS](mitmas.md) | MM | master | items | The item master: one row per item per company, carrying identity, status, grouping codes, basic unit of measure and physical attributes. Every balance, order line and stock movement joins back on ITNO. |
| [MITPLO](mitplo.md) | MO | transaction | planning | The material plan: one row per planned transaction (demand or supply) per item and warehouse, ordered by planning date. Starting point for supply/demand pegging analysis. |
| [MITPOP](mitpop.md) | MP | master | items | Item aliases: one row per alias type, qualifier and alias number, mapping external identities (customer or supplier item numbers, barcodes) to the internal ITNO. |
| [MITTRA](mittra.md) | MT | transaction | inventory | The stock transaction ledger: one row per inventory movement (receipt, issue, transfer, adjustment) with its transaction type, quantity, date and the order reference that caused it. |
| [MITWHL](mitwhl.md) | MW | master | inventory | The warehouse master: one row per warehouse with its name, facility and warehouse type. The WHLO every balance and movement carries resolves here. |
| [MPAGRH](mpagrh.md) | AH | master | purchasing | The purchase agreement header: one row per supplier purchase agreement. The negotiated terms that purchase-order pricing draws from. |
| [MPDHED](mpdhed.md) | PH | master | manufacturing | The product structure header: one row per product and structure type per facility. The design-time recipe that manufacturing orders are created from. |
| [MPDMAT](mpdmat.md) | PM | master | manufacturing | Product structure materials: one row per component in a product structure, with the quantity consumed per unit produced. Joined to its header by PRNO + STRT. |
| [MPHEAD](mphead.md) | IA | transaction | purchasing | The purchase order header: one row per order, carrying supplier, order date, currency, receiving warehouse and the lowest/highest line status pair. |
| [MPLINE](mpline.md) | IB | transaction | purchasing | The purchase order line: one row per ordered item with quantity, price, planned delivery date and the lowest/highest line status pair. Joined to its header by PUNO. |
| [MWOHED](mwohed.md) | VH | transaction | manufacturing | The manufacturing order header: one row per order, carrying the product being made, its status ladder, ordered and completed quantities, and start/finish dates. |
| [MWOMAT](mwomat.md) | VM | transaction | manufacturing | Manufacturing order materials: one row per component line on an order, with required and reported quantities. Joined to its header by MFNO. |
| [MWOOPE](mwoope.md) | VO | transaction | manufacturing | Manufacturing order operations: one row per operation step on an order with its work centre. The grain for capacity and labour reporting. Joined to its header by MFNO. |

## O

| Table | Prefix | Class | Module | Description |
|---|---|---|---|---|
| [OCUSMA](ocusma.md) | OK | master | sales | The customer master: one row per customer per company, with name, address, country, currency, and the default payment, delivery and sales-rep terms new orders inherit. |
| [ODHEAD](odhead.md) | UA | transaction | deliveries | The invoiced-delivery header: one row per delivered and invoiced customer order delivery, with invoice number and date, payer and currency. Carries no direction column, so its DLIX join to MHDISH matches on the delivery index alone. |
| [ODLINE](odline.md) | UB | transaction | deliveries | The invoiced-delivery line: one row per invoiced order line per delivery, with invoiced quantity and price. The revenue-at-line grain of order-to-cash analytics. |
| [OOHEAD](oohead.md) | OA | transaction | sales | The customer order header: one row per order, carrying the customer, order type, dates and currency, plus the lowest and highest line status fields. |
| [OOLINE](ooline.md) | OB | transaction | sales | The customer order line: one row per ordered item with quantities across the ordered/delivered/invoiced flow, price, warehouse and planned delivery date. The core sell-side transaction, joined to its header by ORNO. |

## Notes on this catalogue

- The source tags each table with a module label. The module pages list MITAUN and MITFAC under Items & Product Data, and that assignment is used above.
- **Status:** all 33 per-table detail pages are in this folder. See [README](../README.md) for the column-order note.
