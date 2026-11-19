"""Answers multicast DNS for <name>.local (default copypro.local), so phones on the shop Wi-Fi can open
http://copypro.local:<port> instead of an IP address. Only answers A (IPv4) questions for that one name."""
import socket
import struct
import threading

from .mobile import local_addresses

GROUP, PORT = "224.0.0.251", 5353


def _read_name(data, off, depth=0):
    """DNS name at `off` (with compression pointers) -> (name, offset after it)."""
    labels = []
    while True:
        n = data[off]
        if n == 0:
            return ".".join(labels), off + 1
        if n & 0xC0 == 0xC0:
            if depth > 8:
                raise ValueError("pointer loop")
            ptr = struct.unpack(">H", data[off:off + 2])[0] & 0x3FFF
            rest, _ = _read_name(data, ptr, depth + 1)
            return ".".join(labels + [rest]) if rest else ".".join(labels), off + 2
        labels.append(data[off + 1:off + 1 + n].decode("utf-8", "replace"))
        off += 1 + n


def _name_bytes(name):
    return b"".join(bytes([len(p)]) + p.encode() for p in name.split(".")) + b"\0"


class Responder:
    def __init__(self, name="copypro"):
        self.host = name.lower() + ".local"
        self.sock, self.running, self.answered = None, False, 0

    def start(self):
        """OSError when UDP 5353 cannot be shared on this PC; the IP links still work then."""
        if self.running:
            return
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM, socket.IPPROTO_UDP)
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)   # Windows' own mDNS service uses the port too
        s.bind(("", PORT))
        for ip in local_addresses():
            try:
                s.setsockopt(socket.IPPROTO_IP, socket.IP_ADD_MEMBERSHIP, socket.inet_aton(GROUP) + socket.inet_aton(ip))
            except OSError:
                pass
        s.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_TTL, 255)
        s.settimeout(1.0)
        self.sock, self.running = s, True
        threading.Thread(target=self._loop, daemon=True, name="mdns").start()

    def stop(self):
        self.running = False
        if self.sock:
            self.sock.close()
        self.sock = None

    def _loop(self):
        while self.running:
            try:
                data, addr = self.sock.recvfrom(9000)
            except socket.timeout:
                continue
            except OSError:
                break
            try:
                self._handle(data, addr)
            except (IndexError, ValueError, struct.error, OSError):
                pass   # malformed or foreign packet: ignore

    def _ip_for(self, peer):
        ips = local_addresses()
        same = [ip for ip in ips if ip.rsplit(".", 1)[0] == peer.rsplit(".", 1)[0]]
        return (same or ips or ["127.0.0.1"])[0]

    def _handle(self, data, addr):
        tid, flags, qdcount = struct.unpack(">HHH", data[:6])
        if flags & 0x8000:
            return                                   # an answer from someone else
        off = 12
        for _ in range(qdcount):
            start = off
            name, off = _read_name(data, off)
            qtype, qclass = struct.unpack(">HH", data[off:off + 4])
            off += 4
            if name.lower().rstrip(".") != self.host or qtype not in (1, 255):
                continue
            ip = self._ip_for(addr[0])
            answer = _name_bytes(self.host) + struct.pack(">HHIH", 1, 0x8001, 120, 4) + socket.inet_aton(ip)
            if addr[1] == PORT and not qclass & 0x8000:      # normal mDNS: answer to the group
                pkt, dest = struct.pack(">HHHHHH", 0, 0x8400, 0, 1, 0, 0) + answer, (GROUP, PORT)
            else:                                            # one-shot / unicast-response query: answer the asker
                question = data[start:off]
                pkt, dest = struct.pack(">HHHHHH", tid, 0x8400, 1, 1, 0, 0) + question + answer, addr
            self.sock.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_IF, socket.inet_aton(ip))
            self.sock.sendto(pkt, dest)
            self.answered += 1


def query(name, timeout=2.0):
    """Ask the network who has `name` (one-shot mDNS). Returns the IPv4 or None. Used by the self-test."""
    q = struct.pack(">HHHHHH", 0x1234, 0, 1, 0, 0, 0) + _name_bytes(name) + struct.pack(">HH", 1, 1)
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.settimeout(timeout)
        for ip in local_addresses():   # send on every adapter: the default one may be a dead 169.254 link
            s.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_IF, socket.inet_aton(ip))
            s.sendto(q, (GROUP, PORT))
        try:
            while True:
                data, _ = s.recvfrom(9000)
                if data[:2] == b"\x12\x34" and struct.unpack(">H", data[6:8])[0]:
                    return socket.inet_ntoa(data[-4:])
        except socket.timeout:
            return None
