# Apple Health Analytics Backend

Backend service for uploading, analyzing, and visualizing Apple Health data.

## Features

- Upload Apple Health data archives (ZIP format)
- Automatically extract and parse export.xml files
- Parse all available health record types
- Aggregate data by day, week, month, and year
- Generate trend analysis charts
- Provide RESTful API interface
- Multi-user data isolation
- Automatic data cleanup (specify retention period)
- Privacy protection (no user accounts required)

## Technology Stack

- FastAPI (Web framework)
- Pandas (Data processing)
- Matplotlib (Data visualization)
- XML (Data parsing)
- Threading (Concurrent processing)

## Privacy Protection and Data Isolation

This service adopts a no-account model to protect user privacy:

1. **Unique Task Identifier**: Each upload generates a globally unique task ID
2. **Data Isolation**: Each task's data is stored in a separate directory
3. **Automatic Cleanup**: Users can specify data retention time, automatically deleted after expiration
4. **No User Tracking**: No user identity information is stored, users only need to keep the task ID

## Installation and Running

### 1. System Requirements
- Python 3.7+
- pip package manager

### 2. Install Dependencies
```bash
# Clone project and enter project directory
cd health-analytics-backend

# Create virtual environment (recommended)
python -m venv venv

# Activate virtual environment
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 3. Run Service
```bash
# Method 1: Run directly with uvicorn
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

# Method 2: Use run.py script
python run.py
```

### 4. Access API Documentation
```
http://localhost:8000/docs
```

## API Endpoints

### 1. Upload Health Data
```
POST /api/upload
```
Upload Apple Health data archive.

**Request Parameters:**
- file: ZIP format Apple Health export file
- retention_hours: Data retention time (hours), default 24 hours, maximum 168 hours (7 days)

**Response:**
```json
{
  "task_id": "550e8400-e29b-41d4-a716-446655440000",
  "message": "File uploaded and extracted successfully, data will be automatically deleted after 24 hours"
}
```

### 2. Get Record Types
```
GET /api/record-types/{task_id}
```
Get list of available health record types.

**Path Parameters:**
- task_id: Task ID returned when uploading file

**Response:**
```json
{
  "record_types": [
    "HKQuantityTypeIdentifierStepCount",
    "HKQuantityTypeIdentifierHeartRate",
    "HKQuantityTypeIdentifierDistanceWalkingRunning",
    ...
  ]
}
```

### 3. Analyze Data
```
POST /api/analyze
```
Analyze specified record type data.

**Request Body:**
```json
{
  "task_id": "550e8400-e29b-41d4-a716-446655440000",
  "record_type": "HKQuantityTypeIdentifierStepCount",
  "aggregation_method": "sum"
}
```

**Response:**
```json
{
  "task_id": "550e8400-e29b-41d4-a716-446655440000",
  "record_type": "HKQuantityTypeIdentifierStepCount",
  "csv_url": "/static/csv/stepcount_data_550e8400-e29b-41d4-a716-446655440000.csv",
  "plot_url": "/static/plot/stepcount_plot_550e8400-e29b-41d4-a716-446655440000.png",
  "summary": {
    "date_range": "2023-01-01 to 2023-12-31",
    "total_days": 365,
    "total_value": 5475000.0,
    "average_per_day": 15000.0,
    "maximum_value": 25000.0,
    "maximum_date": "2023-05-20",
    "minimum_value": 1000.0,
    "minimum_date": "2023-01-15"
  }
}
```

## Directory Structure

```
health-analytics-backend/
├── app/                 # Main application directory
│   ├── __init__.py
│   ├── main.py         # FastAPI application entry point
│   ├── config.py       # Configuration file
│   ├── models/         # Data models
│   │   ├── __init__.py
│   │   └── schemas.py  # Pydantic models
│   ├── api/            # API routes
│   │   ├── __init__.py
│   │   └── routes.py   # API route definitions
│   ├── services/       # Business logic layer
│   │   ├── __init__.py
│   │   └── health_analyzer.py  # Health data analysis service
│   ├── utils/          # Utility functions
│   │   ├── __init__.py
│   │   ├── file_utils.py       # File processing utilities
│   │   └── task_manager.py     # Task manager
├── uploads/            # Upload file storage directory
├── outputs/            # Processing result storage directory
├── requirements.txt    # Dependency packages
├── run.py             # Application startup script
└── README.md          # Project documentation
```

## Usage Flow

1. **Export Apple Health Data**:
   - Open Health app on iPhone
   - Tap profile icon in top right → "Health Data" → "Export Health Data"
   - Save the generated ZIP file

2. **Upload Data**:
   - Call `/api/upload` endpoint to upload ZIP file
   - Optionally specify data retention time (default 24 hours)
   - Record the returned `task_id`

3. **Select Analysis Type**:
   - Call `/api/record-types/{task_id}` to get available record types
   - Select record type of interest

4. **Perform Analysis**:
   - Call `/api/analyze` endpoint to perform data analysis
   - Get download links for CSV data and trend charts

5. **View Results**:
   - Download CSV file to view detailed data
   - View trend chart to understand health data patterns

## Data Privacy and Security

1. **No Account Mode**: No registration required, each upload is an independent session
2. **Unique Identifier**: Each upload generates a unique task ID as the sole credential to access data
3. **Automatic Cleanup**: Data is automatically deleted after specified time, leaving no trace
4. **Data Isolation**: Each task's data is completely isolated and does not affect each other
5. **Transmission Security**: HTTPS protocol is recommended in production environment

## Aggregation Methods

- **sum**: Sum (suitable for cumulative data like steps, distance)
- **mean**: Average (suitable for measurement data like heart rate, weight)
- **max**: Maximum (suitable for data where peaks need attention, like blood pressure)
- **min**: Minimum (suitable for data where minimum values need attention)
- **last**: Last value (suitable for data where only the latest value is needed, like weight)

## Visualization Explanation

The generated trend chart contains four levels of information:
1. **Daily Data Points** (light blue dots): Show original data distribution
2. **Weekly Average Line** (blue line): Show short-term trends
3. **Monthly Average Line** (green line): Show medium-term trends
4. **Yearly Average Line** (red line): Show long-term trends (displayed only when data exceeds one year)

This multi-level visualization helps users better understand health data pattern changes.