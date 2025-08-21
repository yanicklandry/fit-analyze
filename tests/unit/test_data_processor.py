#!/usr/bin/env python3
"""
Unit tests for the data_processor module.
Tests core fitness data processing functionality including:
- Weight data processing
- Workout data processing 
- Activity data processing
- Nutrition data processing
- Data aggregation and filtering
"""

import unittest
from unittest.mock import patch, MagicMock
import pandas as pd
import os
import sys
import tempfile
import json
from datetime import datetime, timedelta

# Add src to Python path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'src'))

from data_processor import FitnessAnalyzer


class TestDataProcessor(unittest.TestCase):
    
    def setUp(self):
        """Set up test fixtures before each test method."""
        self.processor = FitnessAnalyzer()
        
        # Create temporary data directory structure
        self.temp_dir = tempfile.mkdtemp()
        self.data_dir = os.path.join(self.temp_dir, 'data')
        os.makedirs(self.data_dir)
        
        # Mock data directories
        self.fitindex_dir = os.path.join(self.data_dir, 'FitIndex')
        self.fitnotes_dir = os.path.join(self.data_dir, 'FitNotes')
        self.garmin_dir = os.path.join(self.data_dir, 'garmin')
        self.mfp_dir = os.path.join(self.data_dir, 'myfitnesspal')
        self.takeout_dir = os.path.join(self.data_dir, 'Takeout', 'Fit', 'Daily activity metrics')
        
        for dir_path in [self.fitindex_dir, self.fitnotes_dir, self.garmin_dir, self.mfp_dir, self.takeout_dir]:
            os.makedirs(dir_path, exist_ok=True)
    
    def tearDown(self):
        """Clean up after each test."""
        import shutil
        shutil.rmtree(self.temp_dir)
    
    def test_process_weight_data_success(self):
        """Test successful weight data processing."""
        # Create mock weight data file
        weight_data = pd.DataFrame({
            'Date': ['2025-08-20', '2025-08-21'],
            'Weight': [70.5, 70.2],
            'BMI': [22.1, 21.9]
        })
        weight_file = os.path.join(self.fitindex_dir, 'Measurement Data.csv')
        weight_data.to_csv(weight_file, index=False)
        
        with patch('src.data_processor.os.path.exists', return_value=True):
            with patch('src.data_processor.pd.read_csv', return_value=weight_data):
                result = self.processor._process_weight_data()
                
        self.assertIsInstance(result, pd.DataFrame)
        self.assertEqual(len(result), 2)
        self.assertIn('Date', result.columns)
        self.assertIn('Weight', result.columns)
        self.assertIn('BMI', result.columns)
    
    def test_process_weight_data_missing_file(self):
        """Test weight data processing when file is missing."""
        with patch('src.data_processor.os.path.exists', return_value=False):
            result = self.processor._process_weight_data()
            
        self.assertIsNone(result)
    
    def test_process_workout_data_success(self):
        """Test successful workout data processing."""
        # Create mock FitNotes data
        workout_data = pd.DataFrame({
            'Date': ['2025-08-20', '2025-08-20', '2025-08-21'],
            'Exercise': ['Push-ups', 'Push-ups', 'Squats'],
            'Category': ['Chest', 'Chest', 'Legs'],
            'Weight (kgs)': [0.0, 0.0, 50.0],
            'Reps': [15, 12, 10],
            'Distance': [0, 0, 0],
            'Distance Unit': ['', '', ''],
            'Time': [0, 0, 0]
        })
        
        fitnotes_file = os.path.join(self.fitnotes_dir, 'FitNotes_Export_2025_08_21_08_31_12.csv')
        workout_data.to_csv(fitnotes_file, index=False)
        
        with patch('src.data_processor.os.listdir', return_value=['FitNotes_Export_2025_08_21_08_31_12.csv']):
            with patch('src.data_processor.os.path.exists', return_value=True):
                with patch('src.data_processor.pd.read_csv', return_value=workout_data):
                    result = self.processor._process_workout_data()
        
        self.assertIsInstance(result, pd.DataFrame)
        self.assertTrue(len(result) > 0)
        self.assertIn('Date', result.columns)
        self.assertIn('Exercise', result.columns)
        self.assertIn('Category', result.columns)
    
    def test_process_workout_data_bodyweight_exercises(self):
        """Test that bodyweight exercises (0.0 kg) are handled correctly."""
        workout_data = pd.DataFrame({
            'Date': ['2025-08-20'],
            'Exercise': ['Push-ups'],
            'Category': ['Chest'],
            'Weight (kgs)': [0.0],
            'Reps': [15],
            'Distance': [0],
            'Distance Unit': [''],
            'Time': [0]
        })
        
        fitnotes_file = os.path.join(self.fitnotes_dir, 'FitNotes_Export_2025_08_21_08_31_12.csv')
        workout_data.to_csv(fitnotes_file, index=False)
        
        with patch('src.data_processor.os.listdir', return_value=['FitNotes_Export_2025_08_21_08_31_12.csv']):
            with patch('src.data_processor.os.path.exists', return_value=True):
                with patch('src.data_processor.pd.read_csv', return_value=workout_data):
                    result = self.processor._process_workout_data()
        
        # Should process bodyweight exercises correctly
        self.assertIsInstance(result, pd.DataFrame)
        self.assertTrue(len(result) > 0)
    
    def test_process_activity_data_success(self):
        """Test successful activity data processing."""
        # Create mock Google Fit activity data
        activity_data = pd.DataFrame({
            'Date': ['2025-08-20', '2025-08-21'],
            'Step count': [8500, 9200],
            'Distance (m)': [6800, 7400],
            'Calories (kcal)': [2100, 2300],
            'Active minutes': [45, 52]
        })
        
        activity_file = os.path.join(self.takeout_dir, '2025-08-20.csv')
        activity_data.iloc[0:1].to_csv(activity_file, index=False)
        
        with patch('src.data_processor.os.listdir', return_value=['2025-08-20.csv']):
            with patch('src.data_processor.os.path.exists', return_value=True):
                with patch('src.data_processor.pd.read_csv', return_value=activity_data.iloc[0:1]):
                    result = self.processor._process_activity_data()
        
        self.assertIsInstance(result, pd.DataFrame)
        if len(result) > 0:
            self.assertIn('Date', result.columns)
            self.assertIn('steps', result.columns.str.lower())
    
    def test_process_nutrition_data_success(self):
        """Test successful nutrition data processing."""
        # Create mock MyFitnessPal nutrition data
        nutrition_data = pd.DataFrame({
            'Date': ['2025-08-20', '2025-08-21'],
            'Calories': [2000, 2100],
            'Protein': [150, 160],
            'Carbs': [200, 220],
            'Fat': [70, 75],
            'Fiber': [25, 30],
            'Sugar': [50, 45],
            'Sodium': [2100, 2200]
        })
        
        nutrition_file = os.path.join(self.mfp_dir, 'nutrition_data.csv')
        nutrition_data.to_csv(nutrition_file, index=False)
        
        with patch('src.data_processor.os.path.exists', return_value=True):
            with patch('src.data_processor.pd.read_csv', return_value=nutrition_data):
                result = self.processor._process_nutrition_data()
        
        self.assertIsInstance(result, pd.DataFrame)
        self.assertEqual(len(result), 2)
        self.assertIn('Date', result.columns)
        self.assertIn('Calories', result.columns)
        self.assertIn('Protein', result.columns)
    
    def test_get_day_data_complete(self):
        """Test getting complete day data with all sources."""
        test_date = '2025-08-20'
        
        # Mock all data sources
        weight_data = pd.DataFrame({
            'Date': [test_date],
            'Weight': [70.5],
            'BMI': [22.1]
        })
        
        workout_data = pd.DataFrame({
            'Date': [test_date],
            'Exercise': ['Push-ups'],
            'Category': ['Chest'],
            'ExerciseCount': [1],
            'SetCount': [3],
            'TotalReps': [45]
        })
        
        activity_data = pd.DataFrame({
            'Date': [test_date],
            'Steps': [8500],
            'Distance': [6.8],
            'Calories': [2100],
            'ActiveMinutes': [45]
        })
        
        nutrition_data = pd.DataFrame({
            'Date': [test_date],
            'Calories': [2000],
            'Protein': [150],
            'Carbs': [200],
            'Fat': [70]
        })
        
        with patch.object(self.processor, '_process_weight_data', return_value=weight_data):
            with patch.object(self.processor, '_process_workout_data', return_value=workout_data):
                with patch.object(self.processor, '_process_activity_data', return_value=activity_data):
                    with patch.object(self.processor, '_process_nutrition_data', return_value=nutrition_data):
                        result = self.processor.get_day_data(test_date)
        
        self.assertIsInstance(result, dict)
        self.assertEqual(result['date'], test_date)
        self.assertIn('weight_data', result)
        self.assertIn('workout_data', result)
        self.assertIn('activity_data', result)
        self.assertIn('nutrition_data', result)
    
    def test_get_day_data_missing_sources(self):
        """Test getting day data when some sources are missing."""
        test_date = '2025-08-20'
        
        # Only weight data available
        weight_data = pd.DataFrame({
            'Date': [test_date],
            'Weight': [70.5],
            'BMI': [22.1]
        })
        
        with patch.object(self.processor, '_process_weight_data', return_value=weight_data):
            with patch.object(self.processor, '_process_workout_data', return_value=None):
                with patch.object(self.processor, '_process_activity_data', return_value=None):
                    with patch.object(self.processor, '_process_nutrition_data', return_value=None):
                        result = self.processor.get_day_data(test_date)
        
        self.assertIsInstance(result, dict)
        self.assertEqual(result['date'], test_date)
        self.assertIn('weight_data', result)
        self.assertIsNone(result['workout_data'])
        self.assertIsNone(result['activity_data'])
        self.assertIsNone(result['nutrition_data'])
    
    def test_get_day_data_no_data_for_date(self):
        """Test getting day data when no data exists for the specified date."""
        test_date = '2025-08-20'
        
        # Mock data that doesn't contain the test date
        empty_data = pd.DataFrame()
        
        with patch.object(self.processor, '_process_weight_data', return_value=empty_data):
            with patch.object(self.processor, '_process_workout_data', return_value=empty_data):
                with patch.object(self.processor, '_process_activity_data', return_value=empty_data):
                    with patch.object(self.processor, '_process_nutrition_data', return_value=empty_data):
                        result = self.processor.get_day_data(test_date)
        
        self.assertIsInstance(result, dict)
        self.assertEqual(result['date'], test_date)
        # All data sources should be None when no data is found
        self.assertIsNone(result['weight_data'])
        self.assertIsNone(result['workout_data'])
        self.assertIsNone(result['activity_data'])
        self.assertIsNone(result['nutrition_data'])
    
    def test_date_filtering(self):
        """Test that data is properly filtered by date."""
        test_date = '2025-08-20'
        
        # Mock data with multiple dates
        weight_data = pd.DataFrame({
            'Date': ['2025-08-19', '2025-08-20', '2025-08-21'],
            'Weight': [70.8, 70.5, 70.2],
            'BMI': [22.2, 22.1, 21.9]
        })
        
        with patch.object(self.processor, '_process_weight_data', return_value=weight_data):
            with patch.object(self.processor, '_process_workout_data', return_value=None):
                with patch.object(self.processor, '_process_activity_data', return_value=None):
                    with patch.object(self.processor, '_process_nutrition_data', return_value=None):
                        result = self.processor.get_day_data(test_date)
        
        self.assertEqual(result['date'], test_date)
        # Should only return data for the specific date
        weight_result = result['weight_data']
        if weight_result:
            self.assertEqual(weight_result['Weight'], 70.5)
            self.assertEqual(weight_result['BMI'], 22.1)
    
    def test_error_handling(self):
        """Test error handling in data processing."""
        # Test with invalid date format
        invalid_date = 'invalid-date'
        
        result = self.processor.get_day_data(invalid_date)
        
        self.assertIsInstance(result, dict)
        self.assertEqual(result['date'], invalid_date)
        # Should handle gracefully and return None for all data sources


if __name__ == '__main__':
    unittest.main()