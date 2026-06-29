# Archival Helper Tools

This repository contains Python utilities designed to automate the **Archival-Ready Submission Workflow** developed by the Music and Sound Cultures (MaSC) research group at NYU Abu Dhabi. These scripts bridge the gap between multimodal field recording collections and the procedural ingest requirements of digital preservation repositories (such as the NYUAD Library's Preservica system).

For theoretical background and context, refer to the paper: *From Field to Archive: A Preservation-Centered Workflow for Multimodal Music Collections*.

---

## Workspace Directory Structure

* **`src/`**: Contains core Python utility scripts.
  * **[generateReport.py](src/generateReport.py)**: Extracts technical metadata from media files (audio, video, and photos) and writes them to CSV reports.
  * **[generateCollection.py](src/generateCollection.py)**: Takes a metadata/mapping CSV and organizes master/derivative media files into the structured archival directory layout.
  * **[generateManifest.py](src/generateManifest.py)**: Computes recursive MD5 checksums for files in the submission folder, writing a cross-platform `CollectionManifest.txt`.
* **`examples/`**: Reference configuration and output logs.
  * **`audioTestWithData.csv`**: Sample CSV structure showing how assets map to their destination folders and names.
  * **`manifest-md5.txt`**: A sample checksum manifest output.

---

## Installation

Ensure you have Python 3 and `ffmpeg` installed on your system.

Install the Python dependencies:
```bash
pip install -r requirements.txt
```

---

## Usage Guide

### 1. Media Metadata Extraction (`generateReport.py`)

Scans a directory recursively for audio, video, and image files, parses their technical details, and outputs separate CSV reports: `audio_metadata.csv`, `video_metadata.csv`, and `photo_metadata.csv`.

* **Audio Files**: Duration, sample rate, channels, codec, bits per sample, bit rate.
* **Video Files**: Video codec, dimensions (width, height), frame rate, duration, video bit rate, and embedded audio specs.
* **Photo Files** (using EXIF extraction via `exifread`): Width, height, color space, codec/format, aperture, focal length, ISO, and shutter speed.

**Command:**
```bash
python src/generateReport.py --dir /path/to/raw/field/recordings --out-dir ./metadata_reports
```

* `--dir` / `-d` (Required): The directory path to scan recursively.
* `--out-dir` / `-o` (Optional): The directory to write output CSVs to (default: current directory).

---

### 2. Organize Submissions (`generateCollection.py`)

Reads a metadata mapping CSV (which specifies which source files go to which destination folder and name) and organizes/renames the files into the submission structure.

**Intelligent Path Resolution:**
CSVs can contain absolute paths from other environments (e.g. `/Users/MaSC/Documents/...`). The script automatically resolves them by:
1. Using absolute paths directly if they exist on the current machine.
2. Joining relative paths under the `--data-root` folder.
3. Matching date-based sub-paths (e.g. `22-03-15/01/Boom.wav`) under `--data-root` if absolute paths are missing.

**Smart Defaults:**
* If `--data-root` / `-d` is not specified, it defaults to the parent folder of the input CSV file.
* If `--dest-root` / `-r` is not specified, it defaults to the `--data-root` directory with `-ToSubmit` appended (e.g. if `--data-root` is `/path/to/MHF_2022`, destination root will be `/path/to/MHF_2022-ToSubmit`).

**Command:**
```bash
python src/generateCollection.py \
  --csv examples/audioTestWithData.csv \
  --data-root /Users/juans/Developer/NYU/MaSC/MHF_2022 \
  --dry-run
```

* `--csv` / `-c` (Required): Path to the mapping CSV.
* `--data-root` / `-d` (Optional): Root directory containing source media files.
* `--dest-root` / `-r` (Optional): Root directory for submission folder output.
* `--dry-run` (Optional): Show what files would be copied/renamed without writing changes.

---

### 3. Checksum Manifest Generation (`generateManifest.py`)

Generates recursive MD5 checksums for the finalized archival folder to verify file fixity. It automatically excludes `.DS_Store`, `.git`, and the output manifest file itself from being checksummed.

Outputs a manifest in the standard BSD format (`<md5-hash> <relative-filepath>`), writing a `CollectionManifest.txt` file directly inside the target directory.

**Command:**
```bash
python src/generateManifest.py --dir ./MHF_2022-ToSubmit
```

* `--dir` / `-d` (Optional): The submission folder path to hash (default: current directory).
* `--out` / `-o` (Optional): Name of the generated manifest file (default: `CollectionManifest.txt`).
* `--dry-run` (Optional): List files that would be hashed without calculating checksums or writing the manifest.

---

## License

This project is licensed under the MIT License - see the `LICENSE` file for details.
