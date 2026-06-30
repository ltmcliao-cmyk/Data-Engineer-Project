# Development Log

This log summarizes the project journey from side-project planning to a working
data engineering POC. It is intentionally written as an engineering record, not
as a tutorial.

## Planning And Tool Selection

- Started from the goal of building an end-to-end data engineering portfolio
  project instead of several disconnected scripts.
- Used job-market research as the project topic: analyze what data engineer
  roles in Taiwan actually ask for.
- Studied Modern Data Stack concepts: data lake, data warehouse, ETL/ELT,
  workflow scheduling, BI dashboards, cloud deployment, and containerization.
- Chose a batch pipeline scope first because it is easier to explain and verify
  than streaming for an early portfolio project.

## Key Milestones

- Built a local Python crawler for 104 job postings.
- Switched from scraping HTML to capturing 104 API JSON because the site is
  front-end separated and the API response already contains the useful job data.
- Implemented Raw / Silver / Gold data layers:
  - Raw: original 104 API JSON by page.
  - Silver: Pydantic-based schema normalization and JSONL output.
  - Gold: keyword-based filtering for data-engineering related roles.
- Processed roughly 3,000 collected job postings and filtered them into about
  700 data-engineering related postings.
- Connected the cleaned data to BigQuery and Looker Studio for dashboard review.
- Containerized the pipeline with Docker and deployed it as a GCP Cloud Run Job.
- Scheduled the batch execution with Cloud Scheduler.
- The project presentation was later used by Institute for Information Industry
  as admissions / program-promotion material.

## Engineering Problems Solved

- Learned that local file handling with `pathlib` does not map directly to cloud
  object storage, then introduced `cloudpathlib` to reduce the gap between local
  and GCS paths.
- Iterated on Dockerfile setup for `uv`, Playwright, Linux dependencies, browser
  installation, cache directories, and Cloud Run runtime permissions.
- Separated Cloud Scheduler and Cloud Run Jobs responsibilities: Scheduler sends
  the trigger, while Cloud Run Jobs executes the batch workload and shuts down.
- Added salary normalization rules so daily/hourly wages and unrealistic salary
  placeholders do not pollute analytical output.

## Known Gaps

- The repository documents cloud deployment but does not expose project-specific
  GCP credentials, IAM bindings, project IDs, bucket names, or scheduler URLs.
- The current filter is keyword-based and explainable, but it is not an NLP
  classifier.
- A production version should add retry policy, monitoring, alerting, data
  quality checks, CI/CD, and a formal BigQuery loading step.
