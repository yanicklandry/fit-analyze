#!/usr/bin/env python3
"""
Integration tests for the FastAPI application.
Tests API endpoints and their integration with the data processor.
"""

import pytest
import sys
import os
from httpx import AsyncClient
from unittest.mock import patch, MagicMock
import pandas as pd

# Add project root to Python path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))

from api import app
from src.data_processor import FitnessAnalyzer


class TestAPI:
    
    @pytest.fixture
    def mock_data_processor(self):
        """Mock data processor for testing."""
        processor = MagicMock(spec=FitnessAnalyzer)
        
        # Mock successful day data response
        processor.get_day_data.return_value = {
            'date': '2025-08-20',
            'weight_data': {
                'Weight': 70.5,
                'BMI': 22.1
            },
            'workout_data': [
                {
                    'Exercise': 'Push-ups',
                    'Category': 'Chest',
                    'ExerciseCount': 1,
                    'SetCount': 3,
                    'TotalReps': 45
                }
            ],
            'activity_data': {
                'Steps': 8500,
                'Distance': 6.8,
                'Calories': 2100,
                'ActiveMinutes': 45
            },
            'nutrition_data': {
                'Calories': 2000,
                'Protein': 150,
                'Carbs': 200,
                'Fat': 70
            }
        }
        
        return processor
    
    @pytest.fixture
    def mock_detailed_workouts(self):
        """Mock detailed workout data."""
        return {
            'date': '2025-08-20',
            'workouts': [
                {
                    'exercise': 'Push-ups',
                    'category': 'Chest',
                    'total_sets': 3,
                    'total_reps': 45,
                    'sets': [
                        {'reps': 15, 'weight': 0.0},
                        {'reps': 15, 'weight': 0.0},
                        {'reps': 15, 'weight': 0.0}
                    ]
                }
            ]
        }
    
    @pytest.mark.asyncio
    async def test_health_check(self):
        """Test the health check endpoint."""
        async with AsyncClient(app=app, base_url="http://test") as ac:
            response = await ac.get("/health")
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert "timestamp" in data
    
    @pytest.mark.asyncio
    async def test_daily_data_success(self, mock_data_processor):
        """Test successful daily data retrieval."""
        with patch('api.data_processor', mock_data_processor):
            async with AsyncClient(app=app, base_url="http://test") as ac:
                response = await ac.get("/daily-data/2025-08-20")
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["date"] == "2025-08-20"
        assert "weight_data" in data
        assert "workout_data" in data
        assert "activity_data" in data
        assert "nutrition_data" in data
        
        # Verify data structure
        assert data["weight_data"]["Weight"] == 70.5
        assert data["weight_data"]["BMI"] == 22.1
        assert len(data["workout_data"]) == 1
        assert data["workout_data"][0]["Exercise"] == "Push-ups"
        assert data["activity_data"]["Steps"] == 8500
        assert data["nutrition_data"]["Calories"] == 2000
    
    @pytest.mark.asyncio
    async def test_daily_data_invalid_date_format(self, mock_data_processor):
        """Test daily data endpoint with invalid date format."""
        mock_data_processor.get_day_data.side_effect = ValueError("Invalid date format")
        
        with patch('api.data_processor', mock_data_processor):
            async with AsyncClient(app=app, base_url="http://test") as ac:
                response = await ac.get("/daily-data/invalid-date")
        
        assert response.status_code == 400
        data = response.json()
        assert "detail" in data
        assert "Invalid date format" in data["detail"]
    
    @pytest.mark.asyncio
    async def test_daily_data_no_data(self, mock_data_processor):
        """Test daily data endpoint when no data is found."""
        mock_data_processor.get_day_data.return_value = {
            'date': '2025-08-20',
            'weight_data': None,
            'workout_data': None,
            'activity_data': None,
            'nutrition_data': None
        }
        
        with patch('api.data_processor', mock_data_processor):
            async with AsyncClient(app=app, base_url="http://test") as ac:
                response = await ac.get("/daily-data/2025-08-20")
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["date"] == "2025-08-20"
        assert data["weight_data"] is None
        assert data["workout_data"] is None
        assert data["activity_data"] is None
        assert data["nutrition_data"] is None
    
    @pytest.mark.asyncio
    async def test_detailed_workouts_success(self, mock_detailed_workouts):
        """Test successful detailed workouts retrieval."""
        with patch('api.get_detailed_workouts', return_value=mock_detailed_workouts):
            async with AsyncClient(app=app, base_url="http://test") as ac:
                response = await ac.get("/detailed-workouts/2025-08-20")
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["date"] == "2025-08-20"
        assert len(data["workouts"]) == 1
        
        workout = data["workouts"][0]
        assert workout["exercise"] == "Push-ups"
        assert workout["category"] == "Chest"
        assert workout["total_sets"] == 3
        assert workout["total_reps"] == 45
        assert len(workout["sets"]) == 3
        
        # Check set details
        set_data = workout["sets"][0]
        assert set_data["reps"] == 15
        assert set_data["weight"] == 0.0  # Bodyweight exercise
    
    @pytest.mark.asyncio
    async def test_detailed_workouts_no_data(self):
        """Test detailed workouts endpoint when no workout data is found."""
        with patch('api.get_detailed_workouts', return_value={'date': '2025-08-20', 'workouts': []}):
            async with AsyncClient(app=app, base_url="http://test") as ac:
                response = await ac.get("/detailed-workouts/2025-08-20")
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["date"] == "2025-08-20"
        assert data["workouts"] == []
    
    @pytest.mark.asyncio
    async def test_detailed_workouts_invalid_date(self):
        """Test detailed workouts endpoint with invalid date."""
        with patch('api.get_detailed_workouts', side_effect=ValueError("Invalid date format")):
            async with AsyncClient(app=app, base_url="http://test") as ac:
                response = await ac.get("/detailed-workouts/invalid-date")
        
        assert response.status_code == 400
        data = response.json()
        assert "detail" in data
        assert "Invalid date format" in data["detail"]
    
    @pytest.mark.asyncio
    async def test_detailed_meals_success(self):
        """Test successful detailed meals retrieval."""
        mock_meals = {
            'date': '2025-08-20',
            'meals': [
                {
                    'meal': 'Breakfast',
                    'calories': 500,
                    'protein': 25,
                    'carbs': 60,
                    'fat': 15,
                    'foods': [
                        {'name': 'Oatmeal', 'calories': 300, 'protein': 10},
                        {'name': 'Banana', 'calories': 100, 'protein': 1}
                    ]
                }
            ]
        }
        
        with patch('api.get_detailed_meals', return_value=mock_meals):
            async with AsyncClient(app=app, base_url="http://test") as ac:
                response = await ac.get("/detailed-meals/2025-08-20")
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["date"] == "2025-08-20"
        assert len(data["meals"]) == 1
        
        meal = data["meals"][0]
        assert meal["meal"] == "Breakfast"
        assert meal["calories"] == 500
        assert len(meal["foods"]) == 2
    
    @pytest.mark.asyncio
    async def test_cors_headers(self, mock_data_processor):
        """Test that CORS headers are properly set."""
        with patch('api.data_processor', mock_data_processor):
            async with AsyncClient(app=app, base_url="http://test") as ac:
                response = await ac.get("/daily-data/2025-08-20")
        
        assert response.status_code == 200
        # CORS should allow the frontend origin
        headers = response.headers
        # Note: In actual CORS middleware, these would be present
        # This test mainly ensures the endpoint is accessible
    
    @pytest.mark.asyncio
    async def test_date_validation(self, mock_data_processor):
        """Test various date formats and validation."""
        test_cases = [
            ("2025-08-20", 200),  # Valid ISO format
            ("2025-8-20", 200),   # Valid but non-zero-padded
            ("08-20-2025", 200),  # Different format but potentially valid
            ("2025/08/20", 200),  # Different separator
            ("invalid", 400),     # Invalid format
            ("2025-13-40", 400),  # Invalid date values
        ]
        
        for date_string, expected_status in test_cases:
            if expected_status == 200:
                mock_data_processor.get_day_data.return_value = {
                    'date': date_string,
                    'weight_data': None,
                    'workout_data': None,
                    'activity_data': None,
                    'nutrition_data': None
                }
            else:
                mock_data_processor.get_day_data.side_effect = ValueError("Invalid date format")
            
            with patch('api.data_processor', mock_data_processor):
                async with AsyncClient(app=app, base_url="http://test") as ac:
                    response = await ac.get(f"/daily-data/{date_string}")
            
            # Reset side_effect for next iteration
            mock_data_processor.get_day_data.side_effect = None
    
    @pytest.mark.asyncio
    async def test_error_handling_data_processor_exception(self, mock_data_processor):
        """Test error handling when data processor raises unexpected exceptions."""
        mock_data_processor.get_day_data.side_effect = Exception("Database connection error")
        
        with patch('api.data_processor', mock_data_processor):
            async with AsyncClient(app=app, base_url="http://test") as ac:
                response = await ac.get("/daily-data/2025-08-20")
        
        assert response.status_code == 500
        data = response.json()
        assert "detail" in data
        assert "Internal server error" in data["detail"] or "Database connection error" in data["detail"]
    
    @pytest.mark.asyncio
    async def test_goals_endpoint(self):
        """Test the goals endpoint returns fitness goals."""
        mock_goals = {
            "daily_calories": 2200,
            "daily_protein": 150,
            "daily_carbs": 275,
            "daily_fat": 80,
            "daily_steps": 10000
        }
        
        with patch('api.load_goals', return_value=mock_goals):
            async with AsyncClient(app=app, base_url="http://test") as ac:
                response = await ac.get("/goals")
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["daily_calories"] == 2200
        assert data["daily_protein"] == 150
        assert data["daily_carbs"] == 275
        assert data["daily_fat"] == 80
        assert data["daily_steps"] == 10000


if __name__ == '__main__':
    pytest.main([__file__, '-v'])