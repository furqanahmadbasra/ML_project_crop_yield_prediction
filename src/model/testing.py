"""
Evaluate all trained models on the test set
Location: src/model/evaluate_test.py
Run from root directory: python src/model/evaluate_test.py

This version:
- Assumes same folder structure as train_models.py
- Uses the same models/ directory
- Overwrites / extends training outputs
"""

import pandas as pd
import numpy as np
import pickle
import json
from pathlib import Path
import warnings
warnings.filterwarnings('ignore')

from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score, median_absolute_error


class TestSetEvaluator:
    def __init__(self):
        # SAME ROOT LOGIC AS train_models.py
        self.project_root = Path(__file__).parent.parent.parent
        self.models_dir = self.project_root / 'models'
        self.artifacts_dir = self.project_root / 'data' / 'processed' / 'preprocessing_artifacts'

        # Reuse same error_analysis folder
        self.error_analysis_dir = self.models_dir / 'error_analysis'
        self.error_analysis_dir.mkdir(exist_ok=True, parents=True)

        print(f"Project root: {self.project_root}")
        print(f"Models directory: {self.models_dir}")
        print(f"Artifacts directory: {self.artifacts_dir}")

    # ------------------------------------------------------------------
    def load_test_data(self):
        print("\n" + "=" * 70)
        print("LOADING TEST DATA")
        print("=" * 70)

        with open(self.artifacts_dir / 'X_test.pkl', 'rb') as f:
            X_test = pickle.load(f)
        with open(self.artifacts_dir / 'y_test.pkl', 'rb') as f:
            y_test = pickle.load(f)

        print(f"  ✓ X_test shape: {X_test.shape}")
        print(f"  ✓ y_test shape: {y_test.shape}")

        return X_test, y_test

    # ------------------------------------------------------------------
    def load_models(self):
        print("\n" + "=" * 70)
        print("LOADING TRAINED MODELS")
        print("=" * 70)

        model_files = list(self.models_dir.glob('*.pkl'))
        models = {}

        if not model_files:
            raise FileNotFoundError("No trained models found. Run train_models.py first.")

        for model_file in model_files:
            model_name = model_file.stem.replace('_', ' ').title()
            try:
                with open(model_file, 'rb') as f:
                    model = pickle.load(f)
                models[model_name] = model
                print(f"  ✓ Loaded: {model_name}")
            except ModuleNotFoundError as e:
                print(f"  ⚠ Skipped {model_name} (missing dependency: {e.name})")
            except Exception as e:
                print(f"  ✗ Failed to load {model_name}: {e}")

        print(f"\nTotal models loaded: {len(models)}")
        return models


    # ------------------------------------------------------------------
    def evaluate_model(self, y_true, y_pred):
        y_true = np.array(y_true)
        y_pred = np.array(y_pred)

        rmse = np.sqrt(mean_squared_error(y_true, y_pred))
        mae = mean_absolute_error(y_true, y_pred)
        r2 = r2_score(y_true, y_pred)
        medae = median_absolute_error(y_true, y_pred)

        mask = y_true != 0
        mape = np.mean(np.abs((y_true[mask] - y_pred[mask]) / y_true[mask])) * 100 if mask.any() else np.nan

        pct_errors = np.abs((y_true - y_pred) / (y_true + 1e-6))
        within_10 = np.mean(pct_errors <= 0.10) * 100

        bias = np.mean(y_pred - y_true)

        return {
            'R²': r2,
            'RMSE': rmse,
            'MAE': mae,
            'MedAE': medae,
            'MAPE (%)': mape,
            'Bias': bias,
            'Within 10%': within_10
        }

    # ------------------------------------------------------------------
    def error_analysis(self, model_name, y_true, y_pred):
        y_true = np.array(y_true)
        y_pred = np.array(y_pred)

        errors = y_pred - y_true
        pct_errors = np.abs(errors / (y_true + 1e-6)) * 100

        top_idx = np.argsort(-pct_errors)[:10]

        print(f"\nERROR ANALYSIS (TEST): {model_name}")

        summary = {
            'dataset': 'test',
            'mean_absolute_error': float(np.mean(np.abs(errors))),
            'median_absolute_error': float(np.median(np.abs(errors))),
            'mean_absolute_percent_error': float(np.mean(pct_errors)),
            'max_absolute_percent_error': float(np.max(pct_errors)),
        }

        ranges = [(0,10),(10,20),(20,50),(50,100),(100,np.inf)]
        distribution = []
        for low, high in ranges:
            count = np.sum((pct_errors >= low) & (pct_errors < high if high < np.inf else pct_errors >= low))
            distribution.append({
                'range': f"{low}-{high if high < np.inf else '+'}%",
                'count': int(count),
                'percentage': float(count / len(y_true) * 100)
            })

        output = {
            'model': model_name,
            'summary': summary,
            'top_10_errors': [
                {
                    'true': float(y_true[i]),
                    'pred': float(y_pred[i]),
                    'percent_error': float(pct_errors[i])
                } for i in top_idx
            ],
            'distribution': distribution
        }

        out_file = self.error_analysis_dir / f"{model_name.replace(' ', '_').lower()}_test.json"
        with open(out_file, 'w') as f:
            json.dump(output, f, indent=2)

        print(f"  ✓ Saved test error analysis → {out_file}")

    # ------------------------------------------------------------------
    def run(self):
        X_test, y_test = self.load_test_data()
        models = self.load_models()

        results = []

        print("\n" + "=" * 70)
        print("TEST SET EVALUATION")
        print("=" * 70)

        for name, model in models.items():
            print(f"\nEvaluating {name}")
            y_pred = model.predict(X_test)

            metrics = self.evaluate_model(y_test, y_pred)
            metrics['Model'] = name
            results.append(metrics)

            print(f"  R²={metrics['R²']:.4f}, RMSE={metrics['RMSE']:.2f}, MAE={metrics['MAE']:.2f}")

            self.error_analysis(name, y_test, y_pred)

        df = pd.DataFrame(results).sort_values('R²', ascending=False)

        # OVERWRITE / EXTEND TRAIN OUTPUTS
        csv_path = self.models_dir / 'test_set_results.csv'
        json_path = self.models_dir / 'test_set_results.json'

        df.to_csv(csv_path, index=False)
        df.to_json(json_path, orient='records', indent=2)

        print("\n" + "=" * 70)
        print("FINAL TEST RESULTS")
        print("=" * 70)
        print(df.to_string(index=False))

        print(f"\n✓ Saved test results to:")
        print(f"  {csv_path}")
        print(f"  {json_path}")

        return df


# ------------------------------------------------------------------
if __name__ == "__main__":
    print("=" * 70)
    print("TEST SET EVALUATION (ALIGNED WITH TRAINING PIPELINE)")
    print("=" * 70)

    evaluator = TestSetEvaluator()
    evaluator.run()

    print("\n✅ Test evaluation complete!")
