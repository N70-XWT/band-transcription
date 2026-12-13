"""Insert a locally saved AD2 Standard VST3 from Live 12 into a GM MIDI track copy."""
from copy import deepcopy
import gzip, argparse
from pathlib import Path
from lxml import etree as ET
GM={36:36,38:38,42:49,46:55,49:77,51:60,50:71,47:69,45:67,43:65}
SLOTS=['KICK','SNAR','HHAT','HHAT','CYM1','RID1','TOM1','TOM2','TOM3','TOM4']
CODES=[1,3,10,16,34,21,31,29,27,25]
DEV='DeviceChain/DeviceChain/Devices'
CLIPS='DeviceChain/MainSequencer/ClipTimeable/ArrangerAutomation/Events'
def read(path):
    return ET.fromstring(gzip.open(path).read(),parser=ET.XMLParser(resolve_entities=False,no_network=True))
def save(d,path):
    with gzip.open(path,'xb') as f:f.write(ET.tostring(d,encoding='utf-8',xml_declaration=True))
def inspect(q):
    if q.find('.//Vst3PluginInfo') is None or not any(x.get('Value')=='Addictive Drums 2' for x in q.iter()):
        raise ValueError('Need a native Addictive Drums 2 VST3 instrument')
    state=bytes.fromhex(q.findtext('.//Vst3Preset/ProcessorState')).split(b'\x00')
    def field(name):return state[state.index(name.encode())+1].decode()
    if field('keyMapCurrentSelection')!='AD2 Standard.AD2Map':raise ValueError('Check map selection')
    for k,slot,code in zip(GM.values(),SLOTS,CODES,strict=True):
        if int(field(f'MidiFilterMap_MAP_KeyMap_{k:03}'))!=code or int(field('Sampler_'+slot+'_KitPieceSelection'))<=0:
            raise ValueError(f'Check AD2 slot {slot}, key {k}')
    return field('Layer1/CurrentPresetName')
def identity(e):
    return 'Id' in e.attrib and (e.tag in ('Pointee','AutomationTarget') or e.tag.startswith('ControllerTargets.') or e.tag.endswith('ModulationTarget'))
def patch(source,template,index,output):
    base=read(source)
    example=read(template)
    if base.get('MinorVersion')!=example.get('MinorVersion'):raise ValueError('Review ALS schema versions')
    q,=example.findall('LiveSet/Tracks/MidiTrack/'+DEV+'/PluginDevice')
    print(inspect(q))
    if q.find('.//PointeeId') is not None:raise ValueError('Use an unautomated template')
    track=base.findall('LiveSet/Tracks/MidiTrack')[index-1]
    old=track.find(DEV)
    if any(x.tag!='DrumGroupDevice' for x in old):raise ValueError('Keep custom chains separate')
    if track.findall('AutomationEnvelopes/Envelopes/AutomationEnvelope'):raise ValueError('Review track automation')
    if track.findall('.//ClipSlot//MidiClip'):raise ValueError('Arrangement-only helper')
    ids=base.find('LiveSet/NextPointeeId')
    nxt=int(ids.get('Value'))
    plugin=deepcopy(q)
    for e in plugin.iter():
        if identity(e):
            e.set('Id',str(nxt))
            nxt+=1
    ids.set('Value',str(nxt))
    for e in list(old):old.remove(e)
    old.append(plugin)
    name=track.find('Name/UserName').get('Value')+' · AD2'
    for key in ('EffectiveName','UserName'):track.find('Name/'+key).set('Value',name)
    for kt in track.findall(CLIPS+'/MidiClip/Notes/KeyTracks/KeyTrack'):
        key=kt.find('MidiKey')
        key.set('Value',str(GM[int(key.get('Value'))]))
    for keys in track.findall(CLIPS+'/MidiClip/Notes/KeyTracks'):
        keys[:]=sorted(keys,key=lambda kt:int(kt.find('MidiKey').get('Value')))
    base.find('LiveSet/HighlightedTrackIndex').set('Value',str(index-1))
    for t in base.findall('LiveSet/Tracks/MidiTrack'):
        t.find('IsContentSelectedInDocument').set('Value','true' if t is track else 'false')
    keys=[e.get('Id') for e in base.iter() if identity(e)]
    if len(set(keys))!=len(keys) or any(e.get('Value') not in keys for e in base.iter('PointeeId')):
        raise ValueError('Unresolved Live device target')
    if track.find('DeviceChain/AudioOutputRouting/Target').get('Value')!='AudioOut/Main':raise ValueError('Check audio routing')
    save(base,output)
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('source')
    ap.add_argument('template')
    ap.add_argument('index',type=int,help='1-based MIDI track index')
    ap.add_argument('output')
    a=ap.parse_args()
    if a.index<1:ap.error('Use 1-based index')
    patch(a.source,a.template,a.index,a.output)
