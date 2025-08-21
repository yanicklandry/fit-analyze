# MyFitnessPal Data Structure

This document outlines the expected data structure from MyFitnessPal integration using the python-myfitnesspal library.

## Data Source
- **Library**: python-myfitnesspal
- **Authentication**: Browser cookie-based (no credentials required)
- **Update Frequency**: Daily
- **Cache Location**: `data/myfitnesspal/nutrition_data.csv`

## Expected CSV Structure

The MyFitnessPal data is stored as daily nutrition summaries with the following columns:

### Core Nutrition Data
| Column | Type | Description | Units |
|--------|------|-------------|-------|
| Date | string | Date in YYYY-MM-DD format | - |
| Calories | float | Total calories consumed | kcal |
| Carbohydrates | float | Total carbohydrates | g |
| Fat | float | Total fat | g |
| Protein | float | Total protein | g |

### Micronutrients
| Column | Type | Description | Units |
|--------|------|-------------|-------|
| Sodium | float | Sodium intake | mg |
| Sugar | float | Sugar intake | g |
| Fiber | float | Dietary fiber | g |
| Cholesterol | float | Cholesterol intake | mg |
| Potassium | float | Potassium intake | mg |

### Vitamins & Minerals
| Column | Type | Description | Units |
|--------|------|-------------|-------|
| VitaminA | float | Vitamin A | μg |
| VitaminC | float | Vitamin C | mg |
| Calcium | float | Calcium | mg |
| Iron | float | Iron | mg |

### Metadata
| Column | Type | Description | Units |
|--------|------|-------------|-------|
| FetchedAt | string | Timestamp when data was retrieved | ISO 8601 |

## Sample Data Record

```csv
Date,Calories,Carbohydrates,Fat,Protein,Sodium,Sugar,Fiber,Cholesterol,Potassium,VitaminA,VitaminC,Calcium,Iron,FetchedAt
2025-01-15,2150,275,85,120,2100,45,28,180,3200,850,85,1100,12,2025-01-16T10:30:00
```

## Data Collection Notes

### Authentication Requirements
- User must be logged into MyFitnessPal in their browser
- Uses browser_cookie3 library to extract authentication cookies
- No username/password required in configuration
- Supports Chrome, Firefox, Safari browsers

### Data Availability
- Historical data: Limited by MyFitnessPal account history
- Real-time updates: Available same day
- Missing days: Returns 0 values for all nutrients
- Private diaries: Requires account to be set to public or logged-in access

### Rate Limiting
- Built-in delays: 2 seconds every 5 requests
- Recommended batch size: 30 days maximum
- Daily updates: Fetch last 7 days with smart caching

### Privacy Protection
- Raw meal data is not stored (only daily totals)
- No individual food items tracked
- Location/timing data excluded
- Only nutritional summaries preserved

## Integration Points

### Cache Management
- **File**: `data/myfitnesspal/nutrition_data.csv`
- **Metadata**: `data/myfitnesspal/metadata.json`
- **Update Strategy**: Incremental (only missing/recent days)
- **Retention**: Unlimited (historical data preserved)

### Export Integration
- Merges with other fitness data in `export_for_llm.py`
- Provides macro analysis capabilities
- Supports trend analysis across date ranges
- Compatible with existing data processing pipeline

### Error Handling
- Authentication failures: Clear browser instructions
- Missing data: Graceful fallback to zero values
- Network issues: Retry logic with exponential backoff
- Invalid dates: Skip and continue processing

## Expected Use Cases

1. **Daily Macro Tracking**: Monitor protein, carbs, fat intake
2. **Calorie Balance**: Compare intake vs. activity expenditure
3. **Nutrition Trends**: Weekly/monthly macro ratio analysis
4. **Deficit/Surplus Tracking**: Weight management insights
5. **Micronutrient Analysis**: Vitamin/mineral adequacy assessment