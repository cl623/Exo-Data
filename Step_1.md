
# Step 1: Build the Initial Source and Series Registry

## Goal

The first step is to create a small, structured list of public external data sources and data series that may be useful for accounting, auditing, and risk analytics.

At this stage, the goal is **not** to collect all possible data. The goal is to build a clean pilot registry that can later be expanded.

---

## 1. Create Two Starter Files

You should create two CSV files:

```text
exo_source_registry.csv
exo_series_registry.csv
```

The first file records **data sources**.

The second file records **specific data series or variables**.

---

# File 1: `exo_source_registry.csv`

This file records where the data come from.

Use these columns:

```csv
source_id,source_name,provider,domain,base_url,api_available,methodology_available,vintage_available,release_date_available,notes
```

Example:

```csv
source_id,source_name,provider,domain,base_url,api_available,methodology_available,vintage_available,release_date_available,notes
FRED,Federal Reserve Economic Data,Federal Reserve Bank of St. Louis,Macroeconomic,https://fred.stlouisfed.org/,yes,yes,yes,yes,Good for macroeconomic and financial indicators
BLS,Bureau of Labor Statistics,Bureau of Labor Statistics,Labor and price data,https://www.bls.gov/,yes,yes,limited,yes,Good for CPI PPI employment wages and industry-level data
SEC,SEC EDGAR,U.S. Securities and Exchange Commission,Company filings,https://www.sec.gov/edgar,yes,yes,no,yes,Good for 10-K filing dates XBRL and firm-level disclosures
REGDATA,RegData,Mercatus Center,Regulatory data,https://www.regdata.org/,limited,yes,no,limited,Good for regulatory restriction and agency-level exposure
FEDREG,Federal Register,Federal Register,Regulatory text,https://www.federalregister.gov/,yes,yes,no,yes,Good for rulemaking and agency activity
```

---

# File 2: `exo_series_registry.csv`

This file records the actual variables you may collect.

Use these columns:

```csv
series_id,source_id,provider_series_id,series_name,domain,frequency,unit,geography_level,industry_level,potential_use_case,methodology_doc_url,human_review_status
```

Example starter version:

```csv
series_id,source_id,provider_series_id,series_name,domain,frequency,unit,geography_level,industry_level,potential_use_case,methodology_doc_url,human_review_status
FRED_CPIAUCSL,FRED,CPIAUCSL,Consumer Price Index for All Urban Consumers,Price inflation,Monthly,Index,National,None,Revenue expectation; cost expectation; macro control,,Pending
FRED_PCE,FRED,PCE,Personal Consumption Expenditures,Consumer demand,Monthly,Billions of dollars,National,None,Revenue expectation; demand environment,,Pending
FRED_DSPIC96,FRED,DSPIC96,Real Disposable Personal Income,Consumer demand,Monthly,Billions of chained dollars,National,None,Revenue expectation; going concern; macro control,,Pending
FRED_UNRATE,FRED,UNRATE,Unemployment Rate,Labor market,Monthly,Percent,National,None,Going concern; allowance; demand risk,,Pending
FRED_FEDFUNDS,FRED,FEDFUNDS,Federal Funds Effective Rate,Interest rate,Monthly,Percent,National,None,Going concern; financing risk; discount rate,,Pending
BLS_CUUR0000SA0,BLS,CUUR0000SA0,Consumer Price Index All Urban Consumers,Price inflation,Monthly,Index,National,None,Revenue expectation; cost expectation,,Pending
BLS_PCUSOP3000SOP3000,BLS,PCUSOP3000SOP3000,Producer Price Index by Commodity Final Demand,Producer price,Monthly,Index,National,None,COGS expectation; input cost pressure,,Pending
SEC_SUBMISSIONS,SEC,company_submissions,Company Submission Metadata,Filing data,Event-based,JSON,Firm,None,Filing date; reporting lag; disclosure analysis,,Pending
REGDATA_AGENCY_INDUSTRY,REGDATA,industry_agency_year,Industry-Year-Agency Regulatory Restrictions,Regulatory risk,Annual,Restriction count,Industry,Industry,Regulatory exposure; 10-K agency disclosure precision,,Pending
FEDREG_AGENCY_RULES,FEDREG,agency_documents,Agency Rulemaking Documents,Regulatory activity,Daily,Document count,National,Agency,Regulatory risk; agency activity; disclosure pressure,,Pending
```

---

# Your First Practical Task

For now, build these two CSVs manually.

Do **not** automate yet.

The first version should include around:

```text
5 data sources
10–20 data series
```

This is enough to test the database design.

---

# Why This Step Matters

This step creates the foundation of the whole system.

Before AI can collect methodology documents or before Python can download data, the system needs to know:

```text
Which source?
Which series?
What does it measure?
What domain does it belong to?
What use case might it support?
Does it need human review?
```

Without this registry, the AI agent would be too unconstrained.

---

# Suggested First Version for Your Project

Because your research connects AuditExo and regulatory disclosure, I recommend this initial scope:

## Source Scope

```text
FRED
BLS
SEC EDGAR
RegData
Federal Register
```

## Use Case Scope

```text
AuditExo revenue / COGS expectation
Going concern / macro risk
Regulatory exposure
10-K agency disclosure precision
```

## Data Domains

```text
Macroeconomic data
Price and cost data
Labor market data
Company filing data
Regulatory data
```

---

# One-Sentence Description of Step 1

> The first step is to create a small source and series registry that identifies the public external data sources, the specific data series to be collected, their basic metadata, and their potential accounting, auditing, or risk-related use cases.

---

你现在可以先在 Excel 里建这两个表。下一步才是：用 Python 把这两个 CSV 读进 DuckDB，正式生成数据库。
