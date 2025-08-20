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


class DataUpdater:
    """Handles fetching and caching data from various sources"""
    
    def __init__(self, data_dir: str = "data"):
        self.data_dir = data_dir
        self.garmin_cache_dir = f"{data_dir}/garmin"
        
        # Ensure cache directories exist
        os.makedirs(self.garmin_cache_dir, exist_ok=True)
        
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
            
        print()


def main():
    parser = argparse.ArgumentParser(description="Update fitness data from various sources")
    parser.add_argument("--source", choices=["garmin", "all"], default="all", 
                       help="Data source to update")
    parser.add_argument("--days", type=int, default=7, 
                       help="Number of days to fetch (default: 7)")
    parser.add_argument("--force", action="store_true", 
                       help="Force update of all data, ignoring cache")
    parser.add_argument("--fill-gaps", action="store_true", 
                       help="Fill all missing dates in historical data (smart bulk update)")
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
        
    print("\n✅ Update complete!")
    print("💡 Run with --info to see cache status")


if __name__ == "__main__":
    main()