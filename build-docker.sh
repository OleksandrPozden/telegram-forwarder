#!/bin/bash

# Build script for Docker container
set -e

# Configuration
PROJECT_ID=${PROJECT_ID:-"your-project-id"}
REGION=${REGION:-"us-central1"}
IMAGE_NAME="telegram-forwarder"
TAG="latest"

# Full image name
FULL_IMAGE_NAME="gcr.io/${PROJECT_ID}/${IMAGE_NAME}:${TAG}"

echo "🐳 Building Docker image for Telegram Forwarder..."
echo "Project ID: ${PROJECT_ID}"
echo "Region: ${REGION}"
echo "Image: ${FULL_IMAGE_NAME}"

# Build the Docker image
echo "Building Docker image..."
docker build -t ${FULL_IMAGE_NAME} .

echo "✅ Docker image built successfully!"
echo ""
echo "To push to Google Container Registry:"
echo "  gcloud auth configure-docker"
echo "  docker push ${FULL_IMAGE_NAME}"
echo ""
echo "To run locally:"
echo "  docker run -p 8080:8080 --env-file .env ${FULL_IMAGE_NAME}"
echo ""
echo "To deploy as Cloud Function:"
echo "  gcloud functions deploy telegram-forwarder \\"
echo "    --gen2 \\"
echo "    --runtime=python311 \\"
echo "    --source=. \\"
echo "    --entry-point=cloud_function_entry \\"
echo "    --trigger-http \\"
echo "    --allow-unauthenticated \\"
echo "    --region=${REGION} \\"
echo "    --memory=512MB \\"
echo "    --timeout=540s"
