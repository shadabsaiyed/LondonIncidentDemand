# Data Source and Preparation

## Data Source

This project uses historical incident records published by the London Fire Brigade through the London Datastore.

- **Dataset:** London Fire Brigade Incident Records (2018–2023)
- **Publisher:** London Fire Brigade
- **Source:** https://data.london.gov.uk/dataset/london-fire-brigade-incident-records-em8xy
- **Licence:** Open Government Licence v2.0
- **Licence details:** https://www.nationalarchives.gov.uk/doc/open-government-licence/version/2/

## Original Workbook

The original Excel workbook is not included in this repository to avoid distributing a separate copy of the source dataset.

To rebuild the prepared dataset, download the 2018–2023 incident workbook from the source catalogue and save it as:

`data/lfb_2018_2023.xlsx`

## Data Preparation

Run `prepare.py` from the project root to generate the weekly dataset.

The preparation process:

1. Reads the Excel workbook in read-only mode.
2. Extracts the incident ID, incident date and incident group.
3. Validates dates and incident categories.
4. Identifies duplicate and conflicting incident IDs.
5. Aggregates daily incident counts.
6. Uses `weekly.sql` to aggregate incidents into Monday-start weeks.
7. Saves the prepared dataset to `output/weekly.csv`.

The forecasting pipeline uses this prepared weekly CSV. Therefore, downloading the original workbook is optional when running the project with the supplied output files.

## Data Scope

| Attribute | Description |
|---|---|
| Period | 1 January 2018 – 24 December 2023 |
| Categories | Fire, False Alarm and Special Service |
| Frequency | Weekly |
| Week definition | Monday to Sunday |
| Aggregation | Incident counts per category per week |
| Prepared dataset | `output/weekly.csv` |

The final incomplete week is excluded to maintain consistent weekly observations.

## Data Usage and Licensing

The incident records are published under the Open Government Licence v2.0. Refer to the licence terms and the original London Datastore catalogue for conditions of reuse and attribution.

This project uses the source data for educational, analytical and forecasting purposes.