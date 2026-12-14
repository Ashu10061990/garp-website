#!/usr/bin/env python3
"""Builds public/index.html and public/privacy.html from the content below.

Edit the content here, then run `python3 tools/build.py` and commit both the script and public/.
ICAI rules for what the site may say are in docs/ICAI_RULES_AND_BRAND.md: read them before adding a claim.
The firm's name is always set in plain type (a decorative name counts as a logo under ICAI's rules).
"""
import datetime
import html, pathlib, re

ROOT = pathlib.Path(__file__).resolve().parent.parent
PUB = ROOT / "public"
FIRM = "G A R P &amp; Associates"
YEAR = 2026
e = html.escape

FACTS = [("2013", "Year of establishment"), ("6", "Partners"), ("50+", "Professionals"), ("5", "Offices")]

# Registration details, shown under the opening and in the footer (ICAI allows the firm registration number and a
# current peer review certificate). Source: the firm's profile (2026-12-14). FRN: the firm has not given it yet;
# leave "" until it does. The peer review line disappears by itself in a build after the certificate expires.
FRN = ""
PEER = {"cert": "026135", "period": "2022–2025", "effective": "15 May 2026", "valid_until": "2029-05-31"}


def registration():
    parts = []
    if FRN:
        parts.append(f"ICAI Firm Registration No. {e(FRN)}")
    until = datetime.date.fromisoformat(PEER["valid_until"])
    if PEER["cert"] and datetime.date.today() <= until:
        parts.append(f'Peer reviewed by the Peer Review Board of ICAI, certificate No. {e(PEER["cert"])} '
                     f'(review period {e(PEER["period"])}), valid until {until.day} {until:%B %Y}')
    elif PEER["cert"]:
        print("warning: the peer review certificate expired on", until, "- left off the site; update PEER")
    return " · ".join(parts)

CERTS = [
    "Forensic Accounting & Fraud Detection (ICAI)", "Diploma in IFRS (ICAI)",
    "Diploma in Information System Audit (ICAI)", "Certificate in Concurrent Audit of Banks (ICAI)",
    "Certificate in Forex & Treasury Management (ICAI)",
    "Certificate in Public Finance & Government Accounting (ICAI)", "Certificate in Anti-Money Laundering (ICAI)",
]

# (id, title, one-line description, [(service, [points])])
PRACTICES = [
    ("audit", "Audit & Assurance", "Statutory, internal, operational, compliance and forensic audits, and tax audit.", [
        ("Statutory Audit", ["Audit of financial statements under the Companies Act", "Assessment of internal financial controls and going concern",
                             "Compliance with Ind AS / IGAAP", "Reporting to shareholders and regulators", "Tax audit under the Income-tax Act, 2025"]),
        ("Internal Audit", ["Evaluation of governance and risk management", "Review of operational effectiveness and efficiency",
                            "Fraud prevention and detection procedures", "Reliability of financial reporting", "Recommendations for process improvement"]),
        ("Operational Audit", ["Review of business processes and systems", "Resource utilisation and cost-efficiency analysis",
                               "Bottlenecks and operational waste", "Policy and procedure compliance", "Improvement plan with priority actions"]),
        ("Compliance Audit", ["Adherence to statutory and regulatory requirements", "Review of internal policies and procedures",
                              "IT systems and financial records compliance", "Sector-specific regulatory mapping", "Gap reports with corrective actions"]),
        ("Bank & PSU Audits", ["Statutory branch audits", "Concurrent audit of banks", "Stock and receivables audits",
                               "Audits of public sector undertakings and government entities", "Revenue and special audits"]),
        ("Forensic Audit", ["Investigation of financial irregularities", "Asset tracing and fund-flow reconstruction",
                            "Transaction trail analysis and evidence", "Reports for legal proceedings", "Fraud risk assessment"]),
    ]),
    ("tax", "Tax & Compliance", "Income tax, GST, TDS / TCS, transfer pricing and international tax, with representation.", [
        ("Income Tax Compliance", ["Returns in all ITR forms", "Advance tax computation and Tax Year 2026-27 planning",
                                   "Tax audit under the Income-tax Act, 2025", "Rectification and revision applications"]),
        ("Assessments, Appeals & Litigation", ["Representation in assessment, scrutiny and demand proceedings",
                                               "Appeals before CIT(A) and ITAT", "GST appellate authorities",
                                               "Support to counsel before the High Court", "NCLT filings and insolvency matters"]),
        ("GST Compliance", ["GSTR-1, 3B, 9 and 9C", "Registration, amendment and cancellation", "Input tax credit reconciliation (GSTR-2A / 2B)",
                            "Departmental audits and assessments", "Notices, demands and GST litigation"]),
        ("TDS / TCS Compliance", ["Deduction and deposit under sections 392 and 393 (Income-tax Act, 2025)", "Quarterly statements in Forms 138, 140 and 141",
                                  "Nil-deduction declarations in Form 121", "TDS on salary, rent, professional fees and property", "Reconciliation and correction of defaults"]),
        ("Transfer Pricing", ["Transfer pricing policy and documentation", "Benchmarking of related-party transactions",
                              "Form 3CEB", "Representation before the TPO and dispute resolution"]),
        ("International Tax", ["DTAA interpretation and treaty benefits", "Withholding tax on cross-border payments", "FEMA / RBI compliance on remittances",
                               "Permanent establishment risk", "BEPS and Pillar Two impact"]),
        ("Tax Advisory", ["Income tax planning", "GST implications of transactions", "Tax due diligence for M&A",
                          "Deductions, exemptions and incentives", "Advance ruling applications and opinions"]),
    ]),
    ("cfo", "CFO Services", "Planning, cash flow, reporting and cost work for companies without a full finance team.", [
        ("Strategic Financial Planning", ["Financial goals and roadmap", "Business plans with projections",
                                          "Scenario models: best, base and downside", "Board and investor presentations"]),
        ("Cash Flow Management", ["Rolling 13-week cash flow forecast", "Working capital cycle (DSO, DPO, DIO)",
                                  "Liquidity and surplus deployment", "Inter-company fund flows and treasury"]),
        ("Financial Reporting", ["Monthly and quarterly management accounts", "Budget against actual, with commentary",
                                 "KPI dashboards", "Ind AS / IFRS financial statements"]),
        ("Lender Reporting & Fundraising Documents", ["CMA data and project reports", "Proposals for working capital and term loan limits",
                                                      "Financial information for credit rating", "Documentation and due diligence for equity and debt"]),
        ("Cost Optimisation", ["Review of cost structures", "Benchmarking of spend against industry peers",
                               "Process inefficiencies and cost leakages", "Procurement and vendor terms"]),
        ("Business Planning", ["Annual budgets and forecasts", "Financial advice on mergers, acquisitions and restructuring",
                               "Make-or-buy and capital expenditure appraisal", "ERP selection and finance function design"]),
    ]),
    ("mis", "MIS & Financial Reporting", "Management information built from the books, ERP and banks: Tally, SAP, Zoho, QuickBooks, Oracle.", [
        ("Executive Dashboard", ["Revenue, EBITDA and net margin in one view", "Month-on-month and year-on-year variance",
                                 "Key indicators against goals", "Drill-down by unit, region or product"]),
        ("P&L Variance & Forecasting", ["Actual against budget and prior year", "Fixed, variable and semi-variable costs",
                                        "Contribution and gross profit analysis", "Explanations of material variances"]),
        ("Cash Flow & Treasury", ["Actual against projected cash flow", "DSO, DPO and DIO tracking",
                                  "Bank positions across accounts", "Cash gap forecasts and alerts"]),
        ("Working Capital & Exposure", ["Debtor ageing and collection priorities", "Creditor ageing and payment cycles",
                                        "Fast, slow and non-moving stock", "Customer and vendor concentration"]),
        ("Profitability & Segments", ["Margins by product, project and customer", "Overhead allocation and cost-to-serve",
                                      "Break-even and sensitivity", "Loss-making segments and their causes"]),
        ("Alerts & Ratios", ["Rule-based alerts on cash, debtors and costs", "Unusual expense patterns",
                             "Liquidity, leverage, efficiency and return ratios", "Commentary with each report"]),
    ]),
    ("funding", "Funding & Credit Advisory", "The analysis, projections and documents a business needs when it seeks credit, guarantees or capital.", [
        ("Credit Proposals & Project Reports", ["Assessment of working capital needs (CC, OD, bill discounting)", "Term loan proposals for capex and expansion",
                                                "Eligibility and documents for MSME credit schemes", "CMA data, project reports and TEV studies"]),
        ("Credit Rating", ["Preparation for a first rating (CRISIL, CARE, ICRA, Acuité)", "Financial and operational review before rating reviews",
                           "Review of credit bureau reports", "Information for rating surveillance"]),
        ("Guarantees, LCs & Surety Bonds", ["Requirements for bid, performance and advance payment bonds", "Financial and performance bank guarantees",
                                            "Letters of credit for imports and exports; SBLC", "Proposals for BG / LC limits"]),
        ("Trade Finance & Receivables", ["Domestic and export invoice factoring", "Supply chain and reverse factoring",
                                         "Bill discounting", "TReDS registration and onboarding"]),
        ("Equity & Valuation", ["Information memorandum and investor presentation", "Valuation reports",
                                "ESOP scheme design", "Dilution and shareholding planning"]),
    ]),
    ("accounting", "Outsourced Accounting", "Bookkeeping, payroll, payables and receivables, reconciliations and statements.", [
        ("Bookkeeping & Accounting", ["Recording of all transactions", "Ledgers, journals and sub-ledgers",
                                      "Bank and cash reconciliation", "Tally, Zoho Books, QuickBooks and SAP"]),
        ("Payroll", ["Monthly payroll with CTC breakup", "PF, ESIC, PT and LWF", "Payslips and salary register", "Full and final settlements"]),
        ("Payables & Receivables", ["Vendor invoices and three-way matching", "Payment schedules and vendor ledgers",
                                    "Customer invoicing and collections", "Ageing analysis"]),
        ("Financial Statements", ["Monthly and quarterly P&L, balance sheet and cash flow", "Ind AS / IGAAP statements",
                                  "Consolidation of group entities", "Year-end close and audit-ready trial balance"]),
        ("Reconciliations", ["Bank reconciliation statements", "GST: books against GSTR-2A / 2B",
                             "TDS: Form 26AS against books", "Suspense and transit accounts"]),
        ("Controller Reporting", ["Management accounts with commentary", "Budget against actual",
                                  "Cost-centre and project profitability", "Liaison with statutory auditors"]),
    ]),
    ("corporate", "Corporate & Secretarial", "Company law, secretarial work, MSME matters and restructuring.", [
        ("Company Law & ROC", ["Incorporation of companies, LLPs and firms", "Annual filings: AOC-4, MGT-7, DIR-3 KYC",
                               "Board meetings, AGMs and EGMs", "Changes in directors, office and capital"]),
        ("Secretarial & Governance", ["Secretarial due diligence and compliance audit", "Statutory registers and minutes",
                                      "SEBI LODR compliance for listed entities", "Secretarial audit (Form MR-3)"]),
        ("Intellectual Property", ["Trademark registration, renewal and monitoring", "Copyright registration",
                                   "IP portfolio records", "IP due diligence for M&A"]),
        ("Agreements & Documentation", ["Shareholder, JV and partnership agreements", "Vendor and service contracts",
                                        "Non-disclosure and non-compete agreements", "Employment contracts and HR policies"]),
        ("MSME & Government Schemes", ["Udyam registration", "Government subsidy frameworks",
                                       "CGTMSE, PMEGP and MUDRA applications", "MSME disputes on the SAMADHAAN portal"]),
        ("Restructuring & M&A", ["Mergers, demergers and amalgamations", "Schemes of arrangement and NCLT filings",
                                 "Share purchase, asset purchase and slump sale", "Financial, legal and operational due diligence"]),
    ]),
]

SECTORS = [
    ("factory", "Manufacturing", "EPC, construction, aluminium formwork, automotive components"),
    ("bank", "Banking & Public Sector", "Bank branch and concurrent audits, PSUs and government entities"),
    ("bolt", "Energy & Infrastructure", "Power transmission and infrastructure undertakings"),
    ("cart", "FMCG & Retail", "Wineries, exporters, distributors and marketing companies"),
    ("screen", "Media & Technology", "Television channels, digital media, HVAC technology services"),
    ("car", "Mobility & EV", "Electric vehicle makers, logistics and fleet operators"),
    ("plus", "Healthcare & Life Sciences", "Healthcare, pharmaceutical and biotech companies"),
    ("building", "Real Estate & Construction", "Builders, construction companies and developers"),
]

ICONS = {  # simple line icons, 24x24, stroke currentColor
    "factory": '<path d="M3 21V10l6 4V10l6 4V5h6v16z"/><path d="M3 21h18"/>',
    "bank": '<path d="M3 10l9-6 9 6"/><path d="M5 10v8M9.5 10v8M14.5 10v8M19 10v8M3 21h18"/>',
    "bolt": '<path d="M13 3L5 14h6l-1 7 8-11h-6z"/>',
    "cart": '<path d="M3 4h2l2.4 11h10.2L20 8H7"/><circle cx="9" cy="19" r="1.5"/><circle cx="17" cy="19" r="1.5"/>',
    "screen": '<rect x="3" y="4" width="18" height="12" rx="1.5"/><path d="M8 20h8M12 16v4"/>',
    "car": '<path d="M5 16V11l2-5h10l2 5v5"/><path d="M3 16h18v3H3z"/><circle cx="7.5" cy="13" r="1"/><circle cx="16.5" cy="13" r="1"/>',
    "plus": '<rect x="3" y="3" width="18" height="18" rx="3"/><path d="M12 8v8M8 12h8"/>',
    "building": '<path d="M4 21V5l8-2v18M12 9h8v12"/><path d="M7 8h2M7 12h2M7 16h2M15 13h2M15 17h2M3 21h18"/>',
}

# (photo, name, role, years, areas)
PARTNERS = [
    ("photos_rajesh-garg.png", "CA Rajesh Garg", "Senior Partner", 37, "Accounts, finance, MIS, costing, taxation, supply chain and commercial operations. Former CFO, Sikkim Power Transmission Ltd."),
    ("photos_mukul-singhal.png", "CA Mukul Singhal", "Partner, Tax & Advisory", 13, "Taxation, audit, financial advisory and compliance for individuals, SMEs and large corporations."),
    ("photos_gaurav-khandelwal.png", "CA Gaurav Khandelwal", "Partner, Finance & Credit", 13, "Financial planning, credit rating, finance cost and financial product structuring for large business houses."),
    ("photos_ashutosh-verma.png", "CA Ashutosh Verma", "Partner, Audit & ERP", 12, "Statutory and internal audit, management consultancy, ERP and Ind AS implementation."),
    ("photos_pravin-bhise.png", "CA Pravin Bhise", "Partner, Assurance & Company Law", 13, "Statutory and internal audit of large business houses, PSUs and banks; company law."),
    ("photos_shlok-jain.jpeg", "CA Shlok Jain", "Partner, PSU Audits & GST", 3, "PSU audits, GST compliance, statutory audit, financial reporting and internal control reviews."),
]
TEAM = [
    ("photos_poorva-jain.png", "CA Poorva Jain", "Senior Manager", 13, "TDS, corporate tax, forex and treasury, bank and PSU audits."),
    ("photos_ankur-gupta.png", "CA Ankur Gupta", "Manager, Direct & Indirect Tax", 8, "Direct and indirect tax; representation before appellate authorities."),
    ("photos_annpurna.png", "CA Annpurna", "Manager, International Tax", 8, "Corporate and international tax; GST appeals."),
    ("photos_ravit-budhiraja.png", "CA Ravit Budhiraja", "Assistant Manager", 3, "Audit, financial advisory and compliance."),
    ("photos_ms-sridhar.png", "M. S. Sridhar", "Senior Advisor, FEMA & International Business", 30, "FEMA, market research, international business, joint ventures and acquisitions in automotive, pharma, real estate and IT."),
    ("photos_anu-luthra.png", "PCS Anu Luthra", "Company Secretary", 13, "Corporate law, IPR, secretarial due diligence, agreements; Companies Act and FEMA compliance."),
    ("photos_mohit-sharma.png", "Adv. Mohit Sharma", "Advocate, Litigation & MSME", 11, "Financial disputes, MSME schemes, debtor recovery and legal proceedings."),
    ("photos_rohaan-singh.jpeg", "Rohaan Singh", "Head, Advisory", 15, "Banking, corporate finance, credit rating and project finance documentation."),
]

OFFICES = [
    ("Greater Noida", "Head office", ["320/TF, C-1, Alpha-1 Krishna Apra Plaza,", "HDFC Bank, Greater Noida,", "Gautam Budh Nagar – 201308"], None),
    ("New Delhi", "Branch", ["17A/44, W.E.A., off Gurudwara Road,", "Karol Bagh, New Delhi – 110005"], None),
    ("Pune", "Branch", ["Office No. 211, J.M. Road,", "Pune, Maharashtra"], "7000291850"),
    ("Agra", "Branch", ["520, 5th Floor, Corporate Park, Sanjay Palace,", "Civil Lines, Agra – 282003"], None),
    ("Indore", "Branch", ["30, Kalindi Mid Town (Shivalik), By Pass Road,", "opposite Sahara City, Indore – 452001"], None),
]

SERVICE_OPTIONS = ["Audit & Assurance", "Tax & Compliance", "CFO Services", "MIS & Financial Reporting",
                   "Funding & Credit Advisory", "Outsourced Accounting", "Corporate & Secretarial", "Careers / Articleship", "Other"]


def icon(name, size=26):
    return (f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" '
            f'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{ICONS[name]}</svg>')


def person(p, lead=False):
    photo, name, role, years, areas = p
    return f'''      <article class="person{' lead' if lead else ''}">
        <div class="ph"><img src="photos/{photo}" alt="{e(name)}" loading="lazy" width="240" height="280"></div>
        <div class="pi"><h4>{e(name)}</h4><p class="role">{e(role)}</p><p class="yrs">{years}{'+' if name == 'Rohaan Singh' else ''} years of experience</p><p class="areas">{e(areas)}</p></div>
      </article>'''


def practices():
    out = []
    for i, (pid, title, desc, items) in enumerate(PRACTICES):
        cards = "\n".join(
            f'          <div class="svc"><h4>{e(t)}</h4><ul>' + "".join(f"<li>{e(x)}</li>" for x in pts) + "</ul></div>"
            for t, pts in items)
        out.append(f'''      <details class="practice" id="{pid}"{' open' if i == 0 else ''}>
        <summary><span class="pn">{i + 1:02d}</span><span class="pt"><strong>{e(title)}</strong><em>{e(desc)}</em></span><span class="chev" aria-hidden="true"></span></summary>
        <div class="svcs">
{cards}
        </div>
      </details>''')
    return "\n".join(out)


HEAD = '''<!DOCTYPE html>
<html lang="en-IN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>@TITLE@</title>
<meta name="description" content="@DESC@">
<link rel="canonical" href="https://www.garp.co.in/@PATH@">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=Source+Serif+4:opsz,wght@8..60,400;8..60,600&display=swap" rel="stylesheet">
<style>
''' + (ROOT / "tools" / "site.css").read_text() + '''</style>
</head>
'''

NAV = f'''<a class="skip" href="#main">Skip to content</a>
<header class="top" id="top">
  <div class="wrap bar">
    <a class="firm" href="/">{FIRM}<span>Chartered Accountants</span></a>
    <nav aria-label="Main">
      <input type="checkbox" id="navt" class="navt" aria-label="Menu"><label for="navt" class="burger" aria-hidden="true"><span></span></label>
      <ul>
        <li><a href="/#about">About</a></li><li><a href="/#services">Services</a></li><li><a href="/#sectors">Sectors</a></li>
        <li><a href="/#people">People</a></li><li><a href="/#offices">Offices</a></li><li><a href="/#careers">Careers</a></li>
        <li><a class="cta" href="/#contact">Contact</a></li>
      </ul>
    </nav>
  </div>
</header>
'''

REG = registration()

FOOT = f'''<footer class="foot">
  <div class="wrap fgrid">
    <div><p class="ffirm">{FIRM}</p><p>Chartered Accountants · established 2013</p>
      {f'<p>{REG}</p>' if REG else ''}
      <p>Greater Noida (head office) · New Delhi · Pune · Agra · Indore</p>
      <p><a href="tel:+918954841762">+91 89548 41762</a> · <a href="tel:+917000291850">+91 70002 91850</a> · <a href="mailto:office@garp.co.in">office@garp.co.in</a></p></div>
    <div><p class="fh">This site</p><p><a href="/#services">Services</a><br><a href="/#people">People</a><br><a href="/#careers">Careers</a><br><a href="/privacy.html">Privacy notice</a><br><a href="/privacy.html#disclaimer">Disclaimer</a></p></div>
    <div><p class="fh">Regulator</p>
      <!-- ICAI's CA India logo exactly as ICAI issues it (public/ca-india.svg, from its own file): white background,
           colours, proportions and orientation unchanged; kept apart from the firm's name (firms may not have logos) -->
      <a class="ca-logo" href="https://www.icai.org" rel="noopener" target="_blank"><img src="/ca-india.svg" width="128" height="100" alt="CA India, the logo of the Institute of Chartered Accountants of India"></a>
      <p>Members of <a href="https://www.icai.org" rel="noopener" target="_blank">The Institute of Chartered Accountants of India</a></p></div>
  </div>
  <div class="wrap fnote">© {YEAR} {FIRM}. The content of this website is for information only and is not an advertisement, solicitation or professional advice.</div>
</footer>
'''


def head(title, desc, path):
    return HEAD.replace("@TITLE@", title).replace("@DESC@", e(desc)).replace("@PATH@", path)


def index():
    facts = "".join(f'<div class="fact"><b>{e(n)}</b><span>{e(l)}</span></div>' for n, l in FACTS)
    certs = "".join(f"<li>{e(c)}</li>" for c in CERTS)
    sectors = "\n".join(f'      <div class="sector">{icon(i)}<h4>{e(t)}</h4><p>{e(d)}</p></div>' for i, t, d in SECTORS)
    offices = "\n".join(
        f'      <div class="office"><p class="otype">{e(k)}</p><h4>{e(c)}</h4><p>' + "<br>".join(e(l) for l in lines) + "</p>"
        + (f'<p><a href="tel:+91{ph}">+91 {ph[:5]} {ph[5:]}</a></p>' if ph else "") + "</div>"
        for c, k, lines, ph in OFFICES)
    opts = "".join(f"<option>{e(o)}</option>" for o in SERVICE_OPTIONS)
    form_js = (ROOT / "tools" / "form.js").read_text()
    return head(title="G A R P &amp; Associates · Chartered Accountants",
                       desc="G A R P & Associates, Chartered Accountants, established 2013: audit and assurance, tax, CFO services, MIS, funding and credit advisory, outsourced accounting and corporate services. Offices in Greater Noida, New Delhi, Pune, Agra and Indore.",
                       path="") + f'''<body>
{NAV}
<main id="main">
<section class="hero">
  <div class="wrap">
    <p class="eyebrow">Chartered Accountants · established 2013</p>
    <h1>{FIRM}</h1>
    <p class="lede">A firm of Chartered Accountants with six partners and more than fifty professionals, providing audit and assurance, taxation, CFO and MIS services, funding and credit advisory, outsourced accounting and corporate services from offices in Greater Noida, New Delhi, Pune, Agra and Indore.</p>
    <p class="btns"><a class="btn" href="#services">Services</a><a class="btn ghost" href="#contact">Contact the firm</a></p>
  </div>
  <div class="wrap facts">{facts}</div>
  {f'<p class="wrap reg">{REG}</p>' if REG else ''}
</section>

<section id="about" class="sec">
  <div class="wrap two">
    <div>
      <p class="eyebrow">About the firm</p>
      <h2>Partner-led practice since 2013</h2>
      <p>G A R P &amp; Associates was established in 2013. The firm serves companies, public sector undertakings, banks, firms and individuals, from multinational subsidiaries to owner-managed businesses.</p>
      <p>Each engagement is led by one of the six partners, who remains responsible for it from planning to sign-off, with a team drawn from audit, tax, finance, company law and advisory.</p>
      <p>The team works with the accounting and ERP systems clients use, including Tally, SAP, Zoho, QuickBooks and Oracle.</p>
    </div>
    <div class="panel">
      <h3>Post-qualification certifications held by the team</h3>
      <ul class="ticks">{certs}</ul>
    </div>
  </div>
</section>

<section id="services" class="sec alt">
  <div class="wrap">
    <p class="eyebrow">Services</p>
    <h2>Seven practice areas</h2>
    <p class="intro">Open a practice area to see the services within it.</p>
    <div class="practices">
{practices()}
    </div>
  </div>
</section>

<section id="sectors" class="sec">
  <div class="wrap">
    <p class="eyebrow">Sectors</p>
    <h2>Sectors the firm works in</h2>
    <div class="sectors">
{sectors}
    </div>
  </div>
</section>

<section id="people" class="sec alt">
  <div class="wrap">
    <p class="eyebrow">People</p>
    <h2>Partners</h2>
    <div class="people">
{chr(10).join(person(p, True) for p in PARTNERS)}
    </div>
    <h2 class="h2b">Team</h2>
    <div class="people">
{chr(10).join(person(p) for p in TEAM)}
    </div>
  </div>
</section>

<section id="offices" class="sec">
  <div class="wrap">
    <p class="eyebrow">Offices</p>
    <h2>Five offices</h2>
    <div class="offices">
{offices}
    </div>
  </div>
</section>

<section id="careers" class="sec alt">
  <div class="wrap two">
    <div>
      <p class="eyebrow">Careers</p>
      <h2>Articleship and positions</h2>
      <p>The firm takes articled assistants and hires qualified and semi-qualified professionals in audit, tax, accounting and advisory.</p>
    </div>
    <div class="panel">
      <p>Send your CV to <a href="mailto:office@garp.co.in?subject=Careers%20%E2%80%94%20articleship%20%2F%20position">office@garp.co.in</a>, saying whether you are applying for articleship or a position, and which office you prefer.</p>
    </div>
  </div>
</section>

<section id="contact" class="sec">
  <div class="wrap two">
    <div>
      <p class="eyebrow">Contact</p>
      <h2>Write to the firm</h2>
      <p>Head office: 320/TF, C-1, Alpha-1 Krishna Apra Plaza, HDFC Bank, Greater Noida, Gautam Budh Nagar – 201308.</p>
      <p><a href="tel:+918954841762">+91 89548 41762</a> · <a href="tel:+917000291850">+91 70002 91850</a><br><a href="mailto:office@garp.co.in">office@garp.co.in</a></p>
      <p class="small">What you send through this form is used only to reply to you; see the <a href="/privacy.html">privacy notice</a>.</p>
    </div>
    <form class="contact-form" id="enquiry" novalidate>
      <div class="form-row">
        <div class="form-group"><label for="f-name">Full name</label><input id="f-name" name="name" type="text" maxlength="120" autocomplete="name" required></div>
        <div class="form-group"><label for="f-org">Organisation</label><input id="f-org" name="company" type="text" maxlength="160" autocomplete="organization"></div>
      </div>
      <div class="form-row">
        <div class="form-group"><label for="f-email">E-mail</label><input id="f-email" name="email" type="email" maxlength="120" autocomplete="email" required></div>
        <div class="form-group"><label for="f-phone">Phone</label><input id="f-phone" name="phone" type="tel" maxlength="40" autocomplete="tel"></div>
      </div>
      <div class="form-group"><label for="f-service">Subject</label><select id="f-service" name="topic"><option value="">Select</option>{opts}</select></div>
      <div class="form-group"><label for="f-msg">Message</label><textarea id="f-msg" name="message" maxlength="4000" rows="5" required></textarea></div>
      <div class="form-hp" aria-hidden="true"><label for="f-hp">Leave this empty</label><input id="f-hp" name="hp" type="text" tabindex="-1" autocomplete="off"></div>
      <label class="form-consent"><input id="f-consent" type="checkbox" required> I agree that G A R P &amp; Associates may contact me about this enquiry, as set out in the privacy notice.</label>
      <p class="form-status" id="f-status" role="status" aria-live="polite"></p>
      <button type="submit" id="f-send" class="btn">Send</button>
    </form>
  </div>
</section>
</main>

{FOOT}
<div class="gate" id="gate" role="dialog" aria-modal="true" aria-labelledby="gate-h" hidden>
  <div class="gbox">
    <h2 id="gate-h">Before you continue</h2>
    <p>The rules of the Institute of Chartered Accountants of India do not permit Chartered Accountants to advertise or solicit work. By choosing “I agree”, you confirm that:</p>
    <ul><li>you are seeking information about G A R P &amp; Associates of your own accord, and there has been no advertisement, solicitation or inducement by the firm or its members;</li>
      <li>the content of this website is for information only and is not professional advice;</li>
      <li>no relationship with the firm arises from using this website or from writing to the firm.</li></ul>
    <p class="gbtns"><button class="btn" id="gate-ok" type="button">I agree</button><button class="btn ghost" id="gate-no" type="button">Decline</button></p>
  </div>
</div>
<script>
  // Notice on first visit (stored in this browser only). Without JavaScript the page is shown as it is.
  (function () {{
    var g = document.getElementById('gate'), k = 'garp-notice-2026';
    try {{ if (localStorage.getItem(k) === 'yes') return; }} catch (x) {{}}
    g.hidden = false; document.body.classList.add('gated'); document.getElementById('gate-ok').focus();
    document.getElementById('gate-ok').onclick = function () {{
      try {{ localStorage.setItem(k, 'yes'); }} catch (x) {{}}
      g.hidden = true; document.body.classList.remove('gated');
    }};
    document.getElementById('gate-no').onclick = function () {{
      if (history.length > 1) history.back(); else location.href = 'https://www.icai.org';
    }};
  }})();
  // Menu on a phone: close it after choosing a section.
  document.querySelectorAll('.top nav a').forEach(function (a) {{ a.addEventListener('click', function () {{ document.getElementById('navt').checked = false; }}); }});
  // A link to a practice area opens it.
  function openPractice() {{ var d = location.hash && document.querySelector('details' + location.hash); if (d) d.open = true; }}
  window.addEventListener('hashchange', openPractice); openPractice();

{form_js}
</script>
</body>
</html>
'''


def privacy():
    return head(title="Privacy notice and disclaimer · G A R P &amp; Associates",
                       desc="How G A R P & Associates uses what you send through its website, and the terms of use of the website.",
                       path="privacy.html") + f'''<body>
{NAV}
<main id="main" class="sec">
  <div class="wrap prose">
    <p class="eyebrow">This website</p>
    <h1>Privacy notice</h1>
    <p>Last updated: 14 December 2026.</p>
    <h3>Who is responsible</h3>
    <p>G A R P &amp; Associates, Chartered Accountants, 320/TF, C-1, Alpha-1 Krishna Apra Plaza, HDFC Bank, Greater Noida, Gautam Budh Nagar – 201308 (“the firm”), is responsible for personal data collected through www.garp.co.in, under the Digital Personal Data Protection Act, 2023.</p>
    <h3>What is collected, and why</h3>
    <p>Only what you type into the enquiry form: your name, organisation, e-mail address, phone number, the subject and your message. The firm uses it to reply to your enquiry and, if you become a client, to keep a record of how the engagement began. It is not used for marketing and is not sold or shared, except as required by law.</p>
    <p>The website sets no cookies and uses no analytics or advertising tools. Your browser remembers that you accepted the notice shown on your first visit; that stays on your device.</p>
    <h3>Where it is processed</h3>
    <p>The form is delivered by Keiri Tech's enquiry service, which stores the enquiry on Amazon Web Services in Mumbai and e-mails it to office@garp.co.in, on the firm's behalf and only for that purpose. The website itself is served by Amazon Web Services; the fonts are loaded from Google Fonts.</p>
    <h3>How long it is kept</h3>
    <p>Enquiries that do not lead to an engagement are deleted within three years. Records of engagements are kept for as long as the law and the professional rules of the Institute of Chartered Accountants of India require.</p>
    <h3>Your rights</h3>
    <p>You may ask for a summary of your data, its correction or its erasure, withdraw your consent, or raise a grievance, by writing to <a href="mailto:office@garp.co.in">office@garp.co.in</a>. If the reply does not satisfy you, you may complain to the Data Protection Board of India.</p>

    <h1 id="disclaimer" class="h2b">Disclaimer</h1>
    <p>The rules of the Institute of Chartered Accountants of India do not permit Chartered Accountants to advertise or solicit work. This website gives information about the firm to those who seek it; it is not an advertisement, solicitation or invitation.</p>
    <p>Nothing on this website is professional advice. Do not act on it without advice on your own facts. The firm accepts no liability for any loss arising from reliance on it. Writing to the firm through this website does not by itself create a professional relationship.</p>
    <p>Links to other websites are given for convenience; the firm is not responsible for their content.</p>
  </div>
</main>
{FOOT}
</body>
</html>
'''


if __name__ == "__main__":
    (PUB / "index.html").write_text(index())
    (PUB / "privacy.html").write_text(privacy())
    print("built public/index.html and public/privacy.html")
