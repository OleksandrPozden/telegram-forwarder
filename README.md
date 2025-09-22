# Telegram Channel Tools

A collection of Python scripts for working with Telegram channels:
1. **Channel Message Reader** - Reads and prints all messages from a private Telegram channel
2. **Channel ID Finder** - Finds and prints the ID of a Telegram channel by its name
3. **Message Forwarder** - Forwards all messages from a source channel to a target group with identical content

## Prerequisites

1. **Python 3.7+** installed on your system
2. **Telegram account** with access to the channel you want to read
3. **Telegram API credentials** (API ID and API Hash)

## Setup

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Get Telegram API Credentials

1. Go to [https://my.telegram.org/apps](https://my.telegram.org/apps)
2. Log in with your phone number
3. Create a new application if you don't have one
4. Note down your **API ID** and **API Hash**

### 3. Create Environment File

Create a `.env` file in the same directory with the following content:

```env
# Telegram API credentials
TELEGRAM_API_ID=your_api_id_here
TELEGRAM_API_HASH=your_api_hash_here
TELEGRAM_PHONE_NUMBER=your_phone_number_here

# Source channel (where to read messages from)
TELEGRAM_SOURCE_CHANNEL=source_channel_username_or_id

# Target group (where to forward messages to)
TELEGRAM_TARGET_GROUP=target_group_username_or_id
```

**Important Notes:**
- Replace `your_api_id_here` with your actual API ID (numbers only)
- Replace `your_api_hash_here` with your actual API Hash
- Replace `your_phone_number_here` with your phone number (include country code, e.g., +1234567890)
- Replace `source_channel_username_or_id` with the source channel username or ID
- Replace `target_group_username_or_id` with the target group username or ID

### 4. Run the Scripts

**To read channel messages:**
```bash
python telegram_channel_reader.py
```

**To find channel ID:**
```bash
python telegram_channel_finder.py
```

**To forward messages to another group:**
```bash
python main.py
```

## Scripts Overview

### Channel Message Reader (`telegram_channel_reader.py`)
- **Reads all messages** from the specified channel
- **Displays message details** including date, sender, and content
- **Handles media messages** (shows media type)
- **Error handling** for common issues
- **Secure credential management** using environment variables

### Channel ID Finder (`telegram_channel_finder.py`)
- **Finds channel ID** by username or name
- **Supports multiple input formats** (username, @username, or full URL)
- **Displays comprehensive channel information** including type, participant count, and description
- **Handles both channels and groups**
- **Interactive input** for easy use

### Message Forwarder (`main.py`)
- **Forwards all messages** from source channel to target group
- **Preserves identical content** including text, media, and formatting
- **Configurable forwarding options** (text only, media only, or both)
- **Rate limiting protection** with configurable delays between messages
- **Progress tracking** with success/failure statistics
- **Confirmation prompt** before starting forwarding process

## Troubleshooting

### Common Issues:

1. **"Could not find channel" error:**
   - Make sure you're a member of the channel
   - Verify the channel username is correct
   - Ensure the channel is accessible

2. **Authentication errors:**
   - Check your API credentials
   - Verify your phone number format
   - Make sure you've completed the verification process

3. **"No module named 'telethon'" error:**
   - Run `pip install -r requirements.txt` to install dependencies

## Security Notes

- Never commit your `.env` file to version control
- Keep your API credentials secure
- The script creates a session file (`session_name.session`) - you can delete this if needed

## Example Outputs

### Channel Message Reader
```
Connecting to Telegram...
Successfully connected to Telegram!

Reading messages from: My Channel Name
==================================================

Message #1
Date: 2024-01-15 10:30:00+00:00
From: John Doe
Text: Hello everyone!
Media: MessageMediaPhoto
------------------------------

Message #2
Date: 2024-01-15 10:35:00+00:00
From: Jane Smith
Text: Welcome to the channel!
------------------------------

Total messages found: 2

Disconnected from Telegram
```

### Message Forwarder
```
Connecting to Telegram...
Successfully connected to Telegram!
Connecting to source channel: mychannel
✅ Connected to source: My Source Channel
Connecting to target group: mygroup
✅ Connected to target: My Target Group

============================================================
FORWARDING MESSAGES
============================================================
From: My Source Channel
To: My Target Group
Media forwarding: Enabled
Text forwarding: Enabled
Delay between messages: 1 seconds
============================================================

Do you want to proceed with forwarding? (yes/no): yes

📥 Reading messages from source channel...
📊 Found 15 messages to forward

📤 Starting to forward messages...

[1/15] Processing message 123
    📝 Text content: 25 characters
    🎬 Media content: MessageMediaPhoto
    📤 Forwarding message 123...
    ✅ Successfully forwarded message 123
    ⏳ Waiting 1 seconds...

[2/15] Processing message 124
    📝 Text content: 0 characters
    🎬 Media content: MessageMediaDocument
    📤 Forwarding message 124...
    ✅ Successfully forwarded message 124
    ⏳ Waiting 1 seconds...

============================================================
FORWARDING COMPLETE
============================================================
Total messages processed: 15
Successfully forwarded: 15
Failed to forward: 0
Success rate: 100.0%
============================================================

Disconnected from Telegram
```

### Channel ID Finder
```
Telegram Channel ID Finder
==============================
Enter channel name or username (e.g., 'channelname' or '@channelname'): mychannel
Connecting to Telegram...
Successfully connected to Telegram!
Searching for channel: @mychannel

==================================================
CHANNEL FOUND!
==================================================
Channel Name: My Channel Name
Channel Username: @mychannel
Channel ID: -1001234567890
Channel Type: Channel
Participants Count: 1500
Description: This is a sample channel description
==================================================

✅ Successfully found channel ID: -1001234567890
You can use this ID in other scripts or save it for future use.

Disconnected from Telegram
```

## License

This script is provided as-is for educational and personal use.
