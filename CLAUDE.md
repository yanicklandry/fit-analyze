# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is a personal fitness data analysis tool designed to collect, store, and analyze fitness data from multiple sources with built-in privacy protection. The primary focus is on data collection and structured analysis rather than recommendations, with the goal of creating comprehensive datasets for LLM-based insights.

## Architecture

The codebase follows a data-centric modular structure:

- `main.py`: Entry point for analysis and basic insights
- `export_for_llm.py`: Creates unified CSV exports for LLM analysis
- `update_data.py`: (Planned) Data collection and update workflows
- `src/data_processor.py`: Core data processing with privacy protection

### Current Data Sources
- **Weight/Body Composition**: FitIndex scale data (`data/FitIndex/Measurement Data.csv`)
- **Workouts**: FitNotes app exports (`data/FitNotes/FitNotes_Export_*.csv`) 
- **Activity**: Google Fit daily metrics (`data/Takeout/Fit/Daily activity metrics/*.csv`)
- **Real-time Activity**: Garmin Connect API integration (steps, calories, heart rate)

### Planned Data Sources (Priority Order)
1. **Nutrition**: MyFitnessPal API (calories, macros, meal timing)
2. **Body Composition**: Smart scale integration (body fat %, muscle mass)
3. **Sleep**: Apple Health, Garmin, or Fitbit (duration, quality, REM)
4. **Recovery**: HRV, stress levels, subjective wellness scores
5. **Manual Measurements**: Waist, chest, arms (monthly tracking)

### Privacy Protection
The system automatically:
- Removes GPS coordinates and location data
- Anonymizes detailed body composition data
- Aggregates data to daily summaries to reduce granular tracking

## Development Setup

### Dependencies
This project uses pipenv for dependency management. Core dependencies include:
- `pandas`, `numpy` for data processing
- `matplotlib`, `seaborn` for visualization
- `scikit-learn` for analysis
- `python-dateutil` for date handling
- `garminconnect` for Garmin Watch integration
- `python-dotenv` for environment variable management

### Commands
```bash
# Install dependencies
pipenv install

# Setup Garmin Connect integration
cp .env.example .env
# Edit .env with your Garmin credentials

# DATA UPDATE WORKFLOW (run first)
# Update Garmin data (smart caching - only fetches missing/recent days)
pipenv run python update_data.py --source garmin --days 30

# Fill all historical gaps (smart bulk update - only fetches missing dates)
pipenv run python update_data.py --source garmin --fill-gaps --days 365

# Force refresh all data (ignores cache)
pipenv run python update_data.py --source garmin --days 30 --force

# Update FitNotes data (guided manual export + auto-download)
pipenv run python update_data.py --source fitnotes

# Update FitNotes data (auto mode - no prompts)
pipenv run python update_data.py --source fitnotes --auto

# Check cache status
pipenv run python update_data.py --info

# ANALYSIS WORKFLOW
# Export data for LLM analysis (uses cached data)
pipenv run python export_for_llm.py --days 90

# Run basic analysis (for testing)
pipenv run python main.py

# Development environment
pipenv shell
```

### Data Setup
The tool expects data files in the `data/` directory structure:
```
data/
├── FitIndex/
│   └── Measurement Data.csv
├── FitNotes/
│   └── FitNotes_Export_*.csv
└── Takeout/
    └── Fit/
        └── Daily activity metrics/
            └── *.csv
```

The `data/` directory is gitignored for privacy protection.

**Garmin Connect Integration**: When Garmin credentials are provided via `.env` file or command line, the tool automatically fetches the last 30 days of activity data including steps, calories, distance, and activity minutes. This data takes priority over Google Fit data when both are available.

### Environment Variables Setup
Create a `.env` file (gitignored for security) with your Garmin credentials:
```
GARMIN_USERNAME=your_garmin_username
GARMIN_PASSWORD=your_garmin_password
```

## Key Design Patterns

- **Data-centric approach**: Focus on comprehensive data collection over analysis
- **Privacy-first design**: All processors include built-in data anonymization
- **Modular data processing**: Each data source has its own processing method
- **Local storage priority**: Files over databases for simplicity and privacy
- **LLM-ready exports**: Structured CSV outputs for external analysis
- **Error resilience**: Data processing continues even if individual files are missing or corrupted
- **Data source prioritization**: Real-time APIs (Garmin) prioritized over static exports

## Recommended Data Collection Workflow

### Daily Update Workflow
1. **Update Garmin data**: `python update_data.py --source garmin --days 7`
   - Smart caching: only fetches missing days and recent data
   - Older data is preserved (won't change)
   - Today + yesterday always refreshed (data can update)

2. **Update FitNotes data**: `python update_data.py --source fitnotes`
   - Guided export process from phone app
   - Auto-downloads latest file from Google Drive
   - Keeps only the most recent export file

### Weekly Deep Dive
1. **Extended data sync**: `python update_data.py --source garmin --days 30`
2. **Export for analysis**: `python export_for_llm.py --days 30`
3. **LLM analysis**: Send CSV to Claude/GPT for insights
4. **Manual input**: Body measurements, subjective metrics

### Monthly Analysis
1. **Full data export**: `python export_for_llm.py --days 90`
2. **Trend identification**: Weight, strength, consistency patterns  
3. **Goal adjustment**: Based on data-driven insights
4. **Cache maintenance**: Check `--info` for data completeness

### Data Storage Structure
```
data/                      # Raw fitness data (gitignored)
├── FitIndex/             # Weight measurements
├── FitNotes/             # Workout exports  
├── Takeout/              # Google Fit data
└── garmin/               # Cached Garmin API data ✨
    ├── garmin_data.csv   # Daily activity cache
    └── metadata.json     # Cache info & timestamps

out/                       # Export outputs (gitignored)
├── fitness_data_for_llm.csv  # Main LLM analysis file
├── monthly_summaries/         # Historical exports
└── reports/                   # Generated insights
```