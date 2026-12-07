"""One long-lived client writes and verifies persistent coordination data."""
import argparse
import logging
import time
import uuid
from kazoo.client import KazooClient
from kazoo.exceptions import ConnectionLoss, SessionExpiredError, OperationTimeoutError
from cluster import PORTS

HOSTS = ','.join(f'127.0.0.1:{port}' for port in PORTS.values())
logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(message)s', datefmt='%H:%M:%S')


class Probe:
    def __init__(self, hosts=HOSTS):
        self.zk = KazooClient(hosts=hosts, timeout=20.0, randomize_hosts=False)
        self.zk.add_listener(self.on_state)
        self.path = '/lab/probes/' + uuid.uuid4().hex
        self.counter = 0

    @staticmethod
    def on_state(state):
        logging.info('CLIENT STATE: %s', state)

    def start(self):
        self.zk.start(timeout=30)
        self.zk.ensure_path(self.path)
        logging.info('Persistent znode: %s', self.path)

    def step(self, timeout=60):
        # Retry the same value after an uncertain write; do not double-increment.
        expected = f'counter={self.counter + 1}'.encode()
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            if not self.zk.connected:
                time.sleep(0.5)
                continue
            try:
                self.zk.set_async(self.path, expected).get(timeout=8)
                self.zk.sync_async(self.path).get(timeout=8)
                actual, stat = self.zk.get_async(self.path).get(timeout=8)
                if actual != expected:
                    raise RuntimeError(f'Unexpected data: {actual!r}')
                self.counter += 1
                logging.info('WRITE+READ OK: %s | znode version=%s', actual.decode(), stat.version)
                return
            except (ConnectionLoss, SessionExpiredError, OperationTimeoutError, self.zk.handler.timeout_exception) as exc:
                logging.warning('Transient error (%s); retrying same operation', type(exc).__name__)
                time.sleep(0.5)
        raise TimeoutError('No verified write/read before deadline')

    def close(self):
        self.zk.stop()
        self.zk.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--hosts', default=HOSTS)
    args = parser.parse_args()
    probe = Probe(args.hosts)
    try:
        probe.start()
        while True:
            probe.step()
            time.sleep(1)
    except KeyboardInterrupt:
        logging.info('Stopped by user')
    finally:
        probe.close()


if __name__ == '__main__':
    main()
