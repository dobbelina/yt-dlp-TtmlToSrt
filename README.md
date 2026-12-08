# yt-dlp-TtmlToSrt

A yt-dlp postprocessor plugin that converts TTML subtitles to SRT.
It is mainly for TTML inside fragmented MP4 (DASH `stpp`), which
FFmpeg can't convert, and tolerates some truncated XML.

## Installation
Place `stpp.py` next to yt-dlp.exe in this folder structure:

    yt-dlp-plugins/TtmlToSrt/yt_dlp_plugins/postprocessor/stpp.py

Run `yt-dlp -v` and check that `TtmlToSrtPP` is listed among the plugins.

## Usage
    yt-dlp --write-subs --sub-langs en --skip-download --use-postprocessor TtmlToSrt:when=before_dl URL

To embed the subtitles in the video:

    yt-dlp --write-subs --sub-langs en --embed-subs --merge-output-format mp4 --use-postprocessor TtmlToSrt:when=before_dl URL

Replace `en` with the language you want, for example `sv`. Use `yt-dlp --list-subs URL` to see what's available.

Don't add `--convert-subs`, as it sends the file to FFmpeg, which can't read MP4-wrapped TTML.

## Limitations
- Text subtitles only; styling and positioning are dropped
- Each `<p>` needs its own `begin` and `end`
- Times must count from the start of the video
- Tested on a limited number of streams
- Download here: [TtmlToSrt.zip](https://github.com/dobbelina/yt-dlp-TtmlToSrt/releases/download/v.1/TtmlToSrt.zip)

This repository contains a plugin package for [yt-dlp](https://github.com/yt-dlp/yt-dlp#readme). 

See [yt-dlp plugins](https://github.com/yt-dlp/yt-dlp#plugins) for more details.
