# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is a personal fitness data analysis tool designed to analyze fitness data from multiple sources (FitIndex weight scale, FitNotes workout app, Google Takeout fitness data) with built-in privacy protection. The tool provides health assessments and personalized fitness recommendations for a 43-year-old user focused on both health and attractiveness goals.

## Architecture

The codebase follows a simple modular structure:

- `main.py`: Entry point that orchestrates the analysis workflow and user interface
- `src/data_processor.py`: Core functionality with two main classes:
  - `PrivacyProtectedProcessor`: Handles data loading from multiple sources with privacy anonymization
  - `FitnessAnalyzer`: Performs health analysis and generates personalized recommendations

### Data Sources
- **FitIndex**: Weight and BMI measurements (`data/FitIndex/Measurement Data.csv`)
- **FitNotes**: Workout history (`data/FitNotes/FitNotes_Export_*.csv`) 
- **Google Fit**: Daily activity metrics from Google Takeout (`data/Takeout/Fit/Daily activity metrics/*.csv`)
- **Garmin Connect**: Live step count and activity data via API (requires credentials)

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

# Run the analysis
pipenv run python main.py

# Setup Garmin Connect integration (recommended)
cp .env.example .env
# Edit .env with your Garmin credentials

# Alternative: Run with command line credentials
pipenv run python main.py <garmin_username> <garmin_password>

# Enter virtual environment for development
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

- **Privacy-first approach**: All processors include built-in data anonymization
- **Modular data processing**: Each data source has its own processing method
- **Health-focused analysis**: BMI calculations and health categorization align with medical standards
- **Personalized recommendations**: Analysis targets specific demographics and goals (43-year-old, health + attractiveness focus)
- **Error resilience**: Data processing continues even if individual files are missing or corrupted
- **Data source prioritization**: Garmin data takes precedence over Google Fit when both are available

## Data Flow Architecture

The application follows this processing workflow:
1. **PrivacyProtectedProcessor** loads and anonymizes data from all sources
2. **FitnessAnalyzer** performs health assessments using the processed data
3. Main orchestration in `main.py` coordinates the workflow and presents results

### Error Handling Patterns
- Missing data files are handled gracefully (empty DataFrames returned)
- Individual file processing failures don't stop the entire analysis
- Garmin API connection issues fall back to local data sources
- All user-facing errors include actionable guidance