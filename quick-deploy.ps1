# Quick deployment script - simplest way to deploy

param(
    [Parameter(Mandatory=$true)]
    [string]$ProjectId,
    [string]$Region = "us-central1"
)

Write-Host "=========================================" -ForegroundColor Cyan
Write-Host "Quick Deployment to Google Cloud" -ForegroundColor Cyan
Write-Host "=========================================" -ForegroundColor Cyan
Write-Host ""

# Check gcloud
if (-not (Get-Command gcloud -ErrorAction SilentlyContinue)) {
    Write-Host "ERROR: gcloud CLI not found. Please install Google Cloud SDK." -ForegroundColor Red
    exit 1
}

# Set project
Write-Host "Setting project to $ProjectId..." -ForegroundColor Yellow
gcloud config set project $ProjectId

if ($LASTEXITCODE -ne 0) {
    Write-Host "ERROR: Failed to set project" -ForegroundColor Red
    exit 1
}

# Enable APIs
Write-Host "Enabling required APIs..." -ForegroundColor Yellow
gcloud services enable cloudbuild.googleapis.com run.googleapis.com artifactregistry.googleapis.com --project=$ProjectId

# Deploy backend
Write-Host ""
Write-Host "=========================================" -ForegroundColor Cyan
Write-Host "Step 1: Deploying Backend" -ForegroundColor Cyan
Write-Host "=========================================" -ForegroundColor Cyan
Write-Host ""
Set-Location backend-langgraph

gcloud run deploy ai-weather-backend `
    --source . `
    --region $Region `
    --allow-unauthenticated `
    --port 8000 `
    --memory 2Gi `
    --cpu 1 `
    --timeout 300 `
    --max-instances 10 `
    --min-instances 1 `
    --project $ProjectId

if ($LASTEXITCODE -ne 0) {
    Write-Host "ERROR: Backend deployment failed!" -ForegroundColor Red
    Set-Location ..
    exit 1
}

$BackendUrl = gcloud run services describe ai-weather-backend --region $Region --project=$ProjectId --format="value(status.url)"

if ([string]::IsNullOrEmpty($BackendUrl)) {
    Write-Host "ERROR: Could not get backend URL" -ForegroundColor Red
    Set-Location ..
    exit 1
}

Write-Host "Backend URL: $BackendUrl" -ForegroundColor Green
Set-Location ..

# Deploy frontend
Write-Host ""
Write-Host "=========================================" -ForegroundColor Cyan
Write-Host "Step 2: Deploying Frontend" -ForegroundColor Cyan
Write-Host "=========================================" -ForegroundColor Cyan
Write-Host ""
Set-Location client

Write-Host "Building React app with API URL: $BackendUrl/api" -ForegroundColor Yellow
$env:REACT_APP_API_URL = "$BackendUrl/api"
npm run build

if ($LASTEXITCODE -ne 0) {
    Write-Host "ERROR: Frontend build failed!" -ForegroundColor Red
    Set-Location ..
    exit 1
}

Write-Host "Deploying frontend to Cloud Run..." -ForegroundColor Yellow
Write-Host "Using build-time environment variable: REACT_APP_API_URL=$BackendUrl/api" -ForegroundColor Gray
gcloud run deploy ai-weather-frontend `
    --source . `
    --region $Region `
    --allow-unauthenticated `
    --port 80 `
    --memory 512Mi `
    --cpu 1 `
    --timeout 300 `
    --max-instances 10 `
    --min-instances 0 `
    --project $ProjectId `
    --set-build-env-vars REACT_APP_API_URL="$BackendUrl/api"

if ($LASTEXITCODE -ne 0) {
    Write-Host "ERROR: Frontend deployment failed!" -ForegroundColor Red
    Set-Location ..
    exit 1
}

$FrontendUrl = gcloud run services describe ai-weather-frontend --region $Region --project=$ProjectId --format="value(status.url)"
Set-Location ..

Write-Host ""
Write-Host "=========================================" -ForegroundColor Green
Write-Host "Deployment Complete!" -ForegroundColor Green
Write-Host "=========================================" -ForegroundColor Green
Write-Host ""
Write-Host "Frontend URL: $FrontendUrl" -ForegroundColor Cyan
Write-Host "Backend URL: $BackendUrl" -ForegroundColor Cyan
Write-Host ""
Write-Host "Next Steps:" -ForegroundColor Yellow
Write-Host "1. Set environment variables for backend:" -ForegroundColor White
Write-Host "   .\setup-env-vars.ps1 -ProjectId $ProjectId -OpenAIApiKey YOUR_KEY -OpenWeatherApiKey YOUR_KEY -FrontendUrl $FrontendUrl" -ForegroundColor Gray
Write-Host ""
Write-Host "2. Or manually:" -ForegroundColor White
Write-Host "   gcloud run services update ai-weather-backend --region $Region --update-env-vars OPENAI_API_KEY=key,OPENWEATHER_API_KEY=key,CORS_ORIGINS=$FrontendUrl" -ForegroundColor Gray
Write-Host ""
Write-Host "3. Test your application at: $FrontendUrl" -ForegroundColor White

