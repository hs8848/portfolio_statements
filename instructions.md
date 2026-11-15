# Mutual Fund Consolidated Statement Generator

> Canonical project rules are maintained in [docs/specification.md](docs/specification.md). This file remains as the detailed source-process reference.

## Description
To generate a consolidated Mutual Fund (MF) statement using statements provided by Asset Management Companies (AMC).

## Input 
Asset Management Companies (AMC) provide regular Mutual Fund (MF) statements as pdf files. These statements have the following details as part of a Portfolio Summary in the pdf file.
- Folio Number or Folio
- Statement Date
- Scheme Name or Scheme
- ISIN number
- Units or Unit Balance or Units held or Balance Units or something similar
- NAV Date (if missing, use the statement date)
- NAV or Last NAV or Last Declared NAV or something similar
- Cost of Investment or Cost
- Current Value
Each AMC provides a statement as a pdf file. Multiple such pdf files are located in folder titled 'input'.

## Rules
- Some pdf files are password protected. The possible passwords to open the files are kept in a file called pwd.dat. Use the passwords given in this dat file sequentially to open the statement pdf file. 
- Read each pdf file and extract these values from the Portfolio Summary section into a JSON file output: StatementDate, AMC, FolioNumber, Scheme, ISIN, Units, NAVDate, NAV, Cost, CurrentValue, Classification
- Date formats must be dd-mmm-yyyy
- In some files, the Portfolio Summary is also called Account Summary or Holding Summary simply Summary.
- File also has a Transaction details section, providing details of purchases made in the last several months. Ignore the Transaction details section. 
- ISIN or ISIN Number is a 12 character, alphanumeric, unique identifier for each Mutual Fund. For Indian securities, ISIN starts with 'IN' e.g. INF209K01LB2. If not available in the pdf statement, leave it as blank. 
- AMC name is in the beginning of the file e.g. HSBC Mutual Fund, Aditya Birla Sun Life Mutual Fund, etc.
- Folio or Folio Number can sometimes have a "/" character in them. Ignore the "/" character and anything that comes after it. E.g. if the Folio number is 1234567/32, use only 1234567 as the folio number.
- Classify each entry into Equity or Debt or Index fund.
- Classify a fund as an Index Fund if it has the word Index in it. 
- Classify a fund as a Debt Fund if ti has a of the phrases 'Short Term', 'Medium Term', 'Long Term', 'Credit Risk', 'Liquid', 'Bond', 'Debt', 'Bond'. And a Debt Fund MUST NOT have the word Equity in it. 
- Anything that is not an Index fund or a Debt Fund, classify it as an Equity Fund

## Name Overrides
- For the AMC names extracted from the pdf file, when creating JSON, use the below overrides.

| Extracted Name | Name to use in HTML | 
| -------------- | ------------------- |
| Aditya Birla Sun Life AMC Ltd | Aditya Birla SL MF |
| Axis Mutual Fund | Axis MF |
| Baroda BNP Paribas | Baroda BNP Paribas MF |
| Canara Robeco | Canara Robeco MF |
| DSP Mutual Fund | DSP MF |
| HDFC Mutual Fund | HDFC MF |
| HSBC | HSBC MF |
| ICICI Prudential Asset Management Company Limited | ICICI Prudential MF |
| Prism | Jio Blackrock |
| Kotak Mutual Fund | Kotak MF |
| SBI Mutual Fund | SBI MF |

## Output
- Return one JSON object per portfolio item. Do not add explanatory text.
