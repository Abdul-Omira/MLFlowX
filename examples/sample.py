from __future__ import annotations

"""Sample functions used by the CLI scaffold created via `mlflowx new-spec`.

Functions:
- load: returns X, y (toy data)
- train: returns a "model" object
- evaluate: returns accuracy float

These are intentionally lightweight and dependency-free so the scaffold runs anywhere.
"""

from typing import Dict, Any


def load(_: Dict[str, Any]) -> Dict[str, Any]:
    # Simple synthetic dataset
    X = [[0.0, 1.0], [1.0, 0.0], [1.0, 1.0], [0.0, 0.0]]
    y = [1, 1, 0, 0]
    return {"X": X, "y": y}


def train(inputs: Dict[str, Any]) -> Dict[str, Any]:
    # Tiny threshold "model" for demonstration
    class DummyModel:
        def __init__(self) -> None:
            self.bias = 0.5

        def predict(self, X):
            return [1 if (row[0] + row[1]) >= self.bias else 0 for row in X]

    return {"model": DummyModel()}


def evaluate(inputs: Dict[str, Any]) -> Dict[str, Any]:
    model = inputs["model"]
    X = inputs["X"]
    y = inputs["y"]
    preds = model.predict(X)
    correct = sum(int(p == t) for p, t in zip(preds, y))
    acc = float(correct) / float(len(y)) if y else 0.0
    return {"accuracy": acc}
