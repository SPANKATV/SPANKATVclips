"""Portuguese command vocabulary. No LLM, network, or arbitrary code execution."""
import re
import unicodedata

def normalize(text):
    return unicodedata.normalize('NFKD',text.lower()).encode('ascii','ignore').decode()

WAKE=re.compile(r'\bchat\s*(?:g\s*p\s*t|e\s*pt|j\s*p\s*t)\b')
ACTION=re.compile(r'\b(?:clip|clipe|clips|clipa|clipar|clipando|clipagem|clippa|clipei|corta|corte|cortar|recorta|recorte|recortar|salva|salve|salvar|guarda|guarde|guardar|marca|marque|marcar|separa|separe|separar)\b')
NUMBERS={'zero':0,'um':1,'uma':1,'dois':2,'duas':2,'tres':3,'quatro':4,'cinco':5,'seis':6,'sete':7,'oito':8,'nove':9,
         'dez':10,'onze':11,'doze':12,'treze':13,'catorze':14,'quatorze':14,'quinze':15,'dezesseis':16,'dezasseis':16,
         'dezessete':17,'dezassete':17,'dezoito':18,'dezenove':19,'dezanove':19,'vinte':20,'trinta':30,'quarenta':40,
         'cinquenta':50,'sessenta':60,'setenta':70,'oitenta':80,'noventa':90,'cem':100,'cento':100,'duzentos':200,
         'trezentos':300,'quatrocentos':400,'quinhentos':500,'seiscentos':600}
TOKEN='(?:'+ '|'.join(sorted(NUMBERS,key=len,reverse=True))+')'
NUMBER=r'(?:\d+(?:[.,]\d+)?|meio|meia|'+TOKEN+r'(?:\s+e\s+'+TOKEN+r')*)'
UNIT=re.compile(r'(?<!\w)('+NUMBER+r')\s*(horas?|hrs?|h|minutos?|mins?|min|m|segundos?|segs?|seg|s)\b')

def value(text):
    if text in ('meio','meia'):return .5
    if re.fullmatch(r'\d+(?:[.,]\d+)?',text):return float(text.replace(',','.'))
    return sum(NUMBERS[t] for t in text.split() if t!='e')

def duration(text,default=90):
    text=normalize(text)
    matches=list(UNIT.finditer(text))
    if matches:
        result=0
        for match in matches:
            unit=match[2]
            factor=3600 if unit.startswith('h') else 60 if unit.startswith('m') else 1
            result+=value(match[1])*factor
        tail=text[matches[-1].end():]
        if re.match(r'\s+e\s+mei[oa]\b',tail):
            unit=matches[-1][2];result+=1800 if unit.startswith('h') else 30 if unit.startswith('m') else .5
        elif matches[-1][2].startswith('m'):
            extra=re.match(r'\s+e\s+('+NUMBER+r')(?!\w)',tail)
            if extra:result+=value(extra[1])
        return result
    clock=re.search(r'\b(\d{1,2}):(\d{2})\b',text)
    if clock:
        if int(clock[2])>=60:raise ValueError('Segundos inválidos no comando.')
        return int(clock[1])*60+int(clock[2])
    # Explicit digits without a unit are ambiguous: do not guess seconds/minutes.
    if re.search(r'\d',text):raise ValueError('Diga a unidade: minutos ou segundos.')
    return default

def commands(words):
    result=[]
    for i,w in enumerate(words):
        window=[x for x in words[i:i+28] if float(x['start'])-float(w['start'])<=12]
        text=normalize(' '.join(x['text'] for x in window)).strip()
        wake=WAKE.search(text);action=ACTION.search(text)
        if not wake or not action:continue
        first=min(wake.start(),action.start());last=max(wake.end(),action.end())
        if first!=0 or len(text[min(wake.end(),action.end()):max(wake.start(),action.start())].split())>7:continue
        before=normalize(' '.join(x['text'] for x in words[max(0,i-3):i]))
        if re.search(r'\b(?:nao|nunca|nem)\b',before):continue
        # A second marker belongs to another request, not this duration.
        another=WAKE.search(text,wake.end())
        command_text=text[:another.start()] if another else text
        tail=ACTION.sub('',WAKE.sub('',command_text))
        seconds=duration(tail)
        if not 10<=seconds<=600:raise ValueError('Duração fora do buffer: use entre dez segundos e dez minutos.')
        result.append({'cue':float(w['start']),'seconds':seconds,'phrase':text})
    return result
