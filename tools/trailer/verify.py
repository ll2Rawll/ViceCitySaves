"""Verify delivery format and compare encoded audio with the full supplied track.

python tools/trailer/verify.py --audio /path/to/supplied/track
Requires ffmpeg, ffprobe and numpy. Does not modify the source audio or saves.
"""
import argparse,hashlib,json,subprocess
from pathlib import Path
import numpy as np

ROOT=Path(__file__).resolve().parents[2]
VIDEO=ROOT/'website/assets/trailer/vicecitysaves-full-showcase-1080p.mp4'


def pcm(path):
    raw=subprocess.check_output(['ffmpeg','-v','error','-i',str(path),'-vn','-ac','1','-ar','22050','-f','f32le','pipe:1'])
    return np.frombuffer(raw,dtype='<f4')


def main():
    p=argparse.ArgumentParser();p.add_argument('--audio',type=Path,required=True);args=p.parse_args()
    info=json.loads(subprocess.check_output(['ffprobe','-v','error','-count_frames','-show_streams','-show_format','-of','json',str(VIDEO)]))
    v=next(s for s in info['streams'] if s['codec_type']=='video')
    a=next(s for s in info['streams'] if s['codec_type']=='audio')
    assert (v['width'],v['height'])==(1080,1920)
    assert v['codec_name']=='h264' and v['pix_fmt']=='yuv420p'
    assert v['color_range']=='tv' and v['color_space']=='bt709'
    assert v['avg_frame_rate']=='60/1' and int(v['nb_read_frames'])==5292
    assert abs(float(info['format']['duration'])-88.2)<.02
    assert a['codec_name']=='aac' and a['channels']==2
    assert abs(float(a['duration'])-88.2)<.025
    source,encoded=pcm(args.audio),pcm(VIDEO);n=min(len(source),len(encoded))
    assert abs(len(source)-len(encoded))<=1024 and n>=88.18*22050
    correlation=float(np.corrcoef(source[:n],encoded[:n])[0,1])
    assert correlation>.995,f'Audio does not match the full supplied track: {correlation}'
    subprocess.run(['ffmpeg','-v','error','-i',str(VIDEO),'-f','null','-'],check=True,capture_output=True)
    raw=VIDEO.read_bytes();assert raw.find(b'moov')<raw.find(b'mdat'),'Metadata must precede media for progressive playback'
    assert len(raw)<100*1024*1024,'Keep the Pages artifact below GitHub’s individual-file limit'
    report={'width':1080,'height':1920,'fps':60,'frames':5292,'duration':float(info['format']['duration']),'video':'H.264 / yuv420p','audio':'AAC stereo, full soundtrack','audio_correlation_at_zero_offset':round(correlation,7),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'progressive_playback':True,'complete_decode':'passed'}
    (ROOT/'build_out/trailer').mkdir(parents=True,exist_ok=True)
    (ROOT/'build_out/trailer/verification.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))


if __name__=='__main__':main()
