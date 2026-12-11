"""Play a cached activation sound without starting a Python worker."""

import os
from pathlib import Path
import subprocess
import threading
import time


def prepare_wake(assets, mpg, env):
    """Decode once, never on the activation path."""
    mp3 = Path(assets) / "wake.mp3"
    wav = Path(assets) / "wake.wav"
    if wav.exists() and (
        not mp3.exists() or wav.stat().st_mtime >= mp3.stat().st_mtime
    ):
        return str(wav)
    temporary = str(wav) + ".new"
    decode_env = env.copy()
    decode_env["LD_LIBRARY_PATH"] = mpg + "/usr/lib/aarch64-linux-gnu"
    try:
        subprocess.run(
            [mpg + "/usr/bin/mpg123.bin", "-q", "-e", "s16", "-w", temporary, str(mp3)],
            env=decode_env,
            check=True,
            capture_output=True,
            timeout=15,
        )
        os.replace(temporary, wav)
    finally:
        Path(temporary).unlink(missing_ok=True)
    return str(wav)


class ActivationCue:
    """The subset of multiprocessing.Process used by the controller."""

    def __init__(self, path, guard, env):
        self.guard = guard
        self.lease = time.monotonic() + 5
        guard.value = self.lease
        try:
            self.process = subprocess.Popen(
                ["paplay", "--latency-msec=40", "--device=master", path],
                env=env,
                start_new_session=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        except OSError:
            guard.value = time.monotonic() + 1
            raise
        self.watcher = threading.Thread(target=self._finish, daemon=True)
        self.watcher.start()

    def _finish(self):
        try:
            self.process.wait(timeout=10)
        except subprocess.TimeoutExpired:
            self.process.kill()
            self.process.wait()
        finally:
            # A cancelled cue must not overwrite a newer cue's mask.
            if self.guard.value == self.lease:
                self.guard.value = time.monotonic() + 1

    @property
    def pid(self):
        return self.process.pid

    @property
    def exitcode(self):
        return self.process.poll()

    def is_alive(self):
        return self.process.poll() is None

    def join(self, timeout=None):
        self.watcher.join(timeout)

    def terminate(self):
        self.process.terminate()

    def kill(self):
        self.process.kill()
