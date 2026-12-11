"""Lifecycle test for the BusyBox service; run on Linux, including the Capsule."""

import os
from pathlib import Path
import subprocess
import tempfile
import time
import unittest


@unittest.skipUnless(os.name == "posix", "Requires the target Linux shell")
class SupervisorTests(unittest.TestCase):
    def test_crash_recovery_and_manual_stop(self):
        source = Path(
            os.environ.get(
                "ALISA_SERVICE_SOURCE",
                Path(__file__).resolve().parents[1] / "deploy/S99alisa",
            )
        ).read_text()
        with tempfile.TemporaryDirectory(prefix="capsula-service-test-") as directory:
            root = Path(directory)
            service = root / "S99alisa"
            text = source.replace("/etc/init.d/S99alisa", str(service))
            text = text.replace("/tmp/alisa-runtime", str(root / "runtime"))
            text = text.replace("/run/alisa", str(root / "alisa"))
            text = text.replace("/data/alisa", str(root / "data"))
            text = text.replace("/tmp/alisa", str(root / "tmp-alisa"))
            start = text.index("start_worker() {")
            end = text.index('case "$1" in', start)
            text = text[:start] + "start_worker() { sleep 60 & wait; }\n" + text[end:]
            # Shorten only the observer poll/backoff, keeping production logic.
            text = text.replace("sleep 5", "sleep 1").replace("delay=5", "delay=1")
            service.write_text(text)
            service.chmod(0o755)
            worker_file = root / "alisa-worker.pid"
            log = root / "data/supervisor.log"

            def command(action):
                subprocess.run([str(service), action], check=True, timeout=25)

            def wait_for(predicate):
                deadline = time.monotonic() + 15
                while time.monotonic() < deadline:
                    if predicate():
                        return
                    time.sleep(0.1)
                self.fail("Timed out waiting for service lifecycle event")

            try:
                command("start")
                wait_for(worker_file.exists)
                first = int(worker_file.read_text())
                os.kill(first, 9)
                wait_for(
                    lambda: worker_file.exists()
                    and int(worker_file.read_text()) != first
                )
                self.assertIn("code=137", log.read_text())
                command("stop")
                time.sleep(2)
                self.assertFalse(worker_file.exists())
                self.assertIn("STOPPED", log.read_text())
                self.assertNotEqual(
                    subprocess.run(
                        [str(service), "status"], stdout=subprocess.DEVNULL
                    ).returncode,
                    0,
                )
            finally:
                subprocess.run([str(service), "stop"], timeout=25)
