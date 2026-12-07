"""Automated integration test: stop leader, restore, stop follower, restore."""
import subprocess
import time
from pathlib import Path
from cluster import PORTS, wait_ready, role
from client import Probe

ROOT = Path(__file__).resolve().parent


def compose(*args):
    print('> docker compose ' + ' '.join(args), flush=True)
    subprocess.run(['docker', 'compose', *args], cwd=ROOT, check=True, timeout=180)


def stage(probe, target, label):
    print(f'\n=== {label}: STOP {target} ===', flush=True)
    before = probe.counter
    try:
        compose('stop', '-t', '2', target)
        # The same client instance must succeed after the outage, without restart.
        start = time.monotonic()
        probe.step(timeout=75)
        elapsed = time.monotonic() - start
        state = wait_ready(set(PORTS) - {target})
        if role(target) != 'unreachable':
            raise AssertionError(f'{target} is not unreachable')
        for _ in range(2):
            probe.step()
        assert probe.counter == before + 3
        print(f'PASS: 3 verified operations with {target} offline; first operation after stop took {elapsed:.3f}s', flush=True)
        if label == 'LEADER FAILURE':
            new = next(n for n, mode in state.items() if mode == 'leader')
            assert new != target
            print(f'PASS: leader changed from {target} to {new}', flush=True)
    finally:
        compose('start', target)
        wait_ready(PORTS)
    probe.step()
    print(f'PASS: {target} recovered; same client still works', flush=True)


def main():
    compose('up', '-d')
    state = wait_ready(PORTS)
    leader = next(n for n, mode in state.items() if mode == 'leader')
    order = [leader] + [n for n in PORTS if n != leader]
    hosts = ','.join(f'127.0.0.1:{PORTS[n]}' for n in order)
    probe = Probe(hosts)
    try:
        print('\n=== BASELINE ===', flush=True)
        probe.start()
        for _ in range(3):
            probe.step()
        stage(probe, leader, 'LEADER FAILURE')
        state = wait_ready(PORTS)
        follower = next(n for n, mode in state.items() if mode == 'follower')
        stage(probe, follower, 'FOLLOWER FAILURE')
        print(f'\nALL TESTS PASSED | verified operations={probe.counter}', flush=True)
    finally:
        probe.close()


if __name__ == '__main__':
    main()
