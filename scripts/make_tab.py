"""Derive a playable TAB candidate from a single transposing guitar/bass MusicXML part."""
import argparse
import itertools
from pathlib import Path
from copy import deepcopy
import xml.etree.ElementTree as ET
from tab_layout import match,pitch,subtitle,write

def set_text(e,tag,x):
    v=e.find(tag)
    if v is None:v=ET.SubElement(e,tag)
    v.text=str(x)

def derive(path,out,tuning,limit):
    original=ET.parse(path)
    doc=deepcopy(original)
    part,=doc.findall('part')
    if len(tuning) not in (4,5,6,7) or sorted(tuning)!=tuning:raise ValueError('Specify low-to-high tuning')
    if part.find('.//backup') is not None or part.find('.//forward') is not None:raise ValueError('Separate voices first')
    a=part.find('measure/attributes')
    tr=a.find('transpose')
    if tr is None or tr.findtext('octave-change')!='-1' or tr.findtext('chromatic','0')!='0':
        raise ValueError('Expected written pitch one octave above sounding pitch')
    if len(part.findall('.//clef'))!=1 or len(part.findall('.//transpose'))!=1:raise ValueError('Inspect clef or transposition changes')
    a.remove(tr)
    for key in part.findall('.//key'):set_text(key,'fifths',0)
    cl=a.find('clef')
    cl.clear()
    set_text(cl,'sign','TAB')
    set_text(cl,'line',len(tuning)-1)
    det=ET.Element('staff-details')
    a.insert(list(a).index(cl)+1,det)
    set_text(det,'staff-lines',len(tuning))
    for line,k in enumerate(tuning,1):
        t=ET.SubElement(det,'staff-tuning',line=str(line))
        sym='C Db D Eb E F Gb G Ab A Bb B'.split()[k%12]
        set_text(t,'tuning-step',sym[0])
        if len(sym)>1:set_text(t,'tuning-alter',-1)
        set_text(t,'tuning-octave',k//12-1)
    center=4
    previous={}
    for m in part.findall('measure'):
        groups=[]
        for n in m.findall('note'):
            if n.find('chord') is None:groups.append([])
            if n.find('pitch') is not None:groups[-1].append(n)
        for group in groups:
            if not group:continue
            group.sort(key=lambda n:pitch(n.find('pitch')))
            ps=[pitch(n.find('pitch'))-12 for n in group]
            options=[]
            for strings in itertools.combinations(range(len(tuning)),len(group)):
                if any(n.find("tie[@type='stop']") is not None and previous.get(p)!=s for n,p,s in zip(group,ps,strings)):continue
                frets=[p-tuning[s] for p,s in zip(ps,strings)]
                if min(frets)<0 or max(frets)>limit:continue
                pressed=[f for f in frets if f] or [0]
                span=max(pressed)-min(pressed)
                if span>4:continue
                c=sum(pressed)/len(pressed)
                skipped=max(strings)-min(strings)+1-len(group)
                cost=1.4*span+7*max(span-3,0)+.92*abs(center-c)+.36*c+1.7*skipped
                options.append((cost,strings,frets,c))
            if not options:raise ValueError('Revoice or choose strings manually at measure '+m.get('number'))
            _,strings,frets,center=min(options)
            previous=dict(zip(ps,strings))
            for n,p,s,f in zip(group,ps,strings,frets):
                set_text(n.find('pitch'),'octave',p//12-1)
                no=n.find('notations')
                if no is None:no=ET.SubElement(n,'notations')
                tech=no.find('technical')
                if tech is None:tech=ET.SubElement(no,'technical')
                set_text(tech,'string',len(tuning)-s)
                set_text(tech,'fret',f)
    match(original.find('part'),part)
    subtitle(doc,part.get('id')+' / TAB')
    write(doc,out)

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('source')
    ap.add_argument('output')
    ap.add_argument('--tuning',type=int,nargs='+',default=[40,45,50,55,59,64])
    ap.add_argument('--frets',type=int,default=22)
    a=ap.parse_args()
    if Path(a.output).exists():ap.error('Choose a new output file')
    derive(a.source,a.output,a.tuning,a.frets)
