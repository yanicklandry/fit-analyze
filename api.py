#!/usr/bin/env python3
"""
FastAPI backend for fitness data visualization
Provides REST endpoints for weight, workout, activity, and nutrition data
"""

import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, Dict, Any, List
from datetime import datetime, timedelta
import pandas as pd
from dotenv import load_dotenv
import json

from data_processor import PrivacyProtectedProcessor, FitnessAnalyzer

# Load environment variables
load_dotenv()

app = FastAPI(title="Fitness Data API", version="1.0.0")

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:3001"],  # NextJS dev server (both ports)
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global processor and analyzer instances
processor = None
analyzer = None

# Goals storage file path
GOALS_FILE = "data/goals.json"

class GoalsConfig(BaseModel):
    weekly_workouts: int = 3
    daily_calories: int = 2000
    daily_protein: float = 150.0  # grams
    daily_carbs: float = 200.0    # grams
    daily_fat: float = 67.0       # grams
    height: Optional[float] = None  # cm

class FitnessDataResponse(BaseModel):
    period: str
    weight_data: List[Dict[str, Any]]
    workout_data: List[Dict[str, Any]]
    activity_data: List[Dict[str, Any]]
    nutrition_data: List[Dict[str, Any]]
    goals: GoalsConfig
    summary: Dict[str, Any]

def load_goals() -> GoalsConfig:
    """Load goals from JSON file"""
    try:
        if os.path.exists(GOALS_FILE):
            with open(GOALS_FILE, 'r') as f:
                goals_data = json.load(f)
                return GoalsConfig(**goals_data)
    except Exception as e:
        print(f"Error loading goals: {e}")
    
    # Return default goals if file doesn't exist or error occurred
    return GoalsConfig()

def save_goals(goals: GoalsConfig) -> bool:
    """Save goals to JSON file"""
    try:
        # Ensure data directory exists
        os.makedirs(os.path.dirname(GOALS_FILE), exist_ok=True)
        
        with open(GOALS_FILE, 'w') as f:
            json.dump(goals.dict(), f, indent=2)
        return True
    except Exception as e:
        print(f"Error saving goals: {e}")
        return False

def initialize_processor():
    """Initialize processor with Garmin credentials if available"""
    global processor, analyzer
    
    garmin_credentials = None
    garmin_username = os.getenv('GARMIN_USERNAME')
    garmin_password = os.getenv('GARMIN_PASSWORD')
    
    if garmin_username and garmin_password:
        garmin_credentials = {
            'username': garmin_username,
            'password': garmin_password
        }
    
    processor = PrivacyProtectedProcessor(garmin_credentials=garmin_credentials)
    analyzer = FitnessAnalyzer(processor)
    analyzer.load_data()

@app.on_event("startup")
async def startup_event():
    """Initialize data processor on startup"""
    initialize_processor()

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "timestamp": datetime.now().isoformat()}

@app.get("/data/{period}", response_model=FitnessDataResponse)
async def get_fitness_data(
    period: str,
    start_date: Optional[str] = Query(None, description="Start date in YYYY-MM-DD format for custom range"),
    end_date: Optional[str] = Query(None, description="End date in YYYY-MM-DD format for custom range"),
    goals: Optional[GoalsConfig] = None
):
    """
    Get fitness data for specified period
    Periods: day, week, month, year, all
    """
    if not analyzer:
        raise HTTPException(status_code=500, detail="Data processor not initialized")
    
    # Load goals from file if none provided
    if goals is None:
        goals = load_goals()
    
    # Calculate date range based on period or custom dates
    if period == "custom" and start_date and end_date:
        try:
            start_date_obj = datetime.strptime(start_date, "%Y-%m-%d").date()
            end_date_obj = datetime.strptime(end_date, "%Y-%m-%d").date()
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid date format. Use YYYY-MM-DD")
    else:
        end_date_obj = datetime.now().date()
        if period == "day":
            start_date_obj = end_date_obj
        elif period == "week":
            start_date_obj = end_date_obj - timedelta(days=7)
        elif period == "month":
            start_date_obj = end_date_obj - timedelta(days=30)
        elif period == "year":
            start_date_obj = end_date_obj - timedelta(days=365)
        elif period == "all":
            start_date_obj = None  # No filter
        elif period == "custom":
            raise HTTPException(status_code=400, detail="Custom period requires start_date and end_date parameters")
        else:
            raise HTTPException(status_code=400, detail="Invalid period. Use: day, week, month, year, all, custom")
    
    try:
        # Filter data by date range
        def filter_by_date(df, date_col='Date'):
            if df.empty or start_date_obj is None:
                return df
            df_copy = df.copy()
            df_copy[date_col] = pd.to_datetime(df_copy[date_col]).dt.date
            filtered_df = df_copy[df_copy[date_col] >= start_date_obj]
            if period == "custom":
                filtered_df = filtered_df[filtered_df[date_col] <= end_date_obj]
            return filtered_df
        
        # Get filtered data
        weight_df = filter_by_date(analyzer.weight_data)
        workout_df = filter_by_date(analyzer.workout_data)
        activity_df = filter_by_date(analyzer.activity_data)
        nutrition_df = filter_by_date(analyzer.nutrition_data)
        
        # Convert to lists of dictionaries
        weight_data = weight_df.to_dict('records') if not weight_df.empty else []
        workout_data = workout_df.to_dict('records') if not workout_df.empty else []
        activity_data = activity_df.to_dict('records') if not activity_df.empty else []
        nutrition_data = nutrition_df.to_dict('records') if not nutrition_df.empty else []
        
        # Calculate summary statistics
        summary = calculate_summary(weight_df, workout_df, activity_df, nutrition_df, goals, period)
        
        return FitnessDataResponse(
            period=period,
            weight_data=weight_data,
            workout_data=workout_data,
            activity_data=activity_data,
            nutrition_data=nutrition_data,
            goals=goals,
            summary=summary
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing data: {str(e)}")

@app.get("/goals")
async def get_current_goals():
    """Get current goals configuration"""
    return load_goals()

@app.post("/goals")
async def update_goals(goals: GoalsConfig):
    """Update goals configuration"""
    if save_goals(goals):
        return {"status": "updated", "goals": goals}
    else:
        raise HTTPException(status_code=500, detail="Failed to save goals")

@app.get("/status")
async def get_current_status():
    """Get current fitness status and recommendations"""
    if not analyzer:
        raise HTTPException(status_code=500, detail="Data processor not initialized")
    
    try:
        status = analyzer.get_current_status()
        recommendations = analyzer.get_fitness_recommendations()
        
        return {
            "status": status,
            "recommendations": recommendations
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting status: {str(e)}")

def calculate_summary(weight_df, workout_df, activity_df, nutrition_df, goals: GoalsConfig, period: str):
    """Calculate summary statistics for the given period"""
    summary = {
        "period": period,
        "data_availability": {
            "weight": len(weight_df),
            "workouts": len(workout_df),
            "activity": len(activity_df),
            "nutrition": len(nutrition_df)
        }
    }
    
    # Weight summary
    if not weight_df.empty:
        summary["weight"] = {
            "current": float(weight_df.iloc[-1]['Weight(kg)']) if 'Weight(kg)' in weight_df.columns else None,
            "change": float(weight_df.iloc[-1]['Weight(kg)'] - weight_df.iloc[0]['Weight(kg)']) if len(weight_df) > 1 and 'Weight(kg)' in weight_df.columns else 0,
            "trend": "decreasing" if len(weight_df) > 1 and weight_df.iloc[-1]['Weight(kg)'] < weight_df.iloc[0]['Weight(kg)'] else "increasing"
        }
    
    # Workout summary
    if not workout_df.empty:
        if period == "week":
            total_workout_days = len(workout_df['Date'].unique()) if 'Date' in workout_df.columns else 0
            workout_goal_achievement = (total_workout_days / goals.weekly_workouts) * 100
        else:
            # For other periods, calculate weekly average
            days_in_period = len(workout_df['Date'].unique()) if 'Date' in workout_df.columns else 1
            weeks_in_period = max(1, days_in_period / 7)
            total_workout_days = len(workout_df['Date'].unique()) if 'Date' in workout_df.columns else 0
            weekly_average = total_workout_days / weeks_in_period
            workout_goal_achievement = (weekly_average / goals.weekly_workouts) * 100
        
        summary["workouts"] = {
            "total_days": len(workout_df['Date'].unique()) if 'Date' in workout_df.columns else 0,
            "goal_achievement": workout_goal_achievement,
            "categories": list(workout_df['Category'].unique()) if 'Category' in workout_df.columns else []
        }
    
    # Activity summary
    if not activity_df.empty:
        summary["activity"] = {
            "avg_steps": int(activity_df['Steps'].mean()) if 'Steps' in activity_df.columns else 0,
            "avg_calories": int(activity_df['Calories'].mean()) if 'Calories' in activity_df.columns else 0,
            "total_distance": float(activity_df['Distance_km'].sum()) if 'Distance_km' in activity_df.columns else 0
        }
    
    # Nutrition summary
    if not nutrition_df.empty:
        avg_calories = nutrition_df['Calories'].mean() if 'Calories' in nutrition_df.columns else 0
        avg_protein = nutrition_df['Protein'].mean() if 'Protein' in nutrition_df.columns else 0
        avg_carbs = nutrition_df['Carbohydrates'].mean() if 'Carbohydrates' in nutrition_df.columns else 0
        avg_fat = nutrition_df['Fat'].mean() if 'Fat' in nutrition_df.columns else 0
        
        summary["nutrition"] = {
            "avg_calories": float(avg_calories),
            "avg_protein": float(avg_protein),
            "avg_carbs": float(avg_carbs),
            "avg_fat": float(avg_fat),
            "calorie_goal_achievement": (avg_calories / goals.daily_calories) * 100,
            "protein_goal_achievement": (avg_protein / goals.daily_protein) * 100,
            "carbs_goal_achievement": (avg_carbs / goals.daily_carbs) * 100,
            "fat_goal_achievement": (avg_fat / goals.daily_fat) * 100
        }
    
    return summary

@app.get("/detailed-workouts/{date}")
async def get_detailed_workouts(date: str):
    """Get detailed workout information for a specific date"""
    global processor
    if processor is None:
        processor = PrivacyProtectedProcessor()
    
    try:
        # Parse the date
        target_date = datetime.strptime(date, '%Y-%m-%d').date()
        
        workout_details = []
        
        # First, try to get Garmin workout data
        garmin_data = processor._process_garmin_data()
        if not garmin_data.empty and 'WorkoutsData' in garmin_data.columns:
            garmin_data['Date'] = pd.to_datetime(garmin_data['Date']).dt.date
            day_garmin = garmin_data[garmin_data['Date'] == target_date]
            
            if not day_garmin.empty:
                workouts_json = day_garmin.iloc[0]['WorkoutsData']
                try:
                    garmin_workouts = json.loads(workouts_json) if workouts_json else []
                    
                    for workout in garmin_workouts:
                        # Convert Garmin workout to FitNotes-like format
                        garmin_workout = {
                            "exercise": workout.get('name', 'Unknown Exercise'),
                            "category": workout.get('category', 'strength').title(),
                            "sets": [{
                                "weight": 0,  # Garmin doesn't track weights for most activities
                                "reps": 1,    # Treat as one "set" of the activity
                                "distance": workout.get('distance', 0),
                                "time": f"{int(workout.get('duration_minutes', 0))} min"
                            }],
                            "total_sets": 1,
                            "total_reps": 1,
                            "max_weight": 0,
                            "duration_minutes": workout.get('duration_minutes', 0),
                            "calories": workout.get('calories', 0),
                            "source": "Garmin"
                        }
                        workout_details.append(garmin_workout)
                except:
                    pass  # If JSON parsing fails, continue to FitNotes
        
        # Then, add FitNotes workout data
        fitnotes_dir = f"{processor.data_dir}/FitNotes"
        if os.path.exists(fitnotes_dir):
            workout_files = [f for f in os.listdir(fitnotes_dir) if f.startswith('FitNotes_Export_') and f.endswith('.csv')]
            
            if workout_files:
                # Get the latest FitNotes file (sorted by timestamp in filename)
                latest_file = sorted(workout_files)[-1]
                workout_file = f"{fitnotes_dir}/{latest_file}"
                
                if os.path.exists(workout_file):
                    df = pd.read_csv(workout_file)
                    df['Date'] = pd.to_datetime(df['Date']).dt.date
                    
                    # Filter for the specific date
                    day_workouts = df[df['Date'] == target_date]
                    
                    if not day_workouts.empty:
                        # Group by exercise and category for detailed view
                        for exercise, group in day_workouts.groupby(['Exercise', 'Category']):
                            exercise_name, category = exercise
                            sets = []
                            
                            for _, row in group.iterrows():
                                set_info = {
                                    "weight": float(row['Weight']) if pd.notna(row['Weight']) else 0,
                                    "reps": int(row['Reps']) if pd.notna(row['Reps']) else 0,
                                    "distance": float(row['Distance']) if pd.notna(row['Distance']) else None,
                                    "time": row['Time'] if pd.notna(row['Time']) else None
                                }
                                sets.append(set_info)
                            
                            fitnotes_workout = {
                                "exercise": exercise_name,
                                "category": category,
                                "sets": sets,
                                "total_sets": len(sets),
                                "total_reps": sum(s['reps'] for s in sets),
                                "max_weight": max(s['weight'] for s in sets) if sets else 0,
                                "source": "FitNotes"
                            }
                            workout_details.append(fitnotes_workout)
        
        return {
            "date": date,
            "workouts": workout_details,
            "total_exercises": len(workout_details),
            "total_sets": sum(w.get('total_sets', 0) for w in workout_details)
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing workout data: {str(e)}")

@app.get("/detailed-meals/{date}")
async def get_detailed_meals(date: str):
    """Get detailed meal information for a specific date"""
    global processor
    if processor is None:
        processor = PrivacyProtectedProcessor()
    
    try:
        # Get daily nutrition data
        nutrition_df = processor._process_myfitnesspal_data()
        
        if nutrition_df.empty:
            # Return empty meal structure
            return {
                "date": date,
                "meals": [
                    {"meal_name": "Breakfast", "foods": [], "totals": {"calories": 0, "protein": 0, "carbs": 0, "fat": 0}},
                    {"meal_name": "Lunch", "foods": [], "totals": {"calories": 0, "protein": 0, "carbs": 0, "fat": 0}},
                    {"meal_name": "Dinner", "foods": [], "totals": {"calories": 0, "protein": 0, "carbs": 0, "fat": 0}},
                    {"meal_name": "Snacks", "foods": [], "totals": {"calories": 0, "protein": 0, "carbs": 0, "fat": 0}}
                ],
                "daily_totals": {"calories": 0, "protein": 0, "carbs": 0, "fat": 0}
            }
        
        # Find data for the specific date
        nutrition_df['Date'] = pd.to_datetime(nutrition_df['Date']).dt.date
        target_date = datetime.strptime(date, '%Y-%m-%d').date()
        day_nutrition = nutrition_df[nutrition_df['Date'] == target_date]
        
        if day_nutrition.empty or day_nutrition.iloc[0]['Calories'] == 0:
            # No data for this date
            return {
                "date": date,
                "meals": [
                    {"meal_name": "Breakfast", "foods": [], "totals": {"calories": 0, "protein": 0, "carbs": 0, "fat": 0}},
                    {"meal_name": "Lunch", "foods": [], "totals": {"calories": 0, "protein": 0, "carbs": 0, "fat": 0}},
                    {"meal_name": "Dinner", "foods": [], "totals": {"calories": 0, "protein": 0, "carbs": 0, "fat": 0}},
                    {"meal_name": "Snacks", "foods": [], "totals": {"calories": 0, "protein": 0, "carbs": 0, "fat": 0}}
                ],
                "daily_totals": {"calories": 0, "protein": 0, "carbs": 0, "fat": 0}
            }
        
        # Get daily totals
        daily_data = day_nutrition.iloc[0]
        daily_totals = {
            "calories": float(daily_data['Calories']),
            "protein": float(daily_data['Protein']),
            "carbs": float(daily_data['Carbohydrates']),
            "fat": float(daily_data['Fat'])
        }
        
        # Check if we have detailed meal data
        meals_data_json = daily_data.get('MealsData', '{}')
        try:
            meals_data = json.loads(meals_data_json) if meals_data_json else {}
        except:
            meals_data = {}
        
        meals = []
        if meals_data:
            # Use actual meal details from MyFitnessPal
            for meal_name, foods in meals_data.items():
                food_items = []
                meal_totals = {"calories": 0, "protein": 0, "carbs": 0, "fat": 0}
                
                for food in foods:
                    food_item = {
                        "name": food.get('name', 'Unknown food'),
                        "calories": 0,  # Individual nutrition data not available from current MyFitnessPal fetch
                        "protein": 0,
                        "carbs": 0,
                        "fat": 0,
                        "quantity": f"{food.get('quantity', 1)} {food.get('unit', 'serving')}"
                    }
                    food_items.append(food_item)
                
                # Estimate meal totals based on food count and daily totals
                if len(meals_data) > 0:
                    estimated_ratio = len(foods) / sum(len(meal_foods) for meal_foods in meals_data.values())
                    meal_totals = {
                        "calories": round(daily_totals["calories"] * estimated_ratio, 1),
                        "protein": round(daily_totals["protein"] * estimated_ratio, 1),
                        "carbs": round(daily_totals["carbs"] * estimated_ratio, 1),
                        "fat": round(daily_totals["fat"] * estimated_ratio, 1)
                    }
                
                meals.append({
                    "meal_name": meal_name,
                    "foods": food_items,
                    "totals": meal_totals
                })
        else:
            # Fall back to estimated distribution if no meal details available
            meal_distributions = [0.25, 0.35, 0.35, 0.05]
            meal_names = ["Breakfast", "Lunch", "Dinner", "Snacks"]
            
            for i, (name, ratio) in enumerate(zip(meal_names, meal_distributions)):
                meal_totals = {
                    "calories": round(daily_totals["calories"] * ratio, 1),
                    "protein": round(daily_totals["protein"] * ratio, 1),
                    "carbs": round(daily_totals["carbs"] * ratio, 1),
                    "fat": round(daily_totals["fat"] * ratio, 1)
                }
                
                # Only show meals with meaningful calories
                if meal_totals["calories"] > 50:
                    meals.append({
                        "meal_name": name,
                        "foods": [
                            {
                                "name": f"Estimated {name} intake",
                                "calories": meal_totals["calories"],
                                "protein": meal_totals["protein"],
                                "carbs": meal_totals["carbs"],
                                "fat": meal_totals["fat"],
                                "quantity": "1 meal"
                            }
                        ],
                        "totals": meal_totals
                    })
                else:
                    meals.append({
                        "meal_name": name,
                        "foods": [],
                        "totals": {"calories": 0, "protein": 0, "carbs": 0, "fat": 0}
                    })
        
        return {
            "date": date,
            "meals": meals,
            "daily_totals": daily_totals
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing meal data: {str(e)}")

@app.post("/update-data")
async def update_data(request: dict):
    """Update data from specified source or all sources"""
    import subprocess
    
    source = request.get('source', 'garmin')
    days = request.get('days', 7)
    options = request.get('options', {})
    
    try:
        # Build command arguments
        cmd = ['pipenv', 'run', 'python', 'update_data.py', '--source', source, '--days', str(days)]
        
        # Add options based on source
        if source == 'fitindex' or (source == 'all' and options.get('auto', True)):
            cmd.append('--auto')
        elif source == 'fitnotes' or (source == 'all' and options.get('auto', True)):
            if '--auto' not in cmd:  # Avoid duplicate --auto flags
                cmd.append('--auto')
        
        # Use longer timeout for "all" sources
        timeout = 900 if source == 'all' else 300  # 15 minutes for all, 5 for individual
        
        # Run the update command
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout,
            cwd=os.path.dirname(__file__)
        )
        
        if result.returncode == 0:
            # Success - reinitialize processor to reload data
            initialize_processor()
            
            return {
                "success": True,
                "source": source,
                "message": f"Successfully updated {source} data for {days} days" if source != 'all' 
                          else f"Successfully updated all data sources for {days} days",
                "details": result.stdout.strip() if result.stdout else None,
                "timestamp": datetime.now().isoformat()
            }
        else:
            return {
                "success": False,
                "source": source,
                "message": f"Failed to update {source} data" if source != 'all' 
                          else "Failed to update some or all data sources",
                "details": result.stderr.strip() if result.stderr else result.stdout.strip(),
                "timestamp": datetime.now().isoformat()
            }
            
    except subprocess.TimeoutExpired:
        timeout_msg = f"Update operation timed out after {timeout // 60} minutes"
        return {
            "success": False,
            "source": source,
            "message": timeout_msg,
            "details": "Consider reducing the number of days or checking your network connection",
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        return {
            "success": False,
            "source": source,
            "message": f"Error running update: {str(e)}",
            "details": None,
            "timestamp": datetime.now().isoformat()
        }

@app.get("/data-info")
async def get_data_info():
    """Get information about available data sources and their status"""
    import subprocess
    
    try:
        # Run the info command
        result = subprocess.run(
            ['pipenv', 'run', 'python', 'update_data.py', '--info'],
            capture_output=True,
            text=True,
            timeout=30,
            cwd=os.path.dirname(__file__)
        )
        
        if result.returncode == 0:
            # Parse the output to extract data info
            output_lines = result.stdout.strip().split('\n')
            data_sources = []
            
            import re
            
            # Parse each line for data source information
            for line in output_lines:
                line = line.strip()
                
                # Look for Garmin data line: "⌚ Garmin data: 735 records"
                if line.startswith('⌚ Garmin data:'):
                    match = re.search(r':\s*(\d+)\s+records', line)
                    record_count = int(match.group(1)) if match else 0
                    data_sources.append({
                        "source": "garmin",
                        "status": "Available" if record_count > 0 else "No Data",
                        "last_update": "Cached",
                        "record_count": record_count,
                        "details": line
                    })
                
                # Look for MyFitnessPal data line: "🥗 MyFitnessPal data: 12 records"
                elif line.startswith('🥗 MyFitnessPal data:'):
                    match = re.search(r':\s*(\d+)\s+records', line)
                    record_count = int(match.group(1)) if match else 0
                    data_sources.append({
                        "source": "myfitnesspal",
                        "status": "Available" if record_count > 0 else "No Data",
                        "last_update": "Cached",
                        "record_count": record_count,
                        "details": line
                    })
                
                # Look for FitNotes data line: "💪 FitNotes data: filename"
                elif line.startswith('💪 FitNotes data:'):
                    data_sources.append({
                        "source": "fitnotes",
                        "status": "Available",
                        "last_update": "File based",
                        "record_count": 1,  # Indicates file presence
                        "details": line
                    })
                
                # Look for last updated dates to update timestamps
                elif 'Last updated:' in line:
                    # Update the last added source with timestamp info
                    if data_sources:
                        timestamp_match = re.search(r'Last updated:\s*(.+)', line)
                        if timestamp_match:
                            data_sources[-1]["last_update"] = timestamp_match.group(1).strip()
                
                # Look for last modified dates for file-based sources  
                elif 'Last modified:' in line:
                    # Update the last added source with timestamp info
                    if data_sources:
                        timestamp_match = re.search(r'Last modified:\s*(.+)', line)
                        if timestamp_match:
                            data_sources[-1]["last_update"] = timestamp_match.group(1).strip()
                
                # Look for FitIndex data line with various patterns
                elif ('🏃‍♂️' in line and 'FitIndex' in line) or ('⚖️' in line and 'FitIndex' in line):
                    data_sources.append({
                        "source": "fitindex",
                        "status": "Available",
                        "last_update": "File based", 
                        "record_count": 0,  # File-based, count not easily available
                        "details": line
                    })
            
            # If no data sources found in parsing, check for basic presence
            found_sources = {ds["source"] for ds in data_sources}
            all_sources = ["garmin", "myfitnesspal", "fitindex", "fitnotes"]
            
            for source in all_sources:
                if source not in found_sources:
                    data_sources.append({
                        "source": source,
                        "status": "No Data",
                        "last_update": "Never",
                        "record_count": 0,
                        "details": f"No {source} data found"
                    })
            
            return {
                "success": True,
                "data_sources": data_sources,
                "raw_output": result.stdout.strip()
            }
        else:
            return {
                "success": False,
                "message": "Failed to get data info",
                "details": result.stderr.strip() if result.stderr else result.stdout.strip()
            }
            
    except Exception as e:
        return {
            "success": False,
            "message": f"Error getting data info: {str(e)}",
            "details": None
        }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)