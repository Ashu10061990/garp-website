---
title: GST monthly returns SOP and checklist
summary: Working procedure for GSTR-1, the Invoice Management System, GSTR-2B and GSTR-3B every month, with a process flow.
group: returns
order: 1
icon: mis
checked: 2026-12-30
---
For a business registered as a normal taxpayer. Work it separately for each GSTIN.

## Process flow

```flow
start: Month end | Accounts team
step: Close the sales register, credit notes and advances | Accounts team
check: Sales agree with e-invoices and e-way bills? | No: Correct the register or issue the missing document.
step: Prepare, review and file GSTR-1 by the 11th | Preparer and reviewer
step: Accept, reject or keep pending the suppliers' invoices in the IMS | Purchase team
step: Match GSTR-2B with the purchase register | Preparer
check: Bill missing from GSTR-2B? | Yes: Ask the supplier to report it. Do not claim its credit this month.
step: Work out credit, reversals and reverse charge | Preparer
check: GSTR-1 correct against the draft GSTR-3B? | No: Correct it in GSTR-1A before GSTR-3B is filed.
step: Approve, pay the tax and file GSTR-3B by the 20th | Reviewer and authorised person
end: Post the entries, agree the ledgers and file the papers
```

## Due dates

| Return | Monthly filer | Quarterly filer (QRMP) |
|---|---|---|
| Invoices to registered buyers | In GSTR-1 | Invoice furnishing facility, by the 13th of the next month, for the first two months (optional) |
| GSTR-1 | 11th of the next month | 13th of the month after the quarter |
| Tax payment | With GSTR-3B | Form PMT-06 by the 25th of the next month, for the first two months |
| GSTR-3B | 20th of the next month | 22nd or 24th of the month after the quarter, depending on the State |

* GSTR-2B is generated on the 14th of the next month.
* The order is fixed: GSTR-1, then GSTR-1A if something must change, then GSTR-3B.

## A working calendar for the month

| By | Work | Who |
|---|---|---|
| 5th | Sales register closed and checked | Accounts team |
| 8th | GSTR-1 draft reviewed | Reviewer |
| 11th | GSTR-1 filed | Authorised person |
| 14th | Action on suppliers' invoices in the IMS completed | Purchase team |
| 16th | GSTR-2B matched with the purchase register | Preparer |
| 18th | GSTR-3B working approved, and funds arranged | Reviewer |
| 20th | Tax paid and GSTR-3B filed | Authorised person |

## Step 1: Sales side

- All invoices of the month entered, with no gap in the serial numbers
- Buyer's GSTIN, place of supply, HSN code and rate checked
- E-invoices generated where they apply (turnover above Rs 5 crore), and agreed with the register
- E-invoices reported within 30 days of the invoice date, where turnover is Rs 10 crore or more
- E-way bills agreed with invoices (generally for consignments above Rs 50,000)
- Credit and debit notes linked to the original invoice
- Exports and supplies to special economic zones listed, with shipping bills
- Exempt, nil-rated and non-GST sales listed
- Advances received for services listed, and advances adjusted
- Sale of fixed assets and scrap, and other income, checked for GST

## Step 2: GSTR-1

- Invoices to registered buyers, large inter-State invoices to others, and the remaining sales put in the right tables
- HSN summary filled, separately for registered and other buyers
- Documents issued and cancelled filled, series by series
- Amendments of earlier months entered
- Totals agreed with the sales register and the tax ledger
- Reviewed by a second person, filed, and the acknowledgement saved

## Step 3: Purchase side

- Purchase register closed, with the supplier's GSTIN, invoice number and date
- Suppliers' invoices and credit notes in the IMS accepted, rejected or kept pending (one left alone is treated as accepted; a credit note can stay pending for one tax period only)
- GSTR-2B downloaded and matched, bill by bill
- Bills missing from GSTR-2B followed up with the supplier
- Bills in GSTR-2B but not in the books traced
- Import credit agreed with bills of entry

## Step 4: Input tax credit

- Credit claimed only on bills that are in GSTR-2B, with the goods or services received
- Blocked credit under section 17(5) left out
- Common credit for exempt or personal use reversed (rules 42 and 43)
- Suppliers unpaid for more than 180 days from the invoice date: credit reversed, with interest
- Credit reversed earlier taken back once the condition is met
- Old bills checked against the last date for claiming credit: 30 November after the financial year of the invoice, or the date the annual return is filed, if earlier

## Step 5: Reverse charge

- Goods transport, legal, security, rent, import of services and similar expenses checked
- Self-invoice raised within 30 days of receiving the supply, where the supplier is not registered
- From 1 January 2027: e-invoice for these supplies too, where e-invoicing applies to the business
- Tax paid in cash, and credit taken where allowed

## Step 6: GSTR-3B

- Sales figures filled by the portal agreed with GSTR-1 and the books
- Credit agreed with GSTR-2B and the working
- Interest filled by the portal checked, and more added if due
- Credit used in the right order: integrated tax credit first
- Rule on paying at least 1% of the tax in cash checked, if taxable sales of the month are above Rs 50 lakh
- Cash balance deposited by challan
- Approved, filed, and the acknowledgement saved

## Step 7: After filing

- Tax set-off and payment entries posted
- Credit, cash and liability ledgers on the portal agreed with the books
- Notices and messages on the portal checked
- Differences between GSTR-1, GSTR-3B and GSTR-2B listed for the next month

## If a return is late

| Item | Cost |
|---|---|
| Late fee | Rs 50 a day for each return, or Rs 20 a day if nil, up to Rs 2,000, Rs 5,000 or Rs 10,000 depending on turnover (Rs 500 if nil) |
| Interest | 18% a year on the tax paid late in cash |
| Next returns | GSTR-1 cannot be filed while the earlier GSTR-3B is pending |
| Three years after the due date | The return can no longer be filed |

* The GST Council has recommended closer matching of tax and credit from the April 2027 returns, and Parliament passed GST amendment Bills in December 2026. This checklist states the rules before those changes.

## Papers to keep

- Sales and purchase registers of the month
- GSTR-2B and the matching statement
- Working of credit, reversals and reverse charge
- Filed returns, challans and acknowledgements
- Approval of the reviewer
