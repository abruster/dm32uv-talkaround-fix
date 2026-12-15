# DM-32UV talkaround fix

Fixes the Baofeng DM-32UV bug where repeater channels show the talkaround arrow **[->]** for no reason, and the arrow comes back every time you write a codeplug from the CPS.

## The short version

The radio ships with some blocks of empty channel memory erased to all 1 bits. When the CPS creates a channel there, by typing it in or importing a CSV, it fills in only the fields it knows about. The leftover talkaround bit stays on. Your saved .dat file carries that bit along, so every write puts it back.

`dm32_clear_talkaround.py` cleans a copy of your .dat file:

- clears the stuck talkaround bit on every existing channel
- with `--zero-empty`, zeroes every **unused** channel slot (up to 4,000) so channels you add later come in clean

It never changes your original file and never touches your channels' other settings. It refuses to write anything if the file doesn't look like a DM-32UV codeplug.

## How to use it

**One-time setup:** install Python from [python.org](https://www.python.org/downloads/) and tick **Add python.exe to PATH** in the installer. Download `dm32_clear_talkaround.py` from this page (click the file, then the download button) into the folder with your codeplug files.

**Fix a programmed radio:**

1. Read the radio in the CPS and save the .dat file. Keep a copy as your backup.
2. Drag the .dat file onto the script, or in Command Prompt in that folder:
   ```
   python dm32_clear_talkaround.py "MyRadio.data" --zero-empty
   ```
3. Open the new `MyRadio_TAcleared.data` file in the CPS and write it to the radio.
4. Use that file, or a fresh read of the radio, as your starting point from now on. Older backups still carry the bad bits.

**Set up a new radio:** do the same **before** you program anything: read it, run the script with `--zero-empty`, write the result. Then import your CSVs or enter channels as usual; they come in clean.

**Just check a file** (writes nothing):
```
python dm32_clear_talkaround.py "MyRadio.data" --check
```

## Which channels are affected

On the radios tested, these channel numbers sit in erased blocks: 85–254, 510–594, 680–764, 850–1019, 1105–1274, 1360–1529, 2550–2804, 2890–2974, 3145–3229, 3485–3569, 3655–3739. Channels 1–84 are always clean. The script checks every slot, so it works even if your radio's pattern differs.

## Technical details

Offsets are positions in the CPS .data file (659,456 bytes):

- Channel table at 0x21000: 2-byte little-endian channel count, 48-byte records from 0x21010.
- 4 KB blocks; records end at 0xFF0, and the last 16 bytes are a trailer (last byte = block sequence number). The first block holds 84 records, later blocks 85.
- Record: 0x00–0x0F name; 0x10–0x13 RX and 0x14–0x17 TX frequency (BCD, little-endian, 10 Hz units); **0x1A bit 0x08 = talkaround**.
- Channels created in erased blocks get 0x1A = `0x0B` and `e0 01 ff ff f3 ff 00 ff ff ff ff` at 0x25–0x2F. Channels in zeroed blocks get zeros.

Suggested fixes for the CPS and firmware (including RadioFoundry and dontcallmecute): initialize every byte of a channel record when creating it, or zero erased channel memory before first use.

## Tested on

- Two DM-32UV radios, same hardware version, different serial numbers
- Firmware DM32.NRF.01.049, CPS v1.59
- 992-channel codeplug: 468 channels flagged before the fix, 0 after. A zeroed new radio took the same 992 channels by CSV import with none flagged.

**Back up your .dat file before you start.** The script writes a separate copy, but you are still writing modified data to your radio.

Found by Alan, W0SY, Haysville, Kansas, with help from Claude (Anthropic) for the file analysis. Reports from other radios and firmware versions are welcome; open an issue.

## License

MIT. See [LICENSE](LICENSE).
