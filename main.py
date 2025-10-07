#!/usr/bin/env python3
"""
Telegram Channel Message Recreator

This script reads all messages from a private Telegram channel, stores them in memory,
and then creates brand new messages with the same text and media content to send
to a target group chat. This creates original messages rather than forwards.
Handles media albums (multiple photos/videos) properly.
You need to have a Telegram API key and phone number to use this script.
"""

import os
import asyncio
import tempfile
import shutil
import json
from datetime import datetime, timedelta
from telethon import TelegramClient
from google.cloud import firestore
from telethon.tl.types import Channel, MessageMediaPhoto, MessageMediaDocument
from telethon.tl.functions.messages import SendMediaRequest
from telethon.sessions import StringSession
import pytz
from telethon.tl.types import InputMediaPhoto, InputMediaDocument
from dotenv import load_dotenv
import io
import functions_framework
from google.cloud import secretmanager


# Load environment variables
load_dotenv()

secret_manager = secretmanager.SecretManagerServiceClient()

PROJECT_ID = os.getenv('GOOGLE_CLOUD_PROJECT') or os.getenv('GCP_PROJECT') or os.getenv('PROJECT_ID')

def get_secret_or_env(secret_name, env_var_name):
    """
    Get a value from Google Secret Manager first, fallback to environment variable.
    
    Args:
        secret_name: Name of the secret in Secret Manager
        env_var_name: Name of the environment variable as fallback
    
    Returns:
        The secret value or environment variable value
    """
    try:
        
        if PROJECT_ID:
            secret_path = f"projects/{PROJECT_ID}/secrets/{secret_name}/versions/latest"
            response = secret_manager.access_secret_version(request={"name": secret_path})
            secret_value = response.payload.data.decode("UTF-8")
            print(f"✅ Retrieved {secret_name} from Secret Manager")
            return secret_value
        raise Exception(f"PROJECT_ID is not set")
    except Exception as e:
        print(f"⚠️ Could not retrieve {secret_name} from Secret Manager: {e}")
    
    # Fallback to environment variable
    env_value = os.getenv(env_var_name)
    if env_value:
        print(f"✅ Using {env_var_name} from environment variables")
        return env_value
    
    # If neither source has the value
    print(f"❌ Neither Secret Manager ({secret_name}) nor environment variable ({env_var_name}) found")
    return None

# Telegram API credentials
# Get these from https://my.telegram.org/apps
API_ID = get_secret_or_env('telegram-api-id', 'TELEGRAM_API_ID')
API_HASH = get_secret_or_env('telegram-api-hash', 'TELEGRAM_API_HASH')
PHONE_NUMBER = get_secret_or_env('telegram-phone-number', 'TELEGRAM_PHONE_NUMBER')

# Source channel (where to read messages from) - only from environment variables
SOURCE_CHANNEL = os.getenv('TELEGRAM_SOURCE_CHANNEL')

# Target group (where to send new messages to) - only from environment variables
TARGET_GROUP = os.getenv('TELEGRAM_TARGET_GROUP')

# Message recreation settings
SEND_MEDIA = True  # Set to False to skip media sending
SEND_TEXT = True   # Set to False to skip text sending
DELAY_BETWEEN_MESSAGES = 1  # Delay in seconds between sent messages
TEMP_MEDIA_DIR = "temp_media"  # Temporary directory for media files

# Firestore settings (only from environment variables)
FIRESTORE_COLLECTION = os.getenv('FIRESTORE_COLLECTION', 'telegram_messages')
FIRESTORE_DATABASE = os.getenv('FIRESTORE_DATABASE', 'telegram-crypto')

def validate_credentials():
    """Validate that all required credentials are available"""
    required_vars = {
        'API_ID': API_ID,
        'API_HASH': API_HASH,
        'PHONE_NUMBER': PHONE_NUMBER,
        'SOURCE_CHANNEL': SOURCE_CHANNEL,
        'TARGET_GROUP': TARGET_GROUP
    }
    
    missing_vars = []
    for var_name, var_value in required_vars.items():
        if not var_value:
            missing_vars.append(var_name)
    
    if missing_vars:
        print(f"❌ Missing required credentials: {', '.join(missing_vars)}")
        print("\nPlease ensure these are set in either:")
        print("1. Google Secret Manager (recommended for production)")
        print("2. Environment variables (for local development)")
        print("\nSecret Manager secret names:")
        print("- telegram-api-id")
        print("- telegram-api-hash") 
        print("- telegram-phone-number")
        print("- telegram-source-channel")
        print("- telegram-target-group")
        return False
    
    print("✅ All required credentials are available")
    return True

class MessageGroup:
    """Class to store a group of related messages (like media albums)"""
    def __init__(self, first_message):
        self.messages = [first_message]
        self.text = first_message.text
        self.date = first_message.date
        self.edit_date = first_message.edit_date
        self.sender = first_message.sender
        self.group_id = first_message.grouped_id if hasattr(first_message, 'grouped_id') and first_message.grouped_id else None
        self.media_files = []  # List of local file paths for media

    def add_message(self, message):
        """Add another message to this group"""
        self.messages.append(message)
        # Use text from the first message that has text
        if not self.text and message.text:
            self.text = message.text
        # Use the latest edit date if any message was edited
        if message.edit_date and (not self.edit_date or message.edit_date > self.edit_date):
            self.edit_date = message.edit_date

    def has_media(self):
        """Check if any message in the group has media"""
        return any(msg.media for msg in self.messages)

    def get_media_count(self):
        """Get the number of media items in this group"""
        return sum(1 for msg in self.messages if msg.media)

class MessageData:
    """Class to store individual message data"""
    def __init__(self, message):
        self.id = message.id
        self.text = message.text
        self.media = message.media
        self.date = message.date
        self.edit_date = getattr(message, 'edit_date', None)
        self.sender = message.sender
        self.grouped_id = getattr(message, 'grouped_id', None)
        self.media_type = type(message.media).__name__ if message.media else None

class FirestoreManager:
    """Manages Firestore operations for tracking sent messages"""
    def __init__(self, database_name=None):
        if database_name:
            # Connect to specific database
            self.db = firestore.Client(database=database_name)
            print(f"    🗄️ Connected to Firestore database: {database_name}")
        else:
            # Connect to default database
            self.db = firestore.Client()
            print(f"    🗄️ Connected to default Firestore database")
        
        self.collection = self.db.collection(FIRESTORE_COLLECTION)
    
    def is_message_sent(self, message_id, source_channel_id, target_group_id):
        """Check if a message has already been sent"""
        try:
            doc_id = f"{source_channel_id}_{target_group_id}_{message_id}"
            doc_ref = self.collection.document(doc_id)
            doc = doc_ref.get()
            return doc.exists
        except Exception as e:
            print(f"    ⚠️ Error checking Firestore: {e}")
            return False
    
    def mark_message_sent(self, message_id, source_channel_id, target_group_id, message_data=None, target_message_id=None):
        """Mark a message as sent in Firestore"""
        try:
            doc_id = f"{source_channel_id}_{target_group_id}_{message_id}"
            doc_data = {
                'message_id': message_id,
                'source_channel_id': source_channel_id,
                'target_group_id': target_group_id,
                'target_message_id': target_message_id,
                'sent_at': datetime.now(),
                'has_text': bool(message_data and message_data.text),
                'has_media': bool(message_data and message_data.media),
                'media_type': message_data.media_type if message_data else None,
                'stored_text': message_data.text if message_data else None,
                'stored_edit_date': message_data.edit_date if message_data else None,
                'last_checked': datetime.now()
            }
            
            self.collection.document(doc_id).set(doc_data)
            return True
        except Exception as e:
            print(f"    ⚠️ Error saving to Firestore: {e}")
            return False
    
    def mark_group_sent(self, message_group, source_channel_id, target_group_id, target_message_id=None):
        """Mark a message group as sent in Firestore"""
        try:
            # Mark each message in the group with the target message ID
            for message in message_group.messages:
                self.mark_message_sent(message.id, source_channel_id, target_group_id, message, target_message_id)
            return True
        except Exception as e:
            print(f"    ⚠️ Error saving group to Firestore: {e}")
            return False
    
    def get_stored_message_data(self, message_id, source_channel_id, target_group_id):
        """Get stored message data from Firestore"""
        try:
            doc_id = f"{source_channel_id}_{target_group_id}_{message_id}"
            doc_ref = self.collection.document(doc_id)
            doc = doc_ref.get()
            if doc.exists:
                return doc.to_dict()
            return None
        except Exception as e:
            print(f"    ⚠️ Error getting stored message data: {e}")
            return None
    
    def is_message_edited(self, message_data, source_channel_id, target_group_id):
        """Check if a message has been edited since last check"""
        try:
            stored_data = self.get_stored_message_data(message_data.id, source_channel_id, target_group_id)
            if not stored_data:
                return False, None
            
            # Check if text has changed
            stored_text = stored_data.get('stored_text', '')
            current_text = message_data.text or ''
            
            # Check if edit date has changed
            stored_edit_date = stored_data.get('stored_edit_date')
            current_edit_date = message_data.edit_date
            
            text_changed = stored_text != current_text
            edit_date_changed = stored_edit_date != current_edit_date
            
            if text_changed or edit_date_changed:
                return True, stored_data.get('target_message_id')
            
            return False, None
        except Exception as e:
            print(f"    ⚠️ Error checking for edits: {e}")
            return False, None

async def download_media_to_file(client, message_data, group_index=0):
    """Download media from message and save to local file"""
    try:
        if not message_data.media:
            return None
        
        print(f"    📥 Downloading media {group_index + 1} to local file...")
        
        # Create temp directory if it doesn't exist
        os.makedirs(TEMP_MEDIA_DIR, exist_ok=True)
        
        # Determine file extension based on media type
        file_extension = ""
        if isinstance(message_data.media, MessageMediaPhoto):
            file_extension = ".jpg"
        elif isinstance(message_data.media, MessageMediaDocument):
            # Try to get original filename
            if hasattr(message_data.media.document, 'attributes'):
                for attr in message_data.media.document.attributes:
                    if hasattr(attr, 'file_name'):
                        file_extension = os.path.splitext(attr.file_name)[1]
                        break
            
            # If no extension found, determine by MIME type
            if not file_extension:
                mime_type = getattr(message_data.media.document, 'mime_type', '')
                if mime_type.startswith('video/'):
                    file_extension = ".mp4"
                elif mime_type.startswith('audio/'):
                    file_extension = ".mp3"
                elif mime_type.startswith('image/'):
                    file_extension = ".jpg"
                else:
                    file_extension = ".bin"
        else:
            file_extension = ".bin"
        
        # Create local file path with group index for multiple media
        if group_index > 0:
            local_filename = f"media_{message_data.id}_{group_index}{file_extension}"
        else:
            local_filename = f"media_{message_data.id}{file_extension}"
        local_path = os.path.join(TEMP_MEDIA_DIR, local_filename)
        
        # Download media to local file
        downloaded_path = await client.download_media(message_data.media, local_path)
        
        if downloaded_path and os.path.exists(downloaded_path):
            file_size = os.path.getsize(downloaded_path)
            print(f"    ✅ Media {group_index + 1} downloaded to {local_filename} ({file_size} bytes)")
            return downloaded_path
        else:
            print(f"    ❌ Failed to download media {group_index + 1}")
            return None
            
    except Exception as e:
        print(f"    ❌ Error downloading media {group_index + 1}: {e}")
        return None

def format_original_time(message_group):
    """Format the original message date and edit date for display in Kyiv timezone"""
    time_info = ""
    
    # Define Kyiv timezone
    kyiv_tz = pytz.timezone('Europe/Kiev')
    
    if message_group.date:
        # Convert UTC time to Kyiv timezone
        if message_group.date.tzinfo is None:
            # If naive datetime, assume it's UTC
            utc_dt = pytz.utc.localize(message_group.date)
        else:
            utc_dt = message_group.date.astimezone(pytz.utc)
        
        kyiv_dt = utc_dt.astimezone(kyiv_tz)
        time_info += f"\n\nPost created at: {kyiv_dt.strftime('%H:%M:%S')} (Kyiv time)"
    
    if message_group.edit_date:
        # Convert UTC time to Kyiv timezone
        if message_group.edit_date.tzinfo is None:
            # If naive datetime, assume it's UTC
            utc_dt = pytz.utc.localize(message_group.edit_date)
        else:
            utc_dt = message_group.edit_date.astimezone(pytz.utc)
        
        kyiv_dt = utc_dt.astimezone(kyiv_tz)
        time_info += f"\nPost was edited at: {kyiv_dt.strftime('%H:%M:%S')} (Kyiv time)"
    
    return time_info

async def edit_message_in_target(client, message_group, target_group, target_message_id):
    """Edit an existing message in the target group"""
    try:
        print(f"    ✏️ Editing message {target_message_id} in target group...")
        
        # Check if message group has content
        has_text = SEND_TEXT and message_group.text
        has_media = SEND_MEDIA and message_group.has_media()
        
        if has_media:
            # For media messages, we can only edit the caption
            if has_text:
                caption_text = message_group.text + format_original_time(message_group)
                print(f"    📝 Updating caption: {len(caption_text)} characters")
                
                # Edit the message caption
                await client.edit_message(
                    target_group,
                    target_message_id,
                    text=caption_text
                )
                print(f"    ✅ Successfully updated media caption")
                return True
            else:
                # Only update the time info if no text
                time_info = format_original_time(message_group)
                if time_info.strip():
                    await client.edit_message(
                        target_group,
                        target_message_id,
                        text=time_info
                    )
                    print(f"    ✅ Successfully updated time info")
                    return True
                else:
                    print(f"    ⏭️ No changes needed for media message")
                    return True
                    
        elif has_text:
            # For text-only messages, update the entire text
            text_with_time = message_group.text + format_original_time(message_group)
            print(f"    📝 Updating text: {len(text_with_time)} characters")
            
            await client.edit_message(
                target_group,
                target_message_id,
                text=text_with_time
            )
            print(f"    ✅ Successfully updated text message")
            return True
        
        else:
            print(f"    ⏭️ No content to update")
            return True
            
    except Exception as e:
        print(f"    ❌ Error editing message: {e}")
        return False

async def send_message_group(client, message_group, target_group):
    """Send a group of messages (handles media albums)"""
    try:
        print(f"    📤 Creating message group with {len(message_group.messages)} items...")
        
        # Check if message group has content
        has_text = SEND_TEXT and message_group.text
        has_media = SEND_MEDIA and message_group.has_media()
        
        sent_message = None  # To capture the sent message ID
        
        if has_media:
            # Download all media files
            media_files = []
            media_count = message_group.get_media_count()
            
            print(f"    🎬 Processing {media_count} media items...")
            
            media_index = 0
            for message in message_group.messages:
                if message.media:
                    local_media_path = await download_media_to_file(client, message, media_index)
                    if local_media_path:
                        media_files.append(local_media_path)
                        media_index += 1
            
            if media_files:
                # Send all media as an album
                caption_text = message_group.text if has_text else ""
                # Add original post time to caption
                original_time = format_original_time(message_group)
                caption_text += original_time

                if has_text or original_time:
                    print(f"    📝 Including text as caption: {len(caption_text)} characters")
                
                if len(media_files) == 1:
                    # Single media item
                    sent_message = await client.send_file(
                        target_group,
                        media_files[0],
                        caption=caption_text if caption_text.strip() else None
                    )
                else:
                    # Multiple media items (album)
                    print(f"    📸 Sending as album with {len(media_files)} items")
                    sent_message = await client.send_file(
                        target_group,
                        media_files,
                        caption=caption_text if caption_text.strip() else None
                    )
                
                # Clean up all media files
                for media_file in media_files:
                    try:
                        os.remove(media_file)
                        print(f"    🗑️ Cleaned up: {os.path.basename(media_file)}")
                    except Exception as cleanup_error:
                        print(f"    ⚠️ Warning: Could not clean up {media_file}: {cleanup_error}")
            else:
                print(f"    ❌ Could not download any media for message group")
                return None
                
        elif has_text:
            # Send text-only message
            text_with_time = message_group.text + format_original_time(message_group)
            print(f"    📝 Sending text only: {len(text_with_time)} characters")
            sent_message = await client.send_message(target_group, text_with_time)
        
        else:
            print(f"    ⏭️ Skipping message group (no content to send)")
            return None
        
        if sent_message:
            print(f"    ✅ Successfully sent message group (ID: {sent_message.id})")
            return sent_message.id
        else:
            print(f"    ❌ Failed to send message group")
            return None
        
    except Exception as e:
        print(f"    ❌ Error sending message group: {e}")
        return None

def group_messages(messages):
    """Group messages that belong together (like media albums)"""
    message_groups = []
    current_group = None
    
    for message in messages:
        # Check if this message should be grouped with the previous one
        if (current_group and 
            current_group.group_id and 
            message.grouped_id and 
            current_group.group_id == message.grouped_id):
            # Add to current group
            current_group.add_message(message)
        else:
            # Start a new group
            if current_group:
                message_groups.append(current_group)
            current_group = MessageGroup(message)
    
    # Add the last group
    if current_group:
        message_groups.append(current_group)
    
    return message_groups

async def authorize(client):
    phone = input('Enter your phone number: ')
    await client.send_code_request()
    try:
        await client.sign_in(phone, input('Enter the code: '))
    except SessionPasswordNeededError:
        await client.sign_in(password=input('Password: '))

async def main():
    """Main function to read messages and recreate them in target group"""
    
    # Validate credentials
    if not validate_credentials():
        return

    try:
        session_raw = secret_manager.access_secret_version(
            request={"name": f"projects/{PROJECT_ID}/secrets/telegram-session/versions/latest"}
        )
        session = StringSession(session_raw.payload.data.decode())
    except Exception as e:
        print(f"Error: Could not retrieve session from Secret Manager: {e}")
        session = None
        #raise ValueError(f"Error: Could not retrieve session from Secret Manager: {e}")
    # Create the client and connect
    client = TelegramClient(session or 'session_name', int(API_ID), API_HASH)
    
    try:
        print("Connecting to Telegram...")
        await client.connect()
    
        if not await client.is_user_authorized():
            await authorize(client)
        # Get the source channel entity
        try:
            # for some reason we need to extract all dialogs in order to make it work
            dialogs = await client.get_dialogs()            

            print(f"Connecting to source channel: {SOURCE_CHANNEL}")
            if SOURCE_CHANNEL.lstrip('-').isdigit():
                # It's a channel ID
                source_id = int(SOURCE_CHANNEL)
                source_channel = await client.get_entity(source_id)
            else:
                # It's a username
                if SOURCE_CHANNEL.startswith('@'):
                    search_name = SOURCE_CHANNEL
                else:
                    search_name = '@' + SOURCE_CHANNEL
                source_channel = await client.get_entity(search_name)
                
            print(f"✅ Connected to source: {source_channel.title}")
            
        except Exception as e:
            print(f"Error: Could not connect to source channel '{SOURCE_CHANNEL}': {e}")
            print("Make sure you have access to the source channel")
            return
        
        # Get the target group entity
        try:
            print(f"Connecting to target group: {TARGET_GROUP}")
            if TARGET_GROUP.lstrip('-').isdigit():
                # It's a group ID
                target_id = int(TARGET_GROUP)
                target_group = await client.get_entity(target_id)
            else:
                # It's a username
                if TARGET_GROUP.startswith('@'):
                    search_name = TARGET_GROUP
                else:
                    search_name = '@' + TARGET_GROUP
                target_group = await client.get_entity(search_name)
                
            print(f"✅ Connected to target: {target_group.title}")
            
        except Exception as e:
            print(f"Error: Could not connect to target group '{TARGET_GROUP}': {e}")
            print("Make sure you have access to the target group")
            return
        
        print("\n" + "=" * 60)
        print("MESSAGE RECREATION")
        print("=" * 60)
        print(f"From: {source_channel.title}")
        print(f"To: {target_group.title}")
        print(f"Media sending: {'Enabled' if SEND_MEDIA else 'Disabled'}")
        print(f"Text sending: {'Enabled' if SEND_TEXT else 'Disabled'}")
        print(f"Delay between messages: {DELAY_BETWEEN_MESSAGES} seconds")
        print(f"Firestore database: {FIRESTORE_DATABASE}")
        print("=" * 60)
        
        # Proceed automatically without confirmation
        
        # Step 1: Read messages from last day only
        print(f"\n📥 Reading messages from last day...")
        messages_in_memory = []
        
        # Calculate date for last day
        yesterday = datetime.now() - timedelta(days=1)
        print(f"📅 Reading messages from: {yesterday.strftime('%Y-%m-%d %H:%M:%S')}")
        
        async for message in client.iter_messages(source_channel, reverse=True, offset_date=yesterday):
            message_data = MessageData(message)
            messages_in_memory.append(message_data)
        
        total_messages = len(messages_in_memory)
        print(f"📊 Found {total_messages} individual messages")
        
        if total_messages == 0:
            print("No messages found to recreate.")
            return
        
        # Step 2: Group related messages (like media albums)
        print(f"🔄 Grouping related messages...")
        message_groups = group_messages(messages_in_memory)
        total_groups = len(message_groups)
        print(f"📊 Grouped into {total_groups} message groups")
        
        # Step 3: Initialize Firestore and send message groups
        print(f"\n📤 Starting to send message groups...")
        print(f"🗄️ Initializing Firestore for duplicate checking...")
        
        try:
            firestore_manager = FirestoreManager(database_name=FIRESTORE_DATABASE)
            print(f"✅ Connected to Firestore")
        except Exception as e:
            print(f"❌ Failed to connect to Firestore: {e}")
            print("⚠️ Continuing without duplicate checking...")
            firestore_manager = None
        
        successful_sends = 0
        failed_sends = 0
        skipped_duplicates = 0
        successful_edits = 0
        failed_edits = 0
        
        for i, message_group in enumerate(message_groups, 1):
            print(f"\n[{i}/{total_groups}] Processing message group with {len(message_group.messages)} items")
            
            # Check if message group has content to send
            has_content = False
            
            if SEND_TEXT and message_group.text:
                has_content = True
                print(f"    📝 Text content: {len(message_group.text)} characters")
            
            if SEND_MEDIA and message_group.has_media():
                has_content = True
                media_count = message_group.get_media_count()
                print(f"    🎬 Media content: {media_count} items")
            
            if not has_content:
                print(f"    ⏭️ Skipping message group (no content to send)")
                continue
            
            # Check if message was already sent or needs editing
            if firestore_manager:
                first_message_id = message_group.messages[0].id
                is_sent = firestore_manager.is_message_sent(first_message_id, source_channel.id, target_group.id)
                
                if is_sent:
                    # Check if message was edited
                    is_edited, target_message_id = firestore_manager.is_message_edited(
                        message_group.messages[0], source_channel.id, target_group.id
                    )
                    
                    if is_edited and target_message_id:
                        print(f"    ✏️ Message was edited, updating target message...")
                        # Edit the existing message
                        edit_success = await edit_message_in_target(client, message_group, target_group, target_message_id)
                        
                        if edit_success:
                            successful_edits += 1
                            # Update Firestore with new content
                            firestore_manager.mark_group_sent(message_group, source_channel.id, target_group.id, target_message_id)
                            print(f"    💾 Updated Firestore with new content")
                        else:
                            failed_edits += 1
                    else:
                        print(f"    ⏭️ Skipping duplicate message group (already sent, no changes)")
                        skipped_duplicates += 1
                    continue
            
            # Send new message group
            target_message_id = await send_message_group(client, message_group, target_group)
            
            if target_message_id:
                successful_sends += 1
                # Mark as sent in Firestore with target message ID
                if firestore_manager:
                    firestore_manager.mark_group_sent(message_group, source_channel.id, target_group.id, target_message_id)
                    print(f"    💾 Marked as sent in Firestore (Target ID: {target_message_id})")
            else:
                failed_sends += 1
            
            # Add delay between message groups to avoid rate limiting
            if i < total_groups and DELAY_BETWEEN_MESSAGES > 0:
                print(f"    ⏳ Waiting {DELAY_BETWEEN_MESSAGES} seconds...")
                await asyncio.sleep(DELAY_BETWEEN_MESSAGES)
        
        # Print summary
        print("\n" + "=" * 60)
        print("MESSAGE RECREATION COMPLETE")
        print("=" * 60)
        print(f"Total individual messages: {total_messages}")
        print(f"Total message groups: {total_groups}")
        print(f"Successfully sent: {successful_sends}")
        print(f"Failed to send: {failed_sends}")
        print(f"Successfully edited: {successful_edits}")
        print(f"Failed to edit: {failed_edits}")
        print(f"Skipped duplicates: {skipped_duplicates}")
        
        total_operations = successful_sends + failed_sends + successful_edits + failed_edits
        if total_operations > 0:
            success_rate = ((successful_sends + successful_edits) / total_operations) * 100
            print(f"Overall success rate: {success_rate:.1f}%")
        else:
            print("No operations performed")
        print("=" * 60)
        
        # Clean up temp directory
        try:
            if os.path.exists(TEMP_MEDIA_DIR):
                shutil.rmtree(TEMP_MEDIA_DIR)
                print(f"🗑️ Cleaned up temporary directory: {TEMP_MEDIA_DIR}")
        except Exception as cleanup_error:
            print(f"⚠️ Warning: Could not clean up temp directory: {cleanup_error}")
        
    except Exception as e:
        print(f"An error occurred: {e}")
        print("\nMake sure:")
        print("1. Your API credentials are correct")
        print("2. You have access to both source and target channels/groups")
        print("3. Your phone number is verified")
    
    finally:
        await client.disconnect()
        print("\nDisconnected from Telegram")


@functions_framework.http
def cloud_function_entry(request):
    """Cloud Function entry point for HTTP triggers"""
    try:
        print("🚀 Starting Telegram message forwarder from Cloud Function...")
        
        # Run the async main function
        asyncio.run(main())
        
        return {
            'statusCode': 200,
            'body': json.dumps({
                'message': 'Telegram message processing completed successfully',
                'timestamp': datetime.now().isoformat()
            })
        }
        
    except Exception as e:
        print(f"❌ Error in Cloud Function: {e}")
        return {
            'statusCode': 500,
            'body': json.dumps({
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            })
        }

if __name__ == "__main__":
    # Run the async main function
    asyncio.run(main())
