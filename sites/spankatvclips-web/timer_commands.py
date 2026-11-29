"""Small, explicit command vocabulary. No synonyms or fuzzy matching."""
import re,unicodedata

def normalize(text):
    n=unicodedata.normalize('NFD',str(text).lower());n=''.join(c for c in n if not unicodedata.combining(c));return ' '.join(re.sub(r'[^a-z ]',' ',n).split())
COMMANDS={
 'grava':'start','rec':'start','timer':'start','time':'start','taimer':'start',
 'pause':'pause','pausa':'pause','pausou':'pause','parou':'pause','para de grava':'pause','para de gravar':'pause','stop':'pause',
 'play':'start','deleta':'delete','delete':'delete',
}
def timer_action(text):return None if re.search(r'\d',str(text)) else COMMANDS.get(normalize(text))
def grammar():return sorted(set(COMMANDS)|{'[unk]'})
