import numpy as np

data = np.random.randint(1, 100, size=(4, 5))

print("Generated Data:")
print(data)

print("\nOverall Statistics:")
print("Mean:", np.mean(data))
print("Max:", np.max(data))
print("Min:", np.min(data))
print("Sum:", np.sum(data))

print("\nRow-wise Statistics:")
print("Row Sums:", np.sum(data, axis=1))
print("Row Means:", np.mean(data, axis=1))

print("\nColumn-wise Statistics:")
print("Column Sums:", np.sum(data, axis=0))
print("Column Means:", np.mean(data, axis=0))