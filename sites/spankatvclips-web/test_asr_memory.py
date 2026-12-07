import sys
import types
import unittest
from unittest.mock import patch, Mock
import asr_runtime
from timer_voice import should_retry_short, action_for


class SpeechMemory(unittest.TestCase):
    def tearDown(self):
        if asr_runtime._timer:
            asr_runtime._timer.cancel()
        asr_runtime.release_idle()

    def test_voice_and_captions_reuse_one_model_then_release(self):
        constructor = Mock(return_value=object())
        with patch.dict(sys.modules, {'faster_whisper': types.SimpleNamespace(WhisperModel=constructor)}):
            with asr_runtime.use_model('models') as first:
                self.assertTrue(asr_runtime.status()['loaded'])
            with asr_runtime.use_model('models') as second:
                self.assertIs(first, second)
            constructor.assert_called_once()
            asr_runtime.release_idle()
            self.assertFalse(asr_runtime.status()['loaded'])

    def test_status_does_not_wait_for_transcription_lock(self):
        import threading
        entered=threading.Event();release=threading.Event();done=threading.Event()
        def busy():
            with asr_runtime._lock:
                entered.set();release.wait(2)
        worker=threading.Thread(target=busy);worker.start();entered.wait(1)
        probe=threading.Thread(target=lambda:(asr_runtime.status(),done.set()));probe.start()
        try:self.assertTrue(done.wait(.2),'Health endpoint blocked behind ASR')
        finally:release.set();worker.join();probe.join()

    def test_normal_conversation_does_not_start_heavy_fallback(self):
        self.assertFalse(should_retry_short(['vamos pegar o carro', 'get the car']))
        self.assertFalse(should_retry_short(['receita'], command_already_handled=True))

    def test_uncertain_reset_still_has_fallback_and_variants_work(self):
        self.assertTrue(should_retry_short(['receita']))
        self.assertTrue(should_retry_short(['', '']))
        for phrase in ('reseta', 'reset', 'resset', 'rezet', 'reseta o timer'):
            self.assertEqual(action_for(phrase), 'delete')


if __name__ == '__main__':
    unittest.main()
