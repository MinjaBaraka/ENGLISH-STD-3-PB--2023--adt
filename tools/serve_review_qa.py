#!/usr/bin/env python3
"""Isolated local reader QA server. Fixture audio is for layout tests ONLY."""
import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
from urllib.parse import urlsplit

ROOT=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--port',type=int,default=5510)
parser.add_argument('--legacy-audio-fixture',action='store_true',help='Use existing, uncorrected recordings only to exercise playback UI; never publish this mode.')
args=parser.parse_args()

class Handler(SimpleHTTPRequestHandler):
    def do_GET(self):
        route=urlsplit(self.path).path
        if args.legacy_audio_fixture and route=='/assets/offline-preloader.js':
            source=(ROOT/'assets/offline-preloader.js').read_text()
            start=source.index('  var INLINE = ')+len('  var INLINE = ')
            end=source.index(';\n  var BASE_DIR = ',start)
            inline=json.loads(source[start:end])
            texts=inline['./content/i18n/en-GB/texts.json']
            audio_dir=ROOT/'content/i18n/en-GB/audio'
            inline['./content/i18n/en-GB/audios.json']={id:(id+'.mp3' if (audio_dir/(id+'.mp3')).is_file() else 'pg015_n0002.mp3') for id in texts}
            inline['./content/i18n/en-GB/audio-status.json']={'pendingTextIds':[]}
            inline['./content/i18n/en-GB/timecode/timecode_output.json']={}
            body=(source[:start]+json.dumps(inline,ensure_ascii=False)+source[end:]).encode()
            self.send_response(200);self.send_header('Content-Type','application/javascript');self.send_header('Cache-Control','no-store');self.send_header('Content-Length',str(len(body)));self.end_headers();self.wfile.write(body)
        else:
            super().do_GET()
    def log_message(self,*args): pass

print(f'QA reader: http://127.0.0.1:{args.port}; legacy audio fixture={args.legacy_audio_fixture}',flush=True)
ThreadingHTTPServer(('127.0.0.1',args.port),partial(Handler,directory=str(ROOT))).serve_forever()
