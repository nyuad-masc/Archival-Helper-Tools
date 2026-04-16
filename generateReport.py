import os
import csv
from mutagen import File as MediaFile
from pathlib import Path
import datetime
import pandas as pd
import numpy as np
import soundfile as sf
import ffmpeg
import exifread

def getAudioMetaData(filePath):
    probe = ffmpeg.probe(filePath)
    stream = probe['streams'][0]
    if stream['channels'] == 16:
        print(stream['channels'])
    meta = {
            'duration': stream.get('duration', 0),
            'sample_rate': int(stream.get('sample_rate', 0)),
            'channels': int(stream.get('channels', 0)),
            'codec': stream.get('codec_long_name', 0),
            'bits_per_sample': int(stream.get('bits_per_sample', 0)),
            'bit_rate': float(stream.get('bit_rate', 0))/1e6
            }
    return meta

def getVideoMetaData(filePath):
    probe = ffmpeg.probe(filePath)
    video_streams = [s for s in probe['streams'] if s['codec_type'] == 'video']
    audio_streams = [s for s in probe['streams'] if s['codec_type'] == 'audio']
    vstream = video_streams[0]
    astream = audio_streams[0]
    meta = {'type': 'Video',
            'duration': float(vstream.get('duration', 0)),
            'width': int(vstream.get('width')),
            'height': int(vstream.get('height')),
            'frame_rate': float(vstream.get('avg_frame_rate', 0)),
            'video_codec': vstream.get('codec_name', 0),
            'video_bit_rate': float(vstream.get('bit_rate', 0))/1e6,
            'sample_rate': int(astream.get('sample_rate', 0)),
            'channels': int(astream.get('channels', 0)),
            'codec': astream.get('codec_long_name', 0),
            'bits_per_sample': int(astream.get('bits_per_sample', 0)),
            'audio_bit_rate': float(astream.get('bit_rate', 0))/1e6
            }
    return meta

def getPhotoMetaData(filePath):
    probe = ffmpeg.probe(filePath)
    stream = probe['streams'][0]
    meta = {'type': 'Video',
        'codec': stream.get('codec_long_name', 0)
        }
    return meta

path = '/Users/MaSC/Documents/CurrentProjects/ForRebecca/MHF_2022'
files_list = []
excluded_extensions = ['.csv', '.py', '.sh', '.txt', '.m']
audio_extensions = ['.wav', '.aif', '.aiff', '.mp3', '.m4a']
video_extensions = ['.mov', '.MOV', '.mp4']
photo_extensions = ['.JPG', '.jpg', '.png', '.NEF']

for dirpath, dirnames, filenames in os.walk(path):
    dirnames[:] = [d for d in dirnames if not d.startswith('.')]
    for file in filenames:
        if file == '.DS_Store': continue
        full_path = Path(dirpath) / file
        if full_path.suffix in excluded_extensions: continue
        files_list.append({
            'filename': str(file),
            'path': str(full_path),
            'size': round(os.path.getsize(full_path)/1e6, 2),
            'ext': full_path.suffix,
            'creation': datetime.datetime.fromtimestamp(full_path.stat().st_ctime),
            'modification': datetime.datetime.fromtimestamp(full_path.stat().st_mtime)
        })
    
df = pd.DataFrame(files_list)
df_audio = df[df['ext'].isin(audio_extensions)]
df_video = df[df['ext'].isin(video_extensions)]
df_photo = df[df['ext'].isin(photo_extensions)]

df_audio_meta = df_audio['path'].apply(getAudioMetaData).apply(pd.Series)
df_video_meta = df_video['path'].apply(getVideoMetaData).apply(pd.Series)
df_photo_meta = df_photo['path'].apply(getPhotoMetaData).apply(pd.Series)

df_audio = pd.concat([df_audio, df_audio_meta], axis=1)
df_video = pd.concat([df_video, df_video_meta], axis=1)
df_photo = pd.concat([df_photo, df_photo_meta], axis=1)

df_audio.to_csv("audioTest.csv")
df_video.to_csv("videoTest.csv")
df_photo.to_csv("photoTest.csv")

print("DONE")