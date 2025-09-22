#!/usr/bin/env python3
"""
Telegram Chat Lister

This script lists all your Telegram chats (channels, groups, and private chats)
along with their IDs, names, and types. You can search for a specific chat by name.
You need to have a Telegram API key and phone number to use this script.
"""

import os
import asyncio
from telethon import TelegramClient
from telethon.tl.types import Channel, Chat, User
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Telegram API credentials
# Get these from https://my.telegram.org/apps
API_ID = os.getenv('TELEGRAM_API_ID')
API_HASH = os.getenv('TELEGRAM_API_HASH')
PHONE_NUMBER = os.getenv('TELEGRAM_PHONE_NUMBER')

async def list_all_chats(client):
    """Search for a specific chat by name or username"""
    try:
        print("=" * 60)
        
        # Get all dialogs
        dialogs = await client.get_dialogs()
        
        
        # Display detailed information for each found chat
        for i, dialog in enumerate(dialogs, 1):
            entity = dialog.entity
            #print(entity)
            #print(entity)
            id_ = entity.id
            title = entity.title if hasattr(entity, 'title') else entity.first_name if hasattr(entity, 'first_name') else 'No title'
            print(f"{id_}: {title}")
            
            # if isinstance(entity, Channel):
            #     if entity.megagroup:
            #         chat_type = "Supergroup"
            #     else:
            #         chat_type = "Channel"
                
            #     print(f"Type: {chat_type}")
            #     print(f"Name: {entity.title}")
            #     print(f"ID: {entity.id}")
            #     if entity.username:
            #         print(f"Username: @{entity.username}")
            #     else:
            #         print("Username: None (Private)")
                
            #     if hasattr(entity, 'participants_count'):
            #         print(f"Participants: {entity.participants_count}")
            #     else:
            #         print("Participants: Unknown")
                
            #     if hasattr(entity, 'about') and entity.about:
            #         print(f"Description: {entity.about}")
            #     else:
            #         print("Description: No description")
                    
            # elif isinstance(entity, Chat):
            #     print(f"Type: Group")
            #     print(f"Name: {entity.title}")
            #     print(f"ID: {entity.id}")
            #     print("Username: None (Private)")
                
            #     if hasattr(entity, 'participants_count'):
            #         print(f"Participants: {entity.participants_count}")
            #     else:
            #         print("Participants: Unknown")
                    
            # elif isinstance(entity, User):
            #     full_name = f"{entity.first_name} {entity.last_name if entity.last_name else ''}".strip()
            #     print(f"Type: Private Chat")
            #     print(f"Name: {full_name}")
            #     print(f"ID: {entity.id}")
            #     if entity.username:
            #         print(f"Username: @{entity.username}")
            #     else:
            #         print("Username: None")
            #     print("Participants: 2")
                
            #     if hasattr(entity, 'status'):
            #         print(f"Status: {entity.status}")
            #     else:
            #         print("Status: Unknown")
            
        
        # Print exportable format
        # print("📋 EXPORTABLE FORMAT:")
        # print("=" * 40)
        # for entity in found_chats:
        #     if isinstance(entity, Channel):
        #         chat_type = "Supergroup" if entity.megagroup else "Channel"
        #         username = f"@{entity.username}" if entity.username else "None"
        #         print(f"{chat_type}: {entity.title} | ID: {entity.id} | Username: {username}")
        #     elif isinstance(entity, Chat):
        #         print(f"Group: {entity.title} | ID: {entity.id} | Username: None")
        #     elif isinstance(entity, User):
        #         full_name = f"{entity.first_name} {entity.last_name if entity.last_name else ''}".strip()
        #         username = f"@{entity.username}" if entity.username else "None"
        #         print(f"Private: {full_name} | ID: {entity.id} | Username: {username}")
        
        # print("=" * 40)
        
    except Exception as e:
        print(f"❌ Error searching for chat: {e}")


async def main():
    """Main function"""
    print("Telegram Chat Lister & Searcher")
    print("=" * 40)
    print("This script can:")
    print("1. List all your Telegram chats, channels, and groups")
    print("2. Search for a specific chat by name or username")
    print()
    
    # Check if required environment variables are set
    if not all([API_ID, API_HASH, PHONE_NUMBER]):
        print("Error: Please set all required environment variables:")
        print("TELEGRAM_API_ID, TELEGRAM_API_HASH, TELEGRAM_PHONE_NUMBER")
        print("\nYou can get API credentials from: https://my.telegram.org/apps")
        return
    
    # Create the client and connect
    client = TelegramClient('session_name', int(API_ID), API_HASH)
    
    try:
        print("Connecting to Telegram...")
        await client.start(phone=PHONE_NUMBER)
        print("Successfully connected to Telegram!")
  
        await list_all_chats(client)
    
    except Exception as e:
        print(f"An error occurred: {e}")
        print("\nMake sure:")
        print("1. Your API credentials are correct")
        print("2. You have access to the channels")
        print("3. Your phone number is verified")
    
    finally:
        await client.disconnect()
        print("\nDisconnected from Telegram")

if __name__ == "__main__":
    # Run the async main function
    asyncio.run(main())
