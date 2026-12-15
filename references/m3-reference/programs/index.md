# Infor M3 Programs - A-Z Catalogue

Source: https://summit-bi.com/resources/m3-reference/programs · 36 programs

M3 exposes the same data through two program kinds, documented here on one axis:

- **Interactive:** the screens functional users name (e.g. OIS100, MMS001).
- **MI API:** the programs integrators call (e.g. MMS200MI, OIS100MI). Names end in `MI`.

**Frequently used:** OIS100 (sales), MMS001 (items), OIS300 (sales), PPS200 (purchasing), MMS200MI (items), OIS100MI (sales).

## A

| Program | Module | Type | Description |
|---|---|---|---|
| [APS200](aps200.md) | finance | Interactive | Accounts payable display: the inquiry over the FPLEDG supplier transactions. |
| [ARS200](ars200.md) | finance | Interactive | Accounts receivable display: the inquiry over the FSLEDG customer transactions. |

## C

| Program | Module | Type | Description |
|---|---|---|---|
| [CRS008](crs008.md) | foundation | Interactive | Facility maintenance: where the CFACIL facilities are opened and configured. |
| [CRS100](crs100.md) | sales | Interactive | Salesperson maintenance: where the sales representatives assigned to customers, quotations and order lines are defined. A basic-data programme set up before customer orders can be entered and invoiced. |
| [CRS175MI](crs175mi.md) | foundation | API | Generic code-table API. GetGeneralCode reads CSYTAB code texts and parameters programmatically. |
| [CRS610](crs610.md) | sales | Interactive | Customer maintenance: where customers are created and their OCUSMA terms managed. |
| [CRS610MI](crs610mi.md) | sales | API | Customer API: reads and maintains customers programmatically. |
| [CRS620](crs620.md) | purchasing | Interactive | Supplier maintenance: where suppliers are created and their CIDMAS identity managed. |

## G

| Program | Module | Type | Description |
|---|---|---|---|
| [GLS200](gls200.md) | finance | Interactive | Voucher display: the general ledger inquiry over the FGLEDG voucher lines. |

## M

| Program | Module | Type | Description |
|---|---|---|---|
| [MMS001](mms001.md) | items | Interactive | Item master maintenance: where items are created and their MITMAS attributes managed. |
| [MMS002](mms002.md) | inventory | Interactive | Item/warehouse maintenance: connects items to warehouses and manages the MITBAL planning parameters. |
| [MMS025MI](mms025mi.md) | items | API | Item alias API: lists the external item identities (customer and supplier item numbers, barcodes) that MITPOP maps to the internal ITNO. |
| [MMS060](mms060.md) | inventory | Interactive | Balance identity display: the inquiry over the MITLOC location-level balances. |
| [MMS080](mms080.md) | planning | Interactive | Material plan: the per-item, per-warehouse view over MITPLO where planners work supply and demand. |
| [MMS200MI](mms200mi.md) | items | API | Item API: reads and maintains items and their warehouse connections programmatically. |
| [MMS850MI](mms850mi.md) | inventory | API | Stock movement API: moves stock between locations programmatically, writing the MITLOC balances and their MITTRA transactions. |
| [MNS100](mns100.md) | foundation | Interactive | Company, connect division: where the CMNDIV divisions under a company are created and maintained. |
| [MWS068](mws068.md) | inventory | Interactive | Balance identity toolbox: the working view over the MITLOC balance identities (item, location, lot, receipt). |
| [MWS070](mws070.md) | inventory | Interactive | Stock transaction history: the display over the MITTRA ledger. |
| [MWS410](mws410.md) | deliveries | Interactive | Delivery toolbox: the delivery workbench where MHDISH deliveries are monitored and driven through picking and dispatch. |
| [MWS420](mws420.md) | deliveries | Interactive | Picking list report: confirms picking on the MHDISH/MHDISL deliveries and updates the on-hand behind them. |

## O

| Program | Module | Type | Description |
|---|---|---|---|
| [OIS100](ois100.md) | sales | Interactive | Customer order entry: creates and maintains customer orders, writing the OOHEAD/OOLINE pair. |
| [OIS100MI](ois100mi.md) | sales | API | Customer order API: creates, reads and maintains customer orders programmatically. |
| [OIS101](ois101.md) | sales | Interactive | Customer order line entry: the line-level screen reached from OIS100, where OOLINE rows under an OOHEAD header are entered and changed. |
| [OIS180](ois180.md) | deliveries | Interactive | Customer order invoice print: invoices delivered orders into ODHEAD/ODLINE. |
| [OIS300](ois300.md) | sales | Interactive | Customer order overview: the order-book view planners and customer service work from. |

## P

| Program | Module | Type | Description |
|---|---|---|---|
| [PDS001](pds001.md) | manufacturing | Interactive | Product structure maintenance: where the MPDHED design-time recipes are opened and created. |
| [PDS002](pds002.md) | manufacturing | Interactive | Product structure materials and operations: connects components to a structure, writing the MPDMAT lines under their MPDHED header. |
| [PMS100](pms100.md) | manufacturing | Interactive | Manufacturing order maintenance: where MWOHED orders are opened, rescheduled and managed through their status ladder. |
| [PMS100MI](pms100mi.md) | manufacturing | API | Manufacturing order API: creates, deletes and reads manufacturing orders programmatically. |
| [PPS100](pps100.md) | purchasing | Interactive | Purchase agreement maintenance: where supplier purchase agreements are created and maintained. The agreement file set is MPAGRH (header), MPAGRL (lines) and MPAGRP (prices), of which only MPAGRH is catalogued. |
| [PPS200](pps200.md) | purchasing | Interactive | Purchase order maintenance: creates and maintains purchase orders, writing the MPHEAD/MPLINE pair. |
| [PPS200MI](pps200mi.md) | purchasing | API | Purchase order API: creates, reads and maintains purchase orders programmatically. |
| [PPS220](pps220.md) | purchasing | Interactive | Purchase order line display: line-level review and mass change across the MPLINE lines. |
| [PPS300](pps300.md) | purchasing | Interactive | Purchase order goods receipt: reports receipts against MPLINE lines, driving the line status to 50 (or straight to 75 when direct put-away is configured) and writing the MITTRA stock transactions. |
| [PPS535](pps535.md) | purchasing | Interactive | Purchase agreement print report: a report writer that prints agreement-line data from the agreements held in MPAGRH. The maintenance programme is PPS100. |

## Notes on this catalogue

- **Status:** all 36 per-program detail pages are in this folder. See [README](../README.md) for details.
