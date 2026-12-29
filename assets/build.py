#!/usr/bin/env python3
"""Draw the remote's face. Needs rsvg-convert. Writes PNGs and layout.json here."""
import json, os, subprocess
W, H = 340, 676
here = os.path.dirname(os.path.abspath(__file__))
layout = {}

def face(hover):
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="Inter, Ubuntu, Noto Sans, sans-serif" font-weight="600" text-anchor="middle">',
    '''<defs>
<linearGradient id="body" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#0d0e10"/><stop offset=".12" stop-color="#212327"/><stop offset=".88" stop-color="#1b1d20"/><stop offset="1" stop-color="#0a0b0c"/></linearGradient>
<linearGradient id="key" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#4b4e55"/><stop offset="1" stop-color="#2c2e33"/></linearGradient>
<linearGradient id="keylit" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#737780"/><stop offset="1" stop-color="#4a4d54"/></linearGradient>
<linearGradient id="silver" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#f4f5f6"/><stop offset=".5" stop-color="#8d9198"/><stop offset="1" stop-color="#d5d7da"/></linearGradient>
<linearGradient id="red" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ee2a35"/><stop offset="1" stop-color="#a80d18"/></linearGradient>
</defs>''',
    f'<rect width="{W}" height="{H}" fill="url(#body)"/><rect x="146" y="62" width="48" height="3" rx="1.5" fill="#e0202c"/>']
    fill, line = 'url(#keylit)' if hover else 'url(#key)', '#7b7f88'
    def pill(i, x, y, w, h, text):
        layout[i] = [x, y, w, h]
        o.append(f'<rect x="{x+1}" y="{y+1}" width="{w-2}" height="{h-2}" rx="12" fill="{fill}" stroke="{line}" stroke-opacity=".6"/><text x="{x+w/2}" y="{y+h/2+4.8}" font-size="13.5" fill="#fff">{text}</text>')
    def disc(i, cx, cy, r, text):
        layout[i] = [cx-r, cy-r, 2*r, 2*r]
        o.append(f'<circle cx="{cx}" cy="{cy}" r="{r-1}" fill="{fill}" stroke="{line}" stroke-opacity=".6"/><text x="{cx}" y="{cy+4.5}" font-size="12.5" fill="#fff">{text}</text>')
    # navigation ring
    cx, cy = 170, 172
    o.append(f'<circle cx="{cx}" cy="{cy}" r="89" fill="url(#silver)"/><circle cx="{cx}" cy="{cy}" r="86" fill="url(#key)"/>')
    for i, dx, dy, a in (('up',0,-60,0),('right',60,0,90),('down',0,60,180),('left',-60,0,270)):
        layout[i] = [cx+dx-24, cy+dy-24, 48, 48]
        if hover: o.append(f'<circle cx="{cx+dx}" cy="{cy+dy}" r="21" fill="#fff" fill-opacity=".25"/>')
        o.append(f'<path d="M-9 5 L0 -6 L9 5" fill="none" stroke="#fff" stroke-width="3.4" stroke-linecap="round" stroke-linejoin="round" transform="translate({cx+dx} {cy+dy}) rotate({a})"/>')
    layout['ok'] = [cx-34, cy-34, 68, 68]
    o.append(f'<circle cx="{cx}" cy="{cy}" r="33" fill="url(#silver)"/><circle cx="{cx}" cy="{cy}" r="30.5" fill="{"#3c3f46" if hover else "#17181b"}"/><text x="{cx}" y="{cy+6}" font-size="17" fill="#fff">OK</text>')
    disc('power', 42, 42, 21, '')
    o.append('<g fill="none" stroke="#ff4a55" stroke-width="2.8" stroke-linecap="round"><path d="M36.5 36 A8.5 8.5 0 1 0 47.5 36"/><path d="M42 31.5 V41"/></g>')
    pill('home', 22, 268, 92, 40, 'Home'); pill('back', 226, 268, 92, 40, 'Back')
    for i, x, d in (('prev', 146, -1), ('next', 194, 1)):
        disc(i, x, 288, 21, '')
        o.append(f'<g transform="translate({x} 288) scale({d} 1)" fill="#fff" stroke="#fff" stroke-width="1.5" stroke-linejoin="round"><path d="M-6 -6 L3 0 L-6 6 Z"/><rect x="5" y="-6" width="1.6" height="12"/></g>')
    # playback
    disc('back60', 40, 422, 25, '-1 m'); disc('back10', 100, 422, 27, '-10 s'); disc('fwd10', 240, 422, 27, '+10 s'); disc('fwd60', 300, 422, 25, '+1 m')
    layout['play'] = [130, 382, 80, 80]
    o.append('<circle cx="170" cy="422" r="38" fill="url(#red)" stroke="#f0707a" stroke-opacity=".6"/>' + ('<circle cx="170" cy="422" r="38" fill="#fff" fill-opacity=".22"/>' if hover else '') +
             '<path d="M157 409 L172 422 L157 435 Z" fill="#fff" stroke="#fff" stroke-width="2" stroke-linejoin="round"/><rect x="177" y="409" width="4.5" height="26" rx="2" fill="#fff"/><rect x="185" y="409" width="4.5" height="26" rx="2" fill="#fff"/>')
    for i, x, y, t in (('volup',22,484,'Vol +'),('mute',124,484,'Mute'),('voldown',226,484,'Vol -'),('audio',22,536,'Audio'),('stop',124,536,'Stop'),('subs',226,536,'Subtitles')):
        pill(i, x, y, 92, 42, t)
    pill('restart', 22, 588, 92, 42, 'Restart TV'); pill('clean', 124, 588, 194, 42, 'Close all apps')
    return '\n'.join(o + ['</svg>'])

for state in ('normal', 'hover'):
    svg = face(state == 'hover')
    for scale in (1, 2):
        subprocess.run(['rsvg-convert', '-z', str(scale), '-o', f'{here}/{state}@{scale}x.png'], input=svg.encode(), check=True)
with open(here + '/layout.json', 'w') as f: json.dump({'size': [W, H], 'buttons': layout}, f, indent=1)
