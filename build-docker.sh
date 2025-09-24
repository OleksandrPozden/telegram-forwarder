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
