"""Query actual ZooKeeper roles, not just container health."""
import socket
import time

PORTS = {'zoo1': 2181, 'zoo2': 2182, 'zoo3': 2183}


def role(name):
    try:
        with socket.create_connection(('127.0.0.1', PORTS[name]), timeout=2) as s:
            s.sendall(b'srvr')
            chunks = []
            while True:
                part = s.recv(4096)
                if not part:
                    break
                chunks.append(part)
        for line in b''.join(chunks).decode(errors='replace').splitlines():
            if line.startswith('Mode:'):
                return line.split(':', 1)[1].strip().lower()
        return 'not-ready'
    except OSError:
        return 'unreachable'


def roles():
    return {name: role(name) for name in PORTS}


def show(state):
    print(' | '.join(f'{name}:{PORTS[name]} = {mode}' for name, mode in state.items()), flush=True)


def wait_ready(active, timeout=90):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        state = roles()
        serving = [n for n, mode in state.items() if mode in ('leader', 'follower')]
        if set(serving) == set(active) and list(state.values()).count('leader') == 1:
            show(state)
            return state
        time.sleep(1)
    raise RuntimeError(f'Quorum did not reach expected state: {roles()}')


if __name__ == '__main__':
    show(roles())
