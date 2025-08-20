#!/usr/bin/env python3
"""
Fitness Data Analysis Tool
Analyzes personal fitness data with privacy protection
Aligned with health and attractiveness goals for a 43-year-old
"""

import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

from data_processor import PrivacyProtectedProcessor, FitnessAnalyzer
import json
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


def main():
    """Main analysis function"""
    print("🏃‍♂️ Fitness Data Analyzer")
    print("=" * 40)
    
    # Check for Garmin credentials (prioritize .env, fallback to command line)
    garmin_credentials = None
    garmin_username = os.getenv('GARMIN_USERNAME')
    garmin_password = os.getenv('GARMIN_PASSWORD')
    
    if garmin_username and garmin_password:
        garmin_credentials = {
            'username': garmin_username,
            'password': garmin_password
        }
        print("📱 Garmin Connect integration enabled (from .env)")
    elif len(sys.argv) >= 3:
        garmin_credentials = {
            'username': sys.argv[1],
            'password': sys.argv[2]
        }
        print("📱 Garmin Connect integration enabled (from command line)")
    else:
        print("ℹ️  To include Garmin data:")
        print("    1. Create .env file with GARMIN_USERNAME and GARMIN_PASSWORD")
        print("    2. Or run: python main.py <username> <password>")
    
    # Initialize processor with privacy protection
    processor = PrivacyProtectedProcessor(garmin_credentials=garmin_credentials)
    analyzer = FitnessAnalyzer(processor)
    
    try:
        # Load and process data
        print("📊 Loading data...")
        analyzer.load_data()
        
        # Get current status
        print("\n📈 Current Fitness Status:")
        status = analyzer.get_current_status()
        
        if "error" in status:
            print(f"❌ Error: {status['error']}")
            return
        
        # Display current status
        print(f"Current Weight: {status['current_weight_kg']:.1f} kg")
        print(f"Current BMI: {status['current_bmi']:.1f}")
        print(f"Health Category: {status['health_category']}")
        
        if status['weight_to_lose_for_health'] > 0:
            print(f"Weight to lose for health: {status['weight_to_lose_for_health']:.1f} kg")
            
        if status['weight_to_lose_for_attractiveness'] > 0:
            print(f"Weight to lose for attractiveness: {status['weight_to_lose_for_attractiveness']:.1f} kg")
        
        # Display recent activity
        recent_activity = status.get('recent_activity_level', {})
        if "error" not in recent_activity and "status" not in recent_activity:
            data_source = recent_activity.get('data_source', 'Unknown')
            print(f"\nRecent Activity (30 days) - Source: {data_source}:")
            print(f"  Average daily steps: {recent_activity.get('avg_daily_steps', 0):.0f}")
            print(f"  Average daily calories: {recent_activity.get('avg_daily_calories', 0):.0f}")
            print(f"  Average active minutes: {recent_activity.get('avg_active_minutes', 0):.0f}")
            
            # Show Garmin-specific metrics if available
            if 'avg_steps_goal' in recent_activity:
                print(f"  Daily steps goal: {recent_activity.get('avg_steps_goal', 0):.0f}")
                print(f"  Goal achievement: {recent_activity.get('steps_goal_achievement', 0):.1f}%")
        
        # Get recommendations
        print("\n💡 Personalized Recommendations:")
        recommendations = analyzer.get_fitness_recommendations()
        
        if "error" not in recommendations:
            # Priority goals
            if recommendations['priority_goals']:
                print("\n🎯 Priority Goals:")
                for goal in recommendations['priority_goals']:
                    print(f"  • {goal}")
            
            # Weekly targets
            if recommendations['weekly_targets']:
                print("\n📅 Weekly Targets:")
                for target, value in recommendations['weekly_targets'].items():
                    if target == 'calorie_deficit':
                        print(f"  • {target.replace('_', ' ').title()}: {value} cal/week (~0.5kg loss)")
                    elif target == 'min_daily_steps':
                        print(f"  • Minimum daily steps: {value:,}")
                    elif target == 'strength_sessions':
                        print(f"  • Strength training sessions: {value}")
            
            # Specific actions
            if recommendations['specific_actions']:
                print("\n✅ Specific Actions:")
                for i, action in enumerate(recommendations['specific_actions'], 1):
                    print(f"  {i}. {action}")
        
        print("\n🔒 Privacy Note: Location data removed, personal details anonymized")
        
    except Exception as e:
        print(f"❌ Error during analysis: {str(e)}")
        return


if __name__ == "__main__":
    main()