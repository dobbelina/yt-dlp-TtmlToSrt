# yt-dlp-TtmlToSrt

A yt-dlp postprocessor plugin that converts TTML subtitles to SRT.
It is mainly for TTML inside fragmented MP4 (DASH `stpp`), which
FFmpeg can't convert, and tolerates some truncated XML.

## Installation
Extract the zip file folder next to yt-dlp.exe in this folder structure:

    yt-dlp-plugins/TtmlToSrt/yt_dlp_plugins/postprocessor/stpp.py

Run `yt-dlp -v` and check that `TtmlToSrtPP` is listed among the plugins.

## Usage
    yt-dlp --write-subs --sub-langs en --skip-download --use-postprocessor TtmlToSrt:when=before_dl URL

To embed the subtitles in the video:

    yt-dlp --write-subs --sub-langs en --embed-subs --merge-output-format mp4 --use-postprocessor TtmlToSrt:when=before_dl URL

Replace `en` with the language you want, for example `sv`. Use `yt-dlp --list-subs URL` to see what's available.

Don't add `--convert-subs`, as it sends the file to FFmpeg, which can't read MP4-wrapped TTML.

## Limitations  
* **Text subtitles only:** Styling, colors, and screen positioning are omitted.
* **Explicit cue timing required:** Each `<p>` tag requires a `begin` attribute alongside either `end`, `dur`, or `frameRateMultiplier` support.
* **Video-relative timestamps:** Timestamps must be relative to the start of the video (`00:00:00`).
* **Limited stream testing:** Tested on a selection of DASH `stpp` streams.

Download here: [TtmlToSrt.zip](https://github.com/dobbelina/yt-dlp-TtmlToSrt/releases/download/v.1/TtmlToSrt.zip)

This repository contains a plugin package for [yt-dlp](https://github.com/yt-dlp/yt-dlp#readme). 

See [yt-dlp plugins](https://github.com/yt-dlp/yt-dlp#plugins) for more details.
