#!/usr/bin/env python3
"""
Test Google Drive authentication setup
"""

import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

def test_credentials():
    print("🔍 Testing Google Drive API setup...")
    print("-" * 40)
    
    # Check if credentials exist
    client_id = os.getenv('GOOGLE_CLIENT_ID')
    client_secret = os.getenv('GOOGLE_CLIENT_SECRET')
    
    print(f"Client ID found: {'✅' if client_id and client_id != 'your_client_id_here' else '❌'}")
    if client_id and client_id != 'your_client_id_here':
        print(f"  Client ID: {client_id[:20]}...{client_id[-10:]}")
    else:
        print("  ❌ Client ID is missing or still placeholder")
        
    print(f"Client Secret found: {'✅' if client_secret and client_secret != 'your_client_secret_here' else '❌'}")
    if client_secret and client_secret != 'your_client_secret_here':
        print(f"  Client Secret: {client_secret[:10]}...{client_secret[-5:]}")
    else:
        print("  ❌ Client Secret is missing or still placeholder")
        
    if not client_id or client_id == 'your_client_id_here':
        print("\n💡 Action needed:")
        print("1. Go to https://console.cloud.google.com/")
        print("2. Go to APIs & Services → Credentials")
        print("3. Create OAuth 2.0 Client ID (Desktop application)")
        print("4. Copy the Client ID and Secret to your .env file")
        return False
        
    # Test the credentials format
    try:
        from google_auth_oauthlib.flow import Flow
        
        client_config = {
            "web": {
                "client_id": client_id,
                "client_secret": client_secret,
                "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                "token_uri": "https://oauth2.googleapis.com/token",
                "redirect_uris": ["http://localhost"]
            }
        }
        
        SCOPES = ['https://www.googleapis.com/auth/drive.readonly']
        flow = Flow.from_client_config(client_config, SCOPES)
        flow.redirect_uri = "http://localhost:8080/"
        
        auth_url, _ = flow.authorization_url(prompt='consent')
        
        print("\n✅ Credentials format looks good!")
        print("🌐 Test authorization URL generated successfully")
        print("💡 Your setup should work!")
        
        return True
        
    except Exception as e:
        print(f"\n❌ Error with credentials: {str(e)}")
        return False

if __name__ == "__main__":
    test_credentials()