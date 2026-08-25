from __future__ import annotations

"""Simple text classification example using scikit-learn if available."""

def main():
    try:
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.metrics import accuracy_score
        from sklearn.model_selection import train_test_split
        from sklearn.pipeline import make_pipeline
        from sklearn.svm import LinearSVC
    except Exception:
        raise SystemExit("scikit-learn is required for this example")

    texts = [
        "I love this", "this is great", "awesome work", "fantastic result",
        "I hate this", "this is bad", "terrible work", "awful result",
    ]
    y = [1, 1, 1, 1, 0, 0, 0, 0]

    X_train, X_test, y_train, y_test = train_test_split(texts, y, test_size=0.25, random_state=42)
    clf = make_pipeline(TfidfVectorizer(), LinearSVC())
    clf.fit(X_train, y_train)
    acc = accuracy_score(y_test, clf.predict(X_test))
    print({"accuracy": float(acc)})


if __name__ == "__main__":
    main()

