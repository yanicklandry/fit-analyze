# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is a personal fitness data analysis tool designed to collect, store, and analyze fitness data from multiple sources with built-in privacy protection. The primary focus is on data collection and structured analysis rather than recommendations, with the goal of creating comprehensive datasets for LLM-based insights.

## Architecture

The codebase follows a data-centric modular structure:

- `main.py`: Entry point for analysis and basic insights
- `export_for_llm.py`: Creates unified CSV exports for LLM analysis
- `update_data.py`: Data collection and update workflows
- `src/data_processor.py`: Core data processing with privacy protection

### Frontend Architecture
- `frontend/`: Next.js React application for data visualization and management
- `frontend/src/app/page.tsx`: Main dashboard with comprehensive fitness tracking
- `frontend/src/app/daily/`: Daily detailed view with workout and nutrition breakdowns
- `frontend/src/app/settings/`: Standalone settings page (legacy)
- **API Integration**: Real-time data updates via FastAPI backend (port 8000)

### Current Data Sources
- **Weight/Body Composition**: FitIndex scale data (`data/FitIndex/Measurement Data.csv`)
- **Workouts**: FitNotes app exports (`data/FitNotes/FitNotes_Export_*.csv`) 
- **Activity**: Google Fit daily metrics (`data/Takeout/Fit/Daily activity metrics/*.csv`)
- **Real-time Activity**: Garmin Connect API integration (steps, calories, heart rate)

### Planned Data Sources (Priority Order)
1. **Nutrition**: MyFitnessPal integration via python-myfitnesspal library (calories, macros, meal timing)
   - Uses browser-cookie authentication (no API key required)
   - Accesses daily nutrition data, measurements, and goals
   - Requires being logged into MyFitnessPal in browser for authentication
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
- `myfitnesspal` for MyFitnessPal nutrition data access

### Commands
```bash
# Install dependencies
pipenv install

# Install development dependencies (testing, linting)
pipenv install --dev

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

# Update FitIndex weight data (auto-detect latest CSV file)
pipenv run python update_data.py --source fitindex --auto

# Update FitNotes data (guided manual export + auto-download from Dropbox/Google Drive)
pipenv run python update_data.py --source fitnotes

# Update FitNotes data (auto mode - no prompts, uses Dropbox or Google Drive)
pipenv run python update_data.py --source fitnotes --auto

# Update MyFitnessPal nutrition data (requires browser login)
pipenv run python update_data.py --source myfitnesspal --days 30

# Check cache status
pipenv run python update_data.py --info

# ANALYSIS WORKFLOW
# Export data for LLM analysis (uses cached data)
pipenv run python export_for_llm.py --days 90

# Run basic analysis (for testing)
pipenv run python main.py

# TESTING WORKFLOW
# Run all tests (Python backend + Next.js frontend + linting)
python run_tests.py

# Run only Python backend tests
pipenv run pytest tests/ -v

# Run Python tests with coverage
pipenv run pytest --cov=src --cov-report=html --cov-report=term

# Run only frontend tests
cd frontend && npm test

# Run frontend tests with coverage
cd frontend && npm run test:coverage

# Run linting
cd frontend && npm run lint

# FRONTEND FEATURES
# Comprehensive Settings Modal (accessible from main dashboard ⚙️ button)
# - Personal Information: Height input
# - Fitness Goals: Weekly workouts, daily calories/protein/carbs/fat targets
# - Data Update: Integrated data source management with real-time updates
#   - Source selection: All, Garmin, MyFitnessPal, FitIndex, FitNotes
#   - Days range: 3, 7, 14, 30, 90 days
#   - "Check Data Status" button for detailed source status
#   - Real-time success/error feedback with timestamps
# - Automatic dashboard refresh after successful updates

# Daily View Features
# - Calendar navigation with date selection
# - Detailed workout breakdowns with sets/reps/weights
# - Meal-by-meal nutrition tracking
# - Coach check-in message generation for copy/paste sharing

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

**MyFitnessPal Integration**: Uses the python-myfitnesspal library to access nutrition data via browser cookie authentication. **You must stay logged into MyFitnessPal in Safari** (or your preferred browser) for this to work. No API keys or credentials needed - authentication is handled automatically through browser cookies.

### MyFitnessPal Setup Instructions
1. **Grant Terminal Permissions** (Required on macOS):
   - Open **System Settings** → **Privacy & Security** → **Full Disk Access**
   - Click the **+** button and add your terminal app:
     - **iTerm2**: Add `/Applications/iTerm.app`
     - **Terminal**: Add `/Applications/Utilities/Terminal.app` 
     - **VSCode**: Add `/Applications/Visual Studio Code.app`
   - **Enable Full Disk Access** for your terminal application
   - **Restart your terminal** after granting permissions

2. **Browser Login**: Open Safari and log into [MyFitnessPal](https://www.myfitnesspal.com)
3. **Keep Session Active**: **Important - Stay logged in to MyFitnessPal in Safari at all times**
4. **Test Connection**: Execute `pipenv run python update_data.py --source myfitnesspal --days 3`
5. **Verify Data**: Check `pipenv run python update_data.py --info`

### Browser Requirements (Confirmed for 2025)
- **Safari**: ✅ Fully supported (recommended for macOS)
- **Chrome**: ✅ Supported (some recent encryption issues on Windows)
- **Firefox**: ✅ Fully supported
- **Edge/Brave/Vivaldi**: ✅ Supported (Chromium-based browsers)

**Critical Authentication Notes**:
- **You must remain logged into MyFitnessPal in your browser**
- The library reads cookies directly from Safari's cookie storage
- Since August 2022, MyFitnessPal blocks direct username/password login (captcha protection)
- If you log out of MyFitnessPal in Safari, the data sync will fail
- Browser cookie authentication is the only available method

**Important Notes**:
- No username/password needed in .env file (MFP_EMAIL and MFP_PASSWORD are deprecated)
- Authentication uses browser cookies automatically via browser_cookie3 library
- **Safari session must stay active** for continuous data access
- Data fetching includes: calories, macros (protein, carbs, fat), vitamins, minerals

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

3. **Update MyFitnessPal data**: `python update_data.py --source myfitnesspal --days 7`
   - Fetches daily nutrition data (calories, macros, meals)
   - Uses browser cookie authentication (login required in browser)
   - Smart caching: only fetches missing/recent days

### Weekly Deep Dive
1. **Extended data sync**: 
   - `python update_data.py --source garmin --days 30`
   - `python update_data.py --source myfitnesspal --days 30`
2. **Export for analysis**: `python export_for_llm.py --days 30`
3. **LLM analysis**: Send CSV to Claude/GPT for insights
4. **Manual input**: Body measurements, subjective metrics

### Monthly Analysis
1. **Full data export**: `python export_for_llm.py --days 90`
2. **Trend identification**: Weight, strength, consistency patterns  
3. **Goal adjustment**: Based on data-driven insights
4. **Cache maintenance**: Check `--info` for data completeness

## MyFitnessPal Integration Workflow

### First-Time Setup
1. **Install dependencies**: `pipenv install` (includes myfitnesspal library)
2. **Grant macOS permissions**: System Settings → Privacy & Security → Full Disk Access → Add `/Applications/iTerm.app` (or your terminal)
3. **Restart Terminal**: Close and reopen Terminal after granting permissions
4. **Login to Safari**: Open Safari and log into [MyFitnessPal.com](https://www.myfitnesspal.com)
5. **Keep Safari session active**: **Do not log out of MyFitnessPal in Safari**
6. **Test connection**: `pipenv run python update_data.py --source myfitnesspal --days 3`
7. **Verify data**: `pipenv run python update_data.py --info`

### Daily Nutrition Tracking
**⚠️ Prerequisites: Ensure you're logged into MyFitnessPal in Safari before running these commands**

```bash
# Morning routine: Sync yesterday's nutrition data
pipenv run python update_data.py --source myfitnesspal --days 7

# Check data completeness
pipenv run python update_data.py --info

# Export with nutrition data for analysis
pipenv run python export_for_llm.py --days 30
```

### Data Available from MyFitnessPal
- **Macronutrients**: Calories, Protein, Carbohydrates, Fat
- **Micronutrients**: Fiber, Sugar, Sodium, Vitamins, Minerals
- **Derived Metrics**: Macro ratios (protein/carb/fat percentages)
- **Calorie Balance**: Intake vs. expenditure calculations

### Troubleshooting MyFitnessPal
1. **"Operation not permitted" Error (macOS)**:
   - **Grant Full Disk Access**: System Settings → Privacy & Security → Full Disk Access
   - **Add YOUR terminal app**: Click + and select:
     - **iTerm2**: `/Applications/iTerm.app`
     - **Terminal**: `/Applications/Utilities/Terminal.app`
     - **VSCode**: `/Applications/Visual Studio Code.app`
   - **Restart your terminal app**: Close and reopen after granting permissions
   - **Check which terminal**: Run `echo $TERM_PROGRAM` to confirm your terminal type
   - **Alternative (Easier)**: Use Chrome instead of Safari - **no permissions needed**
     - Log into MyFitnessPal in Chrome instead of Safari
     - Chrome cookies are accessible without Full Disk Access permissions

2. **Authentication Issues**:
   - **Check Safari login**: Ensure you're logged into MyFitnessPal in Safari
   - **Refresh session**: Visit myfitnesspal.com in Safari and refresh the page
   - **Re-login**: Log out and log back into MyFitnessPal in Safari
   - **Clear Safari cookies**: Safari → Develop → Empty Caches, then re-login
   - **Try different browser**: Chrome or Firefox as alternatives to Safari

2. **No Data Retrieved**:
   - Check if your MyFitnessPal diary is set to public
   - Verify you have logged food for the requested dates
   - Try fetching a smaller date range first

3. **Partial Data**:
   - Some days may have incomplete nutrition logs
   - Zero values indicate no food was logged that day
   - Use `--force` flag to refresh existing data

### Example Analysis Workflows

#### Macro Tracking Analysis
```bash
# Get 2 weeks of nutrition data
pipenv run python update_data.py --source myfitnesspal --days 14

# Export for macro analysis
pipenv run python export_for_llm.py --days 14

# The CSV will include: Protein%, Carb%, Fat%, Fiber, Sugar
# Send to LLM for macro ratio optimization insights
```

#### Calorie Deficit Tracking
```bash
# Sync all data sources for comprehensive analysis
pipenv run python update_data.py --source garmin --days 30
pipenv run python update_data.py --source myfitnesspal --days 30

# Export unified data
pipenv run python export_for_llm.py --days 30

# Analyze CalorieDeficit column for weight loss progress
```

### Data Storage Structure
```
data/                      # Raw fitness data (gitignored)
├── FitIndex/             # Weight measurements
├── FitNotes/             # Workout exports  
├── Takeout/              # Google Fit data
├── garmin/               # Cached Garmin API data ✨
│   ├── garmin_data.csv   # Daily activity cache
│   └── metadata.json     # Cache info & timestamps
└── myfitnesspal/         # Cached MyFitnessPal nutrition data ✨
    ├── nutrition_data.csv # Daily nutrition cache
    └── metadata.json     # Cache info & timestamps

out/                       # Export outputs (gitignored)
├── fitness_data_for_llm.csv  # Main LLM analysis file
├── monthly_summaries/         # Historical exports
└── reports/                   # Generated insights
```