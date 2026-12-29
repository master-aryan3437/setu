"""Local CPU inference using a pinned community IndicConformer CTC conversion."""
from pathlib import Path
import numpy as np
from review import annotate
ROOT=Path(__file__).resolve().parent/'models'/'indic'
def load(lang):
    if lang not in ('mr','hi'):
        raise ValueError('Choose Marathi or Hindi explicitly for IndicConformer.')
    import sherpa_onnx
    path=ROOT/f'indic_conformer_{lang}.onnx'
    tokens=ROOT/'indic_conformer_tokens.txt'
    if not path.is_file() or not tokens.is_file():
        raise ValueError('Run download_indic.py to install the two local voice models.')
    return sherpa_onnx.OfflineRecognizer.from_nemo_ctc(model=str(path),tokens=str(tokens),num_threads=4,feature_dim=80)

def chunks(audio):
    # Prefer low-energy boundaries in long recordings. Retain every sample.
    start=0
    while len(audio)-start>24*16000:
        lo=start+16*16000
        energies=np.mean(audio[lo:start+24*16000].reshape(-1,1600)**2,axis=1)
        end=lo+int(np.argmin(energies))*1600+800
        yield start,end
        start=end
    yield start,len(audio)

def transcribe(model,audio,pad=False):
    segments=[]
    for a,b in chunks(audio):
        x=audio[a:b]
        if np.max(np.abs(x))<.0001:continue
        stream=model.create_stream()
        stream.accept_waveform(16000,np.pad(x,5600) if pad else x)
        model.decode_stream(stream)
        result=stream.result
        text=result.text.strip()
        if not text:continue
        segments.append(annotate(dict(start=a/16000,end=b/16000,text=text,words=[],check=True)))
    return segments
