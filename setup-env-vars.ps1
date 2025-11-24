# Script to set environment variables for Google Cloud Run services

param(
    [Parameter(Mandatory=$true)]
    [string]$ProjectId,
    
    [string]$Region = "us-central1",
    [string]$BackendServiceName = "ai-weather-backend",
    
    [string]$OpenAIApiKey = "",
    [string]$GeminiApiKey = "",
    [string]$OpenWeatherApiKey = "",
    [string]$JwtSecret = "",
    [string]$MongoDbUri = "",
    [string]$FrontendUrl = ""
)

Write-Host "=========================================" -ForegroundColor Cyan
Write-Host "Setting Environment Variables" -ForegroundColor Cyan
Write-Host "=========================================" -ForegroundColor Cyan
Write-Host ""

# Build environment variables string
$EnvVars = @()

if (-not [string]::IsNullOrEmpty($OpenAIApiKey)) {
    $EnvVars += "OPENAI_API_KEY=$OpenAIApiKey"
}

if (-not [string]::IsNullOrEmpty($GeminiApiKey)) {
    $EnvVars += "GEMINI_API_KEY=$GeminiApiKey"
}

if (-not [string]::IsNullOrEmpty($OpenWeatherApiKey)) {
    $EnvVars += "OPENWEATHER_API_KEY=$OpenWeatherApiKey"
}

if (-not [string]::IsNullOrEmpty($JwtSecret)) {
    $EnvVars += "JWT_SECRET=$JwtSecret"
}

if (-not [string]::IsNullOrEmpty($MongoDbUri)) {
    $EnvVars += "MONGODB_URI=$MongoDbUri"
}

if (-not [string]::IsNullOrEmpty($FrontendUrl)) {
    $EnvVars += "CORS_ORIGINS=$FrontendUrl"
}

if ($EnvVars.Count -eq 0) {
    Write-Host "No environment variables provided. Please provide at least one." -ForegroundColor Yellow
    Write-Host ""
    Write-Host "Usage:" -ForegroundColor White
    Write-Host ".\setup-env-vars.ps1 -ProjectId YOUR_PROJECT_ID -OpenAIApiKey YOUR_KEY -OpenWeatherApiKey YOUR_KEY" -ForegroundColor Gray
    exit 1
}

$EnvVarsString = $EnvVars -join ","

Write-Host "Updating environment variables for $BackendServiceName..." -ForegroundColor Yellow
Write-Host "Variables: $EnvVarsString" -ForegroundColor Gray
Write-Host ""

gcloud run services update $BackendServiceName `
    --region=$Region `
    --project=$ProjectId `
    --update-env-vars $EnvVarsString

if ($LASTEXITCODE -eq 0) {
    Write-Host ""
    Write-Host "Environment variables updated successfully!" -ForegroundColor Green
} else {
    Write-Host ""
    Write-Host "ERROR: Failed to update environment variables" -ForegroundColor Red
    exit 1
}

