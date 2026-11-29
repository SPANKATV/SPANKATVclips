from pathlib import Path
import sys,unittest
sys.path.insert(0,str(Path(__file__).parent))
from timer_overlay import Stopwatch
from native_voice import VoiceListener,timer_action
class Tests(unittest.TestCase):
 def test_high_sensitivity(self):
  import numpy as np
  from native_voice import boost_speech
  self.assertEqual(boost_speech(np.zeros(100,dtype='int16')).max(),0)
  self.assertEqual(boost_speech(np.array([100,-100],dtype='int16')).tolist(),[200,-200])
  loud=boost_speech(np.array([32000,-32000],dtype='int16'));self.assertLessEqual(int(abs(loud.astype('int32')).max()),24000)
 def test_clock(self):
  now=[0];w=Stopwatch(lambda:now[0]);w.start();now[0]=185;self.assertEqual(w.text(),'03:05');w.pause();now[0]=200;self.assertEqual(w.text(),'03:05');w.start();now[0]=210;self.assertEqual(w.text(),'03:15');w.reset();self.assertEqual(w.text(),'00:00')
 def test_aliases(self):
  for phrase,action in [('grava','start'),('rec','start'),('Timer!','start'),('time','start'),('taimer','start'),('pause','pause'),('pausa','pause'),('pausou','pause'),('parou','pause'),('para de grava','pause'),('para de gravar','pause'),('stop','pause'),('não apaga o timer',None),('vou ligar o timer depois',None),('liga o contador',None),('o meu time ganhou',None),('contador',None),('apagar',None)]:self.assertEqual(timer_action(phrase),action,phrase)
 def test_new_slang(self):
  for text,action in [('bora timer','start'),('dá play','start'),('retoma o timer','start'),('segura o timer','pause'),('pausa aí','pause'),('reseta','delete'),('reset','delete'),('zero','delete'),('apaga o timer','delete')]:self.assertEqual(timer_action(text),action,text)
  for text in ['vamo lá','vamos lá','bora','segura','apaga','para','não reseta','eu vou falar timer depois','meu time ganhou','pausa o jogo','timer 30 segundos']:self.assertIsNone(timer_action(text),text)
 def test_direct_timer(self):
  actions=[];v=VoiceListener(None,on_timer=actions.append);v.push('Timer!',100);self.assertEqual(actions,['start']);self.assertTrue(v.events[-1]['timerHandled']);v.push('pausa',101);v.push('play',102);v.push('deleta',103);self.assertEqual(actions,['start','pause','start','delete']);self.assertIsNone(timer_action('eu vou falar timer depois'))
 def test_clip_pauses_timer(self):
  actions=[];v=VoiceListener(None,on_timer=actions.append);v.push('clip chat gpt trinta segundos',100);self.assertEqual(actions,['pause'])
 def test_command_dedup_and_timer(self):
  v=VoiceListener(None);v.push('Timer',100);v.push('Timer',101);v.push('conversa sem comando',102);self.assertEqual(len(v.events),1);v.push('ChatGPT gameplay três minutos',103);self.assertEqual(len(v.events),2);self.assertEqual(v.events[-1]['timestamp'],103000)
if __name__=='__main__':unittest.main()
