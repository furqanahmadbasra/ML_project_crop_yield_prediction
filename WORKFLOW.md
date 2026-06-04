# Crop Yield Prediction Project Workflow & Tech Stack

This document outlines the complete workflow, technologies, and tools used to build the Crop Yield Prediction system.

## 1. Technologies and Tools Used

### Data Collection & Data Sources
- **USDA NASS:** Used for collecting historical agricultural crop yield data.
- **Climate Data Sources:** Used to gather temperature, precipitation, and growing degree days information.

### Data Processing & Machine Learning
- **Language:** Python 3.8+
- **Data Manipulation:** `pandas`, `numpy`
- **Preprocessing:** `scikit-learn` (`StandardScaler`, `RobustScaler`, `LabelEncoder`)
- **Machine Learning Models:**
  - *Classical ML:* `scikit-learn` (Linear/Ridge Regression, Decision Trees, KNN, SVR, Random Forest, Gradient Boosting, Ensembles)
  - *Advanced ML:* `xgboost`, `lightgbm`, `catboost`
- **Serialization:** `pickle` (for saving trained models and preprocessing artifacts)

### Backend (REST API)
- **Framework:** Flask (`flask`)
- **Middleware:** Flask-CORS (`flask-cors`) for handling Cross-Origin Resource Sharing.
- **Architecture:** Serves endpoints for single predictions, regional predictions, and fetching model metrics.

### Frontend (Web Dashboard)
- **Environment:** Node.js 16+
- **Framework:** React 19 (`react`, `react-dom`)
- **Routing:** React Router (`react-router-dom`)
- **Data Visualization:** Chart.js with React wrapper (`chart.js`, `react-chartjs-2`) for displaying model metrics and feature importance.

---

## 2. Complete Project Workflow

The project follows a structured end-to-end Machine Learning lifecycle, from raw data to a deployed interactive dashboard.

### Step 1: Data Collection & Assembly
Raw agricultural yield data and climate/soil data are gathered and compiled into a single dataset (`master_yield_dataset.csv`).

### Step 2: Data Preprocessing & Feature Engineering
*(Run via `src/preprocess_data.py`)*
- **Cleaning:** Removes missing values and irrelevant columns.
- **Feature Engineering:** Creates 13 new composite features across 4 categories:
  - *Temporal:* Time trends (e.g., Years since start)
  - *Climate:* Temperature-precipitation interactions, moisture stress, etc.
  - *Soil:* Soil quality score, loam index.
  - *Geographic:* Latitude/Longitude non-linear transformations.
- **Data Splitting:** A temporal split is applied (training on past years, validating/testing on future years) to prevent data leakage.
- **Scaling & Encoding:** Applies label encoders for categorical features (Crop, State, County) and robust/standard scalers for numerical features. Saves these as `.pkl` artifacts.

### Step 3: Model Training
*(Run via `src/model/train_models.py`)*
- Over 17 different models (baselines, classical ML, and advanced boosting algorithms) are trained on the processed dataset.
- Models are evaluated based on metrics like R², RMSE, and MAE.
- The trained `.pkl` models and evaluation metrics are saved to the `models/` directory.

### Step 4: Synchronization to Production
*(Run via `sync_models_to_api.py`)*
- This step bridges the data science environment and the software engineering environment.
- It copies the best trained models and necessary preprocessing artifacts (scalers, encoders) from the data/models folders directly into the `api/artifacts/` folder so the backend can access them.

### Step 5: Backend API Serving
*(Run via `api/app.py`)*
- The Flask application loads the saved `.pkl` artifacts and models into memory.
- It exposes REST endpoints such as:
  - `POST /predict`: Takes raw user input, applies the exact same feature engineering and scaling as Step 2, and returns a yield prediction.
  - `POST /predict-regional`: Runs batch predictions for all crops in a selected region.
  - `GET /metrics`: Returns evaluation metrics to populate frontend charts.

### Step 6: Frontend Visualization
*(Run via `cd client && npm start`)*
- The React application provides an interactive UI for users to:
  - View model performance comparisons on the metrics page (rendered with Chart.js).
  - Select inputs (Crop, State, County) and dynamically switch between models (e.g., XGBoost vs. Random Forest).
  - Send inputs to the Flask API and display the predicted crop yield to the end user.
