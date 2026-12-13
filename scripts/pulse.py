"""Rank tempo candidates in independent onset bands of decoded PCM audio."""
import argparse
from pathlib import Path
import numpy as np
import soundfile as sf
from scipy.signal import find_peaks

def estimate(path):
    with sf.SoundFile(path) as src:
        sr=src.samplerate
        if len(src)<sr*8:raise ValueError("Need at least 8 s")
        hop=max(1,round(sr/300))
        n=2**round(np.log2(.046*sr))
        freq=np.fft.rfftfreq(n,1/sr)
        bands=[(30,16000),(30,130),(4000,16000)]
        masks=[(freq>=a)&(freq<b) for a,b in bands]
        window=np.hanning(n)
        tail=np.empty(0)
        prev=None
        vals=[]
        for block in src.blocks(blocksize=hop*512,dtype='float32',always_2d=True):
            mono=block.mean(axis=1)
            buf=np.concatenate((tail,mono))
            slices=np.lib.stride_tricks.sliding_window_view(buf,n)[::hop]
            tail=buf[hop*len(slices):]
            spec=np.log1p(np.abs(np.fft.rfft(window*slices))*1200/n)
            diff=np.maximum(0,np.diff(spec,axis=0,prepend=spec[:1] if prev is None else prev))
            prev=spec[-1:]
            vals.append(np.array([diff[:,m].sum(axis=1) for m in masks]))
    for (lo,hi),env in zip(bands,np.concatenate(vals,axis=1)):
        size=max(len(env),round(3600*sr/hop))
        strength=abs(np.fft.rfft(env-env.mean(),n=size))
        scale=60*sr/hop/size
        indices=find_peaks(strength,distance=max(1,round(1/scale)))[0]
        peaks=[k for k in indices if 45<=k*scale<=380 and strength[k]>0]
        top=sorted(peaks,key=lambda k:-strength[k])[:6]
        print(lo,hi,'Hz, BPM candidates:',[round(k*scale,3) for k in top])
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('audio',type=Path)
    estimate(parser.parse_args().audio)
