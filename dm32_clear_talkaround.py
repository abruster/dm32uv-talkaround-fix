#!/usr/bin/env python3
"""
dm32_clear_talkaround.py  -  W0SY, Dec 2026

Clears the stuck "talkaround" flag that Baofeng DM-32UV CPS v1.59 sets on
channels created by CSV import (the [->] arrow on the radio).

What it changes: in each channel record, the byte at offset 0x1A (counted from
the start of the channel name) has bit 0x08 = talkaround. This script clears
that one bit on every channel and changes nothing else.

It never overwrites your file. It writes a new copy next to it named
    <original name>_TAcleared.<ext>

Root cause (found Dec 15 2026): the radio ships with some blocks of empty channel
memory erased to all FF bytes. The CPS fills in only the fields it knows when it
creates a channel there, so the leftover 1 bits (talkaround among them) stay.

Usage (Command Prompt, in the folder with the file):
    python dm32_clear_talkaround.py "W0SY_2612151200.data"
    python dm32_clear_talkaround.py "W0SY_2612151200.data" --check     (report only, writes nothing)
    python dm32_clear_talkaround.py "W0SY_2612151200.data" --no-zero   (skip zeroing unused slots)

By default it also sets every UNUSED channel slot (after your last channel, up to
4000) to zeros, the way the radio's clean blocks come from the factory, so channels
you add later come in clean. Existing channels are never touched by that step.
(--zero-empty is still accepted; it is now the default.)

Or drag the .data file onto this script in File Explorer.
"""
import os, sys

TABLE   = 0x21000   # channel table: 2-byte channel count, records start at +0x10
REC     = 48        # bytes per channel record
PAGEEND = 0xFF0     # last 16 bytes of each 4 KB page are not records
MAXCH   = 4000      # DM-32UV channel capacity
FLAGOFS = 0x1A      # talkaround byte within a record
FLAGBIT = 0x08

def slots(d, count):
    out, page, off = [], TABLE, 0x10
    while len(out) < count:
        if off + REC > PAGEEND:
            page += 0x1000; off = 0
        out.append(page + off); off += REC
    return out

def records(d):
    n = int.from_bytes(d[TABLE:TABLE+2], 'little')
    if not 1 <= n <= MAXCH:
        raise ValueError(f"channel count reads as {n}; this doesn't look like a DM-32UV codeplug")
    out, page, off = [], TABLE, 0x10
    while len(out) < n:
        if off + REC > PAGEEND:
            page += 0x1000; off = 0
        out.append(page + off); off += REC
    if out[-1] + REC > len(d):
        raise ValueError("file is shorter than the channel table; wrong file?")
    return out

def name(d, i):
    raw = d[i:i+16].split(b'\0')[0]
    if not raw or any(b < 32 or b > 126 for b in raw):
        raise ValueError(f"record at 0x{i:X} has no readable name; layout may differ (new CPS/firmware?). Nothing written.")
    return raw.decode('ascii')

def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    check = '--check' in sys.argv
    zero = '--no-zero' not in sys.argv
    if not args:
        print(__doc__); return 1
    src = args[0]
    d = bytearray(open(src, 'rb').read())
    recs = records(d)
    hits = []
    for k, i in enumerate(recs, 1):
        nm = name(d, i)               # validates every record before any change
        if d[i+FLAGOFS] & FLAGBIT:
            hits.append((k, nm))
    allslots = slots(d, MAXCH)
    if allslots[-1] + REC > len(d):
        raise ValueError("file too short for 4000 channel slots; wrong file?")
    dirty = [i for i in allslots[len(recs):] if any(d[i:i+REC])]
    print(f"{os.path.basename(src)}: {len(recs)} channels, talkaround flag set on {len(hits)}")
    for k, nm in hits:
        print(f"  {k:4d}  {nm}")
    print(f"Unused slots ({len(recs)+1}-{MAXCH}) not yet zeroed: {len(dirty)}")
    todo = hits or (zero and dirty)
    if check or not todo:
        print("--check: nothing written." if check else "Nothing to fix. Nothing written.")
        return 0
    for k, _ in hits:
        d[recs[k-1]+FLAGOFS] &= ~FLAGBIT & 0xFF
    if zero:
        for i in dirty:
            d[i:i+REC] = bytes(REC)
    base, ext = os.path.splitext(src)
    dst = f"{base}_TAcleared{ext}"
    if os.path.exists(dst):
        print(f"{dst} already exists; rename or delete it first. Nothing written.")
        return 1
    open(dst, 'wb').write(d)
    print(f"Cleared talkaround on {len(hits)} channels" + (f", zeroed {len(dirty)} unused slots" if zero else "") + f" -> {dst}")
    return 0

if __name__ == '__main__':
    try:
        rc = main()
    except Exception as e:
        print("ERROR:", e); rc = 1
    if len(sys.argv) == 2 and os.name == 'nt':   # dragged onto the script: keep window open
        input("\nPress Enter to close...")
    sys.exit(rc)
