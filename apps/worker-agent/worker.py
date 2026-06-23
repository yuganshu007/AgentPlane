from __future__ import annotations

import time


def run_worker_loop() -> None:
    print("AgentPlane worker started. Queue integration placeholder is ready for Azure or local broker mode.")
    while True:
        time.sleep(30)


if __name__ == "__main__":
    run_worker_loop()
