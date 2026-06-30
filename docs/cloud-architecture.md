# Cloud Architecture

This project was deployed as a GCP batch data pipeline during the course project.
The public repository documents the architecture without exposing project-specific
credentials, IAM bindings, bucket names, dataset IDs, or scheduler settings.

## Data Flow

```mermaid
flowchart LR
    A["104 job search page"] --> B["Playwright intercepts API headers"]
    B --> C["requests fetches 104 API JSON"]
    C --> D["Raw Data: original JSON"]
    D --> E["Pydantic cleaner"]
    E --> F["Silver Data: typed and flattened JSONL"]
    F --> G["keyword.yaml filter"]
    G --> H["Gold Data: DE-focused JSONL"]
    H --> I["Cloud Storage"]
    I --> J["BigQuery"]
    J --> K["Looker Studio dashboard"]
```

## GCP Components

- Artifact Registry stores the Docker image that contains the crawler and runtime.
- Cloud Scheduler triggers the batch pipeline on a fixed schedule.
- Cloud Run Jobs pulls the image, runs `main.py`, and stops after the batch job finishes.
- Cloud Storage keeps the raw, silver, and gold data layers.
- BigQuery stores cleaned analytical tables for SQL queries and BI usage.
- Looker Studio connects to BigQuery for dashboard presentation.

## What Is Not Reproducible From This Repository

The GCP deployment cannot be cloned and reproduced directly from this public repo.
The following values are intentionally excluded:

- GCP credentials and service account keys
- Project ID, bucket names, dataset IDs, and service account emails
- IAM policy bindings
- Cloud Scheduler job URI and OAuth settings
- Real production-like data dumps

This is intentional. The repository is designed for code review, portfolio review,
and local pipeline inspection.
