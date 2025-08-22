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

from api import app, processor, analyzer


class TestAPI:
    
    @pytest.mark.asyncio
    async def test_health_check(self):
        """Test the health check endpoint."""
        async with AsyncClient(base_url="http://test") as ac:
            response = await ac.get("/health", follow_redirects=True)
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert "timestamp" in data
    
    @pytest.mark.asyncio
    async def test_data_endpoint_day(self):
        """Test the /data/day endpoint."""
        with patch('api.analyzer') as mock_analyzer:
            # Mock the analyzer
            mock_analyzer.weight_data = pd.DataFrame()
            mock_analyzer.workout_data = pd.DataFrame()
            mock_analyzer.activity_data = pd.DataFrame()
            mock_analyzer.nutrition_data = pd.DataFrame()
            
            async with AsyncClient(base_url="http://test") as ac:
                response = await ac.get("/data/day")
        
        assert response.status_code == 200
        data = response.json()
        assert data["period"] == "day"
        assert "weight_data" in data
        assert "workout_data" in data
        assert "activity_data" in data
        assert "nutrition_data" in data
    
    @pytest.mark.asyncio
    async def test_data_endpoint_week(self):
        """Test the /data/week endpoint."""
        with patch('api.analyzer') as mock_analyzer:
            # Mock the analyzer
            mock_analyzer.weight_data = pd.DataFrame()
            mock_analyzer.workout_data = pd.DataFrame()
            mock_analyzer.activity_data = pd.DataFrame()
            mock_analyzer.nutrition_data = pd.DataFrame()
            
            async with AsyncClient(base_url="http://test") as ac:
                response = await ac.get("/data/week")
        
        assert response.status_code == 200
        data = response.json()
        assert data["period"] == "week"
    
    @pytest.mark.asyncio
    async def test_data_endpoint_invalid_period(self):
        """Test /data endpoint with invalid period."""
        async with AsyncClient(base_url="http://test") as ac:
            response = await ac.get("/data/invalid_period")
        
        assert response.status_code == 400
        data = response.json()
        assert "detail" in data
        assert "Invalid period" in data["detail"]
    
    @pytest.mark.asyncio
    async def test_goals_get_endpoint(self):
        """Test getting goals configuration."""
        with patch('api.load_goals') as mock_load_goals:
            mock_load_goals.return_value = {
                "weekly_workouts": 3,
                "daily_calories": 2000,
                "daily_protein": 150.0,
                "daily_carbs": 200.0,
                "daily_fat": 67.0
            }
            
            async with AsyncClient(base_url="http://test") as ac:
                response = await ac.get("/goals")
        
        assert response.status_code == 200
        data = response.json()
        assert data["weekly_workouts"] == 3
        assert data["daily_calories"] == 2000
    
    @pytest.mark.asyncio
    async def test_goals_post_endpoint(self):
        """Test updating goals configuration."""
        goals_data = {
            "weekly_workouts": 4,
            "daily_calories": 2200,
            "daily_protein": 160.0,
            "daily_carbs": 220.0,
            "daily_fat": 70.0
        }
        
        with patch('api.save_goals') as mock_save_goals:
            mock_save_goals.return_value = True
            
            async with AsyncClient(base_url="http://test") as ac:
                response = await ac.post("/goals", json=goals_data)
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "updated"
        assert data["goals"]["weekly_workouts"] == 4
    
    @pytest.mark.asyncio
    async def test_goals_post_save_failure(self):
        """Test goals update when save fails."""
        goals_data = {
            "weekly_workouts": 4,
            "daily_calories": 2200,
            "daily_protein": 160.0,
            "daily_carbs": 220.0,
            "daily_fat": 70.0
        }
        
        with patch('api.save_goals') as mock_save_goals:
            mock_save_goals.return_value = False
            
            async with AsyncClient(base_url="http://test") as ac:
                response = await ac.post("/goals", json=goals_data)
        
        assert response.status_code == 500
        data = response.json()
        assert "detail" in data
        assert "Failed to save goals" in data["detail"]
    
    @pytest.mark.asyncio
    async def test_status_endpoint(self):
        """Test the status endpoint."""
        with patch('api.analyzer') as mock_analyzer:
            mock_analyzer.get_current_status.return_value = {
                "current_weight_kg": 70.5,
                "current_bmi": 22.1,
                "health_category": "Normal"
            }
            mock_analyzer.get_fitness_recommendations.return_value = {
                "priority_goals": ["Maintain current weight"],
                "weekly_targets": {"calorie_deficit": 3500}
            }
            
            async with AsyncClient(base_url="http://test") as ac:
                response = await ac.get("/status")
        
        assert response.status_code == 200
        data = response.json()
        assert "status" in data
        assert "recommendations" in data
        assert data["status"]["current_weight_kg"] == 70.5
    
    @pytest.mark.asyncio
    async def test_status_endpoint_error(self):
        """Test status endpoint when analyzer fails."""
        with patch('api.analyzer') as mock_analyzer:
            mock_analyzer.get_current_status.side_effect = Exception("Database error")
            
            async with AsyncClient(base_url="http://test") as ac:
                response = await ac.get("/status")
        
        assert response.status_code == 500
        data = response.json()
        assert "detail" in data
        assert "Error getting status" in data["detail"]
    
    @pytest.mark.asyncio
    async def test_detailed_workouts_endpoint(self):
        """Test the detailed workouts endpoint."""
        with patch('api.processor') as mock_processor:
            # Mock the file existence and data
            mock_processor.data_dir = "test_data"
            
            with patch('os.path.exists', return_value=True):
                with patch('os.listdir', return_value=['FitNotes_Export_2025_08_20.csv']):
                    with patch('pandas.read_csv') as mock_read_csv:
                        mock_df = pd.DataFrame({
                            'Date': ['2025-08-20', '2025-08-20'],
                            'Exercise': ['Push-ups', 'Push-ups'],
                            'Category': ['Chest', 'Chest'],
                            'Weight': [0.0, 0.0],
                            'Reps': [15, 12]
                        })
                        mock_read_csv.return_value = mock_df
                        
                        async with AsyncClient(base_url="http://test") as ac:
                            response = await ac.get("/detailed-workouts/2025-08-20")
        
        assert response.status_code == 200
        data = response.json()
        assert data["date"] == "2025-08-20"
        assert "workouts" in data
    
    @pytest.mark.asyncio
    async def test_detailed_meals_endpoint(self):
        """Test the detailed meals endpoint."""
        with patch('api.processor') as mock_processor:
            mock_processor._process_myfitnesspal_data.return_value = pd.DataFrame({
                'Date': ['2025-08-20'],
                'Calories': [2000],
                'Protein': [150],
                'Carbohydrates': [200],
                'Fat': [70]
            })
            
            async with AsyncClient(base_url="http://test") as ac:
                response = await ac.get("/detailed-meals/2025-08-20")
        
        assert response.status_code == 200
        data = response.json()
        assert data["date"] == "2025-08-20"
        assert "meals" in data
        assert "daily_totals" in data
    
    @pytest.mark.asyncio
    async def test_invalid_date_format(self):
        """Test endpoints with invalid date format."""
        async with AsyncClient(base_url="http://test") as ac:
            response = await ac.get("/detailed-workouts/invalid-date")
        
        assert response.status_code == 500  # Will be caught as general exception
        data = response.json()
        assert "detail" in data


if __name__ == '__main__':
    pytest.main([__file__, '-v'])