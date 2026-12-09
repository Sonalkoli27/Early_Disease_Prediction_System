import pandas as pd
import numpy as np

df = pd.read_csv('datasets/diabetes.csv')

cols_with_hidden_zeros = ['Glucose', 'BloodPressure', 'SkinThickness', 'Insulin', 'BMI']

print("Missing values BEFORE fixing hidden zeros:")
print((df[cols_with_hidden_zeros] == 0).sum())

df[cols_with_hidden_zeros] = df[cols_with_hidden_zeros].replace(0, np.nan)

print("\nMissing values AFTER replacing 0 with NaN:")
print(df.isnull().sum())

for col in cols_with_hidden_zeros:
    df[col] = df[col].fillna(df[col].median())

print("\nMissing values AFTER imputation (should be all 0):")
print(df.isnull().sum())

df.to_csv('datasets/diabetes_cleaned.csv', index=False)
print("\nSaved diabetes_cleaned.csv")