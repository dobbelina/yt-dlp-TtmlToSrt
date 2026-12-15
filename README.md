# yt-dlp-TtmlToSrt

A `yt-dlp` postprocessor plugin that converts TTML subtitles—mainly TTML inside fragmented MP4 (DASH `stpp`), as well as standalone `.ttml` and `.dfxp`—to `.srt`.

It tolerates truncated XML across MP4 segments, merges split cues across segment borders, and supports UTF-8/UTF-16, `frameRate`/`tickRate` settings, and `<body>`/`<div>` time offsets.

## Installation

Extract the zip file next to `yt-dlp.exe` in this folder structure:

    yt-dlp-plugins/TtmlToSrt/yt_dlp_plugins/postprocessor/stpp.py

*(Alternatively, place the `TtmlToSrt/` folder inside `~/.config/yt-dlp/plugins/` on Linux/macOS or `%APPDATA%\yt-dlp\plugins\` on Windows.)*

Run `yt-dlp -v` and check that `TtmlToSrtPP` is listed among the plugins.

## Download video and convert subtitles to SRT

Use `:when=before_dl` so the plugin runs before video downloads and before `yt-dlp`'s built-in FFmpeg subtitle converter:

    yt-dlp --write-subs --use-postprocessor TtmlToSrt:when=before_dl URL

## Download and convert subtitles only (`--skip-download`)

    yt-dlp --skip-download --write-subs --use-postprocessor TtmlToSrt:when=before_dl URL

## Convert subtitles to another format (e.g. `.vtt` or `.ass`) via FFmpeg

    yt-dlp --write-subs --convert-subs vtt --use-postprocessor TtmlToSrt:when=before_dl URL

## Download video and embed converted subtitles

    yt-dlp --write-subs --embed-subs --use-postprocessor TtmlToSrt:when=before_dl URL

## Limitations

* **Text subtitles only:** Styling, colors, and screen positioning are omitted, and image-based TTML (`smpte:image`) is not supported.
* **Explicit cue timing required:** Each `<p>` tag requires a `begin` attribute alongside either `end` or `dur`.
* **Video-relative timestamps:** Timestamps must be relative to the start of the video (`00:00:00`).
* **Limited stream testing:** Tested on a selection of DASH `stpp` streams.

Download here: [TtmlToSrt.zip](https://github.com/dobbelina/yt-dlp-TtmlToSrt/releases/download/v.1/TtmlToSrt.zip)

This repository contains a plugin package for [yt-dlp](https://github.com/yt-dlp/yt-dlp#readme).

See [yt-dlp plugins](https://github.com/yt-dlp/yt-dlp#plugins) for more details.
