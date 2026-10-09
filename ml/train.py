import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, confusion_matrix
import joblib

# Step 1: Load cleaned data
data = pd.read_csv("data/processed/news_dataset.csv")

# Step 2: Split into features (X) and labels (y)
X = data["content"]
y = data["label"]

# Step 3: Train/test split (80/20)
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42, stratify=y
)

# Step 4: Convert text to TF-IDF vectors
# fit_transform on train (learns vocabulary + weights from training data only)
# transform on test (reuses the same vocabulary — test set must NOT influence vectorizer)
vectorizer = TfidfVectorizer(max_features=5000, stop_words="english")
X_train_tfidf = vectorizer.fit_transform(X_train)
X_test_tfidf = vectorizer.transform(X_test)

# Step 5: Train Logistic Regression
model = LogisticRegression(max_iter=1000)
model.fit(X_train_tfidf, y_train)

# Step 6: Predict on test set
y_pred = model.predict(X_test_tfidf)

# Step 7: Evaluate
print("Accuracy:", accuracy_score(y_test, y_pred))
print("Precision:", precision_score(y_test, y_pred))
print("Recall:", recall_score(y_test, y_pred))
print("F1 Score:", f1_score(y_test, y_pred))
print("Confusion Matrix:")
print(confusion_matrix(y_test, y_pred))

# Step 8: Save model and vectorizer for later use in the API
joblib.dump(model, "ml/model/logistic_model.pkl")
joblib.dump(vectorizer, "ml/model/tfidf_vectorizer.pkl")
print("Model and vectorizer saved.")
