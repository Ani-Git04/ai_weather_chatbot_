# Google Cloud Platform Deployment Guide

This guide will help you deploy the AI Weather Chatbot to Google Cloud Platform (GCP).

## Prerequisites

1. **Google Cloud Account**: Sign up at https://cloud.google.com/
2. **Google Cloud CLI**: Install from https://cloud.google.com/sdk/docs/install
3. **Billing Enabled**: Enable billing for your GCP project
4. **API Keys**: 
   - OpenAI API key OR Google Gemini API key
   - OpenWeatherMap API key

## Initial Setup

### 1. Install Google Cloud SDK

If not already installed:
```powershell
# Download and install from: https://cloud.google.com/sdk/docs/install
# Or use winget on Windows:
winget install Google.CloudSDK
```

### 2. Authenticate with Google Cloud

```powershell
gcloud auth login
gcloud auth application-default login
```

### 3. Create a New Project (or use existing)

```powershell
# Create new project
gcloud projects create YOUR_PROJECT_ID --name="AI Weather Chatbot"

# Set as default project
gcloud config set project YOUR_PROJECT_ID

# Enable billing (replace BILLING_ACCOUNT_ID)
gcloud billing projects link YOUR_PROJECT_ID --billing-account=BILLING_ACCOUNT_ID
```

### 4. Enable Required APIs

```powershell
gcloud services enable cloudbuild.googleapis.com
gcloud services enable run.googleapis.com
gcloud services enable artifactregistry.googleapis.com
```

## Deployment Options

### Option 1: Deploy Everything at Once (Recommended)

This deploys both backend and frontend in one command:

```powershell
.\deploy-all.ps1 -ProjectId YOUR_PROJECT_ID
```

### Option 2: Deploy Backend and Frontend Separately

#### Step 1: Deploy Backend

```powershell
.\deploy-backend.ps1 -ProjectId YOUR_PROJECT_ID
```

This will:
- Build the Python FastAPI backend
- Deploy to Cloud Run
- Return the backend URL

#### Step 2: Deploy Frontend

After backend is deployed, get the backend URL and deploy frontend:

```powershell
.\deploy-frontend.ps1 -ProjectId YOUR_PROJECT_ID -BackendUrl https://your-backend-url.run.app
```

## Setting Environment Variables

After deployment, you need to set environment variables for the backend:

### Method 1: Using the Setup Script

```powershell
.\setup-env-vars.ps1 `
    -ProjectId YOUR_PROJECT_ID `
    -OpenAIApiKey "your-openai-key" `
    -OpenWeatherApiKey "your-openweather-key" `
    -JwtSecret "your-jwt-secret" `
    -FrontendUrl "https://your-frontend-url.run.app"
```

### Method 2: Using gcloud CLI Directly

```powershell
gcloud run services update ai-weather-backend `
    --region us-central1 `
    --update-env-vars OPENAI_API_KEY=your_key,OPENWEATHER_API_KEY=your_key,CORS_ORIGINS=https://your-frontend-url.run.app
```

### Method 3: Using Secret Manager (Recommended for Production)

For sensitive keys, use Google Secret Manager:

```powershell
# Create secrets
echo -n "your-openai-key" | gcloud secrets create openai-api-key --data-file=-
echo -n "your-openweather-key" | gcloud secrets create openweather-api-key --data-file=-

# Grant Cloud Run access to secrets
gcloud secrets add-iam-policy-binding openai-api-key --member="serviceAccount:PROJECT_NUMBER-compute@developer.gserviceaccount.com" --role="roles/secretmanager.secretAccessor"
gcloud secrets add-iam-policy-binding openweather-api-key --member="serviceAccount:PROJECT_NUMBER-compute@developer.gserviceaccount.com" --role="roles/secretmanager.secretAccessor"

# Update service to use secrets
gcloud run services update ai-weather-backend `
    --region us-central1 `
    --update-secrets OPENAI_API_KEY=openai-api-key:latest,OPENWEATHER_API_KEY=openweather-api-key:latest
```

## MongoDB Setup (Optional)

If you need MongoDB, you can:

### Option 1: Use MongoDB Atlas (Recommended)

1. Sign up at https://www.mongodb.com/cloud/atlas
2. Create a cluster
3. Get connection string
4. Set as environment variable: `MONGODB_URI=mongodb+srv://...`

### Option 2: Deploy MongoDB on GCE

```powershell
# Create VM instance
gcloud compute instances create mongodb-instance `
    --zone=us-central1-a `
    --machine-type=e2-medium `
    --image-family=ubuntu-2004-lts `
    --image-project=ubuntu-os-cloud

# SSH and install MongoDB
# Then set MONGODB_URI environment variable
```

## Customization

### Change Region

```powershell
.\deploy-all.ps1 -ProjectId YOUR_PROJECT_ID -Region europe-west1
```

### Change Service Names

```powershell
.\deploy-all.ps1 `
    -ProjectId YOUR_PROJECT_ID `
    -BackendServiceName "my-backend" `
    -FrontendServiceName "my-frontend"
```

## Updating Deployments

### Update Backend

```powershell
cd backend-langgraph
.\..\deploy-backend.ps1 -ProjectId YOUR_PROJECT_ID
```

### Update Frontend

```powershell
cd client
.\..\deploy-frontend.ps1 -ProjectId YOUR_PROJECT_ID -BackendUrl https://your-backend-url.run.app
```

## Monitoring and Logs

### View Logs

```powershell
# Backend logs
gcloud run services logs read ai-weather-backend --region us-central1

# Frontend logs
gcloud run services logs read ai-weather-frontend --region us-central1
```

### View Service Status

```powershell
gcloud run services list
```

### Get Service URLs

```powershell
# Backend URL
gcloud run services describe ai-weather-backend --region us-central1 --format="value(status.url)"

# Frontend URL
gcloud run services describe ai-weather-frontend --region us-central1 --format="value(status.url)"
```

## Troubleshooting

### Build Fails

1. Check that all required APIs are enabled
2. Verify Dockerfile is correct
3. Check build logs: `gcloud builds list`

### Service Won't Start

1. Check environment variables are set correctly
2. View logs: `gcloud run services logs read SERVICE_NAME --region REGION`
3. Verify API keys are valid

### CORS Errors

1. Make sure CORS_ORIGINS includes your frontend URL
2. Update: `gcloud run services update ai-weather-backend --update-env-vars CORS_ORIGINS=https://your-frontend-url.run.app`

### High Costs

- Set `--min-instances 0` to allow scaling to zero
- Use smaller instance sizes: `--memory 512Mi --cpu 1`
- Set max instances: `--max-instances 5`

## Cost Estimation

Cloud Run pricing (approximate):
- **Backend**: ~$10-30/month (depending on traffic)
- **Frontend**: ~$5-15/month (depending on traffic)
- **Total**: ~$15-45/month for moderate traffic

To reduce costs:
- Use `--min-instances 0` (scales to zero when not in use)
- Set lower memory/CPU limits
- Use smaller regions (us-central1 is usually cheapest)

## Security Best Practices

1. **Use Secret Manager** for API keys (not environment variables)
2. **Enable IAM** authentication for internal services
3. **Set up VPC** for database connections
4. **Enable Cloud Armor** for DDoS protection
5. **Use HTTPS only** (Cloud Run provides this by default)

## Next Steps

1. Set up custom domain (optional)
2. Configure monitoring and alerts
3. Set up CI/CD pipeline
4. Configure auto-scaling policies
5. Set up backup strategy for MongoDB

## Support

For issues:
- Check Google Cloud documentation: https://cloud.google.com/run/docs
- View service logs for errors
- Check Cloud Build logs for deployment issues

