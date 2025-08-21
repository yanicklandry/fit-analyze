#!/usr/bin/env python3
"""
FitIndex Data Update Script
Automatically processes the latest FitIndex CSV file in data/FitIndex directory
"""

import os
import glob
import pandas as pd
import shutil
from datetime import datetime
from pathlib import Path


class FitIndexUpdater:
    def __init__(self, data_dir: str = "data"):
        self.data_dir = data_dir
        self.fitindex_dir = os.path.join(data_dir, "FitIndex")
        self.target_file = os.path.join(self.fitindex_dir, "Measurement Data.csv")
        
    def find_latest_fitindex_file(self):
        """Find the most recently modified FitIndex CSV file"""
        if not os.path.exists(self.fitindex_dir):
            print(f"❌ FitIndex directory not found: {self.fitindex_dir}")
            return None
            
        # Look for all CSV files in FitIndex directory
        csv_files = glob.glob(os.path.join(self.fitindex_dir, "*.csv"))
        
        if not csv_files:
            print("❌ No CSV files found in FitIndex directory")
            return None
            
        # Sort by modification time (newest first)
        csv_files.sort(key=os.path.getmtime, reverse=True)
        
        print(f"📁 Found {len(csv_files)} CSV files:")
        for i, file_path in enumerate(csv_files):
            filename = os.path.basename(file_path)
            mod_time = datetime.fromtimestamp(os.path.getmtime(file_path))
            status = "🟢 LATEST" if i == 0 else "🟡 older"
            print(f"   {status} - {filename} (modified: {mod_time.strftime('%Y-%m-%d %H:%M:%S')})")
            
        return csv_files[0]
    
    def validate_fitindex_file(self, file_path: str) -> bool:
        """Validate that the file has the expected FitIndex format"""
        try:
            # Read first few lines to check format
            df = pd.read_csv(file_path, encoding='utf-8-sig', nrows=5)
            
            # Check for required columns
            required_columns = ['Time of Measurement', 'Weight(kg)', 'BMI']
            missing_columns = [col for col in required_columns if col not in df.columns]
            
            if missing_columns:
                print(f"❌ Missing required columns: {missing_columns}")
                return False
                
            # Check if we have at least one data row
            if len(df) == 0:
                print("❌ File appears to be empty")
                return False
                
            print(f"✅ File validation passed - {len(df)} sample records found")
            return True
            
        except Exception as e:
            print(f"❌ Error validating file: {str(e)}")
            return False
    
    def get_file_stats(self, file_path: str) -> dict:
        """Get statistics about the FitIndex file"""
        try:
            df = pd.read_csv(file_path, encoding='utf-8-sig')
            
            # Convert date column
            df['Date'] = pd.to_datetime(df['Time of Measurement'], format='mixed')
            
            # Remove rows with missing weight data
            df_clean = df.dropna(subset=['Weight(kg)'])
            
            if len(df_clean) == 0:
                return {"error": "No valid weight measurements found"}
                
            stats = {
                "total_records": len(df),
                "valid_records": len(df_clean),
                "date_range": {
                    "earliest": df_clean['Date'].min().strftime('%Y-%m-%d'),
                    "latest": df_clean['Date'].max().strftime('%Y-%m-%d')
                },
                "weight_range": {
                    "min": float(df_clean['Weight(kg)'].min()),
                    "max": float(df_clean['Weight(kg)'].max()),
                    "current": float(df_clean.iloc[-1]['Weight(kg)'])  # Most recent
                }
            }
            
            return stats
            
        except Exception as e:
            return {"error": f"Error analyzing file: {str(e)}"}
    
    def update_measurement_data(self, source_file: str) -> bool:
        """Update the main Measurement Data.csv file with the latest data"""
        try:
            # Create backup of existing file
            if os.path.exists(self.target_file):
                backup_path = f"{self.target_file}.backup.{datetime.now().strftime('%Y%m%d_%H%M%S')}"
                shutil.copy2(self.target_file, backup_path)
                print(f"💾 Created backup: {os.path.basename(backup_path)}")
            
            # Copy latest file to standard location
            shutil.copy2(source_file, self.target_file)
            print(f"📋 Updated Measurement Data.csv with latest FitIndex data")
            
            return True
            
        except Exception as e:
            print(f"❌ Error updating measurement data: {str(e)}")
            return False
    
    def update(self, auto_confirm: bool = False) -> bool:
        """Main update process"""
        print("🏃‍♂️ FitIndex Data Update Tool")
        print("=" * 40)
        
        # Find latest file
        latest_file = self.find_latest_fitindex_file()
        if not latest_file:
            return False
            
        latest_filename = os.path.basename(latest_file)
        
        # Skip if it's already the target file
        if latest_filename == "Measurement Data.csv":
            print("✅ Measurement Data.csv is already the latest file")
            
            # Show file stats
            stats = self.get_file_stats(latest_file)
            if "error" not in stats:
                print(f"\n📊 Current Data Summary:")
                print(f"   Records: {stats['valid_records']} valid measurements")
                print(f"   Date range: {stats['date_range']['earliest']} to {stats['date_range']['latest']}")
                print(f"   Weight range: {stats['weight_range']['min']} - {stats['weight_range']['max']} kg")
                print(f"   Current weight: {stats['weight_range']['current']} kg")
            
            return True
        
        # Validate the file
        print(f"\n🔍 Validating latest file: {latest_filename}")
        if not self.validate_fitindex_file(latest_file):
            return False
        
        # Show file statistics
        stats = self.get_file_stats(latest_file)
        if "error" in stats:
            print(f"❌ {stats['error']}")
            return False
            
        print(f"\n📊 Latest File Summary:")
        print(f"   Records: {stats['valid_records']} valid measurements")
        print(f"   Date range: {stats['date_range']['earliest']} to {stats['date_range']['latest']}")
        print(f"   Weight range: {stats['weight_range']['min']} - {stats['weight_range']['max']} kg")
        print(f"   Current weight: {stats['weight_range']['current']} kg")
        
        # Confirm update
        if not auto_confirm:
            response = input(f"\n❓ Update Measurement Data.csv with {latest_filename}? (y/N): ")
            if response.lower() != 'y':
                print("❌ Update cancelled")
                return False
        
        # Perform update
        print(f"\n🔄 Updating measurement data...")
        success = self.update_measurement_data(latest_file)
        
        if success:
            print("✅ FitIndex data update completed successfully!")
            print("💡 Run your fitness analysis to see the updated data")
            return True
        else:
            return False


def main():
    """Main entry point"""
    import argparse
    
    parser = argparse.ArgumentParser(description="Update FitIndex measurement data")
    parser.add_argument("--auto", action="store_true", help="Auto-confirm updates without prompting")
    parser.add_argument("--info", action="store_true", help="Show information about current data only")
    
    args = parser.parse_args()
    
    updater = FitIndexUpdater()
    
    if args.info:
        # Just show info about current data
        latest_file = updater.find_latest_fitindex_file()
        if latest_file:
            stats = updater.get_file_stats(latest_file)
            if "error" not in stats:
                print("📊 FitIndex Data Status:")
                print(f"   Latest file: {os.path.basename(latest_file)}")
                print(f"   Records: {stats['valid_records']} valid measurements")
                print(f"   Date range: {stats['date_range']['earliest']} to {stats['date_range']['latest']}")
                print(f"   Current weight: {stats['weight_range']['current']} kg")
    else:
        success = updater.update(auto_confirm=args.auto)
        exit(0 if success else 1)


if __name__ == "__main__":
    main()