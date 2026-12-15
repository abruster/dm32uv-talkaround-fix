# Fixing the Baofeng DM-32UV "stuck talkaround" bug for good

Dec 15, 2026 · @Al, W0SY

If your DM-32UV shows the talkaround arrow **\[->\]** on some repeater channels for no reason, the cause is now known, and there is a permanent fix. The radio leaves parts of its empty channel memory filled with leftover "1" bits from the factory, and the CPS never clears them when it creates a channel there. Clear those leftovers once, and the problem does not come back.

The symptom: a repeater channel you programmed with a normal + or − offset shows **\[->\]** and transmits on the receive frequency. You can turn talkaround off with a side key, and it stays off through a power cycle. But the next time you write a codeplug from the CPS, it comes back. It only hits some channels, it seems random, and it has been reported across several CPS versions.

## What is actually going on

Every channel is stored as a small record, and one bit in that record is the talkaround switch. The CPS screens and its CSV export never show that bit, so you cannot see or fix it from the CPS.

The problem comes from two things working together:

1. **The radio.** Out of the box, the radio's channel memory is split into blocks of 85 channels. Some empty blocks come zeroed (all 0 bits). Others come erased (all 1 bits, shown as FF). An erased block already has the talkaround bit "on" in every empty slot.
2. **The CPS.** When you create a channel, by typing it in or importing a CSV, the CPS writes only the fields it knows about: name, frequencies, tones, talkgroup and so on. It leaves the rest of the slot alone. In an erased block, the leftover talkaround bit stays on.

The .dat file you save carries those leftover bits along. Every write puts them back on the radio, which is why switching talkaround off on the radio never sticks.

This also explains the reports:

- **Only some channels:** only channels in the erased blocks get it.
- **Channels 1–25 never show it:** the first block is always clean, and the factory channels live there.
- **It appears once you add enough channels:** you won't see it until you go past channel 84.

## Which channels are affected

On the two radios tested, which have different serial numbers, these channel numbers fall in erased blocks. Any channel the CPS creates in these ranges comes in with talkaround stuck on. Every other range comes in clean.

| Block | Channel numbers |
| --- | --- |
| 2 | 85–169 |
| 3 | 170–254 |
| 7 | 510–594 |
| 9 | 680–764 |
| 11 | 850–934 |
| 12 | 935–1019 |
| 14 | 1105–1189 |
| 15 | 1190–1274 |
| 17 | 1360–1444 |
| 18 | 1445–1529 |
| 31 | 2550–2634 |
| 32 | 2635–2719 |
| 33 | 2720–2804 |
| 35 | 2890–2974 |
| 38 | 3145–3229 |
| 42 | 3485–3569 |
| 44 | 3655–3739 |

In the test codeplug, every one of the 468 flagged channels fell in these ranges, and no channel outside them was flagged. Your radio may have a different pattern; the fix below works either way, because it checks each slot rather than relying on this table.

## How to fix it for good

The fix is a small free script, `dm32_clear_talkaround.py`, that edits a copy of your saved .dat file. It does two things:

- clears the stuck talkaround bit on every existing channel
- with `--zero-empty`, sets every **unused** channel slot, up to 4,000, to zeros, so channels you add later come in clean

It never changes your original file, never touches your existing channels' settings, and refuses to write anything if the file doesn't look like a DM-32UV codeplug.

**Get the script:** [github.com/abruster/dm32uv-talkaround-fix](https://github.com/abruster/dm32uv-talkaround-fix)

### One-time setup

1. Install Python from [python.org](https://www.python.org/downloads/). In the installer, tick **Add python.exe to PATH**.
2. Open Command Prompt and type `python --version` to confirm it works.
3. Save `dm32_clear_talkaround.py` in the same folder as your codeplug files.

### Fixing a radio you have already programmed

1. Read the radio in the CPS and save the .dat file. **Keep a copy of this file as your backup.**
2. Run the script on that file. Either drag the .dat file onto the script in File Explorer, or in Command Prompt, in that folder, type: `python dm32_clear_talkaround.py "MyRadio.data" --zero-empty`
3. It lists every channel it fixed and saves a new file with `_TAcleared` added to the name, e.g. `MyRadio_TAcleared.data`.
4. Open the `_TAcleared` file in the CPS and write it to the radio.
5. Check a channel that used to show **\[->\]**. It should now show + or −.

From now on, use the `_TAcleared` file, or a fresh read of the radio, as your starting point. Older .dat backups still carry the bad bits.

### Setting up a brand-new radio

Do this **before** you program anything:

1. Read the new radio and save the .dat file. Keep it as your factory backup.
2. Run the script with `--zero-empty` on that file.
3. Write the `_TAcleared` file to the radio.
4. Now import your CSVs or enter channels as usual. They will come in clean.

This was tested by importing 992 channels into a zeroed new radio: none came in with talkaround stuck on.

### Checking a file

To see whether a file has the problem, without changing anything:

`python dm32_clear_talkaround.py "MyRadio.data" --check`

It lists any flagged channels and how many unused slots still hold leftover bits. If both are zero, the file is clean.

## Fixes that don't last

- **Turning talkaround off on the radio.** It survives a power cycle, but writing an older .dat file puts it back, because the bit in that file is still on.
- **Setting Forbid Talkaround on the channel.** The arrow goes away, but so does your ability to use talkaround on purpose. The bad bit is still there underneath.
- **Re-importing the CSV.** The CSV has no talkaround column, so an import can't clear it. New channels land in the same erased slots and pick up the same bits.

## Technical details for developers

This section is for firmware and CPS developers, including the RadioFoundry and dontcallmecute projects. All offsets are positions in the CPS's saved .data file (659,456 bytes); they may not match the radio's flash addresses.

**Channel table**

- Starts at 0x21000. The first two bytes are the channel count, little-endian (0x03E0 = 992).
- Records are 48 bytes, starting at 0x21010.
- The table is split into 4 KB blocks. Records stop at offset 0xFF0 in each block. The last 16 bytes are a trailer whose final byte is a block sequence number (0x12 for the first channel block, then 0x13, 0x14…).
- The first block holds 84 records; every later block holds 85. 48 blocks give 4,079 slots, covering the radio's 4,000 channels.

**Channel record (offsets within the record)**

| Offset | Contents |
| --- | --- |
| 0x00–0x0F | Name, ASCII, null-terminated |
| 0x10–0x13 | RX frequency, BCD, little-endian, 10 Hz units (442.85000 MHz = `00 50 28 44`) |
| 0x14–0x17 | TX frequency, same format |
| 0x1A | Flags. **Bit 0x08 = talkaround** |
| 0x25–0x2F | Fields the CPS doesn't initialize (see below) |

**The defect**

- On the factory radio, 17 of the channel blocks are erased to 0xFF; the rest are zeroed.
- When the CPS (v1.59 tested) creates a channel, it writes its known fields over the old slot contents and leaves the rest. In an erased block, that leaves 0x1A = `0x0B` (talkaround set) and 0x25–0x2F = `e0 01 ff ff f3 ff 00 ff ff ff ff`.
- A channel created in a zeroed block gets 0x1A = `0x00` and zeros at 0x25–0x2F.
- Toggling talkaround on the radio changes only bit 0x08 of byte 0x1A. Comparing reads taken before and after showed exactly one changed byte per channel.

**Suggested fixes**

- **CPS:** initialize every byte of a channel record when creating it, not just the fields shown on screen.
- **Firmware:** treat an erased (0xFF) slot as empty and zero it before first use, or format unused channel memory to 0x00.

Other tables in the file also have erased blocks, for example around 0x13000, 0x15000 and 0x19000. Their effect wasn't investigated. They might explain other import oddities, such as scan-list names going missing on CSV import.

## What was tested

- Two DM-32UV radios of the same hardware version, with different serial numbers. One had been programmed heavily; the other was new, read straight from the factory.
- Firmware DM32.NRF.01.049, CPS v1.59.
- The programmed radio's codeplug had 992 channels. Before the fix, 468 of them had the talkaround bit set; afterward, none did, and the \[->\] arrow was gone on the radio.
- On the new radio, the erased blocks were zeroed and written, then the same 992 channels were imported by CSV. None came in with talkaround set.

Back up your .dat file before trying this. The script writes a separate copy, but you are still writing modified data to your radio, so keep your original file in case you need to go back.

Found and fixed by Alan, W0SY, Haysville, Kansas, with help from Claude (Anthropic) for the file analysis. Corrections and results from other radios are welcome.
