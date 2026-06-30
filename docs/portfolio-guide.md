# Portfolio Guide

## How To Read This Project

This project should be evaluated as a data pipeline POC. It is not presented as
a production-ready product or a fully reusable open-source deployment template.

The goal is to show that the author can:

- Convert a real job-market question into a data engineering problem.
- Build a batch data pipeline from raw source data to analytical output.
- Clean semi-structured job data into a schema suitable for BigQuery and BI.
- Use cloud batch execution and scheduling to automate a workflow.
- Explain security boundaries when publishing a cloud-related project publicly.

## Resume Version

Built a 104 data engineer job-market analysis pipeline POC using Python,
Playwright, Pydantic, Docker, GCP Cloud Run Jobs, Cloud Scheduler, Cloud Storage,
BigQuery, and Looker Studio. Processed roughly 3,000 job postings into about 700
data-engineering related records through a Raw / Silver / Gold data flow; the
project presentation was later used by Institute for Information Industry as
admissions / program-promotion material.

## Interview Version

I wanted to understand what the data engineer job market actually asks for, so I
built a pipeline around 104 job postings. The crawler captures 104 API JSON, the
cleaning layer normalizes fields with Pydantic, and the filtering layer uses YAML
keyword rules to produce a Gold dataset of data-engineering related roles. I then
deployed the workflow as a GCP Cloud Run Job triggered by Cloud Scheduler and
used BigQuery / Looker Studio for analysis.

I would position this as a POC, not a production product. The next production
steps would be retries, monitoring, data quality checks, CI/CD, and stronger
classification logic.

## What To Show In GitHub

- README first screen: positioning, metrics, architecture, screenshots.
- `docs/cloud-architecture.md`: GCP component responsibilities and data flow.
- `docs/deployment-notes.md`: sanitized deployment shape and debugging notes.
- `docs/development-log.md`: project journey and engineering problems solved.
- `docs/assets/`: selected screenshots that show stable project behavior without
  exposing cloud identifiers. Avoid screenshots from temporary failure/debug
  periods unless they are clearly explained in a troubleshooting section.
