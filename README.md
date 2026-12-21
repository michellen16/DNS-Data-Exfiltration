# DNS-Exfiltrator

A hands-on demonstration of **DNS data exfiltration** — a real technique used by attackers (including APT groups such as OilRig) to smuggle data out of a compromised network by hiding it inside DNS queries, which are rarely blocked or inspected by firewalls.

## Overview

Two Docker containers simulate a compromised client and an attacker-controlled DNS server:

| Container | Role | IP | MAC |
|---|---|---|---|
| `client` | The "compromised" host; reads a secret file and leaks it via crafted DNS queries | `172.28.10.12` | `02:42:ac:11:00:12` |
| `dns` | Runs `dnsmasq` as a DNS resolver, plus a listener that reconstructs the leaked file from incoming queries | `172.28.10.2` | `02:42:ac:11:00:02` |

Both run on a Docker bridge network (`hwnet`, `172.28.10.0/24`).

## How it works

### Task 1 — Basic DNS setup
`Dockerfile.dns` installs and configures `dnsmasq` (via `dnsmasq.conf`) as a working DNS resolver listening on UDP port 53. `Dockerfile.client` is configured to use it as its resolver instead of Docker's default. A normal `nslookup`/`dig` query for `cs.uic.edu` from the client is captured in `basic-dns.pcap` to verify the resolver works.

### Task 2 — Exfiltration
- **`exfiltrate.py`** (runs on `client`) reads `/secret.txt`, base64-encodes it, and splits the encoded string into ~50-character chunks. Each chunk is embedded as a subdomain label in a DNS query (e.g. `<chunk>.doesnotexist.com`) and sent with `scapy`, using an ascending DNS Transaction ID (TxID) per chunk to preserve ordering. `doesnotexist.com` is used as the base domain so no real DNS infrastructure is touched.
- **`listener.py`** (runs on `dns`) sniffs incoming UDP/53 traffic with `scapy`, filters for queries matching the `doesnotexist.com` suffix, and collects each chunk keyed by its TxID. Once collection stops, it sorts chunks by TxID, verifies the sequence is contiguous, reassembles and base64-decodes them, and writes the result back out to `/secret.txt` — fully reconstructing the original file purely from the subdomains of outbound DNS queries.
- The full attack traffic is captured in `exfil-dns.pcap`.

This works because DNS queries are typically allowed to pass through firewalls unfiltered, and the arbitrary-looking subdomain labels are an easy (if detectable, in practice) covert channel for smuggling data one query at a time.

## Files

- `docker-compose.yml` — defines the `client` and `dns` containers and the shared `hwnet` bridge network
- `Dockerfile.client` — builds the client container (networking tools, Python, `scapy` via `uv`)
- `Dockerfile.dns` — builds the DNS server container (`dnsmasq`, `scapy`, capture tools)
- `dnsmasq.conf` — `dnsmasq` configuration: listens on `172.28.10.2:53`, treats `doesnotexist.com` as local
- `exfiltrate.py` — reads, encodes, chunks, and sends `secret.txt` via crafted DNS queries
- `listener.py` — sniffs DNS queries and reconstructs `secret.txt` from them
- `secret.txt` — the file being exfiltrated (sample text — the opening of *1984*)
- `requirements.txt` — Python dependency (`scapy`)
- `basic-dns.pcap` — capture verifying the basic DNS resolver setup (Task 1)
- `exfil-dns.pcap` — capture of the full exfiltration attack in progress (Task 2)
- `HW3.md` — original assignment instructions and background

## Running it

```bash
docker-compose up --build -d
docker exec -it dns bash -c "python3 listener.py &"     # start the listener on the DNS container
docker exec -it client bash -c "python3 exfiltrate.py"  # run the exfiltration on the client
```

Capture traffic with `tcpdump` on the `dns` container to reproduce the `.pcap` files.

## Context

This was built as coursework for CS 468 on DNS fundamentals and covert channels, illustrating how a legitimate protocol (DNS) can be abused to exfiltrate data out of a network, and why DNS traffic deserves monitoring even though it's often treated as implicitly trusted.
