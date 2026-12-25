# London Incident Demand Forecast

An end-to-end time-series forecasting project that analyses historical London Fire Brigade incident records and predicts weekly demand across three incident categories:

- Fire
- False Alarm
- Special Service

The project compares a Poisson gradient boosting model against three baseline forecasting methods, evaluates performance on a chronological holdout period and investigates prediction errors through residual diagnostics.

It also includes an interactive dashboard built with Streamlit and Plotly to explore incident trends, model performance and forecasting errors.

## Project Overview

**Research question:** How accurately can weekly London Fire Brigade incident demand be forecast using historical observations?

The project covers:

- Data validation and preparation.
- Exploratory analysis of historical incident patterns.
- Weekly time-series aggregation using SQL.
- Lag-based feature engineering.
- Machine learning model training.
- Baseline comparison and chronological evaluation.
- Residual analysis and automated verification.
- Interactive data visualisation through a Streamlit dashboard.

## Dataset

**Source:** London Fire Brigade incident records, published through the London Datastore.

- **Period:** January 2018 – December 2023
- **Frequency:** Weekly
- **Target:** Number of incidents per category per week
- **Categories:** Fire, False Alarm and Special Service

The original workbook contains incident-level records. These are validated, deduplicated and aggregated into weekly category-level counts.

The final incomplete week is excluded from the forecasting dataset.

The supplied weekly dataset allows the forecasting pipeline and dashboard to run without downloading the original workbook.

For source information, preparation details and licensing, see [`data/README.md`](data/README.md).

## Methodology

### 1. Data Preparation

- Read the original Excel workbook in read-only mode.
- Validate incident dates, categories and identifiers.
- Detect duplicate and conflicting incident IDs.
- Aggregate daily incident counts.
- Use SQLite and SQL to generate Monday-start weekly counts.
- Validate the resulting dataset.

### 2. Exploratory Data Analysis

Explore historical incident demand and calculate descriptive statistics for the development period.

### 3. Feature Engineering

The forecasting model uses historical information, including:

- Previous week incident counts.
- Lagged values from earlier weeks.
- Four-week and thirteen-week rolling averages.
- Annual seasonal features using sine and cosine transformations.
- Incident category indicators.

Features are constructed using past observations to avoid target leakage.

### 4. Forecasting Models

Four methods are compared:

| Method | Description |
|---|---|
| Previous week | Uses the previous week's incident count |
| Four-week mean | Uses the average of the previous four weeks |
| Seasonal 52 | Uses the corresponding week from the previous year |
| Gradient boosting | Poisson HistGradientBoostingRegressor |

### 5. Model Evaluation

The dataset is divided chronologically:

| Period | Purpose |
|---|---|
| 2018–2021 | Model development |
| 2022 | Validation and model selection |
| 2023 | Final holdout evaluation |

The 2023 test period contains 51 complete weeks.

Evaluation uses:

- Mean Absolute Error (MAE)
- Root Mean Squared Error (RMSE)
- Prediction Bias
- Weighted Absolute Percentage Error (WAPE)

Prediction bias is calculated as predicted values minus actual values. Positive bias indicates overall overprediction, while negative bias indicates overall underprediction.

The evaluation follows a one-week-ahead rolling approach: actual observations from preceding weeks are available when generating each subsequent week's features. It is not a recursive 51-week forecast made without updating observations.

### 6. Residual Diagnostics

The project examines prediction errors over time and their distribution to identify systematic underprediction, overprediction and unusually large errors.

## Results

### Overall Test Performance (2023)

| Method | MAE | RMSE | Bias | WAPE |
|---|---:|---:|---:|---:|
| Previous week | 59.97 | 77.89 | -2.31 | 7.41% |
| Four-week mean | 59.84 | 84.33 | +1.29 | 7.40% |
| Seasonal 52 | 106.42 | 153.76 | -5.42 | 13.16% |
| **Gradient boosting** | **58.80** | **76.55** | **+1.16** | **7.27%** |

Gradient boosting achieved the lowest overall MAE, RMSE and WAPE. However, its MAE improvement over the four-week mean was modest (approximately 1.7%).

### Performance by Incident Category

| Category | Best-performing method | MAE |
|---|---|---:|
| False Alarm | Four-week mean | 69.48 |
| Fire | Gradient boosting | 42.30 |
| Special Service | Previous week | 60.51 |

The results show that a single forecasting approach does not perform best for every incident category.

The seasonal 52-week baseline performed substantially worse than the other methods on this test period.

**Interpretation:** Gradient boosting provides the best overall result, but the improvement is relatively small. The baseline comparisons are important because they show that simpler forecasting methods remain competitive.

Full evaluation results are available in `output/metrics.csv`.

## Interactive Dashboard

The project includes an interactive dashboard developed using **Streamlit** and **Plotly**.

The dashboard provides four main sections:

**1. Incident Trends**
- Interactive weekly incident demand visualisation.
- Category selection and historical date-range filters.
- Category-level descriptive statistics.

**2. Model Performance**
- Comparison of forecasting methods using MAE, RMSE, Bias and WAPE.
- Overall and category-wise model performance.
- Validation-period results.

**3. Error Diagnostics**
- Actual versus predicted incident counts.
- Residual patterns over time.
- Residual distribution.
- Category-level error analysis.

**4. Historical Forecast**
- Visualisation of the next-week forecast generated by the pipeline.
- Forecast values for all three incident categories.

### Launch the Dashboard

After installing the project dependencies and ensuring the supplied output files are available, run:

```bash
python -m streamlit run app.py
```

The dashboard opens locally in your web browser, usually at:

`http://localhost:8501`

The dashboard reads the existing CSV outputs generated by the forecasting pipeline. Run `python run_project.py` first if these outputs need to be regenerated.

## Project Structure

```text
LondonIncidentDemand/
│
├── .gitignore
├── app.py
├── diagnostics.py
├── explore.py
├── forecast.py
├── prepare.py
├── README.md
├── requirements.txt
├── run_project.py
├── verify.py
├── weekly.sql
│
├── data/
│   └── README.md
│
├── models/
│   └── forecast.joblib
│
└── output/
    ├── actual_vs_predicted.png
    ├── backtest.csv
    ├── backtest.png
    ├── development.png
    ├── development_summary.csv
    ├── metrics.csv
    ├── next_week.csv
    ├── residual_distribution.png
    ├── residuals_over_time.png
    ├── validation.csv
    └── weekly.csv
```

The original Excel workbook and generated SQLite database are not included in the repository. The `.gitignore` file excludes temporary files, Python caches and local development settings.

## Installation and Usage

### Requirements

- Python 3.14.10 (tested environment).
- Windows 11 (tested environment).

### 1. Clone the Repository

```bash
git clone https://github.com/YOUR_USERNAME/LondonIncidentDemand.git
cd LondonIncidentDemand
```

Replace `YOUR_USERNAME` with your GitHub username after publishing the repository.

Alternatively, download and extract the repository ZIP.

### 2. Create a Virtual Environment

**Windows PowerShell:**

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**Linux / macOS:**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install Dependencies

```bash
python -m pip install -r requirements.txt
```

### 4. Run the Complete Pipeline

```bash
python run_project.py
```

The pipeline executes all five stages:

1. Exploratory analysis.
2. Model training and evaluation.
3. Next-week prediction.
4. Residual diagnostics.
5. Automated verification.

After successful execution, inspect the `output/` directory for the generated charts, evaluation results and forecasts.

### 5. Launch the Dashboard

```bash
python -m streamlit run app.py
```

## Individual Pipeline Commands

Each stage can also be executed separately:

```bash
python explore.py
python forecast.py train
python forecast.py predict
python diagnostics.py
python verify.py
```

## Generated Outputs

| Output | Description |
|---|---|
| `weekly.csv` | Prepared weekly incident counts |
| `development_summary.csv` | Descriptive statistics |
| `metrics.csv` | Forecasting model comparison |
| `validation.csv` | Validation-period evaluation |
| `backtest.csv` | Actual and predicted test observations |
| `next_week.csv` | Historical next-week forecast |
| `development.png` | Development-period visualisation |
| `backtest.png` | Forecasting backtest visualisation |
| `actual_vs_predicted.png` | Actual versus predicted values |
| `residuals_over_time.png` | Residual patterns over time |
| `residual_distribution.png` | Residual distribution |
| `forecast.joblib` | Saved forecasting model |

## Rebuilding the Dataset from the Original Workbook

The original Excel workbook is optional because the prepared weekly dataset is supplied with the project.

To rebuild the data from the original source, download the 2018–2023 workbook from the [London Datastore](https://data.london.gov.uk/dataset/london-fire-brigade-incident-records-em8xy).

Save it as:

```text
data/lfb_2018_2023.xlsx
```

Then run:

```bash
python prepare.py data/lfb_2018_2023.xlsx
python run_project.py
```

The reference workbook has the following SHA-256 checksum:

```text
3248bc20f2bf9bac0c8c17c48d4cabd5a7cc1dc142078d85548b3e12beced9fe
```

Reference data preparation produced:

- 670,635 nonblank workbook records.
- 1,955 records in the final six days, which form an incomplete week.
- 668,680 distinct incidents after deduplication.
- 936 category-week observations.

## Important Forecasting Limitation

The dataset ends on 24 December 2023.

Consequently, the supplied `next_week.csv` contains a historical demonstration forecast for **25 December 2023**. It is not a live forecast for the current year.

The project demonstrates a reproducible forecasting workflow using historical data rather than a real-time incident demand system.

## Technologies Used

| Technology | Purpose |
|---|---|
| Python | Data processing and forecasting |
| pandas | Data manipulation |
| NumPy | Numerical operations |
| scikit-learn | Machine learning |
| Matplotlib | Static data visualisation |
| Plotly | Interactive visualisations |
| Streamlit | Interactive dashboard |
| SQLite | Data storage and SQL aggregation |
| SQL | Weekly time-series aggregation |
| openpyxl | Excel workbook processing |
| joblib | Model persistence |


## Dashboard Screenshots

### Incident Trends
![Incident Trends](screenshots/incident-trends.png)

### Model Performance
![Model Performance](screenshots/model-performance.png)

### Error Diagnostics
![Error Diagnostics](screenshots/error-diagnostics.png)

### Historical Forecast
![Historical Forecast](screenshots/historical-forecast.png)


## Data Source and Licence

Data published by the London Fire Brigade through the London Datastore.

[London Fire Brigade Incident Records](https://data.london.gov.uk/dataset/london-fire-brigade-incident-records-em8xy)

The source dataset is published under the [Open Government Licence v2.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/2/).

The licence for the source data is separate from any licence applied to this project's code.
