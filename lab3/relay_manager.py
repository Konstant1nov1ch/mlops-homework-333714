"""Keep the local relay connection alive while the user is logged in."""
import os
import signal
import socket
import subprocess
import sys
import time
from pathlib import Path

stopping = False
children = []

def stop(_signum, _frame):
    global stopping
    stopping = True
    for child in children:
        if child.poll() is None:
            child.terminate()

for sig in (signal.SIGINT, signal.SIGTERM):
    signal.signal(sig, stop)

def port_ready():
    try:
        with socket.create_connection(('127.0.0.1', 18501), timeout=1):
            return True
    except OSError:
        return False

while not stopping:
    kubectl = os.environ.get('KUBECTL_PATH', 'kubectl')
    kubeconfig = os.environ['KUBECONFIG']
    forward = subprocess.Popen([kubectl, '--kubeconfig', kubeconfig, '-n', 'itmo-student-06', 'port-forward', 'svc/pinchuk-cloud-relay', '18501:8000'], stdout=subprocess.DEVNULL)
    children = [forward]
    for _ in range(30):
        if stopping or forward.poll() is not None or port_ready():
            break
        time.sleep(1)
    if not stopping and forward.poll() is None and port_ready():
        env = os.environ.copy()
        env['RELAY_URL'] = 'http://127.0.0.1:18501'
        worker = subprocess.Popen([sys.executable, str(Path(__file__).with_name('relay_worker.py'))], env=env)
        children.append(worker)
        while not stopping and forward.poll() is None and worker.poll() is None:
            time.sleep(2)
    for child in children:
        if child.poll() is None:
            child.terminate()
        try:
            child.wait(timeout=5)
        except subprocess.TimeoutExpired:
            child.kill()
            child.wait()
    children = []
    if not stopping:
        time.sleep(5)
