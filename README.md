# PAS Project Controls - Version 1 Prototype

This is the first build of the PAS Project Controls dashboard.

## What this version does

- Manual spreadsheet uploads
- Company dashboard
- Job dashboard with dropdown selector
- Variations register
- Budget vs Actual vs Forecast view
- Cost breakdown charts
- Excel report export
- PAS-styled interface

## Main upload

The most important upload is the **Management Forecast Workbook**, because it already contains:

- PM
- Job number
- Site/job name
- Forecast revenue
- Valuation
- Aggregates & Concrete
- Plant
- Materials
- Fuel/Vans
- Labour/Manpower
- Subbies
- Overheads

## How to run locally

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Deployment

This app is ready to deploy to Streamlit Community Cloud.

Upload these files to GitHub:

- app.py
- requirements.txt
- README.md

Then deploy the repo from Streamlit.

## Important note

This is V1 prototype logic. It uses manual uploads and session-based processing.

For the proper live version, the next build stage should connect to Supabase so data is stored online and available to all users at any time.
