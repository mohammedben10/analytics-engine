import pandas as pd
import numpy as np

np.random.seed(42)
n = 100_000
df = pd.DataFrame({
    "product_id": np.random.randint(1, 50, n),
    "sale_amount": np.random.uniform(5, 500, n).round(2),
    "region": np.random.choice(["North", "South", "East", "West"], n),
})
df.to_csv("sales.csv", index=False)

products_ref = pd.DataFrame({
    "product_id": range(1, 50),
    "category": np.random.choice(["Electronics", "Clothing", "Food", "Toys"], 49),
})
products_ref.to_csv("products_ref.csv", index=False)