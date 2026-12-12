"""Process-local Python audit hook used ONLY by offline audit subprocesses.

Not an OS firewall: native libraries and non-Python children need separate checks.
Only loopback TCP/DNS/UDP destinations are allowed. No patient data are recorded.
"""
import ipaddress
import json
import os
import sys


def loopback(host):
    if isinstance(host, bytes):
        host = host.decode('ascii', errors='replace')
    if host is None or str(host).lower() == 'localhost':
        return True
    try:
        return ipaddress.ip_address(str(host).split('%')[0]).is_loopback
    except ValueError:
        return False


def install():
    def audit(event, args):
        if event in {'socket.getaddrinfo', 'socket.gethostbyname', 'socket.gethostbyname_ex', 'socket.gethostbyaddr'}:
            host = args[0]
        elif event in {'socket.connect', 'socket.sendto'}:
            address = args[-1]
            if not isinstance(address, tuple):
                return  # Local IPC such as AF_UNIX is not an Internet destination.
            host = address[0]
        else:
            return
        if loopback(host):
            return
        path = os.environ.get('OFFLINE_AUDIT_EVENTS')
        if path:
            with open(path, 'a', encoding='utf-8') as output:
                output.write(json.dumps({'pid': os.getpid(), 'event': event, 'host': str(host)})+'\n')
        raise PermissionError('Offline audit: external networking is blocked')

    sys.addaudithook(audit)
    os.environ['OFFLINE_AUDIT_GUARD_ACTIVE'] = '1'
