import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import glob
import os
from typing import Dict, List, Optional, Tuple
import warnings
warnings.filterwarnings('ignore')

try:
    from garminconnect import Garmin
    GARMIN_AVAILABLE = True
except ImportError:
    GARMIN_AVAILABLE = False


class PrivacyProtectedProcessor:
    """Handles fitness data with built-in privacy protection"""
    
    def __init__(self, data_dir: str = "data", garmin_credentials: Optional[Dict[str, str]] = None):
        self.data_dir = data_dir
        self.anonymized_data = {}
        self.garmin_credentials = garmin_credentials
        self.garmin_api = None
        
    def _anonymize_location_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """Remove precise GPS coordinates, keep general activity patterns"""
        location_cols = ['Low latitude (deg)', 'Low longitude (deg)', 
                        'High latitude (deg)', 'High longitude (deg)']
        
        # Remove location data entirely for privacy
        for col in location_cols:
            if col in df.columns:
                df = df.drop(columns=[col])
                
        return df
    
    def _process_weight_data(self) -> pd.DataFrame:
        """Process FitIndex weight measurements"""
        weight_file = f"{self.data_dir}/FitIndex/Measurement Data.csv"
        
        if not os.path.exists(weight_file):
            return pd.DataFrame()
            
        df = pd.read_csv(weight_file, encoding='utf-8-sig')
        
        # Clean and parse dates
        df['Date'] = pd.to_datetime(df['Time of Measurement'], format='mixed')
        
        # Keep only essential health metrics, remove detailed body composition for privacy
        essential_cols = ['Date', 'Weight(kg)', 'BMI']
        df = df[essential_cols].copy()
        
        # Remove rows with missing weight data
        df = df.dropna(subset=['Weight(kg)'])
        df = df.sort_values('Date')
        
        return df
    
    def _process_workout_data(self) -> pd.DataFrame:
        """Process FitNotes workout history"""
        fitnotes_dir = f"{self.data_dir}/FitNotes"
        
        if not os.path.exists(fitnotes_dir):
            return pd.DataFrame()
        
        # Find the latest FitNotes export file
        fitnotes_files = [f for f in os.listdir(fitnotes_dir) if f.startswith('FitNotes_Export_') and f.endswith('.csv')]
        
        if not fitnotes_files:
            return pd.DataFrame()
        
        # Sort by filename to get the latest export (they contain timestamps)
        latest_file = sorted(fitnotes_files)[-1]
        workout_file = f"{fitnotes_dir}/{latest_file}"
            
        df = pd.read_csv(workout_file, on_bad_lines='skip', engine='python')
        df['Date'] = pd.to_datetime(df['Date'])
        
        # FitNotes structure: Each row is one SET
        # - Reps column = reps for that set
        # - Weight 0.0 = bodyweight exercise
        # - Each exercise may have multiple sets (multiple rows with same exercise name)
        
        # Count sets per exercise (each row is a set)
        sets_per_exercise = df.groupby(['Date', 'Exercise', 'Category']).size().reset_index(name='SetCount')
        
        # Sum reps per exercise (total reps across all sets)
        reps_per_exercise = df.groupby(['Date', 'Exercise', 'Category'])['Reps'].sum().reset_index(name='TotalReps')
        
        # Get max weight per exercise (for bodyweight exercises, this will be 0.0)
        weight_per_exercise = df.groupby(['Date', 'Exercise', 'Category'])['Weight'].max().reset_index(name='MaxWeight')
        
        # Merge exercise-level data
        exercise_summary = sets_per_exercise.merge(reps_per_exercise, on=['Date', 'Exercise', 'Category'])
        exercise_summary = exercise_summary.merge(weight_per_exercise, on=['Date', 'Exercise', 'Category'])
        
        # Aggregate by date and category for daily summary
        daily_workouts = exercise_summary.groupby(['Date', 'Category']).agg({
            'Exercise': 'nunique',  # Count unique exercises per category
            'SetCount': 'sum',      # Total sets per category  
            'TotalReps': 'sum',     # Total reps per category
            'MaxWeight': 'mean'     # Average max weight per category
        }).reset_index()
        
        daily_workouts.columns = ['Date', 'Category', 'ExerciseCount', 'TotalSets', 'TotalReps', 'AvgWeight']
        
        return daily_workouts
    
    def _process_google_fit_data(self) -> pd.DataFrame:
        """Process Google Fit daily activity metrics with privacy protection"""
        fit_dir = f"{self.data_dir}/Takeout/Fit/Daily activity metrics"
        
        if not os.path.exists(fit_dir):
            return pd.DataFrame()
        
        all_files = glob.glob(f"{fit_dir}/*.csv")
        daily_data = []
        
        for file in all_files:
            try:
                date_str = os.path.basename(file).replace('.csv', '')
                date = pd.to_datetime(date_str)
                
                df = pd.read_csv(file)
                df = self._anonymize_location_data(df)
                
                # Aggregate to daily level for privacy
                daily_summary = {
                    'Date': date,
                    'TotalCalories': df['Calories (kcal)'].sum() if 'Calories (kcal)' in df.columns else 0,
                    'TotalSteps': df['Step count'].sum() if 'Step count' in df.columns else 0,
                    'TotalDistance': df['Distance (m)'].sum() if 'Distance (m)' in df.columns else 0,
                    'ActiveMinutes': df['Move Minutes count'].sum() if 'Move Minutes count' in df.columns else 0,
                    'HeartPoints': df['Heart Points'].sum() if 'Heart Points' in df.columns else 0,
                    'AvgHeartRate': df['Average heart rate (bpm)'].mean() if 'Average heart rate (bpm)' in df.columns else None
                }
                
                daily_data.append(daily_summary)
                
            except Exception as e:
                # Skip problematic files silently
                continue
        
        return pd.DataFrame(daily_data)
    
    def _process_garmin_data(self, days_back: int = 30) -> pd.DataFrame:
        """Process Garmin data from cache (use update_data.py to refresh)"""
        garmin_cache_file = f"{self.data_dir}/garmin/garmin_data.csv"
        
        # Try to load cached data first
        if os.path.exists(garmin_cache_file):
            try:
                cached_df = pd.read_csv(garmin_cache_file)
                cached_df['Date'] = pd.to_datetime(cached_df['Date']).dt.date
                
                # Filter to requested date range
                end_date = datetime.now().date()
                start_date = end_date - timedelta(days=days_back)
                
                filtered_df = cached_df[
                    (cached_df['Date'] >= start_date) & 
                    (cached_df['Date'] <= end_date)
                ].copy()
                
                if not filtered_df.empty:
                    # Convert cached format to expected format, including workout data
                    processed_df = pd.DataFrame({
                        'Date': filtered_df['Date'],
                        'TotalSteps': filtered_df['TotalSteps'].fillna(0),
                        'StepsGoal': filtered_df['StepsGoal'].fillna(0),
                        'TotalCalories': filtered_df['TotalCalories'].fillna(0),
                        'ActiveCalories': filtered_df['ActiveCalories'].fillna(0),
                        'TotalDistance': filtered_df['TotalDistance'].fillna(0),
                        'ActiveMinutes': (filtered_df['ModerateMinutes'].fillna(0) + 
                                        filtered_df['VigorousMinutes'].fillna(0)),
                        'WorkoutsData': filtered_df['WorkoutsData'].fillna('[]') if 'WorkoutsData' in filtered_df.columns else '[]'  # Include workout details
                    })
                    
                    print(f"     📁 Loaded {len(processed_df)} records from cache")
                    print(f"     💡 To update Garmin data, run: python update_data.py --source garmin")
                    return processed_df
                else:
                    print(f"     ⚠️  No cached data for requested date range ({start_date} to {end_date})")
                    
            except Exception as e:
                print(f"     ❌ Error reading cached Garmin data: {str(e)}")
                
        else:
            print("     ⚠️  No Garmin cache found.")
            
        print("     💡 Run 'python update_data.py --source garmin' to fetch Garmin data")
        return pd.DataFrame()
    
    def _process_myfitnesspal_data(self, days_back: int = 30) -> pd.DataFrame:
        """Process MyFitnessPal nutrition data from cache"""
        nutrition_cache_file = f"{self.data_dir}/myfitnesspal/nutrition_data.csv"
        
        # Try to load cached data
        if os.path.exists(nutrition_cache_file):
            try:
                cached_df = pd.read_csv(nutrition_cache_file)
                cached_df['Date'] = pd.to_datetime(cached_df['Date']).dt.date
                
                # Filter to requested date range
                end_date = datetime.now().date()
                start_date = end_date - timedelta(days=days_back)
                
                filtered_df = cached_df[
                    (cached_df['Date'] >= start_date) & 
                    (cached_df['Date'] <= end_date)
                ].copy()
                
                if not filtered_df.empty:
                    # Convert cached format to expected format, including meal details
                    processed_df = pd.DataFrame({
                        'Date': filtered_df['Date'],
                        'Calories': filtered_df['Calories'].fillna(0),
                        'Protein': filtered_df['Protein'].fillna(0),
                        'Carbohydrates': filtered_df['Carbohydrates'].fillna(0),
                        'Fat': filtered_df['Fat'].fillna(0),
                        'Fiber': filtered_df['Fiber'].fillna(0),
                        'Sugar': filtered_df['Sugar'].fillna(0),
                        'Sodium': filtered_df['Sodium'].fillna(0),
                        'MealsData': filtered_df['MealsData'].fillna('{}')  # Include meal details
                    })
                    
                    print(f"     📁 Loaded {len(processed_df)} records from cache")
                    print(f"     💡 To update nutrition data, run: python update_data.py --source myfitnesspal")
                    return processed_df
                else:
                    print(f"     ⚠️  No cached nutrition data for requested date range ({start_date} to {end_date})")
                    
            except Exception as e:
                print(f"     ❌ Error reading cached nutrition data: {str(e)}")
                
        else:
            print("     ⚠️  No MyFitnessPal cache found.")
            
        print("     💡 Run 'python update_data.py --source myfitnesspal' to fetch nutrition data")
        return pd.DataFrame()


class FitnessAnalyzer:
    """Analyzes fitness data aligned with health and attractiveness goals"""
    
    def __init__(self, processor: PrivacyProtectedProcessor):
        self.processor = processor
        self.weight_data = None
        self.workout_data = None
        self.activity_data = None
        self.garmin_data = None
        self.nutrition_data = None
        
    def load_data(self):
        """Load all processed data"""
        print("  🔍 Loading weight data...")
        self.weight_data = self.processor._process_weight_data()
        print(f"     Found {len(self.weight_data)} weight records")
        
        print("  🏋️  Loading workout data...")
        self.workout_data = self.processor._process_workout_data()
        print(f"     Found {len(self.workout_data)} workout records")
        
        print("  📱 Loading Google Fit data...")
        google_fit_data = self.processor._process_google_fit_data()
        print(f"     Found {len(google_fit_data)} Google Fit records")
        
        print("  ⌚ Loading Garmin data...")
        self.garmin_data = self.processor._process_garmin_data()
        print(f"     Found {len(self.garmin_data)} Garmin records")
        
        # Merge Garmin and Google Fit data intelligently
        self.activity_data = self._merge_activity_data(self.garmin_data, google_fit_data)
        
        print("  🥗 Loading MyFitnessPal data...")
        self.nutrition_data = self.processor._process_myfitnesspal_data()
        print(f"     Found {len(self.nutrition_data)} nutrition records")
    
    def _merge_activity_data(self, garmin_data: pd.DataFrame, google_fit_data: pd.DataFrame) -> pd.DataFrame:
        """Intelligently merge Garmin and Google Fit data, prioritizing Garmin but filling gaps with Google Fit"""
        
        if garmin_data.empty and google_fit_data.empty:
            print("     ⚠️  No activity data from either source")
            return pd.DataFrame()
        
        if garmin_data.empty:
            print("     💡 Using Google Fit data as primary activity source")
            return google_fit_data
        
        if google_fit_data.empty:
            print("     💡 Using Garmin data as primary activity source")
            return garmin_data
        
        # Both data sources available - merge intelligently
        print("     🔄 Merging Garmin and Google Fit data...")
        
        # Ensure both have Date columns as datetime for merging
        garmin_dates = pd.to_datetime(garmin_data['Date']).dt.date
        google_fit_dates = pd.to_datetime(google_fit_data['Date']).dt.date
        
        # Start with Garmin data as base (higher priority)
        merged_data = garmin_data.copy()
        merged_data['Date'] = garmin_dates
        merged_data['DataSource'] = 'Garmin'
        
        # Find dates missing in Garmin but available in Google Fit
        garmin_date_set = set(garmin_dates)
        google_fit_missing = google_fit_data[~google_fit_dates.isin(garmin_date_set)].copy()
        
        if not google_fit_missing.empty:
            # Prepare Google Fit data to match Garmin format
            google_fit_missing = google_fit_missing.copy()
            google_fit_missing['Date'] = pd.to_datetime(google_fit_missing['Date']).dt.date
            google_fit_missing['DataSource'] = 'Google Fit'
            
            # Map Google Fit columns to Garmin format
            google_fit_mapped = pd.DataFrame({
                'Date': google_fit_missing['Date'],
                'TotalSteps': google_fit_missing['TotalSteps'],
                'StepsGoal': 0,  # Google Fit doesn't have goals in our current format
                'TotalCalories': google_fit_missing['TotalCalories'],
                'ActiveCalories': 0,  # Not available from Google Fit
                'TotalDistance': google_fit_missing['TotalDistance'] / 1000,  # Convert m to km
                'ActiveMinutes': google_fit_missing['ActiveMinutes'],
                'DataSource': 'Google Fit'
            })
            
            # Append missing dates from Google Fit
            merged_data = pd.concat([merged_data, google_fit_mapped], ignore_index=True)
            
            gap_days = len(google_fit_missing)
            print(f"     📈 Filled {gap_days} missing days with Google Fit data")
        
        # Sort by date and return
        merged_data = merged_data.sort_values('Date').reset_index(drop=True)
        
        garmin_days = len(merged_data[merged_data['DataSource'] == 'Garmin'])
        google_fit_days = len(merged_data[merged_data['DataSource'] == 'Google Fit'])
        
        print(f"     💡 Final activity data: {garmin_days} Garmin days + {google_fit_days} Google Fit days = {len(merged_data)} total")
        
        return merged_data
        
    def get_current_status(self) -> Dict:
        """Assess current fitness status for 43-year-old health goals"""
        if self.weight_data.empty:
            return {"error": "No weight data available"}
            
        current_weight = self.weight_data.iloc[-1]['Weight(kg)']
        current_bmi = self.weight_data.iloc[-1]['BMI']
        
        # Health benchmarks for 43-year-old male
        healthy_bmi_range = (18.5, 24.9)
        target_weight_for_attractiveness = 80  # Based on height ~175cm assumption
        
        recent_activity = self._get_recent_activity_summary(30)  # Last 30 days
        
        status = {
            'current_weight_kg': current_weight,
            'current_bmi': current_bmi,
            'health_category': self._categorize_health_status(current_bmi),
            'weight_to_lose_for_health': max(0, current_weight - (24.9 * (current_weight/current_bmi))),
            'weight_to_lose_for_attractiveness': max(0, current_weight - target_weight_for_attractiveness),
            'recent_activity_level': recent_activity
        }
        
        return status
    
    def _categorize_health_status(self, bmi: float) -> str:
        """Categorize health status based on BMI"""
        if bmi < 18.5:
            return "Underweight"
        elif bmi < 25:
            return "Normal weight"
        elif bmi < 30:
            return "Overweight"
        else:
            return "Obese"
    
    def _get_recent_activity_summary(self, days: int) -> Dict:
        """Get activity summary for recent period, prioritizing Garmin data"""
        cutoff_date = datetime.now() - timedelta(days=days)
        
        # Prioritize Garmin data if available
        activity_source = None
        if not self.garmin_data.empty:
            recent = self.garmin_data[pd.to_datetime(self.garmin_data['Date']) >= cutoff_date]
            activity_source = "Garmin"
        elif not self.activity_data.empty:
            recent = self.activity_data[self.activity_data['Date'] >= cutoff_date]
            activity_source = "Google Fit"
        else:
            return {"error": "No activity data"}
        
        if recent.empty:
            return {"status": "No recent activity data"}
            
        result = {
            'avg_daily_steps': recent['TotalSteps'].mean(),
            'avg_daily_calories': recent['TotalCalories'].mean(),
            'avg_active_minutes': recent['ActiveMinutes'].mean(),
            'total_days_with_data': len(recent),
            'data_source': activity_source
        }
        
        # Add Garmin-specific metrics if available
        if activity_source == "Garmin" and 'StepsGoal' in recent.columns:
            result['avg_steps_goal'] = recent['StepsGoal'].mean()
            result['steps_goal_achievement'] = (recent['TotalSteps'].mean() / recent['StepsGoal'].mean() * 100) if recent['StepsGoal'].mean() > 0 else 0
            
        return result
    
    def get_fitness_recommendations(self) -> Dict:
        """Provide actionable fitness recommendations"""
        status = self.get_current_status()
        
        if "error" in status:
            return status
            
        recommendations = {
            'priority_goals': [],
            'weekly_targets': {},
            'specific_actions': []
        }
        
        # Weight management recommendations
        if status['current_bmi'] >= 25:
            recommendations['priority_goals'].append('Weight loss for health')
            recommendations['weekly_targets']['calorie_deficit'] = 3500  # ~0.5kg/week loss
            
        if status['weight_to_lose_for_attractiveness'] > 0:
            recommendations['priority_goals'].append('Body composition improvement')
            
        # Activity recommendations for sedentary 43-year-old
        recent_activity = status.get('recent_activity_level', {})
        avg_steps = recent_activity.get('avg_daily_steps', 0)
        
        if avg_steps < 6000:
            recommendations['specific_actions'].extend([
                'Increase daily steps to 8,000+ (currently low activity)',
                'Start with 20-minute daily walks',
                'Take stairs instead of elevators'
            ])
            recommendations['weekly_targets']['min_daily_steps'] = 8000
            
        # Strength training for attractiveness (important in gay community)
        workout_frequency = self._assess_workout_frequency()
        if workout_frequency < 3:
            recommendations['specific_actions'].extend([
                'Add 3x/week strength training focusing on upper body',
                'Prioritize compound movements: push-ups, pull-ups, dips',
                'Progressive overload for muscle definition'
            ])
            recommendations['weekly_targets']['strength_sessions'] = 3
            
        return recommendations
    
    def _assess_workout_frequency(self) -> int:
        """Assess recent workout frequency per week"""
        if self.workout_data.empty:
            return 0
            
        recent_30_days = datetime.now() - timedelta(days=30)
        recent_workouts = self.workout_data[self.workout_data['Date'] >= recent_30_days]
        
        if recent_workouts.empty:
            return 0
            
        unique_workout_days = recent_workouts['Date'].dt.date.nunique()
        weeks_in_period = min(30, (datetime.now().date() - recent_workouts['Date'].min().date()).days) / 7
        
        return int(unique_workout_days / max(weeks_in_period, 1))