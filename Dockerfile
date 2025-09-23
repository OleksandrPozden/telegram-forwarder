# Use the official Python runtime as the base image
FROM python:3.11-slim

# Set the working directory in the container
WORKDIR /app

# Copy requirements first to leverage Docker cache
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy the main.py file
COPY main.py .

# Set the entrypoint to main.py
ENTRYPOINT ["python", "main.py"]

# Expose port 8080 (Cloud Functions default)
EXPOSE 8080

# Set environment variables for Cloud Functions
ENV PORT=8080
ENV PYTHONUNBUFFERED=1
