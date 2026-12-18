#!/usr/bin/env python3
"""Install the four reviewed playlist sets into written Tests 16–19."""
from pathlib import Path
import argparse,json,sys,subprocess,shutil
from concurrent.futures import ThreadPoolExecutor
from import_listening import STUDY,check,generated_data

REVIEW=STUDY.parent/'research/playlist-overlap-2026-10-25'
SETS=[(1,16,'f7aKHApuxFQ',1949),(2,17,'AmCLEIgSfdQ',1800),(3,18,'2KBkgzCZpWU',1543),(12,19,'c5tDlDIksiw',1756)]

def main():
 parser=argparse.ArgumentParser(description=__doc__)
 parser.add_argument('--media-dir',type=Path,help='Directory containing video-NN.f*.m4a originals; omit to use existing encoded clips')
 args=parser.parse_args()
 source_path=STUDY/'data/listening_sources.json'
 source=json.loads(source_path.read_text())
 replacements={n for _,n,_,_ in SETS}
 originals=[test for test in source['tests'] if test['number'] not in replacements]
 for test in originals:
  test['pairedTestNumbers']=[n for n in test['pairedTestNumbers'] if n not in replacements]
 # Set 09 no longer has a written-test assignment. Preserve its original files as reference.
 source['tests']=[test for test in originals if test['pairedTestNumbers']]
 def install(item):
  video,n,video_id,duration=item
  record=json.loads((REVIEW/f'listening-{n:02}.json').read_text())
  if args.media_dir:
   from imageio_ffmpeg import get_ffmpeg_exe
   audio=next(args.media_dir.glob(f'video-{video:02}.f*.m4a'))
   for part in record['parts']:
    subprocess.run([get_ffmpeg_exe(),'-v','error','-y','-ss',str(part['startSeconds']),'-i',str(audio),'-t',str(part['endSeconds']-part['startSeconds']),'-vn','-c:a','aac','-b:a','48k','-ac','1','-ar','32000','-movflags','+faststart',str(STUDY/part['audio'])],check=True)
  original=STUDY/record['transcriptSource']['file']
  if not original.is_file():
   raise FileNotFoundError(f'Supplied captions required: {original}')
  shutil.copyfile(REVIEW/f'listening-{n:02}.json',STUDY/f'data/listening/listening-{n:02}.json')
  return {'id':record['id'],'number':n,'title':f'Listening test {n:02}','sourceTitle':f'Deutsch Metamorphosis · Modelltest #{video:02}','sourceUrl':f'https://www.youtube.com/watch?v={video_id}','durationSeconds':duration,'pairedTestNumbers':[n],'creator':'Deutsch Metamorphosis','playlist':'https://www.youtube.com/playlist?list=PLUmztQnSuHd3Zr2JkXvIY6o8-D5GCAn0k'}
 with ThreadPoolExecutor(max_workers=2) as pool:source['tests'].extend(pool.map(install,SETS))
 source['tests'].sort(key=lambda test:test['number'])
 assignments=[n for test in source['tests'] for n in test['pairedTestNumbers']]
 assert sorted(assignments)==list(range(1,31)),assignments
 issues=check(source,STUDY/'data/listening')
 if issues:raise SystemExit('\n'.join(issues))
 source_path.write_text(json.dumps(source,ensure_ascii=False,indent=2)+'\n')
 (STUDY/'data/listening.js').write_text(generated_data(source,STUDY/'data/listening'))
 print('Installed playlist videos 1, 2, 3 and 12 into Tests 16, 17, 18 and 19. Other test assignments retained.')

if __name__=='__main__':main()
