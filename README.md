# WMV → MP4 Converter

Simple desktop GUI that converts WMV (and similar) videos to MP4 using ffmpeg.

## Requirements

- Python 3.10+
- [ffmpeg](https://ffmpeg.org/) on your PATH

macOS (Homebrew):

```bash
brew install ffmpeg
```

## Run

```bash
python3 converter.py
```

1. Click **Browse…** and pick a `.wmv` file  
2. Confirm or change the output `.mp4` path  
3. Click **Convert**

Uses H.264 video + AAC audio (`libx264` / `aac`) for broad playback compatibility.
