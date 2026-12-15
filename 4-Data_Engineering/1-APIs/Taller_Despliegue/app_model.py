
import os
import pickle
from pathlib import Path

import numpy as np
import pandas as pd

from flask import Flask, request, jsonify

from sklearn.model_selection import train_test_split
from sklearn.metrics import (
    mean_squared_error,
    mean_absolute_percentage_error
)
from sklearn.linear_model import Lasso


# --------------------------------------------------
# 1. CONFIGURACIÓN
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
MODEL_PATH = BASE_DIR / "ad_model.pkl"

app = Flask(__name__)


# --------------------------------------------------
# 2. ENDPOINT HOME
# --------------------------------------------------

@app.route("/", methods=["GET"])
def hello():
    return "Bienvenido a mi API del modelo advertising"


# --------------------------------------------------
# 3. ENDPOINT PREDICT
# --------------------------------------------------

@app.route("/api/v1/predict", methods=["GET"])
def predict():

    with open(MODEL_PATH, "rb") as file:
        model = pickle.load(file)

    tv = request.args.get("tv")
    radio = request.args.get("radio")
    newspaper = request.args.get("newspaper")

    print(tv, radio, newspaper)

    if tv is None or radio is None or newspaper is None:
        return "Args empty, the data are not enough to predict", 400

    try:
        prediction = model.predict([[
            float(tv),
            float(radio),
            float(newspaper)
        ]])

    except ValueError:
        return jsonify({"error": "Los valores deben ser numéricos"}), 400

    return jsonify({
        "predictions": float(prediction[0])
    })


# --------------------------------------------------
# 4. ENDPOINT RETRAIN
# --------------------------------------------------

@app.route("/api/v1/retrain/", methods=["GET"])
def retrain():

    new_data_path = DATA_DIR / "Advertising_new.csv"

    if new_data_path.exists():

        data = pd.read_csv(new_data_path)

        X_train, X_test, y_train, y_test = train_test_split(
            data.drop(columns=["sales"]),
            data["sales"],
            test_size=0.20,
            random_state=42
        )

        model = Lasso(alpha=6000)

        model.fit(X_train, y_train)

        predictions = model.predict(X_test)

        rmse = np.sqrt(
            mean_squared_error(y_test, predictions)
        )

        mape = mean_absolute_percentage_error(
            y_test, predictions
        )

        model.fit(
            data.drop(columns=["sales"]),
            data["sales"]
        )

        with open(MODEL_PATH, "wb") as file:
            pickle.dump(model, file)

        return (
            f"Model retrained. "
            f"New evaluation metric RMSE: {rmse}, "
            f"MAPE: {mape}"
        )

    else:
        return "<h2>New data for retrain NOT FOUND. Nothing done!</h2>"


# --------------------------------------------------
# 5. ARRANCAR SERVIDOR
# --------------------------------------------------

if __name__ == "__main__":
    app.run(debug=True)
