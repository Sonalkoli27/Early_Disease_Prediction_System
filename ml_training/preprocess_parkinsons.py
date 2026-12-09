import pandas as pd

df = pd.read_csv('datasets/parkinsons.csv')

print("Shape BEFORE dropping name column:", df.shape)

df = df.drop(columns=['name'])

print("Shape AFTER dropping name column:", df.shape)
print("\nColumns now:", df.columns.tolist())

df.to_csv('datasets/parkinsons_cleaned.csv', index=False)
print("\nSaved parkinsons_cleaned.csv")