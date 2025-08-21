#!/usr/bin/env python3
"""
Export fitness data in compressed CSV format for LLM analysis
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from src.data_processor import PrivacyProtectedProcessor, FitnessAnalyzer
import argparse
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

def create_unified_daily_summary(analyzer: FitnessAnalyzer, days_back: int = 90) -> pd.DataFrame:
    """Create a unified daily summary combining all data sources"""
    
    end_date = datetime.now().date()
    start_date = end_date - timedelta(days=days_back)
    
    # Generate date range
    date_range = pd.date_range(start=start_date, end=end_date, freq='D')
    summary_df = pd.DataFrame({'Date': date_range})
    
    # Weight data (daily average if multiple readings)
    if not analyzer.weight_data.empty:
        # Convert datetime to date for proper grouping
        weight_data_copy = analyzer.weight_data.copy()
        weight_data_copy['DateOnly'] = weight_data_copy['Date'].dt.date
        weight_daily = weight_data_copy.groupby('DateOnly').agg({
            'Weight(kg)': 'mean',
            'BMI': 'mean'
        }).round(1)
        # Convert Date column in summary_df to date for matching
        summary_df['DateOnly'] = pd.to_datetime(summary_df['Date']).dt.date
        summary_df = summary_df.merge(weight_daily, left_on='DateOnly', right_index=True, how='left')
        summary_df.drop('DateOnly', axis=1, inplace=True)
    
    # Workout data (daily aggregation)
    if not analyzer.workout_data.empty:
        # Convert datetime to date for proper grouping
        workout_data_copy = analyzer.workout_data.copy()
        workout_data_copy['DateOnly'] = pd.to_datetime(workout_data_copy['Date']).dt.date
        workout_daily = workout_data_copy.groupby('DateOnly').agg({
            'ExerciseCount': 'sum',
            'TotalReps': 'sum',
            'AvgWeight': 'mean'
        }).round(1)
        workout_daily['WorkoutDuration'] = workout_daily['ExerciseCount'] * 2  # Estimate 2min per exercise
        # Use same date format for matching
        summary_df['DateOnly'] = pd.to_datetime(summary_df['Date']).dt.date
        summary_df = summary_df.merge(workout_daily, left_on='DateOnly', right_index=True, how='left')
        summary_df.drop('DateOnly', axis=1, inplace=True)
    
    # Activity data (Garmin priority, Google Fit fallback)
    activity_data = analyzer.garmin_data if not analyzer.garmin_data.empty else analyzer.activity_data
    if not activity_data.empty:
        # Convert datetime to date for proper grouping
        activity_data_copy = activity_data.copy()
        activity_data_copy['DateOnly'] = pd.to_datetime(activity_data_copy['Date']).dt.date
        activity_daily = activity_data_copy.groupby('DateOnly').agg({
            'TotalSteps': 'sum',
            'TotalCalories': 'mean',
            'TotalDistance': 'sum',
            'ActiveMinutes': 'sum'
        }).round(0).astype('Int64')
        # Use same date format for matching
        summary_df['DateOnly'] = pd.to_datetime(summary_df['Date']).dt.date
        summary_df = summary_df.merge(activity_daily, left_on='DateOnly', right_index=True, how='left')
        summary_df.drop('DateOnly', axis=1, inplace=True)
    
    # Nutrition data (MyFitnessPal)
    if not analyzer.nutrition_data.empty:
        # Convert datetime to date for proper grouping
        nutrition_data_copy = analyzer.nutrition_data.copy()
        nutrition_data_copy['DateOnly'] = pd.to_datetime(nutrition_data_copy['Date']).dt.date
        nutrition_daily = nutrition_data_copy.groupby('DateOnly').agg({
            'Calories': 'sum',
            'Protein': 'sum',
            'Carbohydrates': 'sum',
            'Fat': 'sum',
            'Fiber': 'sum',
            'Sugar': 'sum',
            'Sodium': 'sum'
        }).round(1)
        # Use same date format for matching
        summary_df['DateOnly'] = pd.to_datetime(summary_df['Date']).dt.date
        summary_df = summary_df.merge(nutrition_daily, left_on='DateOnly', right_index=True, how='left')
        summary_df.drop('DateOnly', axis=1, inplace=True)
    
    # Add derived metrics
    summary_df['WeightChange_7d'] = summary_df['Weight(kg)'].diff(7).round(2)
    summary_df['StepsGoalAchieved'] = (summary_df['TotalSteps'] / 6200 * 100).round(1)  # Using 6200 as default goal
    
    # Nutrition-based calculations (use nutrition calories if available, otherwise activity calories)
    if 'Calories' in summary_df.columns:
        # Use nutrition data for calorie deficit calculation
        summary_df['CalorieDeficit'] = (2200 - summary_df['Calories']).fillna(0).round(0)
        
        # Add macro ratios
        summary_df['ProteinPercent'] = ((summary_df['Protein'] * 4) / summary_df['Calories'] * 100).round(1)
        summary_df['CarbPercent'] = ((summary_df['Carbohydrates'] * 4) / summary_df['Calories'] * 100).round(1)
        summary_df['FatPercent'] = ((summary_df['Fat'] * 9) / summary_df['Calories'] * 100).round(1)
    else:
        # Fallback to activity-based calorie deficit
        summary_df['CalorieDeficit'] = (2200 - summary_df['TotalCalories']).fillna(0).round(0)
    
    # Fill missing values with 0 for numeric columns, keep NaN for weight/BMI
    numeric_cols = ['ExerciseCount', 'TotalReps', 'AvgWeight', 'WorkoutDuration', 
                   'TotalSteps', 'TotalCalories', 'TotalDistance', 'ActiveMinutes',
                   'Calories', 'Protein', 'Carbohydrates', 'Fat', 'Fiber', 'Sugar', 'Sodium']
    for col in numeric_cols:
        if col in summary_df.columns:
            summary_df[col] = summary_df[col].fillna(0)
    
    return summary_df

def export_for_llm_analysis(output_file: str = "out/fitness_data_for_llm.csv", days_back: int = 90):
    """Export fitness data in LLM-friendly format"""
    
    print(f"📊 Exporting last {days_back} days of fitness data for LLM analysis...")
    
    # Check for Garmin credentials
    garmin_credentials = None
    garmin_username = os.getenv('GARMIN_USERNAME')
    garmin_password = os.getenv('GARMIN_PASSWORD')
    
    if garmin_username and garmin_password:
        garmin_credentials = {
            'username': garmin_username,
            'password': garmin_password
        }
        print("📱 Garmin Connect integration enabled")
    else:
        print("⚠️  No Garmin credentials found in .env file")
    
    # Load data
    processor = PrivacyProtectedProcessor("data", garmin_credentials)
    analyzer = FitnessAnalyzer(processor)
    analyzer.load_data()
    
    # Create unified summary
    summary_df = create_unified_daily_summary(analyzer, days_back)
    
    # Add metadata columns for context
    summary_df['DayOfWeek'] = pd.to_datetime(summary_df['Date']).dt.day_name()
    summary_df['WeekNumber'] = pd.to_datetime(summary_df['Date']).dt.isocalendar().week
    summary_df['IsWeekend'] = pd.to_datetime(summary_df['Date']).dt.weekday >= 5
    
    # Reorder columns for better readability
    column_order = [
        'Date', 'DayOfWeek', 'IsWeekend',
        'Weight(kg)', 'BMI', 'WeightChange_7d',
        'TotalSteps', 'StepsGoalAchieved', 'TotalDistance', 'ActiveMinutes',
        'TotalCalories', 'Calories', 'CalorieDeficit',
        'Protein', 'ProteinPercent', 'Carbohydrates', 'CarbPercent', 'Fat', 'FatPercent',
        'Fiber', 'Sugar', 'Sodium',
        'ExerciseCount', 'TotalReps', 'AvgWeight', 'WorkoutDuration'
    ]
    
    summary_df = summary_df[[col for col in column_order if col in summary_df.columns]]
    
    # Ensure output directory exists
    os.makedirs(os.path.dirname(output_file), exist_ok=True)
    
    # Export to CSV
    summary_df.to_csv(output_file, index=False)
    
    # Print summary stats
    print(f"✅ Exported {len(summary_df)} days to {output_file}")
    print(f"📈 Data completeness:")
    print(f"   Weight measurements: {summary_df['Weight(kg)'].notna().sum()}/{len(summary_df)} days")
    print(f"   Activity data: {summary_df['TotalSteps'].gt(0).sum()}/{len(summary_df)} days")
    print(f"   Workout sessions: {summary_df['ExerciseCount'].gt(0).sum()}/{len(summary_df)} days")
    if 'Calories' in summary_df.columns:
        print(f"   Nutrition data: {summary_df['Calories'].gt(0).sum()}/{len(summary_df)} days")
    
    # Show sample data
    print(f"\n📋 Sample data (last 5 days):")
    print(summary_df.tail().to_string(index=False))
    
    return summary_df

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Export fitness data for LLM analysis")
    parser.add_argument("--output", "-o", default="out/fitness_data_for_llm.csv", help="Output CSV file")
    parser.add_argument("--days", "-d", type=int, default=90, help="Number of days to export")
    
    args = parser.parse_args()
    
    export_for_llm_analysis(args.output, args.days)