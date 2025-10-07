#!/bin/bash

# Deployment script for Cloud Function using Docker
#set -e

# Configuration
PROJECT_NAME=${PROJECT_NAME:-"your-project-id"}
PROJECT_ID=${PROJECT_ID:-"your-project-id"}
REGION=${REGION:-"us-central1"}
FUNCTION_NAME="telegram-forwarder"
IMAGE_NAME="gcr.io/${PROJECT_NAME}/telegram-forwarder:latest"

echo "🚀 Deploying Telegram Forwarder as Cloud Function..."
echo "Project ID: ${PROJECT_NAME}"
echo "Region: ${REGION}"
echo "Function Name: ${FUNCTION_NAME}"
echo "Image: ${IMAGE_NAME}"


# Set the project
echo "Setting project to ${PROJECT_NAME}..."
gcloud config set project ${PROJECT_NAME}

# Enable required APIs
echo "Enabling required APIs..."
gcloud services enable cloudfunctions.googleapis.com
gcloud services enable cloudbuild.googleapis.com
gcloud services enable run.googleapis.com
gcloud services enable secretmanager.googleapis.com
gcloud services enable firestore.googleapis.com

# Build and push Docker image
echo "Building and pushing Docker image..."
gcloud builds submit --tag ${IMAGE_NAME}

# Deploy Cloud Function
echo "Deploying Cloud Function..."
gcloud functions deploy ${FUNCTION_NAME} \
  --gen2 \
  --runtime=python311 \
  --source=. \
  --entry-point=cloud_function_entry \
  --trigger-http \
  --allow-unauthenticated \
  --region=${REGION} \
  --memory=512MB \
  --timeout=540s \
  --set-env-vars="FIRESTORE_COLLECTION=${FIRESTORE_COLLECTION:-telegram_messages},FIRESTORE_DATABASE=${FIRESTORE_DATABASE:-telegram-crypto},TELEGRAM_SOURCE_CHANNEL=${TELEGRAM_SOURCE_CHANNEL},TELEGRAM_TARGET_GROUP=${TELEGRAM_TARGET_GROUP},PROJECT_ID=${PROJECT_ID}"

echo "✅ Cloud Function deployed successfully!"