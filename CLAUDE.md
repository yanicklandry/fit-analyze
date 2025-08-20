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

### Commands
```bash
# Install dependencies
pipenv install

# Run the analysis
pipenv run python main.py

# Enter virtual environment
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

## Key Design Patterns

- **Privacy-first approach**: All processors include built-in data anonymization
- **Modular data processing**: Each data source has its own processing method
- **Health-focused analysis**: BMI calculations and health categorization align with medical standards
- **Personalized recommendations**: Analysis targets specific demographics and goals (43-year-old, health + attractiveness focus)