# Quick sanity check — confirms all libraries are installed correctly
import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestClassifier
import joblib
import matplotlib
import seaborn as sns

print("pandas version:", pd.__version__)
print("numpy version:", np.__version__)
print("scikit-learn ✓")
print("joblib ✓")
print("matplotlib version:", matplotlib.__version__)
print("seaborn version:", sns.__version__)
print("\n✅ All libraries installed correctly. Ready to build.")python ml_training/test_setup.py