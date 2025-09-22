# Firestore Setup Guide

This guide will help you set up Google Cloud Firestore for the Telegram message forwarder to prevent duplicate messages.

## Prerequisites

1. **Google Cloud Account**: You need a Google Cloud account
2. **Google Cloud Project**: Create a new project or use an existing one
3. **Billing**: Firestore requires billing to be enabled (but has a generous free tier)

## Step 1: Create a Google Cloud Project

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Click "Select a project" → "New Project"
3. Enter a project name (e.g., "telegram-forwarder")
4. Click "Create"

## Step 2: Enable Firestore API

1. In the Google Cloud Console, go to "APIs & Services" → "Library"
2. Search for "Cloud Firestore API"
3. Click on it and press "Enable"

## Step 3: Create Firestore Database

1. Go to "Firestore" in the left sidebar
2. Click "Create database"
3. Choose "Start in test mode" (for development)
4. Select a location (choose one close to you)
5. Click "Create"

## Step 4: Create Service Account

1. Go to "IAM & Admin" → "Service Accounts"
2. Click "Create Service Account"
3. Enter a name (e.g., "telegram-forwarder")
4. Click "Create and Continue"
5. Add role: "Cloud Datastore User" or "Firestore User"
6. Click "Continue" → "Done"

## Step 5: Download Service Account Key

1. Click on the service account you just created
2. Go to "Keys" tab
3. Click "Add Key" → "Create new key"
4. Choose "JSON" format
5. Click "Create"
6. Save the downloaded JSON file securely

## Step 6: Set Environment Variable

Set the path to your service account key file:

```bash
export GOOGLE_APPLICATION_CREDENTIALS="/path/to/your/service-account-key.json"
```

Or add it to your `.env` file:

```env
GOOGLE_APPLICATION_CREDENTIALS=/path/to/your/service-account-key.json
```

## Step 7: Install Dependencies

```bash
pip install -r requirements.txt
```

## Step 8: Test the Setup

Run the script to test if Firestore is working:

```bash
python main.py
```

You should see:
```
🗄️ Initializing Firestore for duplicate checking...
✅ Connected to Firestore
```

## Firestore Data Structure

The script stores message tracking data in the following format:

**Collection**: `telegram_messages`

**Document ID**: `{source_channel_id}_{target_group_id}_{message_id}`

**Document Data**:
```json
{
  "message_id": 123456,
  "source_channel_id": -1001234567890,
  "target_group_id": -1009876543210,
  "sent_at": "2024-01-15T10:30:00Z",
  "has_text": true,
  "has_media": true,
  "media_type": "MessageMediaPhoto"
}
```

## Troubleshooting

### Error: "Could not automatically determine credentials"

**Solution**: Make sure `GOOGLE_APPLICATION_CREDENTIALS` is set correctly:

```bash
echo $GOOGLE_APPLICATION_CREDENTIALS
```

### Error: "Permission denied"

**Solution**: Make sure your service account has the "Cloud Datastore User" role.

### Error: "Project not found"

**Solution**: Make sure you're using the correct project ID in your service account key.

## Security Notes

1. **Keep your service account key secure** - never commit it to version control
2. **Use environment variables** to store the key path
3. **Consider using IAM roles** with minimal permissions
4. **Regularly rotate your service account keys**

## Cost Considerations

- **Free tier**: 50,000 reads, 20,000 writes, 1GB storage per day
- **Pricing**: Very affordable for typical usage
- **Monitoring**: Use Google Cloud Console to monitor usage

## Alternative: Local SQLite Database

If you prefer not to use Firestore, you can modify the script to use a local SQLite database instead. This would eliminate the need for Google Cloud setup but wouldn't work across multiple machines.
