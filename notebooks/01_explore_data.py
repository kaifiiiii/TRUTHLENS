import pandas as pd

fake = pd.read_csv("data/raw/Fake.csv")
real = pd.read_csv("data/raw/True.csv")

print("Fake shape:", fake.shape)
print("Real shape:", real.shape)
print("Columns:", fake.columns.tolist())
print(fake.head(2))

print(fake['subject'].value_counts())
print(fake.duplicated().sum(), real.duplicated().sum())
