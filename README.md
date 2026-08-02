# 104 資料工程師職缺分析系統

以 104 資料工程師職缺為資料來源，建立一個資料管線 POC，驗證從資料擷取、清理、分層、雲端排程到 BI 視覺化的流程，並用分析結果回饋資料工程求職策略。

> GCP credentials, project-specific IAM roles, bucket names, dataset IDs, and scheduler settings are excluded for security and cost-control reasons. This repository documents the cloud deployment architecture and provides local pipeline code for review.

## Highlights

- Built an end-to-end data engineering POC from job-market question to dashboard.
- Processed roughly 3,000 collected 104 job postings and filtered them into about 700 data-engineering related postings.
- Implemented a Raw / Silver / Gold pipeline with Python, Pydantic, YAML keyword rules, and BigQuery-oriented schema design.
- Deployed the batch workflow on GCP with Docker, Artifact Registry, Cloud Run Jobs, Cloud Scheduler, Cloud Storage, BigQuery, and Looker Studio.
- The project presentation was later used by Institute for Information Industry as admissions / program-promotion material.

## Portfolio Preview

| Local collection | Gold output | Scheduler concept |
| --- | --- | --- |
| ![Local raw fetch success](docs/assets/local-raw-fetch-success.png) | ![Gold output redacted](docs/assets/local-gold-output-redacted.png) | ![Cloud Scheduler trigger options](docs/assets/cloud-scheduler-trigger-options.png) |

## Project Positioning

This is a data pipeline proof of concept, not a production-ready SaaS product or a one-click GCP deployment template.

The repository is designed to show:

- How a real job-market question can be translated into a data engineering workflow.
- How raw 104 job data is cleaned into structured analytical records.
- How a Raw / Silver / Gold data flow can be implemented in Python.
- How the same pipeline was adapted for GCP batch execution with Cloud Run Jobs and Cloud Scheduler.
- How the cleaned data can support BigQuery and Looker Studio analysis.

## Architecture

```mermaid
flowchart LR
    A["104 API JSON"] --> B["Raw Data"]
    B --> C["Pydantic cleaning"]
    C --> D["Silver JSONL"]
    D --> E["keyword.yaml filtering"]
    E --> F["Gold JSONL"]
    F --> G["Cloud Storage / BigQuery"]
    G --> H["Looker Studio"]
```

## Local Pipeline

The local pipeline is the reviewable part of this repository. It shows how
`main.py` wires the collector, cleaner, and filter together.

```powershell
uv sync
uv run playwright install chromium
uv run python main.py
```

By default, the script uses local paths. Optional GCS mode is controlled through
environment variables:

```powershell
$env:USE_GCS = "true"
$env:GCS_BUCKET_NAME = "your-sanitized-bucket-name"
uv run python main.py
```

Pipeline stages:

1. `src/collector.py` uses Playwright to intercept the 104 API request context, then uses `requests` to fetch job JSON.
2. `src/cleaner.py` converts raw dictionaries into a Pydantic schema, normalizes salary/date fields, flattens key fields, and writes Silver JSONL.
3. `src/filter.py` loads keyword lists from YAML and filters jobs into Gold JSONL for data engineering related roles.
4. `configs/paths.py` switches between local file paths and optional GCS paths.

## Cloud Deployment

The course project was deployed on GCP with this shape:

- Artifact Registry stored the Docker image.
- Cloud Scheduler triggered the batch job every day at 23:30 Asia/Taipei time.
- Cloud Run Jobs executed the crawler pipeline and shut down after completion.
- Cloud Storage held Raw, Silver, and Gold data layers.
- BigQuery and Looker Studio were used for analysis and dashboarding.

Cloud deployment documentation:

- [Cloud architecture](docs/cloud-architecture.md)
- [Deployment notes](docs/deployment-notes.md)
- [Crawler failure analysis](docs/crawler-failure-analysis.md)
- [Development log](docs/development-log.md)
- [Portfolio guide](docs/portfolio-guide.md)
- [Sanitized config example](configs/example.yaml)

## Tech Stack

- Python 3.11
- Playwright
- requests
- Pydantic
- PyYAML
- cloudpathlib
- Docker
- uv
- GCP Cloud Run Jobs
- GCP Cloud Scheduler
- Cloud Storage
- BigQuery
- Looker Studio

## Data Model

The cleaned job schema keeps fields useful for job-market analysis:

- `job_id`
- `job_title`
- `company_name`
- `location`
- `salary_low`
- `salary_high`
- `appear_date`
- `job_url`
- `description`
- `required_skills`
- `related_majors`
- `scraped_at`
- `is_DE`

See `configs/bq_schemas/104_schema.json` for the BigQuery-oriented schema.

## Security And Reproducibility Notes

This public repository intentionally does not include:

- GCP service account keys
- real project IDs
- real bucket names
- IAM policy bindings
- Cloud Scheduler OAuth settings
- large raw data dumps intended only for local experimentation

For portfolio review, the important evidence is the pipeline code, architecture, sanitized deployment notes, and carefully selected execution/result screenshots.

## Limitations

- This is a POC, so it does not include production-grade retries, monitoring, alerting, or CI/CD.
- 104 page structure and API behavior may change.
- Job data can be incomplete or biased by search keyword and collection timing.
- The keyword-based filter is explainable and simple, but not a full NLP classifier.
- Cloud deployment requires project-specific GCP setup that is intentionally not public.

## Next Steps

- Add only screenshots that represent stable, successful project behavior under `docs/assets/`.
- Add a small sample raw JSON file and a local-only sample command.
- Add data quality checks for required fields and duplicate job IDs.
- Add BigQuery load scripts with sanitized configuration.
- Add a clean final-result screenshot or short demo video for portfolio review.
