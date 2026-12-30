---
title: GST: what changes from 1 January 2027
date: 2026-12-30
type: GST update
summary: E-invoices for reverse charge purchases, longer e-way bill numbers, a new TDS certificate and the IGST Bill: what starts on 1 January 2027, who is affected, and what waits until April.
services: tax, accounting
---
Several GST changes are dated 1 January 2027. The one that needs work in most offices is the e-invoice for certain reverse charge purchases. Others are changes of format, and one depends on a Bill that Parliament has passed but that was not reported as law when this note was written.

This note states the position on 30 December 2026.

## At a glance

| Change | Who is affected | Status |
|---|---|---|
| E-invoice for reverse charge purchases from unregistered persons, and for import of services | Businesses to which e-invoicing applies: turnover above Rs 5 crore | Notified |
| New codes in the e-invoice format | Businesses that issue e-invoices, and their software | Notified |
| Longer e-way bill numbers | Suppliers, transporters and software users | Announced by the GST Network as proposed from this date |
| Invoice-wise TDS certificate, Form GSTR-7A | Those who deduct TDS under GST, and their suppliers | Notified |
| Changes in the IGST Act on export of services and supplies to special economic zones | Service exporters, foreign branches, suppliers delivering to such zones | Passed by Parliament on 28 December; the President's assent was not found reported |

No change in GST rates from 1 January 2027 was found.

## 1. E-invoice for reverse charge purchases

When a business buys from an unregistered person and pays the tax itself under reverse charge, or imports a service, it raises an invoice on itself. From 1 January 2027 a business covered by e-invoicing must report that self-invoice to the Invoice Registration Portal and obtain an Invoice Reference Number (IRN).

```flow
start: A purchase on which you pay tax under reverse charge
check: Does e-invoicing apply to your business? | No: Raise the self-invoice as before. No IRN is needed.
check: Unregistered supplier, or import of services? | No: The registered supplier raises the invoice. The new rule does not apply.
step: Raise the self-invoice within 30 days of receiving the supply
step: Report it on the portal and obtain the IRN
step: Pay the tax in GSTR-3B, and take credit if eligible
end: Match the IRN list with GSTR-3B every month
```

### What is covered, and what is not

| Covered | Not covered |
|---|---|
| Supplies from unregistered persons on which the recipient pays the tax | Reverse charge supplies from registered persons |
| Import of services, such as software, cloud, advertising or consultancy from abroad | Import of goods, which has a bill of entry |

Since 1 November 2026, reverse charge is also reported to apply to used cooking oil and to plastic, tyre and electronic scrap bought from unregistered persons. Businesses that buy these and are covered by e-invoicing will need an IRN for them as well.

Units in special economic zones are exempt from e-invoicing, as are some other classes such as banks, insurers and goods transport agencies. The exemption belongs to the business that raises the invoice, which here is the buyer.

### Details the portal checks

| Field | Purchase from an unregistered person | Import of services |
|---|---|---|
| Supply type | RCMDOM | RCMIMP |
| Reverse charge | Yes | Yes |
| Supplier's GSTIN | URP | URP |
| Supplier's country | India | The foreign country, with state code 96 |
| Goods or services | Either | Services only |
| Recipient | Your own GSTIN | Your own GSTIN |

### Points to watch

- An e-way bill is not generated from these invoices. If one is needed for the goods, it is made separately.
- The portal has accepted these invoices voluntarily since 15 December 2026.
- Where the service was received in December and the self-invoice is raised in January, it is safer to obtain the IRN. The invoice should not be backdated.
- A document that needed an IRN and does not have one is not treated as an invoice under the rules. The tax is still payable, and the credit may be questioned.
- E-invoices must be reported within 30 days of their date where turnover is Rs 10 crore or more. Whether this limit covers the new self-invoices is not stated clearly, so it is prudent to follow it.
- No official statement was found that these invoices will fill GSTR-1 or GSTR-3B by themselves. Match them by hand.

## 2. New codes in the e-invoice format

Besides the two codes above, the format adds separate codes for supplies to special economic zones made with payment of tax: one for the zone's authorised operations (SEZWPA) and one for others (SEZWPNA). Suppliers to such zones should ask their software provider which codes to use, because it is not clear whether the old single code will still be accepted.

## 3. Longer e-way bill numbers

| Number | Earlier | New |
|---|---|---|
| E-way bill | 12 digits | 14 digits |
| Consolidated e-way bill | 10 digits | 11 digits |

The GST Network's notice of 4 November 2026 describes this as proposed from 1 January 2027. Accounting software, transport records and Excel sheets that allow only 12 digits need a change. In Excel, keep the number as text.

## 4. TDS certificate with invoice details

Form GSTR-7A, the certificate for tax deducted under GST, will show each invoice, its value, the amount on which tax was deducted and the tax. Deductors should enter the right invoice details in GSTR-7, and suppliers can match the certificate with their own invoices.

## 5. IGST Act: passed by Parliament, assent to be checked

The IGST (Amendment) Bill, 2026 gives 1 January 2027 as the start for these changes. They apply only once the Bill becomes law, so check before acting on them.

| Change proposed | In plain words |
|---|---|
| Services to your own office abroad | A service to one's own branch or head office outside India would no longer be kept out of "export" only for that reason. The other conditions for an export would still apply |
| Services on goods sent to India, such as testing or repair | The place of supply would generally be the recipient's location, not the place where the work is done |
| Goods sold to an overseas buyer but delivered in a special economic zone | Would count as a supply to the zone, and so be zero-rated, if payment is received in the permitted currency |

## What does not start on 1 January

| Item | Expected from |
|---|---|
| Amendments to the CGST Act, including blocked credit, late fee relief and an earlier last date for returns | 1 April 2027, once the Bill becomes law |
| Closer matching and locking of tax and credit in GSTR-3B | April 2027 return; recommended by the GST Council, not notified |
| Refund of credit on capital goods | Credit taken on or after 1 April 2027 |
| Closure of e-way bills and compulsory ship-to GSTIN | On hold until further notice |

## What to do now

1. List purchases under reverse charge from unregistered persons, and all foreign services.
2. Check whether e-invoicing applies: the notification says turnover above Rs 5 crore, while the portal's notice says Rs 5 crore and above.
3. Collect the supplier's name, address, PIN code and the HSN or SAC code.
4. Keep a separate number series for self-invoices.
5. Ask the software provider for the new supply types and the longer e-way bill number, and test both.
6. Raise the self-invoice as soon as the supply is received.
7. Match IRNs, the reverse charge register and GSTR-3B every month.

The monthly work is set out step by step in the [GST monthly returns checklist](/downloads/sop-gst-monthly-returns/).

## Sources

- [Notification 04/2026-Central Tax](https://tutorial.gst.gov.in/einvoice/files/Notification_No._04_2026.pdf) on e-invoices for reverse charge
- [Notification 05/2026-Central Tax](https://tutorial.gst.gov.in/einvoice/files/Notification_No._05_2026.pdf) on the formats and forms
- GST Network notices of 4 and 17 November 2026
- [IGST (Amendment) Bill, 2026](https://prsindia.org/billtrack/the-integrated-goods-and-services-tax-amendment-bill-2026) and its progress in Parliament

The list of reverse charge scrap items, some of the exempt classes and the treatment of invoices without an IRN are taken from professional publications.
