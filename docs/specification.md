# Portfolio Statement Specification

## Extraction

Read every PDF in `data/input/pdf/`. Use passwords in `data/input/secrets/pwd.dat` sequentially. Extract only portfolio, account, holding, or summary sections and ignore transactions.

Each JSON item contains:

`StatementDate`, `AMC`, `FolioNumber`, `Scheme`, `ISIN`, `Units`, `NAVDate`, `NAV`, `Cost`, `CurrentValue`, `Classification`.

Dates use `dd-mmm-yyyy`. Folio values discard `/` and everything after it. Missing ISIN values remain blank. Missing NAV dates use the statement date.

## Classification

1. If the scheme contains `Index`, use `Index Fund`.
2. Otherwise, if it contains `Short Term`, `Medium Term`, `Long Term`, `Credit Risk`, `Liquid`, `Bond`, or `Debt`, use `Debt Fund`, unless the scheme also contains `Equity`.
3. Otherwise, use `Equity Fund`.

## AMC Overrides

Overrides are applied during PDF extraction and saved into JSON. HTML rendering reads the JSON values directly.

| Extracted name | JSON name |
| --- | --- |
| Aditya Birla Sun Life AMC Ltd | Aditya Birla SL MF |
| Axis Mutual Fund | Axis MF |
| Baroda BNP Paribas | Baroda BNP Paribas MF |
| BARODA BNP PARIBAS | Baroda BNP Paribas MF |
| Canara Robeco | Canara Robeco MF |
| DSP Mutual Fund | DSP MF |
| HDFC Mutual Fund | HDFC MF |
| HSBC | HSBC MF |
| ICICI Prudential Asset Management Company Limited | ICICI Prudential MF |
| Prism | Jio Blackrock |
| Kotak Mutual Fund | Kotak MF |
| SBI Mutual Fund | SBI MF |

## HTML

The report reads curated JSON, includes all configured display columns except ISIN, formats rupee amounts with commas and two decimals, includes a CurrentValue total, and renders valuation charts by Classification and AMC.
