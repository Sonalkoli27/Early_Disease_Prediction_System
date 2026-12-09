import pandas as pd

df = pd.read_csv('datasets/breast_cancer.csv')

print("Shape before cleaning:", df.shape)

df = df.drop(columns=['id', 'Unnamed: 32'])

df['diagnosis'] = df['diagnosis'].map({'M': 1, 'B': 0})

print("Shape after cleaning:", df.shape)
print("\nTarget distribution after encoding:\n", df['diagnosis'].value_counts())
print("\nMissing values check:\n", df.isnull().sum().sum())

df.to_csv('datasets/breast_cancer_cleaned.csv', index=False)
print("\nSaved breast_cancer_cleaned.csv")