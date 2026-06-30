# Deployment Notes

These notes explain how the cloud deployment was structured. They are not a
one-click deployment guide.

## Local Pipeline

The default runtime uses local paths:

```powershell
uv sync
uv run playwright install chromium
uv run python main.py
```

## Optional Cloud Mode

Cloud mode is controlled through environment variables:

```powershell
$env:USE_GCS = "true"
$env:GCS_BUCKET_NAME = "your-sanitized-bucket-name"
$env:MAX_PAGES = "10"
uv run python main.py
```

Do not commit real bucket names, service account keys, or project-specific values.

## Sanitized GCP Setup Shape

The original deployment used the following shape:

```powershell
$PROJ_ID = "your-gcp-project-id"
$REG     = "asia-east1"
$JOB     = "your-cloud-run-job"
$SCHED   = "your-cloud-scheduler-job"
$CRON    = "30 23 * * *"
$IMG     = "asia-east1-docker.pkg.dev/$PROJ_ID/your-repo/your-image:tag"
$SA      = "your-service-account@$PROJ_ID.iam.gserviceaccount.com"

gcloud run jobs deploy $JOB `
    --image $IMG `
    --region $REG `
    --tasks 1 `
    --cpu 1 `
    --memory 2Gi `
    --service-account $SA `
    --task-timeout 600s `
    --set-env-vars "PYTHONUNBUFFERED=1,PLAYWRIGHT_BROWSERS_PATH=/app/pw-browsers,USE_GCS=true,GCS_BUCKET_NAME=your-sanitized-bucket-name"

gcloud scheduler jobs create http $SCHED `
    --schedule $CRON `
    --time-zone "Asia/Taipei" `
    --uri "https://${REG}-run.googleapis.com/apis/run.googleapis.com/v1/namespaces/${PROJ_ID}/jobs/${JOB}:run" `
    --http-method POST `
    --oauth-service-account-email $SA `
    --location $REG
```

## Debugging Notes From The Project

- Dockerfile took multiple iterations because Playwright, uv, Linux system
  dependencies, cache directories, and Cloud Run permissions had to work together.
- `pathlib.Path` worked locally, but cloud object storage required path operations
  compatible with `cloudpathlib`.
- Cloud Scheduler and Cloud Run Jobs require separate thinking: Scheduler triggers
  the job, while Cloud Run Jobs executes the batch workload and then shuts down.
- A production version should add retry policy, monitoring, alerting, data quality
  checks, CI/CD, and a more formal BigQuery loading step.
