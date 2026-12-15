import html
import re

from yt_dlp.postprocessor.common import PostProcessor
from yt_dlp.utils import replace_extension


def seconds(value, fps, tick_rate):
    value = value.strip()
    m = re.fullmatch(r'(\d+):(\d\d):(\d\d(?:\.\d+)?)(?::(\d+))?', value)
    if m:
        h, mi, s, frames = m.groups()
        return int(h) * 3600 + int(mi) * 60 + float(s) + (int(frames) / fps if frames is not None else 0)
    m = re.fullmatch(r'(\d+(?:\.\d+)?|\.\d+)(ms|h|m|s|f|t)', value)
    if not m:
        raise ValueError(f'Unknown TTML time: {value}')
    val, unit = float(m[1]), m[2]
    if unit == 'f':
        return val / fps
    if unit == 't':
        return val / tick_rate
    return val * {'h': 3600, 'm': 60, 's': 1, 'ms': 0.001}[unit]


def _tt_settings(attrs, fps, tick_rate):
    for name in ('frameRate', 'tickRate'):
        m = re.search(r'(?:^|[\s:])' + name + r'=(["\'])([\d.]+)\1', attrs)
        if m:
            try:
                val = float(m[2])
                if name == 'frameRate':
                    fps = val
                else:
                    tick_rate = val
            except ValueError:
                pass
    mult = re.search(r'(?:^|[\s:])frameRateMultiplier=(["\'])(\d+)\s+(\d+)\1', attrs)
    if mult and int(mult[3]) > 0:
        fps *= int(mult[2]) / int(mult[3])
    return fps, tick_rate


def parse(data):
    # Read each <p> on its own: some segments hold truncated XML documents
    if data.startswith((b'\xff\xfe', b'\xfe\xff')):
        doc = data.decode('utf-16', 'replace')
    else:
        doc = data.decode('utf-8', 'replace')

    head = re.split(r'<(?:[\w-]+:)?p[\s>]', doc, 1)[0]
    fps, tick_rate = _tt_settings(head, 25, 1)
    body_begin, div_begins = 0.0, []
    cues, complete, bad = [], 0, 0

    token_re = re.compile(
        r'<((?:[\w-]+:)?p)(\s[^<>]*)(?<!/)>((?:(?!<(?:[\w-]+:)?p[\s>]).)*?)</\1\s*>'
        r'|<(?:[\w-]+:)?(tt|body|div)\b([^<>]*)>'
        r'|</(?:[\w-]+:)?(body|div)\s*>',
        re.S,
    )

    for m in token_re.finditer(doc):
        if m[1]:
            complete += 1
            times = {k: v for k, _, v in re.findall(r'(?:^|\s)(begin|end|dur)=(["\'])(.*?)\2', m[2])}
            if 'begin' not in times or ('end' not in times and 'dur' not in times):
                continue
            text = re.sub(r'\s+', ' ', m[3])
            text = re.sub(r'<(?:[\w-]+:)?br\b[^>]*>', '\n', text)
            text = html.unescape(re.sub(r'<[^>]*>', '', text))
            text = '\n'.join(filter(None, (x.strip() for x in text.split('\n'))))
            if text:
                try:
                    offset = body_begin + sum(div_begins)
                    start = seconds(times['begin'], fps, tick_rate) + offset
                    end = (seconds(times['end'], fps, tick_rate) + offset
                           if 'end' in times
                           else start + seconds(times['dur'], fps, tick_rate))
                    if end < start:
                        bad += 1
                        continue
                    if end <= start or end <= 0:
                        continue
                    cues.append((max(start, 0.0), end, text))
                except (ValueError, ZeroDivisionError):
                    bad += 1
        elif m[4]:
            tag, attrs = m[4], m[5]
            self_closing = attrs.rstrip().endswith('/')
            if tag == 'tt':
                fps, tick_rate = _tt_settings(attrs, 25, 1)
                body_begin, div_begins = 0.0, []
            elif tag == 'body':
                body_begin, div_begins = 0.0, []
                if not self_closing:
                    bm = re.search(r'(?:^|\s)begin=(["\'])(.*?)\1', attrs)
                    if bm:
                        try:
                            body_begin = seconds(bm[2], fps, tick_rate)
                        except (ValueError, ZeroDivisionError):
                            pass
            elif tag == 'div' and not self_closing:
                db = 0.0
                bm = re.search(r'(?:^|\s)begin=(["\'])(.*?)\1', attrs)
                if bm:
                    try:
                        db = seconds(bm[2], fps, tick_rate)
                    except (ValueError, ZeroDivisionError):
                        pass
                div_begins.append(db)
        elif m[6]:
            if m[6] == 'body':
                body_begin, div_begins = 0.0, []
            elif m[6] == 'div' and div_begins:
                div_begins.pop()

    opened = len(re.findall(r'<(?:[\w-]+:)?p(?:\s[^<>]*)?\sbegin=(["\'])[^<>]*(?<!/)>', doc))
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
                    raw = f.read()
                cues, skipped = parse(raw)
                if skipped:
                    self.report_warning(f'{lang}: {skipped} incomplete or unreadable line(s) skipped '
                                        '(another segment may contain a complete copy)')
                if not cues:
                    if b'smpte:image' in raw or b'imageType=' in raw:
                        raise ValueError('Image-based TTML subtitles are not supported')
                    raise ValueError('No text TTML cues found')
                with open(new_path, 'w', encoding='utf-8') as f:
                    for i, (start, end, text) in enumerate(cues, 1):
                        f.write(f'{i}\n{stamp(start)} --> {stamp(end)}\n{text}\n\n')
            except Exception as e:
                self.report_warning(f'{lang}: could not convert {path}: {e}')
                del subs[lang]  # keep the file, but don't try to embed it
                continue
            self.to_screen(f'{lang}: wrote {len(cues)} cues to {new_path}')
            moves = info.get('__files_to_move') or {}
            if path in moves:
                moves[new_path] = replace_extension(moves.pop(path), 'srt', sub['ext'])
            sub.update(ext='srt', filepath=new_path)
            old_files.append(path)
        return old_files, info
