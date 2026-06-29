#!/usr/bin/env python3
import os
import hashlib
import argparse
from pathlib import Path

def calculate_md5(file_path):
    """
    Computes the MD5 checksum of a file by reading it in chunks.
    """
    hash_md5 = hashlib.md5()
    try:
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(4096), b""):
                hash_md5.update(chunk)
        return hash_md5.hexdigest()
    except Exception as e:
        print(f"[ERROR] Failed to compute MD5 for {file_path}: {e}")
        return None

def generate_manifest(target_dir, output_filename="CollectionManifest.txt", dry_run=False):
    target_path = Path(target_dir).resolve()
    if not target_path.is_dir():
        print(f"[ERROR] Target directory does not exist: {target_path}")
        return

    output_path = target_path / output_filename
    print(f"Generating manifest for directory: {target_path}")
    print(f"Output file: {output_path}")

    manifest_entries = []
    
    # Traverse directory recursively
    for dirpath, dirnames, filenames in os.walk(target_path):
        # Exclude hidden directories (like .git)
        dirnames[:] = [d for d in dirnames if not d.startswith('.')]
        
        for filename in filenames:
            # Exclude .DS_Store, other dotfiles, and the manifest itself
            if filename == '.DS_Store' or filename.startswith('.'):
                continue
            if filename == output_filename:
                continue

            full_file_path = Path(dirpath) / filename
            # Compute relative path from the target directory
            relative_path = full_file_path.relative_to(target_path)
            
            manifest_entries.append((full_file_path, relative_path))

    # Sort files by relative path for consistency
    manifest_entries.sort(key=lambda x: x[1])

    if not manifest_entries:
        print("No files found to checksum.")
        return

    print(f"Found {len(manifest_entries)} files to process.")
    
    output_lines = []
    for full_path, rel_path in manifest_entries:
        if dry_run:
            print(f"[DRY-RUN] Would checksum: {rel_path}")
            continue
            
        md5_hash = calculate_md5(full_path)
        if md5_hash:
            # Standard BSD format: <md5> <file> (single space separator)
            line = f"{md5_hash} {rel_path}"
            output_lines.append(line)
            print(f"[OK] Checksummed: {rel_path} → {md5_hash}")

    if not dry_run:
        try:
            with open(output_path, "w", encoding="utf-8") as f:
                f.write("\n".join(output_lines) + "\n")
            print(f"\n[SUCCESS] Manifest written to {output_path}")
        except Exception as e:
            print(f"[ERROR] Failed to write manifest file: {e}")

def main():
    parser = argparse.ArgumentParser(
        description="Recursively generate MD5 checksums for all files in a directory and write to a manifest file."
    )
    parser.add_argument(
        "-d", "--dir",
        default=".",
        help="Directory to scan and generate manifest for (default: current directory)."
    )
    parser.add_argument(
        "-o", "--out",
        default="CollectionManifest.txt",
        help="Name of the output manifest file (default: CollectionManifest.txt)."
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="List files that would be checksummed without calculating hashes or writing the manifest."
    )

    args = parser.parse_args()
    generate_manifest(args.dir, args.out, args.dry_run)

if __name__ == "__main__":
    main()
