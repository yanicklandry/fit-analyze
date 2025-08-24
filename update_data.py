#!/usr/bin/env python3
"""
Data update script for fitness analysis tool.
Fetches fresh data from APIs and caches it locally.
"""

import argparse
import os
import pandas as pd
from datetime import datetime, timedelta
from dotenv import load_dotenv
from typing import Optional, Dict
import json

# Load environment variables
load_dotenv()

try:
    from garminconnect import Garmin
    GARMIN_AVAILABLE = True
except ImportError:
    GARMIN_AVAILABLE = False

try:
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import Flow
    from google.auth.transport.requests import Request
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaIoBaseDownload
    import pickle
    import io
    GOOGLE_DRIVE_AVAILABLE = True
except ImportError:
    GOOGLE_DRIVE_AVAILABLE = False

try:
    import myfitnesspal
    MYFITNESSPAL_AVAILABLE = True
except ImportError:
    MYFITNESSPAL_AVAILABLE = False

try:
    import dropbox
    DROPBOX_AVAILABLE = True
except ImportError:
    DROPBOX_AVAILABLE = False


class DataUpdater:
    """Handles fetching and caching data from various sources"""
    
    def __init__(self, data_dir: str = "data"):
        self.data_dir = data_dir
        self.garmin_cache_dir = f"{data_dir}/garmin"
        self.fitnotes_dir = f"{data_dir}/FitNotes"
        self.fitindex_dir = f"{data_dir}/FitIndex"
        self.myfitnesspal_cache_dir = f"{data_dir}/myfitnesspal"
        
        # Ensure cache directories exist
        os.makedirs(self.garmin_cache_dir, exist_ok=True)
        os.makedirs(self.fitnotes_dir, exist_ok=True)
        os.makedirs(self.fitindex_dir, exist_ok=True)
        os.makedirs(self.myfitnesspal_cache_dir, exist_ok=True)
        
    def update_garmin_data(self, days_back: int = 7, force_update: bool = False, fill_gaps: bool = False):
        """Update Garmin data, only fetching missing or recent days"""
        
        if not GARMIN_AVAILABLE:
            print("❌ Garmin Connect library not available. Install with: pip install garminconnect")
            return
            
        # Get credentials
        username = os.getenv('GARMIN_USERNAME')
        password = os.getenv('GARMIN_PASSWORD')
        
        if not username or not password:
            print("❌ Garmin credentials not found in .env file")
            return
            
        print(f"⌚ Updating Garmin data (last {days_back} days)...")
        
        try:
            # Connect to Garmin
            print("🔐 Connecting to Garmin Connect...")
            garmin_api = Garmin(username, password)
            garmin_api.login()
            print("✅ Successfully authenticated")
            
            # Determine date range
            end_date = datetime.now().date()
            start_date = end_date - timedelta(days=days_back)
            
            # Load existing cached data
            existing_data = self._load_existing_garmin_data()
            existing_dates = set()
            if not existing_data.empty:
                existing_dates = set(pd.to_datetime(existing_data['Date']).dt.date)
                print(f"📁 Found {len(existing_data)} cached Garmin records")
            
            # Determine which dates need updating
            if fill_gaps:
                # Fill gaps mode: extend range to cover all missing historical data
                if existing_dates:
                    earliest_cached = min(pd.to_datetime(existing_data['Date']).dt.date)
                    # Go back further to find all gaps
                    historical_start = earliest_cached - timedelta(days=days_back)
                    print(f"🔍 Fill gaps mode: checking from {historical_start} to {end_date}")
                    
                    # Find ALL missing dates in the extended range
                    dates_to_fetch = []
                    current_date = historical_start
                    while current_date <= end_date:
                        if current_date not in existing_dates:
                            dates_to_fetch.append(current_date)
                        current_date += timedelta(days=1)
                        
                    if dates_to_fetch:
                        print(f"📋 Found {len(dates_to_fetch)} missing dates to fetch")
                        # Show date ranges for clarity
                        if len(dates_to_fetch) > 5:
                            print(f"    Date ranges: {dates_to_fetch[0]} to {dates_to_fetch[-1]}")
                            # Group consecutive dates for cleaner output
                            ranges = []
                            range_start = dates_to_fetch[0]
                            prev_date = dates_to_fetch[0]
                            
                            for date in dates_to_fetch[1:]:
                                if date - prev_date > timedelta(days=1):
                                    ranges.append(f"{range_start} to {prev_date}")
                                    range_start = date
                                prev_date = date
                            ranges.append(f"{range_start} to {prev_date}")
                            
                            print(f"    Gap ranges: {', '.join(ranges[:3])}" + 
                                 (f" ... and {len(ranges)-3} more" if len(ranges) > 3 else ""))
                else:
                    print("📋 No existing cache - fetching full historical range")
                    dates_to_fetch = []
                    current_date = start_date
                    while current_date <= end_date:
                        dates_to_fetch.append(current_date)
                        current_date += timedelta(days=1)
            else:
                # Normal mode: only fetch requested range with smart updates
                current_date = start_date
                dates_to_fetch = []
                
                while current_date <= end_date:
                    # Always update today and yesterday (data might change)
                    recent_threshold = end_date - timedelta(days=1)
                    
                    if force_update or current_date not in existing_dates or current_date >= recent_threshold:
                        dates_to_fetch.append(current_date)
                        
                    current_date += timedelta(days=1)
                
            if not dates_to_fetch:
                print("✅ All Garmin data is up to date")
                return
                
            print(f"📅 Fetching {len(dates_to_fetch)} days: {dates_to_fetch[0]} to {dates_to_fetch[-1]}")
            
            # Fetch new data
            new_records = []
            for i, date in enumerate(dates_to_fetch):
                date_str = date.strftime('%Y-%m-%d')
                print(f"📊 Processing {date_str} ({i+1}/{len(dates_to_fetch)})...", end=' ')
                
                try:
                    user_summary = garmin_api.get_user_summary(date_str)
                    
                    if user_summary and isinstance(user_summary, dict):
                        # Get activities/workouts for this date
                        activities = garmin_api.get_activities_by_date(date_str, date_str)
                        workouts_data = []
                        
                        for activity in activities:
                            workout_type = activity.get('activityType', {}).get('typeKey', '')
                            
                            # Categorize workouts
                            cardio_types = ['running', 'cycling', 'walking', 'swimming', 'hiking', 'elliptical', 'treadmill']
                            strength_types = ['strength_training', 'functional_strength_training', 'weight_training']
                            
                            is_cardio = any(cardio in workout_type.lower() for cardio in cardio_types)
                            is_strength = any(strength in workout_type.lower() for strength in strength_types) or 'strength' in workout_type.lower()
                            
                            # Default categorization for unclear types
                            if not is_cardio and not is_strength:
                                # If it has high calories burned and duration > 20 min, likely cardio
                                duration_minutes = activity.get('duration', 0) / 60
                                calories = activity.get('calories', 0)
                                if duration_minutes > 20 and calories > 200:
                                    is_cardio = True
                                elif workout_type.lower() in ['hiit', 'circuit_training']:
                                    is_cardio = True  # HIIT is cardio as requested
                                else:
                                    is_strength = True  # Default to strength for unclear activities
                            
                            workout_info = {
                                'name': activity.get('activityName', workout_type),
                                'type': workout_type,
                                'duration_minutes': activity.get('duration', 0) / 60 if activity.get('duration') else 0,
                                'calories': activity.get('calories', 0),
                                'distance': activity.get('distance', 0),
                                'category': 'cardio' if is_cardio else 'strength'
                            }
                            workouts_data.append(workout_info)
                        
                        record = {
                            'Date': date.strftime('%Y-%m-%d'),
                            'TotalSteps': user_summary.get('totalSteps', 0),
                            'StepsGoal': user_summary.get('dailyStepGoal', 0),
                            'TotalCalories': user_summary.get('totalKilocalories', 0),
                            'ActiveCalories': user_summary.get('activeKilocalories', 0),
                            'TotalDistance': user_summary.get('totalDistanceMeters', 0),
                            'ModerateMinutes': user_summary.get('moderateIntensityMinutes') or 0,
                            'VigorousMinutes': user_summary.get('vigorousIntensityMinutes') or 0,
                            'RestingHeartRate': user_summary.get('restingHeartRate'),
                            'MaxHeartRate': user_summary.get('maxHeartRate'),
                            'AvgStressLevel': user_summary.get('averageStressLevel'),
                            'BodyBatteryHigh': user_summary.get('bodyBatteryHighestValue'),
                            'BodyBatteryLow': user_summary.get('bodyBatteryLowestValue'),
                            'LastSync': user_summary.get('lastSyncTimestampGMT'),
                            'WorkoutsData': json.dumps(workouts_data),  # Store workout details as JSON
                            'FetchedAt': datetime.now().isoformat()
                        }
                        new_records.append(record)
                        print("✅")
                    else:
                        print("❌ No data")
                        
                except Exception as e:
                    print(f"❌ Error: {str(e)}")
                    
                # Add delay to avoid rate limiting
                if i > 0 and i % 10 == 0:
                    print(f"⏸️  Brief pause after {i} requests...")
                    import time
                    time.sleep(1)
                    
            if new_records:
                # Convert to DataFrame
                new_df = pd.DataFrame(new_records)
                
                # Merge with existing data
                if not existing_data.empty:
                    # Remove existing records for dates we're updating
                    existing_dates_to_remove = {record['Date'] for record in new_records}
                    existing_data_filtered = existing_data[
                        ~existing_data['Date'].isin(existing_dates_to_remove)
                    ]
                    combined_df = pd.concat([existing_data_filtered, new_df], ignore_index=True)
                else:
                    combined_df = new_df
                    
                # Sort by date and save
                combined_df = combined_df.sort_values('Date')
                self._save_garmin_data(combined_df)
                
                print(f"💾 Saved {len(new_records)} new records, total: {len(combined_df)}")
            else:
                print("⚠️  No new data fetched")
                
        except Exception as e:
            print(f"❌ Error updating Garmin data: {str(e)}")
            
    def update_fitnotes_data(self, manual_mode: bool = True):
        """Update FitNotes data from local Dropbox folder or Google Drive export"""
        print("💪 Updating FitNotes data...")
        
        # First try local Dropbox folder
        if self._update_from_local_dropbox_fitnotes():
            return True
            
        # Fall back to manual or auto mode
        if manual_mode:
            return self._update_fitnotes_manual()
        else:
            return self._update_fitnotes_auto()
            
    def _update_fitnotes_manual(self):
        """Manual FitNotes update with user guidance"""
        print("📱 FitNotes Manual Export Process:")
        print("-" * 40)
        print("1. Open FitNotes app on your phone")
        print("2. Go to: Settings > Data > Spreadsheet Export")
        print("3. Tap 'Share Export'")
        print("4. Choose 'Google Drive'")
        print("5. Save to folder 'FitNotes backup'")
        print()
        
        input("Press Enter after you've completed the export...")
        
        print("📁 Manual Download Instructions:")
        print("-" * 40)
        print("1. Open: https://drive.google.com/drive/folders/1RIkQIgtCYLifxfgmB0S9fJPhK7hHKs9m")
        print("2. Find the latest FitNotes_Export_*.csv file")
        print("3. Right-click → Download")
        print(f"4. Move the downloaded file to: {self.fitnotes_dir}/")
        print()
        
        input("Press Enter after you've downloaded the file...")
        
        # Check if file was downloaded
        fitnotes_files = [f for f in os.listdir(self.fitnotes_dir) if f.startswith('FitNotes_Export_')] if os.path.exists(self.fitnotes_dir) else []
        
        if fitnotes_files:
            latest_file = sorted(fitnotes_files)[-1]
            print(f"✅ Found FitNotes file: {latest_file}")
            
            # Clean up old files
            old_files = [f for f in fitnotes_files if f != latest_file]
            for old_file in old_files:
                old_path = f"{self.fitnotes_dir}/{old_file}"
                os.remove(old_path)
                print(f"🗑️  Removed old file: {old_file}")
                
            return True
        else:
            print("❌ No FitNotes files found. Please check the file location.")
            print(f"📁 Expected location: {self.fitnotes_dir}/")
            return False
            
        
    def _update_fitnotes_auto(self):
        """Automatic FitNotes update from Dropbox or Google Drive"""
        
        # Check for Dropbox access token first (simpler setup)
        dropbox_token = os.getenv('DROPBOX_ACCESS_TOKEN')
        if dropbox_token and DROPBOX_AVAILABLE:
            print("📁 Using Dropbox integration...")
            return self._download_from_dropbox(dropbox_token)
        
        # Fall back to Google Drive
        if not GOOGLE_DRIVE_AVAILABLE:
            print("❌ Neither Google Drive nor Dropbox integration available.")
            print("For Dropbox: Set DROPBOX_ACCESS_TOKEN in .env and install: pipenv install dropbox")
            print("For Google Drive: Install: pipenv install google-api-python-client google-auth google-auth-oauthlib")
            return False
            
        print("📁 Checking Google Drive for latest FitNotes export...")
        return self._download_from_google_drive()
        
    def _download_from_dropbox(self, access_token: str):
        """Download latest FitNotes file from Dropbox"""
        try:
            dbx = dropbox.Dropbox(access_token)
            
            print("🔍 Searching for FitNotes export files in Dropbox...")
            
            # Search for FitNotes files in the root directory and Downloads folder
            search_paths = ["/", "/Downloads", "/Apps"]
            latest_file = None
            latest_time = None
            
            for path in search_paths:
                try:
                    # List files in the path
                    result = dbx.files_list_folder(path)
                    
                    for entry in result.entries:
                        if (isinstance(entry, dropbox.files.FileMetadata) and 
                            entry.name.startswith('FitNotes_Export_') and 
                            entry.name.endswith('.csv')):
                            
                            if latest_time is None or entry.client_modified > latest_time:
                                latest_file = entry
                                latest_time = entry.client_modified
                                
                except dropbox.exceptions.ApiError as e:
                    # Path might not exist or not accessible, continue
                    continue
            
            if not latest_file:
                print("❌ No FitNotes export files found in Dropbox")
                print("💡 Make sure to upload FitNotes_Export_*.csv files to your Dropbox")
                return False
            
            print(f"📁 Found latest file: {latest_file.name}")
            print(f"📅 Last modified: {latest_file.client_modified}")
            
            # Check if we already have this file
            local_path = f"{self.fitnotes_dir}/{latest_file.name}"
            if os.path.exists(local_path):
                local_mod_time = datetime.fromtimestamp(os.path.getmtime(local_path))
                if local_mod_time.replace(tzinfo=None) >= latest_file.client_modified.replace(tzinfo=None):
                    print("✅ Local file is already up to date")
                    return True
            
            # Download the file
            print(f"📥 Downloading {latest_file.name}...")
            _, response = dbx.files_download(latest_file.path_lower)
            
            with open(local_path, 'wb') as f:
                f.write(response.content)
            
            print(f"✅ Downloaded to {local_path}")
            
            # Clean up old files
            self._cleanup_old_fitnotes_files(latest_file.name)
            
            return True
            
        except dropbox.exceptions.AuthError:
            print("❌ Dropbox authentication failed. Check your DROPBOX_ACCESS_TOKEN")
            print("💡 Get a token from https://www.dropbox.com/developers/apps")
            return False
        except Exception as e:
            print(f"❌ Error downloading from Dropbox: {str(e)}")
            return False

    def _download_from_google_drive(self):
        """Download latest FitNotes file from Google Drive"""
        try:
            # Get Google Drive service
            service = self._get_drive_service()
            if not service:
                return False
                
            # Get files from the FitNotes backup folder
            folder_id = "1RIkQIgtCYLifxfgmB0S9fJPhK7hHKs9m"
            
            print("🔍 Searching for FitNotes exports...")
            results = service.files().list(
                q=f"'{folder_id}' in parents and name contains 'FitNotes_Export'",
                orderBy='modifiedTime desc',
                fields="files(id, name, modifiedTime)"
            ).execute()
            
            files = results.get('files', [])
            
            if not files:
                print("❌ No FitNotes export files found in Google Drive")
                return False
                
            # Get the latest file
            latest_file = files[0]
            print(f"📥 Found latest export: {latest_file['name']}")
            print(f"   Modified: {latest_file['modifiedTime']}")
            
            # Check if we already have this file
            local_path = f"{self.fitnotes_dir}/{latest_file['name']}"
            if os.path.exists(local_path):
                print("✅ File already exists locally - no update needed")
                return True
                
            # Download the file
            print("💾 Downloading latest FitNotes export...")
            request = service.files().get_media(fileId=latest_file['id'])
            
            with open(local_path, 'wb') as fh:
                downloader = MediaIoBaseDownload(fh, request)
                done = False
                while done is False:
                    status, done = downloader.next_chunk()
                    if status:
                        print(f"   Progress: {int(status.progress() * 100)}%")
                        
            print(f"✅ Downloaded: {latest_file['name']}")
            print(f"📁 Saved to: {local_path}")
            
            # Remove old FitNotes files to keep directory clean
            self._cleanup_old_fitnotes_files(latest_file['name'])
            
            return True
            
        except Exception as e:
            print(f"❌ Error downloading from Google Drive: {str(e)}")
            return False
            
    def _get_drive_service(self):
        """Get authenticated Google Drive service"""
        SCOPES = ['https://www.googleapis.com/auth/drive.readonly']
        creds = None
        
        # Load existing credentials
        token_file = f"{self.data_dir}/.google_token.pickle"
        if os.path.exists(token_file):
            with open(token_file, 'rb') as token:
                creds = pickle.load(token)
                
        # If credentials are invalid or don't exist, get new ones
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                print("🔄 Refreshing Google Drive credentials...")
                creds.refresh(Request())
            else:
                # Check for credentials in .env
                client_id = os.getenv('GOOGLE_CLIENT_ID')
                client_secret = os.getenv('GOOGLE_CLIENT_SECRET')
                
                if not client_id or not client_secret:
                    print("❌ Google Drive credentials not found in .env file")
                    print("💡 Add GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET to your .env file")
                    print("📖 See: https://developers.google.com/drive/api/quickstart/python")
                    return None
                    
                print("🔐 Setting up Google Drive authentication...")
                client_config = {
                    "installed": {
                        "client_id": client_id,
                        "client_secret": client_secret,
                        "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                        "token_uri": "https://oauth2.googleapis.com/token",
                        "redirect_uris": ["http://localhost:8080/", "urn:ietf:wg:oauth:2.0:oob"]
                    }
                }
                
                try:
                    flow = Flow.from_client_config(client_config, SCOPES)
                    flow.redirect_uri = "http://localhost:8080/"
                    
                    auth_url, _ = flow.authorization_url(prompt='consent')
                    
                    print("🌐 Please visit this URL to authorize access:")
                    print(auth_url)
                    print()
                    print("After authorizing, copy the FULL redirect URL from your browser")
                    print("(It will look like: http://localhost:8080/?code=...)")
                    redirect_response = input("Paste the full redirect URL here: ")
                    
                    # Extract code from redirect URL
                    if "code=" in redirect_response:
                        code = redirect_response.split("code=")[1].split("&")[0]
                        flow.fetch_token(code=code)
                    else:
                        print("❌ Could not extract code from URL. Please try manual mode.")
                        return None
                        
                except Exception as e:
                    print(f"❌ OAuth flow failed: {str(e)}")
                    print("💡 Trying alternative OAuth method...")
                    
                    # Fallback to manual code entry
                    flow = Flow.from_client_config(client_config, SCOPES)
                    flow.redirect_uri = "urn:ietf:wg:oauth:2.0:oob"
                    
                    auth_url, _ = flow.authorization_url(prompt='consent')
                    print("🌐 Please visit this URL to authorize access:")
                    print(auth_url)
                    print()
                    print("Copy the authorization code from the page and paste it here:")
                    code = input("Authorization code: ")
                    flow.fetch_token(code=code)
                creds = flow.credentials
                
            # Save credentials for next time
            with open(token_file, 'wb') as token:
                pickle.dump(creds, token)
                
        return build('drive', 'v3', credentials=creds)
        
    def _cleanup_old_fitnotes_files(self, keep_file: str):
        """Remove old FitNotes export files, keeping only the latest"""
        try:
            files = os.listdir(self.fitnotes_dir)
            old_exports = [f for f in files if f.startswith('FitNotes_Export_') and f != keep_file]
            
            for old_file in old_exports:
                old_path = f"{self.fitnotes_dir}/{old_file}"
                os.remove(old_path)
                print(f"🗑️  Removed old export: {old_file}")
                
        except Exception as e:
            print(f"⚠️  Warning: Could not cleanup old files: {str(e)}")

    def _update_from_local_dropbox_fitnotes(self):
        """Update FitNotes data from local Dropbox folder"""
        dropbox_backup_path = "/Users/yanick/Library/CloudStorage/Dropbox/Yanick-Perso/Sport/FitNotes backup"
        
        if not os.path.exists(dropbox_backup_path):
            return False
            
        try:
            print("📁 Checking local Dropbox folder for FitNotes files...")
            
            # Find all FitNotes export files
            files = os.listdir(dropbox_backup_path)
            fitnotes_files = [f for f in files if f.startswith('FitNotes_Export_') and f.endswith('.csv')]
            
            if not fitnotes_files:
                print("❌ No FitNotes export files found in Dropbox folder")
                return False
                
            # Get the latest file by modification time
            latest_file = None
            latest_time = None
            
            for filename in fitnotes_files:
                file_path = os.path.join(dropbox_backup_path, filename)
                file_time = os.path.getmtime(file_path)
                
                if latest_time is None or file_time > latest_time:
                    latest_file = filename
                    latest_time = file_time
                    
            if not latest_file:
                return False
                
            # Check if we already have this file
            source_path = os.path.join(dropbox_backup_path, latest_file)
            dest_path = os.path.join(self.fitnotes_dir, latest_file)
            
            if os.path.exists(dest_path):
                source_time = os.path.getmtime(source_path)
                dest_time = os.path.getmtime(dest_path)
                
                if dest_time >= source_time:
                    print(f"✅ FitNotes file {latest_file} is already up to date")
                    return True
                    
            # Copy the latest file
            print(f"📥 Copying latest FitNotes file: {latest_file}")
            
            import shutil
            shutil.copy2(source_path, dest_path)
            
            print(f"✅ Successfully copied {latest_file} to {self.fitnotes_dir}")
            
            # Clean up old files
            self._cleanup_old_fitnotes_files(latest_file)
            
            return True
            
        except Exception as e:
            print(f"❌ Error copying from local Dropbox folder: {str(e)}")
            return False

    def _update_from_local_dropbox_fitindex(self):
        """Update FitIndex data from local Dropbox folder"""
        dropbox_backup_path = "/Users/yanick/Library/CloudStorage/Dropbox/Yanick-Perso/Sport/FitNotes backup"
        
        if not os.path.exists(dropbox_backup_path):
            return False
            
        try:
            print("📁 Checking local Dropbox folder for FitIndex files...")
            
            # Find all FitIndex export files
            files = os.listdir(dropbox_backup_path)
            fitindex_files = [f for f in files if f.startswith('FITINDEX-') and f.endswith('.csv')]
            
            if not fitindex_files:
                print("❌ No FitIndex files found in Dropbox folder")
                return False
                
            # Get the latest file by modification time
            latest_file = None
            latest_time = None
            
            for filename in fitindex_files:
                file_path = os.path.join(dropbox_backup_path, filename)
                file_time = os.path.getmtime(file_path)
                
                if latest_time is None or file_time > latest_time:
                    latest_file = filename
                    latest_time = file_time
                    
            if not latest_file:
                return False
                
            # Check if we already have this file (rename to expected format)
            source_path = os.path.join(dropbox_backup_path, latest_file)
            dest_filename = "Measurement Data.csv"  # Expected FitIndex filename
            dest_path = os.path.join(self.fitindex_dir, dest_filename)
            
            if os.path.exists(dest_path):
                source_time = os.path.getmtime(source_path)
                dest_time = os.path.getmtime(dest_path)
                
                if dest_time >= source_time:
                    print(f"✅ FitIndex file is already up to date")
                    return True
                    
            # Copy and rename the latest file
            print(f"📥 Copying latest FitIndex file: {latest_file}")
            
            import shutil
            shutil.copy2(source_path, dest_path)
            
            print(f"✅ Successfully copied {latest_file} as {dest_filename} to {self.fitindex_dir}")
            
            return True
            
        except Exception as e:
            print(f"❌ Error copying FitIndex from local Dropbox folder: {str(e)}")
            return False

    def update_fitindex_data(self, auto_confirm: bool = False):
        """Update FitIndex weight data from local Dropbox folder or by processing the latest CSV file"""
        print("🏃‍♂️ Updating FitIndex data...")
        
        # First try local Dropbox folder
        if self._update_from_local_dropbox_fitindex():
            return True
        
        try:
            # Fall back to the standalone FitIndex updater script
            import subprocess
            import sys
            
            # Run the standalone FitIndex updater script
            script_path = os.path.join(os.path.dirname(__file__), 'update_fitindex.py')
            cmd = [sys.executable, script_path]
            
            if auto_confirm:
                cmd.append('--auto')
                
            result = subprocess.run(cmd, capture_output=True, text=True)
            
            if result.returncode == 0:
                print("✅ FitIndex data updated successfully!")
                # Show the output from the script
                for line in result.stdout.split('\n'):
                    if line.strip() and not line.startswith('Loading .env'):
                        print(f"   {line}")
            else:
                print("❌ FitIndex update failed")
                if result.stderr:
                    print(f"Error: {result.stderr}")
                    
        except Exception as e:
            print(f"❌ Error running FitIndex updater: {str(e)}")

    def update_myfitnesspal_data(self, days_back: int = 7, force_update: bool = False, fill_gaps: bool = False):
        """Update MyFitnessPal nutrition data using browser cookies"""
        
        if not MYFITNESSPAL_AVAILABLE:
            print("❌ MyFitnessPal library not available. Install with: pip install myfitnesspal")
            return
            
        print(f"🥗 Updating MyFitnessPal data (last {days_back} days)...")
        
        try:
            # Connect to MyFitnessPal using browser cookies
            print("🔐 Connecting to MyFitnessPal (using browser cookies)...")
            client = myfitnesspal.Client()
            print("✅ Successfully authenticated")
            
            # Determine date range
            end_date = datetime.now().date()
            start_date = end_date - timedelta(days=days_back)
            
            # Load existing cached data
            existing_data = self._load_existing_myfitnesspal_data()
            existing_dates = set()
            if not existing_data.empty:
                existing_dates = set(pd.to_datetime(existing_data['Date']).dt.date)
                print(f"📁 Found {len(existing_data)} cached MyFitnessPal records")
            
            # Determine which dates need updating
            if fill_gaps:
                # Fill gaps mode: extend range to cover all missing historical data
                if existing_dates:
                    earliest_cached = min(pd.to_datetime(existing_data['Date']).dt.date)
                    historical_start = earliest_cached - timedelta(days=days_back)
                    print(f"🔍 Fill gaps mode: checking from {historical_start} to {end_date}")
                    
                    dates_to_fetch = []
                    current_date = historical_start
                    while current_date <= end_date:
                        if current_date not in existing_dates:
                            dates_to_fetch.append(current_date)
                        current_date += timedelta(days=1)
                        
                    if dates_to_fetch:
                        print(f"📋 Found {len(dates_to_fetch)} missing dates to fetch")
                else:
                    print("📋 No existing cache - fetching full historical range")
                    dates_to_fetch = []
                    current_date = start_date
                    while current_date <= end_date:
                        dates_to_fetch.append(current_date)
                        current_date += timedelta(days=1)
            else:
                # Normal mode: only fetch requested range with smart updates
                current_date = start_date
                dates_to_fetch = []
                
                while current_date <= end_date:
                    # Always update today and yesterday (data might change)
                    recent_threshold = end_date - timedelta(days=1)
                    
                    if force_update or current_date not in existing_dates or current_date >= recent_threshold:
                        dates_to_fetch.append(current_date)
                        
                    current_date += timedelta(days=1)
                
            if not dates_to_fetch:
                print("✅ All MyFitnessPal data is up to date")
                return
                
            print(f"📅 Fetching {len(dates_to_fetch)} days: {dates_to_fetch[0]} to {dates_to_fetch[-1]}")
            
            # Fetch new data
            new_records = []
            for i, date in enumerate(dates_to_fetch):
                print(f"📊 Processing {date.strftime('%Y-%m-%d')} ({i+1}/{len(dates_to_fetch)})...", end=' ')
                
                try:
                    day = client.get_date(date.year, date.month, date.day)
                    
                    if day:
                        # Extract nutrition totals with error handling
                        try:
                            totals = day.totals or {}
                        except Exception as totals_error:
                            print(f"⚠️  Totals parsing error: {totals_error}")
                            totals = {}
                        
                        # Extract meal details
                        meals_data = {}
                        
                        # Handle different meal data structures from MyFitnessPal API
                        try:
                            if hasattr(day, 'meals') and day.meals:
                                # Check if meals is a list of tuples (meal_name, entries)
                                if isinstance(day.meals, (list, tuple)):
                                    for meal_item in day.meals:
                                        if isinstance(meal_item, (list, tuple)) and len(meal_item) == 2:
                                            meal_name, entries = meal_item
                                            meal_foods = []
                                            if entries:
                                                for entry in entries:
                                                    if hasattr(entry, 'name'):
                                                        food_item = {
                                                            'name': getattr(entry, 'name', 'Unknown'),
                                                            'quantity': getattr(entry, 'quantity', 0),
                                                            'unit': getattr(entry, 'unit', '')
                                                        }
                                                        meal_foods.append(food_item)
                                            meals_data[meal_name] = meal_foods
                                        elif isinstance(meal_item, str):
                                            # Handle case where meals is just a list of meal names
                                            meals_data[meal_item] = []
                                # Handle case where meals is a dictionary
                                elif isinstance(day.meals, dict):
                                    for meal_name, entries in day.meals.items():
                                        meal_foods = []
                                        if entries:
                                            for entry in entries:
                                                if hasattr(entry, 'name'):
                                                    food_item = {
                                                        'name': getattr(entry, 'name', 'Unknown'),
                                                        'quantity': getattr(entry, 'quantity', 0),
                                                        'unit': getattr(entry, 'unit', '')
                                                    }
                                                    meal_foods.append(food_item)
                                        meals_data[meal_name] = meal_foods
                        except Exception as meal_error:
                            # If meal parsing fails, continue with empty meals data
                            print(f"⚠️  Meal parsing error: {meal_error}")
                            meals_data = {}
                        
                        record = {
                            'Date': date.strftime('%Y-%m-%d'),
                            'Calories': totals.get('calories', 0),
                            'Carbohydrates': totals.get('carbohydrates', 0),
                            'Fat': totals.get('fat', 0),
                            'Protein': totals.get('protein', 0),
                            'Sodium': totals.get('sodium', 0),
                            'Sugar': totals.get('sugar', 0),
                            'Fiber': totals.get('fiber', 0),
                            'Cholesterol': totals.get('cholesterol', 0),
                            'Potassium': totals.get('potassium', 0),
                            'VitaminA': totals.get('vitamin_a', 0),
                            'VitaminC': totals.get('vitamin_c', 0),
                            'Calcium': totals.get('calcium', 0),
                            'Iron': totals.get('iron', 0),
                            'FetchedAt': datetime.now().isoformat(),
                            'MealsData': json.dumps(meals_data)  # Store meal details as JSON
                        }
                        new_records.append(record)
                        print("✅")
                    else:
                        print("❌ No data")
                        
                except Exception as e:
                    print(f"❌ Error: {str(e)}")
                    
                # Add delay to avoid rate limiting
                if i > 0 and i % 5 == 0:
                    print(f"⏸️  Brief pause after {i} requests...")
                    import time
                    time.sleep(2)
                    
            if new_records:
                # Convert to DataFrame
                new_df = pd.DataFrame(new_records)
                
                # Merge with existing data
                if not existing_data.empty:
                    # Remove existing records for dates we're updating
                    existing_dates_to_remove = {record['Date'] for record in new_records}
                    existing_data_filtered = existing_data[
                        ~existing_data['Date'].isin(existing_dates_to_remove)
                    ]
                    combined_df = pd.concat([existing_data_filtered, new_df], ignore_index=True)
                else:
                    combined_df = new_df
                    
                # Sort by date and save
                combined_df = combined_df.sort_values('Date')
                self._save_myfitnesspal_data(combined_df)
                
                print(f"💾 Saved {len(new_records)} new records, total: {len(combined_df)}")
            else:
                print("⚠️  No new data fetched")
                
        except Exception as e:
            print(f"❌ Error updating MyFitnessPal data: {str(e)}")
            print("💡 Make sure you're logged into MyFitnessPal in your browser")
            
    def _load_existing_myfitnesspal_data(self) -> pd.DataFrame:
        """Load existing cached MyFitnessPal data"""
        cache_file = f"{self.myfitnesspal_cache_dir}/nutrition_data.csv"
        
        if os.path.exists(cache_file):
            try:
                return pd.read_csv(cache_file)
            except Exception as e:
                print(f"⚠️  Error reading cached nutrition data: {str(e)}")
                
        return pd.DataFrame()
        
    def _save_myfitnesspal_data(self, df: pd.DataFrame):
        """Save MyFitnessPal data to cache"""
        cache_file = f"{self.myfitnesspal_cache_dir}/nutrition_data.csv"
        df.to_csv(cache_file, index=False)
        
        # Also save metadata
        metadata = {
            'last_updated': datetime.now().isoformat(),
            'total_records': len(df),
            'date_range': {
                'start': df['Date'].min() if not df.empty else None,
                'end': df['Date'].max() if not df.empty else None
            }
        }
        
        metadata_file = f"{self.myfitnesspal_cache_dir}/metadata.json"
        with open(metadata_file, 'w') as f:
            json.dump(metadata, f, indent=2)
            
    def _load_existing_garmin_data(self) -> pd.DataFrame:
        """Load existing cached Garmin data"""
        cache_file = f"{self.garmin_cache_dir}/garmin_data.csv"
        
        if os.path.exists(cache_file):
            try:
                return pd.read_csv(cache_file)
            except Exception as e:
                print(f"⚠️  Error reading cached data: {str(e)}")
                
        return pd.DataFrame()
        
    def _save_garmin_data(self, df: pd.DataFrame):
        """Save Garmin data to cache"""
        cache_file = f"{self.garmin_cache_dir}/garmin_data.csv"
        df.to_csv(cache_file, index=False)
        
        # Also save metadata
        metadata = {
            'last_updated': datetime.now().isoformat(),
            'total_records': len(df),
            'date_range': {
                'start': df['Date'].min() if not df.empty else None,
                'end': df['Date'].max() if not df.empty else None
            }
        }
        
        metadata_file = f"{self.garmin_cache_dir}/metadata.json"
        with open(metadata_file, 'w') as f:
            json.dump(metadata, f, indent=2)
            
    def get_cache_info(self):
        """Display information about cached data"""
        print("📊 Data Cache Information:")
        print("-" * 40)
        
        # Garmin cache info
        garmin_data = self._load_existing_garmin_data()
        if not garmin_data.empty:
            print(f"⌚ Garmin data: {len(garmin_data)} records")
            print(f"   Date range: {garmin_data['Date'].min()} to {garmin_data['Date'].max()}")
            
            metadata_file = f"{self.garmin_cache_dir}/metadata.json"
            if os.path.exists(metadata_file):
                with open(metadata_file, 'r') as f:
                    metadata = json.load(f)
                    last_updated = datetime.fromisoformat(metadata['last_updated'])
                    print(f"   Last updated: {last_updated.strftime('%Y-%m-%d %H:%M:%S')}")
        else:
            print("⌚ Garmin data: No cached data")
            
        # FitNotes cache info
        fitnotes_files = [f for f in os.listdir(self.fitnotes_dir) if f.startswith('FitNotes_Export_')] if os.path.exists(self.fitnotes_dir) else []
        if fitnotes_files:
            latest_file = sorted(fitnotes_files)[-1]
            file_path = f"{self.fitnotes_dir}/{latest_file}"
            file_stat = os.stat(file_path)
            file_time = datetime.fromtimestamp(file_stat.st_mtime)
            print(f"💪 FitNotes data: {latest_file}")
            print(f"   Last modified: {file_time.strftime('%Y-%m-%d %H:%M:%S')}")
        else:
            print("💪 FitNotes data: No export files found")
            
        # MyFitnessPal cache info
        myfitnesspal_data = self._load_existing_myfitnesspal_data()
        if not myfitnesspal_data.empty:
            print(f"🥗 MyFitnessPal data: {len(myfitnesspal_data)} records")
            print(f"   Date range: {myfitnesspal_data['Date'].min()} to {myfitnesspal_data['Date'].max()}")
            
            metadata_file = f"{self.myfitnesspal_cache_dir}/metadata.json"
            if os.path.exists(metadata_file):
                with open(metadata_file, 'r') as f:
                    metadata = json.load(f)
                    last_updated = datetime.fromisoformat(metadata['last_updated'])
                    print(f"   Last updated: {last_updated.strftime('%Y-%m-%d %H:%M:%S')}")
        else:
            print("🥗 MyFitnessPal data: No cached data")
            
        print()


def main():
    parser = argparse.ArgumentParser(description="Update fitness data from various sources")
    parser.add_argument("--source", choices=["garmin", "fitnotes", "fitindex", "myfitnesspal", "all"], default="all", 
                       help="Data source to update")
    parser.add_argument("--days", type=int, default=7, 
                       help="Number of days to fetch (default: 7)")
    parser.add_argument("--force", action="store_true", 
                       help="Force update of all data, ignoring cache")
    parser.add_argument("--fill-gaps", action="store_true", 
                       help="Fill all missing dates in historical data (smart bulk update)")
    parser.add_argument("--auto", action="store_true", 
                       help="Automatic mode (skip manual prompts for FitNotes)")
    parser.add_argument("--info", action="store_true", 
                       help="Show cache information")
    
    args = parser.parse_args()
    
    updater = DataUpdater()
    
    if args.info:
        updater.get_cache_info()
        return
        
    print("🔄 Data Update Tool")
    print("=" * 40)
    
    if args.source in ["garmin", "all"]:
        updater.update_garmin_data(days_back=args.days, force_update=args.force, fill_gaps=args.fill_gaps)
        
    if args.source in ["fitnotes", "all"]:
        updater.update_fitnotes_data(manual_mode=not args.auto)
        
    if args.source in ["fitindex", "all"]:
        updater.update_fitindex_data(auto_confirm=args.auto)
        
    if args.source in ["myfitnesspal", "all"]:
        updater.update_myfitnesspal_data(days_back=args.days, force_update=args.force, fill_gaps=args.fill_gaps)
        
    print("\n✅ Update complete!")
    print("💡 Run with --info to see cache status")


if __name__ == "__main__":
    main()