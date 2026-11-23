"""Run the original backend and standalone Next.js frontend on one public origin."""
import os
import signal
import subprocess
import sys
import threading
import time
import urllib.request

environment = os.environ.copy()
for key in [
    'MONDAY_API_TOKEN', 'MONDAY_DEALS_BOARD_ID', 'MONDAY_WORK_ORDERS_BOARD_ID',
    'OPENAI_API_KEY', 'ANTHROPIC_API_KEY', 'LLM_PROVIDER', 'OPENAI_MODEL',
]:
    if environment.get('SKYLARK_' + key):
        environment[key] = environment['SKYLARK_' + key]
environment['BACKEND_URL'] = 'http://127.0.0.1:8000'
environment['CORS_ALLOW_ORIGINS'] = environment.get('SKYLARK_PUBLIC_ORIGIN', 'https://ajeya95-llmfleet-sre.hf.space')
environment['DETERMINISTIC_SYNTHESIS_FALLBACK'] = 'false'
environment['OPENAI_MAX_TOKENS'] = '700'


def database_network_probe():
    """Check a future deployment prerequisite without transmitting DB credentials."""
    host = environment.get('DEPLOYMENT_MONGODB_SRV_HOST')
    if not host:
        return
    import dns.resolver
    import socket
    import ssl
    try:
        answer = next(iter(dns.resolver.resolve('_mongodb._tcp.' + host, 'SRV', lifetime=6)))
        name = str(answer.target).rstrip('.')
        with socket.create_connection((name, answer.port), timeout=8) as sock:
            with ssl.create_default_context().wrap_socket(sock, server_hostname=name):
                print('DEPLOYMENT_DATABASE_TLS_PROBE: connected', flush=True)
    except Exception as error:
        print('DEPLOYMENT_DATABASE_TLS_PROBE: unavailable (' + type(error).__name__ + ')', flush=True)


threading.Thread(target=database_network_probe, daemon=True).start()
backend = subprocess.Popen([sys.executable, '-m', 'uvicorn', 'app.main:app',
    '--host', '127.0.0.1', '--port', '8000'], env=environment)
frontend = subprocess.Popen(['node', '/app/web/server.js'], env=environment, cwd='/app/web')
children = [backend, frontend]


def stop(_signal=None, _frame=None):
    for process in children:
        if process.poll() is None:
            process.terminate()
    deadline = time.monotonic() + 5
    for process in children:
        try:
            process.wait(timeout=max(.1, deadline - time.monotonic()))
        except subprocess.TimeoutExpired:
            process.kill()


signal.signal(signal.SIGTERM, lambda *args: (stop(), sys.exit(0)))
signal.signal(signal.SIGINT, lambda *args: (stop(), sys.exit(0)))
try:
    while all(process.poll() is None for process in children):
        time.sleep(.5)
finally:
    stop()
sys.exit(1)
