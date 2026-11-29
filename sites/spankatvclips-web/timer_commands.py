"""Explicit whole-utterance timer commands; no substring or fuzzy matching."""
import re, unicodedata

def normalize(text):
    n=unicodedata.normalize('NFD',str(text).lower())
    n=''.join(c for c in n if not unicodedata.combining(c))
    return ' '.join(re.sub(r'[^a-z ]',' ',n).split())

GROUPS={
 'start': ('grava','rec','timer','time','taimer','play','inicia timer','iniciar timer','inicia o timer','liga timer','liga o timer','ativa timer','ativa o timer','começa timer','começa o timer','bora timer','bora gravar','começa a gravar','pode gravar','manda gravar','retoma timer','retoma o timer','continua timer','continua o timer','volta timer','volta o timer','dá play','solta o timer'),
 'pause': ('pause','pausa','pausou','parou','stop','para de grava','para de gravar','pausa timer','pausa o timer','para timer','para o timer','segura timer','segura o timer','congela timer','congela o timer','dá uma pausa','pausa aí','pausa ai timer','segura aí timer'),
 'delete': ('zero','zerou','reset timer','reset the timer','delete','deleta','reset','reseta','resetar','zera timer','zera o timer','zera contador','zera o contador','reseta timer','reseta o timer','reinicia timer','reinicia o timer','deleta timer','deleta o timer','apaga timer','apaga o timer','limpa timer','limpa o timer','cancela timer','cancela o timer','zera essa contagem','apaga essa contagem','manda o timer pro zero'),
}
COMMANDS={normalize(phrase): action for action, phrases in GROUPS.items() for phrase in phrases}
def timer_action(text):
    return None if re.search(r'\d',str(text)) else COMMANDS.get(normalize(text))
def grammar():
    return sorted(set(COMMANDS)|{'[unk]'})
