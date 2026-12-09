import html
import re

from yt_dlp.postprocessor.common import PostProcessor
from yt_dlp.utils import replace_extension


def seconds(value, fps, tick_rate):
    m = re.fullmatch(r'(\d+):(\d\d):(\d\d(?:\.\d+)?)(?::(\d+))?', value)
    if m:
        h, mi, s, frames = m.groups()
        return int(h) * 3600 + int(mi) * 60 + float(s) + int(frames or 0) / fps
    m = re.fullmatch(r'([\d.]+)(ms|h|m|s|f|t)', value)
    if not m:
        raise ValueError(f'Unknown TTML time: {value}')
    unit = {'h': 3600, 'm': 60, 's': 1, 'ms': 0.001, 'f': 1 / fps, 't': 1 / tick_rate}
    return float(m[1]) * unit[m[2]]


def parse(data):
    # Read each <p> on its own: some segments hold truncated XML documents
    doc = data.decode('utf-8', 'replace')

    def setting(name, default):
        m = re.search(name + r'=(["\'])([\d.]+)\1', doc)
        return float(m[2]) if m else default

    fps, tick_rate = setting('frameRate', 25), setting('tickRate', 1)
    mult = re.search(r'frameRateMultiplier=(["\'])(\d+)\s+(\d+)\1', doc)
    if mult:
        fps *= int(mult[2]) / int(mult[3])

    cues, complete, bad = [], 0, 0
    pattern = r'<((?:[\w-]+:)?p)(\s[^<>]*)(?<!/)>((?:(?!<(?:[\w-]+:)?p[\s>]).)*?)</\1\s*>'
    for m in re.finditer(pattern, doc, re.S):
        complete += 1
        times = {k: v for k, _, v in re.findall(r'\b(begin|end|dur)=(["\'])(.*?)\2', m[2])}
        if 'begin' not in times or ('end' not in times and 'dur' not in times):
            continue
        text = re.sub(r'\s+', ' ', m[3])
        text = re.sub(r'<(?:[\w-]+:)?br\b[^>]*>', '\n', text)
        text = html.unescape(re.sub(r'<[^>]*>', '', text))
        text = '\n'.join(filter(None, (x.strip() for x in text.split('\n'))))
        if text:
            try:
                start = seconds(times['begin'], fps, tick_rate)
                end = (seconds(times['end'], fps, tick_rate)
                       if 'end' in times
                       else start + seconds(times['dur'], fps, tick_rate))
                cues.append((start, end, text))
            except (ValueError, ZeroDivisionError):
                bad += 1

    opened = len(re.findall(r'<(?:[\w-]+:)?p\s[^<>]*\bbegin=(["\'])[^<>]*(?<!/)>', doc))
    skipped = max(opened - complete, 0) + bad
    # Join cues that were repeated or split across segment borders
    merged, last = [], {}
    for start, end, text in sorted(cues):
        cue = last.get(text)
        if cue and start <= cue[1] + 0.05:
            cue[1] = max(cue[1], end)
        else:
            last[text] = [start, end, text]
            merged.append(last[text])
    return merged, skipped


def stamp(t):
    s, ms = divmod(round(t * 1000), 1000)
    return f'{s // 3600:02}:{s // 60 % 60:02}:{s % 60:02},{ms:03}'


class TtmlToSrtPP(PostProcessor):
    def run(self, info):
        old_files = []
        subs = info.get('requested_subtitles') or {}
        for lang, sub in list(subs.items()):
            path = sub.get('filepath')
            if not path or sub.get('ext') not in ('mp4', 'ttml', 'dfxp'):
                continue
            new_path = replace_extension(path, 'srt', sub['ext'])
            try:
                with open(path, 'rb') as f:
                    cues, skipped = parse(f.read())
                if skipped:
                    self.report_warning(f'{lang}: {skipped} incomplete or unreadable line(s) skipped '
                                        '(another segment may contain a complete copy)')
                if not cues:
                    raise ValueError('No text TTML cues found')
                with open(new_path, 'w', encoding='utf-8') as f:
                    for i, (start, end, text) in enumerate(cues, 1):
                        f.write(f'{i}\n{stamp(start)} --> {stamp(end)}\n{text}\n\n')
            except Exception as e:
                self.report_warning(f'{lang}: could not convert {path}: {e}')
                del subs[lang]  # keep the file, but don't try to embed it
                continue
            self.to_screen(f'{lang}: wrote {len(cues)} cues to {new_path}')
            moves = info.get('__files_to_move', {})
            if path in moves:
                moves[new_path] = replace_extension(moves.pop(path), 'srt', sub['ext'])
            sub.update(ext='srt', filepath=new_path)
            old_files.append(path)
        return old_files, info