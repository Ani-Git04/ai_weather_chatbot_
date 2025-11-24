# 🚀 Quick Start - GCP Deployment

## Prerequisites
- ✅ Google Cloud account with billing enabled
- ✅ gcloud CLI installed and authenticated
- ✅ API keys ready (OpenAI, OpenWeather)

## Simple 2-Step Deployment

```powershell
# Step 1: Deploy everything (backend + frontend)
.\quick-deploy.ps1 -ProjectId YOUR_PROJECT_ID

# Step 2: Set API keys (replace with your actual keys)
.\setup-env-vars.ps1 -ProjectId YOUR_PROJECT_ID `
    -OpenAIApiKey "sk-..." `
    -OpenWeatherApiKey "..." `
    -FrontendUrl "https://ai-weather-frontend-xxxxx.run.app"
```

**Note:** `quick-deploy.ps1` automatically:
- Sets your GCP project
- Enables required APIs
- Deploys backend to Cloud Run
- Deploys frontend to Cloud Run
- Shows you the frontend and backend URLs

## What Gets Deployed

| Service | URL Format | Port | Memory |
|---------|-----------|------|--------|
| Backend | `https://ai-weather-backend-xxxxx.run.app` | 8000 | 2Gi |
| Frontend | `https://ai-weather-frontend-xxxxx.run.app` | 80 | 512Mi |

## Common Commands

```powershell
# View backend logs
gcloud run services logs read ai-weather-backend --region us-central1

# View frontend logs
gcloud run services logs read ai-weather-frontend --region us-central1

# Update environment variables
.\setup-env-vars.ps1 -ProjectId YOUR_PROJECT_ID -OpenAIApiKey "new-key"

# Get service URLs
gcloud run services describe ai-weather-backend --region us-central1 --format="value(status.url)"
gcloud run services describe ai-weather-frontend --region us-central1 --format="value(status.url)"

# List all services
gcloud run services list --region us-central1
```

## Troubleshooting

### Backend not starting?
```powershell
gcloud run services logs read ai-weather-backend --region us-central1 --limit 50
```

### Frontend shows CORS error?
Update CORS_ORIGINS with your frontend URL:
```powershell
.\setup-env-vars.ps1 -ProjectId YOUR_PROJECT_ID -FrontendUrl "https://your-frontend-url.run.app"
```

### Build fails?
- Check that you're in the correct directory
- Ensure all dependencies are in requirements.txt / package.json
- Check gcloud logs for detailed errors

## Next Steps After Deployment

1. ✅ Test frontend URL in browser
2. ✅ Test chat functionality
3. ✅ Verify weather data displays
4. ✅ Check dashboard shows Tokyo weather on startup
5. ✅ Monitor costs in GCP Console

## Cost Optimization

- Backend: Min instances = 1 (always running) - ~$25/month
- Frontend: Min instances = 0 (scales to zero) - Pay per request
- To reduce costs, set backend min-instances to 0:
  ```powershell
  gcloud run services update ai-weather-backend --region us-central1 --min-instances 0
  ```

---

**Need help?** Check `DEPLOYMENT_GUIDE.md` for detailed instructions.

