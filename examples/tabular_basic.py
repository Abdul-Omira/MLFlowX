from __future__ import annotations

"""Minimal tabular example using scikit-learn if available.

Runs a simple pipeline: load -> split -> train -> eval
"""

from mlflowx.core import Node, DAG, Pipeline, LocalExecutor
from mlflowx.tracking import Experiment


def load_data(_):
    try:
        from sklearn.datasets import load_iris
    except Exception:  # pragma: no cover
        raise SystemExit("scikit-learn is required for this example")
    data = load_iris()
    return {"X": data.data, "y": data.target}


def split(inputs):
    from sklearn.model_selection import train_test_split

    X_train, X_test, y_train, y_test = train_test_split(
        inputs["X"], inputs["y"], test_size=0.2, random_state=42
    )
    return {"X_train": X_train, "X_test": X_test, "y_train": y_train, "y_test": y_test}


def train(inputs):
    from sklearn.linear_model import LogisticRegression

    clf = LogisticRegression(max_iter=1000)
    clf.fit(inputs["X_train"], inputs["y_train"])
    return {"model": clf}


def evaluate(inputs):
    from sklearn.metrics import accuracy_score

    preds = inputs["model"].predict(inputs["X_test"])
    acc = accuracy_score(inputs["y_test"], preds)
    return {"accuracy": float(acc)}


def main():
    dag = DAG()
    dag.add_node(Node("load", load_data))
    dag.add_node(Node("split", split))
    dag.add_node(Node("train", train))
    dag.add_node(Node("eval", evaluate))
    dag.add_edge("load", "split")
    dag.add_edge("split", "train")
    dag.add_edge("train", "eval")

    pipe = Pipeline(dag)
    result = LocalExecutor(pipe).run({})

    exp = Experiment("tabular_basic")
    with exp.run() as r:
        r.log_metric("accuracy", result["accuracy"])
        print({"accuracy": result["accuracy"], "run_id": r.run_id})


if __name__ == "__main__":
    main()

