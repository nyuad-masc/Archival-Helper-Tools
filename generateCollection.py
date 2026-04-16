import os
import shutil
import pandas as pd

def copy_and_rename_files(csv_path):
    # Read CSV into DataFrame
    df = pd.read_csv(csv_path)

    # Check required columns exist
    required_columns = ['path', 'destination_folder', 'destination_name']
    for col in required_columns:
        if col not in df.columns:
            raise ValueError(f"Missing required column: '{col}'")

    for index, row in df.iterrows():
        source_path = row['path']
        dest_folder = row['destination_folder']
        dest_name = row['destination_name']

        if not os.path.isfile(source_path):
            print(f"[WARNING] Skipping missing file: {source_path}")
            continue

        _, extension = os.path.splitext(source_path)

        # Ensure destination folder exists
        os.makedirs(dest_folder, exist_ok=True)

        # Build full destination path
        dest_path = os.path.join(dest_folder, dest_name + extension)

        try:
            shutil.copy2(source_path, dest_path)
            print(f"[OK] Copied: {source_path} → {dest_path}")
        except Exception as e:
            print(f"[ERROR] Failed to copy {source_path} → {dest_path}\n{e}")

if __name__ == "__main__":
    csv_file = "audioTestWithData.csv"  # Change this to your CSV path
    copy_and_rename_files(csv_file)