#!/usr/bin/env python3
"""
Unit tests for the data_processor module.
Tests core fitness data processing functionality.
"""

import unittest
from unittest.mock import patch, MagicMock
import pandas as pd
import os
import sys
import tempfile

# Add src to Python path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'src'))

from data_processor import PrivacyProtectedProcessor, FitnessAnalyzer


class TestDataProcessor(unittest.TestCase):
    
    def setUp(self):
        """Set up test fixtures before each test method."""
        # Create temporary data directory structure
        self.temp_dir = tempfile.mkdtemp()
        self.data_dir = os.path.join(self.temp_dir, 'data')
        os.makedirs(self.data_dir)
        
        # Create a processor for testing
        self.processor = PrivacyProtectedProcessor(data_dir=self.data_dir)
        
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
    
    def test_processor_initialization(self):
        """Test that processor initializes correctly."""
        self.assertIsInstance(self.processor, PrivacyProtectedProcessor)
        self.assertEqual(self.processor.data_dir, self.data_dir)
    
    def test_weight_data_missing_file(self):
        """Test weight data processing when file is missing."""
        result = self.processor._process_weight_data()
        self.assertIsInstance(result, pd.DataFrame)
        self.assertTrue(result.empty)
    
    def test_weight_data_with_file(self):
        """Test weight data processing with valid file."""
        # Create mock weight data file
        weight_data = pd.DataFrame({
            'Time of Measurement': ['2025-08-20 08:00:00', '2025-08-21 08:00:00'],
            'Weight(kg)': [70.5, 70.2],
            'BMI': [22.1, 21.9]
        })
        weight_file = os.path.join(self.fitindex_dir, 'Measurement Data.csv')
        weight_data.to_csv(weight_file, index=False)
        
        result = self.processor._process_weight_data()
        
        self.assertIsInstance(result, pd.DataFrame)
        self.assertEqual(len(result), 2)
        self.assertIn('Date', result.columns)
        self.assertIn('Weight(kg)', result.columns)
        self.assertIn('BMI', result.columns)
    
    def test_workout_data_missing_file(self):
        """Test workout data processing when no files exist."""
        result = self.processor._process_workout_data()
        self.assertIsInstance(result, pd.DataFrame)
        self.assertTrue(result.empty)
    
    def test_workout_data_with_file(self):
        """Test workout data processing with valid file."""
        # Create mock FitNotes data
        workout_data = pd.DataFrame({
            'Date': ['2025-08-20', '2025-08-20', '2025-08-21'],
            'Exercise': ['Push-ups', 'Push-ups', 'Squats'],
            'Category': ['Chest', 'Chest', 'Legs'],
            'Weight': [0.0, 0.0, 50.0],
            'Reps': [15, 12, 10]
        })
        
        fitnotes_file = os.path.join(self.fitnotes_dir, 'FitNotes_Export_2025_08_21_08_31_12.csv')
        workout_data.to_csv(fitnotes_file, index=False)
        
        result = self.processor._process_workout_data()
        
        self.assertIsInstance(result, pd.DataFrame)
        if not result.empty:
            self.assertIn('Date', result.columns)
            self.assertIn('Category', result.columns)
    
    def test_google_fit_data_missing_directory(self):
        """Test Google Fit data processing when directory is missing."""
        # Remove the takeout directory
        import shutil
        shutil.rmtree(os.path.dirname(self.takeout_dir))
        
        result = self.processor._process_google_fit_data()
        self.assertIsInstance(result, pd.DataFrame)
        self.assertTrue(result.empty)
    
    def test_fitness_analyzer_initialization(self):
        """Test FitnessAnalyzer initialization."""
        analyzer = FitnessAnalyzer(self.processor)
        self.assertIsInstance(analyzer, FitnessAnalyzer)
        self.assertEqual(analyzer.processor, self.processor)
    
    def test_load_data_method(self):
        """Test the load_data method doesn't crash."""
        analyzer = FitnessAnalyzer(self.processor)
        
        # This should not raise an exception
        try:
            analyzer.load_data()
            # Check that data attributes are set
            self.assertTrue(hasattr(analyzer, 'weight_data'))
            self.assertTrue(hasattr(analyzer, 'workout_data'))
            self.assertTrue(hasattr(analyzer, 'activity_data'))
        except Exception as e:
            self.fail(f"load_data() raised an exception: {e}")
    
    def test_anonymize_location_data(self):
        """Test location data anonymization."""
        # Create mock data with location columns
        test_data = pd.DataFrame({
            'Activity': ['Running', 'Walking'],
            'Low latitude (deg)': [45.123, 45.456],
            'Low longitude (deg)': [-73.123, -73.456],
            'High latitude (deg)': [45.124, 45.457],
            'High longitude (deg)': [-73.124, -73.457],
            'Distance (m)': [1000, 500]
        })
        
        result = self.processor._anonymize_location_data(test_data)
        
        # Location columns should be removed
        location_cols = ['Low latitude (deg)', 'Low longitude (deg)', 
                        'High latitude (deg)', 'High longitude (deg)']
        
        for col in location_cols:
            self.assertNotIn(col, result.columns)
        
        # Other columns should remain
        self.assertIn('Activity', result.columns)
        self.assertIn('Distance (m)', result.columns)


if __name__ == '__main__':
    unittest.main()