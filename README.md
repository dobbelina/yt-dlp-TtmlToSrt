# yt-dlp-TtmlToSrt

A yt-dlp postprocessor plugin that converts TTML subtitles to SRT.
It is mainly for TTML inside fragmented MP4 (DASH `stpp`), which
FFmpeg can't convert, and tolerates some truncated XML.

## Installation
Place the files next to yt-dlp.exe like this:

    yt-dlp-plugins/TtmlToSrt/yt_dlp_plugins/postprocessor/stpp.py

## Usage
    yt-dlp --write-subs --sub-langs sv --use-postprocessor TtmlToSrt:when=before_dl URL

## Limitations
- Text subtitles only; styling and positioning are dropped
- Each `<p>` needs its own `begin` and `end`
- Times must count from the start of the video
- Tested on a limited number of streams
