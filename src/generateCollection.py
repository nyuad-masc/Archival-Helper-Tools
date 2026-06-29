#!/usr/bin/env python3
import os
import re
import shutil
import argparse
from pathlib import Path
import pandas as pd

def resolve_source_path(source_str, data_root):
    """
    Intelligently resolves the source path of a file under the data_root directory.
    - If the path exists as-is, returns it.
    - If relative, joins with data_root.
    - If absolute and doesn't exist, extracts components (such as the date directory)
      and searches for them under data_root.
    """
    src_obj = Path(source_str)
    
    # 1. If path exists as-is, return it resolved
    if src_obj.exists():
        return src_obj.resolve()
        
    # 2. If path is relative, resolve it under data_root
    if not src_obj.is_absolute():
        return (Path(data_root) / src_obj).resolve()
        
    # 3. If absolute but doesn't exist, scan components
    parts = list(src_obj.parts)
    if parts and parts[0] == '/':
        parts = parts[1:]
        
    # Match standard Date folder patterns (e.g. 22-03-15 or 2022-03-15)
    date_pattern = re.compile(r'^\d{2,4}-\d{2}-\d{2}$')
    date_idx = -1
    for idx, part in enumerate(parts):
        if date_pattern.match(part):
            date_idx = idx
            break
            
    if date_idx != -1:
        # Try matching from the date component onwards (e.g., 22-03-15/01/Boom.wav)
        sub_path = Path(*parts[date_idx:])
        candidate = Path(data_root) / sub_path
        if candidate.exists():
            return candidate.resolve()
            
    # General right-to-left component matching fallback
    for i in range(len(parts)):
        sub_path = Path(*parts[i:])
        candidate = Path(data_root) / sub_path
        if candidate.exists():
            return candidate.resolve()
            
    # Try finding the filename directly under data_root
    candidate = Path(data_root) / src_obj.name
    if candidate.exists():
        return candidate.resolve()
        
    # Fallback path if it doesn't exist (returns best-effort path mapping)
    if date_idx != -1:
        return (Path(data_root) / Path(*parts[date_idx:])).resolve()
    return (Path(data_root) / src_obj.name).resolve()

def resolve_dest_folder(dest_folder_str, dest_root):
    """
    Intelligently maps the destination folder under the dest_root submission directory.
    - If relative, joins with dest_root.
    - If absolute, extracts sub-paths (usually starting with the date folder e.g., 2022-03-15/_S)
      and joins them with dest_root.
    """
    dest_obj = Path(dest_folder_str)
    
    # 1. If relative, join with dest_root
    if not dest_obj.is_absolute():
        return (Path(dest_root) / dest_obj).resolve()
        
    # 2. If absolute, map to dest_root based on sub-directories
    parts = list(dest_obj.parts)
    if parts and parts[0] == '/':
        parts = parts[1:]
        
    # Locate the date directory (e.g. 2022-03-15)
    date_pattern = re.compile(r'^\d{2,4}-\d{2}-\d{2}$')
    date_idx = -1
    for idx, part in enumerate(parts):
        if date_pattern.match(part):
            date_idx = idx
            break
            
    if date_idx != -1:
        sub_path = Path(*parts[date_idx:])
        return (Path(dest_root) / sub_path).resolve()
        
    # Fallback to the last two folders (e.g., 2022-03-15/_S)
    if len(parts) >= 2:
        return (Path(dest_root) / Path(*parts[-2:])).resolve()
        
    return (Path(dest_root) / dest_obj.name).resolve()

def copy_and_rename_files(csv_path, data_root=None, dest_root=None, dry_run=False):
    # Read CSV into DataFrame
    try:
        df = pd.read_csv(csv_path)
    except Exception as e:
        print(f"[ERROR] Failed to read CSV file: {csv_path}\n{e}")
        return

    # Check required columns exist
    required_columns = ['path', 'destination_folder', 'destination_name']
    for col in required_columns:
        if col not in df.columns:
            print(f"[ERROR] Missing required column in CSV: '{col}'")
            return

    # Infer default data root from the directory containing the CSV file
    if not data_root:
        data_root = str(Path(csv_path).resolve().parent)
        print(f"[INFO] Inferred data-root: {data_root}")
        
    # Infer default destination root by appending '-ToSubmit' to data root name
    if not dest_root:
        data_root_path = Path(data_root).resolve()
        dest_root = str(data_root_path.parent / (data_root_path.name + "-ToSubmit"))
        print(f"[INFO] Inferred dest-root: {dest_root}")

    copied_count = 0
    failed_count = 0
    skipped_count = 0

    for index, row in df.iterrows():
        source_raw = str(row['path'])
        dest_folder_raw = str(row['destination_folder'])
        dest_name = str(row['destination_name'])

        # Resolve paths intelligently
        source_path = resolve_source_path(source_raw, data_root)
        dest_folder = resolve_dest_folder(dest_folder_raw, dest_root)

        if not source_path.is_file():
            print(f"[WARNING] Skipping missing file: {source_raw} (attempted resolution: {source_path})")
            skipped_count += 1
            continue

        extension = source_path.suffix

        # Ensure destination folder exists
        if not dry_run:
            os.makedirs(dest_folder, exist_ok=True)

        # Build full destination path
        dest_path = dest_folder / (dest_name + extension)

        if dry_run:
            print(f"[DRY-RUN] Would copy: {source_path} → {dest_path}")
            copied_count += 1
        else:
            try:
                shutil.copy2(source_path, dest_path)
                print(f"[OK] Copied: {source_path} → {dest_path}")
                copied_count += 1
            except Exception as e:
                print(f"[ERROR] Failed to copy {source_path} → {dest_path}\n{e}")
                failed_count += 1

    print(f"\n--- Summary ---\n"
          f"Successfully copied: {copied_count}\n"
          f"Failed: {failed_count}\n"
          f"Skipped (missing source): {skipped_count}")

def main():
    parser = argparse.ArgumentParser(description="Copy and organize files into the archival collection directory structure based on a metadata CSV.")
    parser.add_argument("-c", "--csv", required=True, help="Path to the metadata CSV file containing file mappings.")
    parser.add_argument("-d", "--data-root", help="Root directory containing source files (default: parent directory of CSV file).")
    parser.add_argument("-r", "--dest-root", help="Root directory for the destination output folder (default: data-root + '-ToSubmit').")
    parser.add_argument("--dry-run", action="store_true", help="Perform a dry run without copying any files.")

    args = parser.parse_args()

    copy_and_rename_files(
        csv_path=args.csv,
        data_root=args.data_root,
        dest_root=args.dest_root,
        dry_run=args.dry_run
    )

if __name__ == "__main__":
    main()
