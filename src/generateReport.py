#!/usr/bin/env python3
import os
import argparse
import datetime
from pathlib import Path
import pandas as pd
import ffmpeg
import exifread

def getAudioMetaData(filePath):
    """
    Extracts audio metadata using ffmpeg.probe.
    """
    meta = {
        'duration': 0.0,
        'sample_rate': 0,
        'channels': 0,
        'codec': 'Unknown',
        'bits_per_sample': 0,
        'bit_rate': 0.0
    }
    try:
        probe = ffmpeg.probe(filePath)
        audio_streams = [s for s in probe['streams'] if s['codec_type'] == 'audio']
        if audio_streams:
            stream = audio_streams[0]
            meta['duration'] = float(stream.get('duration', probe.get('format', {}).get('duration', 0)))
            meta['sample_rate'] = int(stream.get('sample_rate', 0))
            meta['channels'] = int(stream.get('channels', 0))
            meta['codec'] = stream.get('codec_long_name', stream.get('codec_name', 'Unknown'))
            meta['bits_per_sample'] = int(stream.get('bits_per_sample', 0))
            
            # Convert bit_rate from bps to Mbps
            br = stream.get('bit_rate') or probe.get('format', {}).get('bit_rate')
            if br:
                meta['bit_rate'] = float(br) / 1e6
    except Exception as e:
        print(f"[WARNING] Failed to extract audio metadata for {filePath}: {e}")
    return meta

def getVideoMetaData(filePath):
    """
    Extracts video and embedded audio metadata using ffmpeg.probe.
    """
    meta = {
        'type': 'Video',
        'duration': 0.0,
        'width': 0,
        'height': 0,
        'frame_rate': 0.0,
        'video_codec': 'Unknown',
        'video_bit_rate': 0.0,
        'sample_rate': 0,
        'channels': 0,
        'codec': 'Unknown',
        'bits_per_sample': 0,
        'audio_bit_rate': 0.0
    }
    try:
        probe = ffmpeg.probe(filePath)
        video_streams = [s for s in probe['streams'] if s['codec_type'] == 'video']
        audio_streams = [s for s in probe['streams'] if s['codec_type'] == 'audio']
        
        if video_streams:
            vstream = video_streams[0]
            meta['duration'] = float(vstream.get('duration', probe.get('format', {}).get('duration', 0)))
            meta['width'] = int(vstream.get('width', 0))
            meta['height'] = int(vstream.get('height', 0))
            
            # avg_frame_rate is usually represented as a fraction (e.g. "30000/1001" or "25/1")
            fr = vstream.get('avg_frame_rate', '0/1')
            if '/' in fr:
                num, den = fr.split('/')
                meta['frame_rate'] = float(num) / float(den) if float(den) != 0 else 0.0
            else:
                meta['frame_rate'] = float(fr)
                
            meta['video_codec'] = vstream.get('codec_name', 'Unknown')
            
            vbr = vstream.get('bit_rate')
            if vbr:
                meta['video_bit_rate'] = float(vbr) / 1e6
                
        if audio_streams:
            astream = audio_streams[0]
            meta['sample_rate'] = int(astream.get('sample_rate', 0))
            meta['channels'] = int(astream.get('channels', 0))
            meta['codec'] = astream.get('codec_long_name', astream.get('codec_name', 'Unknown'))
            meta['bits_per_sample'] = int(astream.get('bits_per_sample', 0))
            
            abr = astream.get('bit_rate')
            if abr:
                meta['audio_bit_rate'] = float(abr) / 1e6
    except Exception as e:
        print(f"[WARNING] Failed to extract video metadata for {filePath}: {e}")
    return meta

def getPhotoMetaData(filePath):
    """
    Extracts photo metadata using exifread, falling back to ffmpeg.probe if needed.
    """
    meta = {
        'type': 'Photo',
        'width': 0,
        'height': 0,
        'color_space': 'Unknown',
        'codec': 'Unknown',
        'aperture': 'Unknown',
        'focal_length': 'Unknown',
        'iso': 'Unknown',
        'shutter_speed': 'Unknown'
    }
    
    # Extract codec/format from extension
    suffix = Path(filePath).suffix.lower()
    meta['codec'] = suffix[1:] if suffix.startswith('.') else suffix
    
    try:
        with open(filePath, 'rb') as f:
            tags = exifread.process_file(f, details=False)
            
            # Width and Height
            width_tag = tags.get('EXIF ExifImageWidth') or tags.get('Image ImageWidth')
            if width_tag:
                meta['width'] = int(str(width_tag))
            height_tag = tags.get('EXIF ExifImageLength') or tags.get('Image ImageLength')
            if height_tag:
                meta['height'] = int(str(height_tag))
                
            # ISO
            iso_tag = tags.get('EXIF ISOSpeedRatings') or tags.get('Image ISOSpeedRatings')
            if iso_tag:
                meta['iso'] = str(iso_tag)
                
            # Aperture (F-Number)
            fnum_tag = tags.get('EXIF FNumber') or tags.get('Image FNumber')
            if fnum_tag:
                meta['aperture'] = str(fnum_tag)
                
            # Focal Length
            focal_tag = tags.get('EXIF FocalLength')
            if focal_tag:
                meta['focal_length'] = str(focal_tag)
                
            # Shutter Speed (Exposure Time)
            exposure_tag = tags.get('EXIF ExposureTime')
            if exposure_tag:
                meta['shutter_speed'] = str(exposure_tag)
                
            # Color Space
            colorspace_tag = tags.get('EXIF ColorSpace')
            if colorspace_tag:
                cs_val = str(colorspace_tag)
                if cs_val == '1':
                    meta['color_space'] = 'sRGB'
                elif cs_val == '65535':
                    meta['color_space'] = 'Uncalibrated'
                else:
                    meta['color_space'] = cs_val
    except Exception as e:
        print(f"[WARNING] exifread failed to process {filePath}: {e}")
        
    # Fallback to ffmpeg probe for dimensions if exifread didn't extract them
    if meta['width'] == 0 or meta['height'] == 0:
        try:
            probe = ffmpeg.probe(filePath)
            if 'streams' in probe and len(probe['streams']) > 0:
                stream = probe['streams'][0]
                meta['width'] = int(stream.get('width', 0))
                meta['height'] = int(stream.get('height', 0))
                if meta['codec'] == 'Unknown':
                    meta['codec'] = stream.get('codec_name', 'Unknown')
        except Exception as e:
            pass
            
    return meta

def main():
    parser = argparse.ArgumentParser(description="Extract media files technical metadata into CSV reports.")
    parser.add_argument("-d", "--dir", required=True, help="Directory path to scan recursively for media files.")
    parser.add_argument("-o", "--out-dir", default=".", help="Directory to save the output CSV reports (default: current directory).")
    parser.add_argument("--absolute-paths", action="store_true", help="Store absolute paths in the CSV instead of relative paths.")
    
    args = parser.parse_args()
    
    scan_path = Path(args.dir).resolve()
    out_path = Path(args.out_dir).resolve()
    
    if not scan_path.is_dir():
        print(f"[ERROR] Scan path does not exist or is not a directory: {scan_path}")
        return
        
    os.makedirs(out_path, exist_ok=True)
    
    excluded_extensions = ['.csv', '.py', '.sh', '.txt', '.m']
    audio_extensions = ['.wav', '.aif', '.aiff', '.mp3', '.m4a']
    video_extensions = ['.mov', '.MOV', '.mp4']
    photo_extensions = ['.JPG', '.jpg', '.png', '.NEF']
    
    files_list = []
    
    print(f"Scanning directory: {scan_path}...")
    for dirpath, dirnames, filenames in os.walk(scan_path):
        # Exclude hidden directories (like .git)
        dirnames[:] = [d for d in dirnames if not d.startswith('.')]
        for file in filenames:
            if file == '.DS_Store' or file.startswith('.'):
                continue
            full_path = Path(dirpath) / file
            if full_path.suffix in excluded_extensions:
                continue
                
            try:
                stat_info = full_path.stat()
                # Determine how to write path to CSV (relative by default, or absolute if requested)
                path_repr = str(full_path.relative_to(scan_path)) if not args.absolute_paths else str(full_path)
                
                files_list.append({
                    'filename': str(file),
                    'path': path_repr,
                    'size': round(stat_info.st_size / 1e6, 2),
                    'ext': full_path.suffix,
                    'creation': datetime.datetime.fromtimestamp(stat_info.st_ctime).isoformat(),
                    'modification': datetime.datetime.fromtimestamp(stat_info.st_mtime).isoformat()
                })
            except Exception as e:
                print(f"[WARNING] Failed to gather basic file info for {full_path}: {e}")
                
    if not files_list:
        print("No media files found to process.")
        return
        
    df = pd.DataFrame(files_list)
    df_audio = df[df['ext'].isin(audio_extensions)].copy()
    df_video = df[df['ext'].isin(video_extensions)].copy()
    df_photo = df[df['ext'].isin(photo_extensions)].copy()
    
    print(f"Found {len(df_audio)} audio, {len(df_video)} video, and {len(df_photo)} photo files.")
    
    # Function to resolve the absolute file path for metadata probing
    def resolve_probe_path(p_repr):
        p_obj = Path(p_repr)
        if p_obj.is_absolute():
            return str(p_obj)
        return str(scan_path / p_obj)
    
    if not df_audio.empty:
        print("Processing audio metadata...")
        probe_paths = df_audio['path'].apply(resolve_probe_path)
        audio_meta = probe_paths.apply(getAudioMetaData).apply(pd.Series)
        df_audio = pd.concat([df_audio, audio_meta], axis=1)
        df_audio.to_csv(out_path / "audio_metadata.csv", index=False)
        print(f"Saved audio report to {out_path / 'audio_metadata.csv'}")
        
    if not df_video.empty:
        print("Processing video metadata...")
        probe_paths = df_video['path'].apply(resolve_probe_path)
        video_meta = probe_paths.apply(getVideoMetaData).apply(pd.Series)
        df_video = pd.concat([df_video, video_meta], axis=1)
        df_video.to_csv(out_path / "video_metadata.csv", index=False)
        print(f"Saved video report to {out_path / 'video_metadata.csv'}")
        
    if not df_photo.empty:
        print("Processing photo metadata...")
        probe_paths = df_photo['path'].apply(resolve_probe_path)
        photo_meta = probe_paths.apply(getPhotoMetaData).apply(pd.Series)
        df_photo = pd.concat([df_photo, photo_meta], axis=1)
        df_photo.to_csv(out_path / "photo_metadata.csv", index=False)
        print(f"Saved photo report to {out_path / 'photo_metadata.csv'}")
        
    print("Metadata extraction completed.")

if __name__ == "__main__":
    main()
