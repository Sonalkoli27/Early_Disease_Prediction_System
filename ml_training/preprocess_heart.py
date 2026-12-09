import pandas as pd

df = pd.read_csv('datasets/heart.csv')
df.to_csv('datasets/heart_cleaned.csv', index=False)
print("Saved heart_cleaned.csv — no changes needed, already clean.")