"""One serialized speech model, released after 15 seconds without work."""
from contextlib import contextmanager
from pathlib import Path
import gc
import threading

_lock = threading.RLock()
_model = None
_key = None
_timer = None
IDLE_SECONDS = 15


def release_idle():
    global _model, _key, _timer
    with _lock:
        _model = None
        _key = None
        _timer = None
    gc.collect()


def status():
    # This is an advisory snapshot. Never wait for a transcription to finish
    # just to answer /api/engine and initialize the interface.
    return {'loaded': _model is not None, 'idle_release_seconds': IDLE_SECONDS,
            'shared_model': True, 'cpu_threads': 1}


@contextmanager
def use_model(models):
    global _model, _key, _timer
    key = str(Path(models).resolve())
    with _lock:
        if _timer is not None:
            _timer.cancel()
            _timer = None
        if _model is None or _key != key:
            from faster_whisper import WhisperModel
            _model = WhisperModel('small', device='cpu', compute_type='int8',
                                  cpu_threads=1, download_root=key, local_files_only=True)
            _key = key
        try:
            yield _model
        finally:
            _timer = threading.Timer(IDLE_SECONDS, release_idle)
            _timer.daemon = True
            _timer.start()
