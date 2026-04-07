import pandas as pd
import shutil
import json
import os

absolute_path = r'c:\Users\harle\OneDrive\Desktop\dumpgaurd1234\dumpgaurd\dumpguard dataset1.xlsx'
temp_path = r'c:\Users\harle\OneDrive\Desktop\dumpgaurd1234\dumpgaurd\temp_dataset.xlsx'

try:
    # Copy to avoid "Permission Denied" if file is open in Excel
    shutil.copy2(absolute_path, temp_path)
    df = pd.read_excel(temp_path)
    if 'Date of recording the image' in df.columns:
        df['Date of recording the image'] = df['Date of recording the image'].astype(str)
    # Print the first 20 records as JSON
    print(df.head(20).to_json(orient='records'))
except Exception as e:
    print(f"Error: {e}")
finally:
    if os.path.exists(temp_path):
        os.remove(temp_path)
