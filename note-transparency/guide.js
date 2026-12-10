globalThis.NoteGuide = {
  "asOf": "2026-12-10",
  "title": "How it works",
  "summary": "A loan-level reporting workflow connects servicing activity, bank settlement, fund policy and investor allocations. Inspect those connections, change one event, and retain both the original and revised statements.",
  "scope": "Three synthetic loans, two illustrative equity investors and a fixed accounting policy make the arithmetic reproducible. Production configuration supplies the actual servicing records, governing terms and access rules.",
  "roles": [
    {
      "role": "Fund / issuer",
      "responsibility": "Holds the portfolio assets and applies the governing economic terms to the fund's investor interests.",
      "record": "Fund agreement, asset register, liabilities, accounting policies",
      "screen": "Fund overview and allocation basis"
    },
    {
      "role": "Manager",
      "responsibility": "Selects and manages assets, supplies operating decisions, resolves exceptions, and proposes reporting changes.",
      "record": "Acquisition decisions, workout instructions, expense approvals, correction reasons",
      "screen": "Manager workspace and exception queue"
    },
    {
      "role": "Loan servicer",
      "responsibility": "Records borrower activity, applies payments, tracks servicing balances, and reports remittances under its service agreement.",
      "record": "Loan history, principal, interest, escrow, unapplied funds, deductions, remittances",
      "screen": "Loan detail and source records"
    },
    {
      "role": "Fund accountant / administrator",
      "responsibility": "Maintains fund books and capital accounts and prepares calculations under the agreed accounting and allocation policies.",
      "record": "General ledger, valuation basis, capital accounts, distribution calculations",
      "screen": "Cash bridge and investor allocation"
    },
    {
      "role": "Bank / cash custodian",
      "responsibility": "Supplies evidence that cash settled into or out of the designated account.",
      "record": "Bank statement, settled transaction, remittance reference",
      "screen": "Reconciliation"
    },
    {
      "role": "Investor",
      "responsibility": "Holds a fund position and receives the reporting permitted for that account.",
      "record": "Subscription, effective-dated capital position, published statement",
      "screen": "Investor statement and authorized evidence export"
    },
    {
      "role": "Reviewer / publisher",
      "responsibility": "Approves a specific reporting version and its evidence before publication, according to the reporting policy.",
      "record": "Version comparison, review decision, publication timestamp",
      "screen": "Publication review and revision history"
    }
  ],
  "vendors": [
    {
      "name": "FCI Lender Services",
      "category": "Loan servicing and source data",
      "capabilities": "Client portal with loan activity, payments, disbursements, notes, custom views, and Excel exports. FCI also documents API push/pull connectivity.",
      "integration": "Read-only loan exports or the customer's authorized API access can supply the servicing side of the evidence chain.",
      "boundary": "The detailed API article is dated May 16, 2022. Current account entitlements, field coverage, and a working schema require confirmation.",
      "sourceIds": [
        "fci-current",
        "fci-api"
      ],
      "urls": [
        "https://www.trustfci.com/",
        "https://loanservicing.myfci.com/fci-api/"
      ]
    },
    {
      "name": "Madison Management",
      "category": "Loan servicing and remittance reports",
      "capabilities": "The portal describes loan balances, histories, servicing notes, dates, and status. Its FAQ places accounting detail and remittance breakdowns in ShareFile.",
      "integration": "Combine the loan activity report with the corresponding remittance detail and settled bank transaction.",
      "boundary": "A live loan balance and a cash remittance have separate evidence. Public API coverage was not established in the inspected pages.",
      "sourceIds": [
        "madison-servicing",
        "madison-remittance"
      ],
      "urls": [
        "https://www.madisonmanagement.net/loan-servicing/",
        "https://www.madisonmanagement.net/frequently-asked-questions/"
      ]
    },
    {
      "name": "SN Servicing Corporation",
      "category": "Loan servicing and portfolio reporting",
      "capabilities": "Describes monthly workbooks containing loan and investor summaries, transactions, advances, fees, month-end snapshots, unapplied funds, and escrow, plus a reporting portal.",
      "integration": "A supplied workbook can anchor a file adapter for loan activity, servicing deductions, and remittance reconciliation.",
      "boundary": "The public description establishes report categories. Field names, historical availability, and actual export compatibility need a sample file.",
      "sourceIds": [
        "sn-reporting"
      ],
      "urls": [
        "https://www.snsc.com/SpecializedServicing.aspx"
      ]
    },
    {
      "name": "The Mortgage Office",
      "category": "Servicing software and lender portal",
      "capabilities": "Describes payment and escrow calculations, investor accounting, fund management, portals, and an API. Its lender portal includes loan detail, payment splits, and Excel export.",
      "integration": "Existing software can supply loan and investor records or serve as a broader operating alternative.",
      "boundary": "Vendor descriptions establish offered features. Licensed modules, enabled APIs, and the customer's data model require confirmation.",
      "sourceIds": [
        "tmo-servicing",
        "tmo-portal",
        "tmo-api"
      ],
      "urls": [
        "https://www.themortgageoffice.com/products/loan-servicing-software/",
        "https://www.themortgageoffice.com/features-hub/lender-portal/",
        "https://developers.themortgageoffice.com/"
      ]
    },
    {
      "name": "Juniper Square",
      "category": "Private-credit administration and investor reporting",
      "capabilities": "Describes loan administration connected to fund accounting and allocations, access to underlying calculations, and API-based integrations.",
      "integration": "A potential fund-accounting source or integrated operating alternative, depending on the fund and its chosen services.",
      "boundary": "The public private-credit offering does not establish this project's consumer-mortgage servicing fit, contracted services, or available account schema.",
      "sourceIds": [
        "juniper-credit",
        "juniper-api"
      ],
      "urls": [
        "https://www.junipersquare.com/who-we-serve/private-credit",
        "https://www.junipersquare.com/gpx/apis-and-integrations"
      ]
    }
  ],
  "unknowns": [
    {
      "id": "governing-terms",
      "artifact": "Fund entity and governing terms",
      "whyItMatters": "Defines what the fund owns, what each investor is entitled to, and which decisions belong to the manager.",
      "screens": [
        "Fund overview",
        "Investor statement",
        "Allocation basis"
      ],
      "calculations": [
        "Distribution waterfall",
        "Fees",
        "Preferred return",
        "Redemptions"
      ],
      "decision": "Replace the explicit sample policy with the approved fund policy and its version."
    },
    {
      "id": "loan-register",
      "artifact": "Loan tape, acquisition records, and loan terms",
      "whyItMatters": "Separates borrower principal from the fund's acquisition cost and establishes lien position, contractual dates, and asset identifiers.",
      "screens": [
        "Loan register",
        "Loan detail",
        "Portfolio composition"
      ],
      "calculations": [
        "UPB roll-forward",
        "Acquisition basis",
        "Delinquency",
        "Concentration"
      ],
      "decision": "Map actual loan identifiers and terms while retaining each record's source."
    },
    {
      "id": "servicer-evidence",
      "artifact": "Servicer sample exports and data dictionary",
      "whyItMatters": "Defines principal, interest, escrow, unapplied funds, advances, reversals, deductions, and source freshness.",
      "screens": [
        "Source records",
        "Loan history",
        "Cash bridge",
        "Exceptions"
      ],
      "calculations": [
        "Receipt classification",
        "Net remittance",
        "Duplicate detection",
        "Effective-date treatment"
      ],
      "decision": "Implement and verify a source-specific adapter against real sample records."
    },
    {
      "id": "settlement-evidence",
      "artifact": "Bank exports and remittance identifiers",
      "whyItMatters": "Connects recorded servicing activity to cash that actually settled into the fund account.",
      "screens": [
        "Reconciliation",
        "Cash bridge",
        "Exceptions"
      ],
      "calculations": [
        "Deposit matching",
        "Timing differences",
        "Available cash",
        "Unmatched amounts"
      ],
      "decision": "Set the matching rules and timing window from actual payment and bank records."
    },
    {
      "id": "accounting-policy",
      "artifact": "Accounting, valuation, expense, and reserve policies",
      "whyItMatters": "Defines the treatment of discounts, gains, accruals, expenses, reserves, and losses.",
      "screens": [
        "Fund overview",
        "Cash bridge",
        "Statement explanations"
      ],
      "calculations": [
        "Carrying value",
        "Income versus returned principal",
        "Expenses",
        "Reserves",
        "NAV if supported"
      ],
      "decision": "Attach each displayed measure to a dated policy and an explicit calculation basis."
    },
    {
      "id": "investor-positions",
      "artifact": "Investor register, capital history, classes, and side letters",
      "whyItMatters": "An investor's economic share can depend on effective dates and contractual class terms.",
      "screens": [
        "Investor statement",
        "Allocation basis",
        "Capital history"
      ],
      "calculations": [
        "Eligible capital",
        "Class allocation",
        "Time weighting",
        "Distribution rounding"
      ],
      "decision": "Use effective-dated positions and the applicable terms rather than a presumed current percentage."
    },
    {
      "id": "publication-policy",
      "artifact": "Disclosure matrix and publication policy",
      "whyItMatters": "Defines which records each account can inspect, who approves publication, and how corrections reach investors.",
      "screens": [
        "Manager workspace",
        "Investor statement",
        "Revision history",
        "Export"
      ],
      "calculations": [
        "Authorized evidence projection",
        "Publication eligibility",
        "Revision comparison"
      ],
      "decision": "Configure disclosure, approval, retention, and redaction rules for the actual fund."
    },
    {
      "id": "implementation-context",
      "artifact": "Existing prototype, deployment configuration, and integration entitlements",
      "whyItMatters": "Determines the reusable code, available connections, persistent storage, and enforceable identity boundaries.",
      "screens": [
        "Import",
        "Manager workspace",
        "Investor access",
        "Export and replay"
      ],
      "calculations": [
        "Mapping versions",
        "Deterministic replay",
        "Server-side authorization",
        "Data freshness"
      ],
      "decision": "Connect the reviewed workflow to the actual runtime and verify permission checks at every data boundary."
    }
  ],
  "sources": [
    {
      "id": "fci-current",
      "label": "FCI: client reporting and connectivity",
      "url": "https://www.trustfci.com/",
      "date": "Retrieved 2026-12-10",
      "tier": "Vendor product description",
      "boundary": "Describes offered portal, export, and connectivity capabilities."
    },
    {
      "id": "fci-api",
      "label": "FCI: API connectivity",
      "url": "https://loanservicing.myfci.com/fci-api/",
      "date": "2022-05-16",
      "tier": "Vendor technical explanation",
      "boundary": "Historical API description; current entitlements and field coverage need verification."
    },
    {
      "id": "madison-servicing",
      "label": "Madison Management: loan servicing",
      "url": "https://www.madisonmanagement.net/loan-servicing/",
      "date": "Retrieved 2026-12-10",
      "tier": "Vendor service description",
      "boundary": "Lists the portal's loan-activity fields and servicing categories."
    },
    {
      "id": "madison-remittance",
      "label": "Madison Management: accounting and remittance FAQ",
      "url": "https://www.madisonmanagement.net/frequently-asked-questions/",
      "date": "Retrieved 2026-12-10",
      "tier": "Vendor operating FAQ",
      "boundary": "Describes separate accounting files, deductions, and remittance detail."
    },
    {
      "id": "sn-reporting",
      "label": "SN Servicing: investor reporting",
      "url": "https://www.snsc.com/SpecializedServicing.aspx",
      "date": "Retrieved 2026-12-10",
      "tier": "Vendor service description",
      "boundary": "Lists workbook categories and portal capabilities; no authenticated export was tested."
    },
    {
      "id": "tmo-servicing",
      "label": "The Mortgage Office: servicing platform",
      "url": "https://www.themortgageoffice.com/products/loan-servicing-software/",
      "date": "Retrieved 2026-12-10",
      "tier": "Vendor product description",
      "boundary": "Describes offered servicing, accounting, portal, and integration features."
    },
    {
      "id": "tmo-portal",
      "label": "The Mortgage Office: lender portal",
      "url": "https://www.themortgageoffice.com/features-hub/lender-portal/",
      "date": "Retrieved 2026-12-10",
      "tier": "Vendor feature documentation",
      "boundary": "Describes loan drilldown, payment splits, and Excel export."
    },
    {
      "id": "tmo-api",
      "label": "The Mortgage Office: API documentation",
      "url": "https://developers.themortgageoffice.com/",
      "date": "Retrieved 2026-12-10",
      "tier": "Vendor developer documentation",
      "boundary": "Public API documentation exists; customer credentials and schema behavior were not exercised."
    },
    {
      "id": "juniper-credit",
      "label": "Juniper Square: private credit",
      "url": "https://www.junipersquare.com/who-we-serve/private-credit",
      "date": "Retrieved 2026-12-10",
      "tier": "Vendor product description",
      "boundary": "Describes loan administration, fund accounting, investor allocations, and calculation visibility."
    },
    {
      "id": "juniper-api",
      "label": "Juniper Square: APIs and integrations",
      "url": "https://www.junipersquare.com/gpx/apis-and-integrations",
      "date": "Retrieved 2026-12-10",
      "tier": "Vendor integration description",
      "boundary": "Describes developer integration surfaces; exact account coverage requires confirmation."
    }
  ]
};
