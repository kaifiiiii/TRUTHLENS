import pandas as pd

# Load raw data
fake = pd.read_csv("data/raw/Fake.csv")
real = pd.read_csv("data/raw/True.csv")

# Step 1: Add label column
# 0 = fake, 1 = real
fake["label"] = 0
real["label"] = 1

# Step 2: Combine text fields into a single feature
# We combine title + text so the model sees both the headline and body
fake["content"] = fake["title"] + " " + fake["text"]
real["content"] = real["title"] + " " + real["text"]

# Step 3: Keep only what we need for modeling
fake_clean = fake[["content", "label"]]
real_clean = real[["content", "label"]]

# Step 4: Combine into one DataFrame
data = pd.concat([fake_clean, real_clean], ignore_index=True)

# Step 5: Remove exact duplicate rows
before = data.shape[0]
data = data.drop_duplicates(subset=["content"])
after = data.shape[0]
print(f"Removed {before - after} duplicate rows")

# Step 6: Remove rows with missing content
data = data.dropna(subset=["content"])

# Step 7: Shuffle the dataset
data = data.sample(frac=1, random_state=42).reset_index(drop=True)

# Step 8: Save processed data
data.to_csv("data/processed/news_dataset.csv", index=False)

print("Final dataset shape:", data.shape)
print(data["label"].value_counts())
print(data.head(3))
