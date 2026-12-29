"""Bounded local text and print OCR worker. No uploaded files written to disk."""
import sys,io,json,zipfile,subprocess,re
from pathlib import Path
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P/'vendor'))
from fir import extract
def decode(b,kind,lang,force=False,review=False):
    warnings=[]
    def ocr(im):
        if im.width*im.height>16000000:raise ValueError('Reduce the image to under 16 megapixels.')
        im.thumbnail((2300,3100))
        pic=io.BytesIO();im.convert('RGB').save(pic,format='PNG')
        out=subprocess.run(['node',str(P/'ocr/read.cjs'),lang],input=pic.getvalue(),capture_output=True,timeout=45,check=True)
        warnings.append('OCR used. Compare digits, names, negations and tokens with the original image.')
        return out.stdout.decode('utf8')
    if kind=='pdf':
        import pypdfium2 as pdf
        pages=[];embedded=[]
        with pdf.PdfDocument(b) as doc:
            if not 1<=len(doc)<=8:raise ValueError('Select 1–8 PDF pages for this demonstration.')
            for page in doc:
                tp=page.get_textpage()
                t=tp.get_text_range()
                # Some PDF generators map both the base and the accent to the same word.
                # Only collapse copies occupying the same horizontal space on the same line.
                for m in reversed(list(re.finditer(r'(?<!\S)([\u0900-\u097f]{2,32})\1(?=\s|$)',t))[:100]):
                    x,y,_,_=tp.get_charbox(m.start())
                    u,v,_,_=tp.get_charbox(m.end(1))
                    if abs(x-u)<3 and abs(y-v)<14:
                        t=t[:m.start()]+m[1]+t[m.end():]
                        warnings.append('Overlapping PDF glyphs were combined. Verify the text against the page.')
                t=t.strip()
                tp.close()
                embedded.append(t)
                if force or len(t)<20 or '\ufffd' in t:
                    w,h=page.get_size()
                    if min(w,h)<1:raise ValueError('Invalid PDF dimensions.')
                    t=ocr(page.render(scale=min(2100/w,2900/h,4)).to_pil())
                pages.append(t)
        text='\n'.join(pages)
    elif kind=='docx':
        from defusedxml.ElementTree import fromstring
        with zipfile.ZipFile(io.BytesIO(b)) as z:
            entry=z.getinfo('word/document.xml')
            if entry.file_size>4000000:raise ValueError('Word file is too large.')
            root=fromstring(z.read(entry))
            ns='{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
            text='\n'.join(''.join(t.text or '' for t in p.iter(ns+'t')) for p in root.iter(ns+'p'))
        warnings.append('Word body text only. Check any embedded pictures or unusual table layouts.')
    elif kind=='txt':text=b.decode('utf-8-sig')
    elif kind in ('jpg','jpeg','png'):
        from PIL import Image,ImageOps
        im=Image.open(io.BytesIO(b),formats=['JPEG','PNG'])
        if im.width*im.height>16000000:raise ValueError('Image too large.')
        text=ocr(ImageOps.exif_transpose(im))
    else:raise ValueError('Choose a PDF, DOCX, TXT, PNG or JPEG.')
    try:result=extract(text,lang)
    except ValueError as exc:
        if not review or 'Multiple or conflicting identities' not in str(exc):raise
        result=dict(fields={},sources={},language=lang if lang!='auto' else 'en',text=text.strip(),warnings=[],ambiguous=True)
    if kind=='pdf' and force and any(embedded):
        try:reference=extract('\n'.join(embedded),lang)['fields']
        except ValueError:reference={}
        # Never prefer hidden PDF text over a scan. The officer checks both.
        conflicts={k:dict(ocr=v,embedded=reference[k]) for k,v in result['fields'].items()
                   if k in reference and v!=reference[k] and k!='statement'}
        if conflicts:
            result['ocrConflicts']=conflicts
            for k,pair in conflicts.items():
                warnings.append(f"OCR conflict for {k}. Scan read {pair['ocr']}, PDF text read {pair['embedded']}. Field withheld. Verify the original before entering it.")
                result['fields'].pop(k,None)
                result['sources'].pop(k,None)
    result['warnings']=list(dict.fromkeys(warnings))+result['warnings']
    return result
if __name__=='__main__':
    try:
        result=decode(sys.stdin.buffer.read(),sys.argv[1],sys.argv[2],sys.argv[3]=='1','--review' in sys.argv[4:])
    except (UnicodeError,zipfile.BadZipFile):result=dict(error='Use a valid DOCX or UTF-8 text file.')
    except ValueError as e:result=dict(error=str(e)[:180])
    except Exception:
        import traceback
        traceback.print_exc()
        result=dict(error='Cannot read this document. Check the format or use a clear unlocked file.')
    sys.stdout.buffer.write(json.dumps(result).encode())
