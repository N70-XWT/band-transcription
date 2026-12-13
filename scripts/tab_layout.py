"""Match simple monophonic/chordal MusicXML parts with existing TAB by sounding pitch."""
import argparse
from copy import deepcopy
from fractions import Fraction
from pathlib import Path
import xml.etree.ElementTree as ET

def pitch(el, prefix=''):
    key = 'C D EF G A B'.index(el.findtext(prefix+'step'))
    return 12*(1+int(el.findtext(prefix+'octave'))) + key + int(el.findtext(prefix+'alter','0'))

def events(part, tab=False):
    result=[]
    transpose=0
    divisions=None
    tuning=[]
    for measure in part.findall('measure'):
        if measure.find('backup') is not None or measure.find('forward') is not None:
            raise ValueError('Separate voices before matching')
        a=measure.find('attributes')
        if a is not None:
            divisions=int(a.findtext('divisions',divisions or 1))
            if a.find('transpose') is not None:
                transpose=12*int(a.findtext('transpose/octave-change','0'))+int(a.findtext('transpose/chromatic','0'))
            if a.find('staff-details/staff-tuning') is not None:
                tuning=[pitch(t,'tuning-') for t in sorted(a.findall('staff-details/staff-tuning'),key=lambda t:int(t.get('line')))]
        t=Fraction()
        for n in measure.findall('note'):
            if n.find('grace') is not None: raise ValueError('Review grace notes separately')
            length=Fraction(int(n.findtext('duration')),divisions)
            if n.find('chord') is None:
                start=t
                t+=length
                strings=set()
            p=-1
            if n.find('pitch') is not None:
                p=pitch(n.find('pitch'))+transpose
                if tab:
                    tech=n.find('notations/technical')
                    s,f=int(tech.findtext('string')),int(tech.findtext('fret'))
                    if not (1<=s<=len(tuning) and f>=0 and s not in strings and tuning[-s]+f==p):
                        raise ValueError(f'Bad string/fret in measure {measure.get("number")}')
                    strings.add(s)
            result.append((measure.get('number'),start,length,p,tuple(x.get('type') for x in n.findall('tie'))))
    return result

def match(standard,tab):
    if events(standard)!=events(tab,True):
        raise ValueError('Check rhythm, tie splits, pitch or transposition')

def subtitle(doc,label):
    for c in doc.findall('credit'):
        if c.findtext('credit-type')=='subtitle':
            c.find('credit-words').text=label

def write(doc,out):
    ET.indent(doc)
    doc.write(out,encoding='utf-8',xml_declaration=True)

def pair(standard,tab,out,label):
    doc,other=ET.parse(standard),ET.parse(tab)
    top=doc.find('part')
    low=other.find('part')
    match(top,low)
    pl=doc.find('part-list')
    if len(doc.findall('part'))!=1 or len(other.findall('part'))!=1: raise ValueError('Expected single parts')
    sp=other.find('part-list/score-part')
    old=sp.get('id')
    for root in (sp,low):
        for e in root.iter():
            if e.get('id','').startswith(old):e.set('id',e.get('id').replace(old,'Tab'+old,1))
    for node in sp.findall('midi-instrument'):
        node.find('volume').text='0'
        node.find('midi-channel').text='16' if node.findtext('midi-channel')!='16' else '15'
    for tag in ('part-name','part-abbreviation'):
        if sp.find(tag) is not None:sp.find(tag).text='TAB'
    for m in low.findall('measure'):
        for e in list(m):
            if e.tag in ('direction','harmony','print'):m.remove(e)
    group=ET.Element('part-group',type='start',number='1')
    ET.SubElement(group,'group-symbol').text='bracket'
    ET.SubElement(group,'group-barline').text='yes'
    pl.insert(0,group)
    pl.append(sp)
    ET.SubElement(pl,'part-group',type='stop',number='1')
    doc.getroot().append(low)
    subtitle(doc,label)
    write(doc,out)

def tab_score(full,tabs,out,label):
    doc=ET.parse(full)
    for pid,path in tabs.items():
        top=doc.find("part[@id='%s']"%pid)
        low=ET.parse(path).find('part')
        match(top,low)
        for a,b in zip(top.findall('measure'),low.findall('measure'),strict=True):
            for note,new in zip(a.findall('note'),b.findall('note'),strict=True):
                ix=list(a).index(note)
                a.remove(note)
                a.insert(ix,deepcopy(new))
            if b.find('attributes/clef') is not None:
                old=a.find('attributes')
                if old is None:raise ValueError('Check clef changes')
                attr=deepcopy(b.find('attributes'))
                for e in attr.findall('measure-style'):attr.remove(e)
                a.remove(old)
                a.insert(0,attr)
    subtitle(doc,label)
    write(doc,out)

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('mode',choices=['pair','full'])
    parser.add_argument('source')
    parser.add_argument('output')
    parser.add_argument('tab',nargs='+',help='TAB path for pair, PID=path for full')
    parser.add_argument('--label',required=True)
    args=parser.parse_args()
    if Path(args.output).exists():parser.error('Choose an unused output path')
    if args.mode=='pair':pair(args.source,args.tab[0],args.output,args.label)
    else:tab_score(args.source,dict(k.split('=',1) for k in args.tab),args.output,args.label)
