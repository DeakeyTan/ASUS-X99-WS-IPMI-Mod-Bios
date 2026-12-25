# ASUS X99-WS/IPMI · PCIe bifurcation BIOS

[简体中文](README.md) · **English** · [USB BIOS Flashback](#flash-with-usb-bios-flashback) · [Companion BMC project](https://github.com/DeakeyTan/ASUS-X99-WS-IPMI-Mod-BMC)

**4001 · Community V2.2** | **ASUS X99-WS/IPMI only** | Intended for a 40-lane CPU

Use two NVMe SSDs in one slot with a compatible passive dual-drive card. The new menu lets you give each SSD its own x4 link. Leave unused groups on Auto to keep the board's normal lane sharing. If you only need a browser console, see the BMC project above. Either modification works independently.

> [!WARNING]
> This is an unofficial modification. ASUS has not signed the changed contents. A wrong image, power loss or failed update can leave the board unable to start. Flashback can recover some failures without a programmer. Prepare a separate stock recovery drive first. Do not use this file on an X99-E WS or any other model, or in the BMC firmware updater.

## Download and verify

| File | Purpose |
|---|---|
| [X99WSI.CAP](https://github.com/DeakeyTan/ASUS-X99-WS-IPMI-Mod-Bios/raw/refs/heads/main/X99WSI.CAP) | The only file to flash, 16,779,264 bytes. Alternatively, open the [file page](X99WSI.CAP) and select Download raw file |
| [SHA256SUMS](SHA256SUMS) | SHA-256 for this mod |
| [ASUS 4001 ZIP](https://dlcdnets.asus.com/pub/ASUS/mb/Socket2011-R3/X99-WS_IPMI/BIOS/X99-WS-ASUS-IPMI-4001.zip?model=X99-WS/IPMI) · [Support page](https://www.asus.com/ca-en/supportonly/x99wsipmi/helpdesk_bios/) | Extract the original CAP for recovery. Store it separately |

In the download folder, run `shasum -a 256 X99WSI.CAP` on macOS, `sha256sum X99WSI.CAP` on Linux, or `Get-FileHash .\X99WSI.CAP -Algorithm SHA256` in Windows PowerShell. Compare all 64 digits. Stop if they differ. Never rename an HTML page, a ZIP, an unrelated CAP or a raw SPI dump to use it as an update.

- Modified V2.2　`ff97a31c808132d09dcdcdb55e2a40b4569ead9de03337342e735b0b3d1a0bdf`
- Original ASUS 4001 CAP used here, after extraction　`69807432f9fb1f77a9ee4cae5accdca465382a2a941035458afe7a8a0693f6e5`

## What changed

In English Advanced Mode, open **Advanced → PCIe Bifurcation**. Follow the slot numbers printed on the board. The setting before the slash applies to the first slot in that row. The setting after it applies to the second. `x4x4` means two independent x4 links in one slot. The updated initialization logic respects the menu choices within the board's lane routing and CPU limits. This does not add lanes or unlock extra voltage, overclocking or password controls.

| Menu row | Options |
|---|---|
| SLOT 1 / SLOT 2 | Auto, x8 / x8, x4x4 / x8, x8 / x4x4, x4x4 / x4x4 |
| SLOT 3 / SLOT 4 | Auto, x8 / x8, x4x4 / x8, x8 / x4x4, x4x4 / x4x4 |
| SLOT 5 | Auto, x4x4 |

**Example 1.** For a dual-drive card in slot 1 and an x8 NIC in slot 2, choose `x4x4 / x8` on the first row. For a GPU in slot 3 and a dual-drive card in slot 4, choose `x8 / x4x4` on the second row. Only change the groups you use.

**Example 2.** For a dual-drive card in slot 5, choose `x4x4` on the last row and leave the other two on Auto. For an x8 NIC in slot 5, use Auto. For a single x16 GPU in a paired group, choose Auto, leave its shared slot empty as directed by the board manual, then check the negotiated width.

The adapter must route the second drive to the correct lanes. A single drive running at x4 in the first socket proves little. Try each socket with a non-boot drive. Shut down, unplug AC and wait for the standby LED to go out before moving cards or drives. Use `lspci -tv`, `lspci -vv` and `lsblk` on Linux or Proxmox, or Device Manager's connection view on Windows. Recheck boot devices, NIC names and passthrough mappings after changes. PCI addresses may move. Keep a local console available.

Boot, menu and some link tests were performed with a 40-lane Xeon E5 v3. See the [simulation results](verification/evidence/sim.log) for offline coverage. A 28-lane CPU, every adapter and ten simultaneous drives across five slots have not been validated on hardware.

## PCIe slot settings

Open **Advanced → PCIe Slots**. The first two rows control the two pairs of slots. The third row controls SLOT 5. In this example, slots 1 through 4 each use x8, and slot 5 is split into two x4 links.

[![BIOS PCIe Slots menu with both pairs set to x8 / x8 and SLOT 5 set to x4x4](docs/images/pcie-slots.webp)](docs/images/pcie-slots.webp)

## Flash with USB BIOS Flashback

1. **Plan recovery.** Read the exact model on the board. Back up data and disk encryption recovery keys. Photograph SATA/RAID settings, boot mode, boot order, virtualization and PCIe settings. Label two separate USB drives, one stock and one modified. Both files must be called `X99WSI.CAP`. If booting from the second drive on a split card, first prepare another way to boot without bifurcation.
2. **Only for the old V2.0 IOU menu.** In Advanced → IIO 0, change a standalone x16 in either of the first two rows and a standalone x8 in the third row to Auto. Save with F10 and verify boot. Skip this step for stock firmware or the SLOT menu.
3. **Prepare USB.** Prefer a USB 2.0 stick with one FAT32 partition on an MBR drive. Formatting erases the stick. Put the verified CAP at its root. Check for a duplicate suffix or hidden extension, then verify the copy again.
4. **Shut down and leave standby power on.** Use the **lower port of the rear USB 2.0 7/8 pair**. The upper one is for Q-Code Logger. Hold the **USB BIOS Flashback** button for about three seconds. Release it after three flashes.
5. **Wait for sustained flashing to finish and the LED to go out.** Do not start the host, unplug USB, interrupt power, reset or press Clear CMOS. A solid light after about five seconds of flashing indicates a failed start. Check the file, name, format and port. If the modified file is still rejected, stop and try the official image.
6. **First boot.** Allow time for memory training. Press Del and check for `BIOS 4001 | V2.2` on the English Main page. The OS may still display 4001. Check storage, boot and virtualization before changing one slot group at a time. Save with F10 and check that the choice persists. Avoid importing old setup profiles.

## Recovery without a programmer

| Symptom | What to do |
|---|---|
| Setup works but a device disappeared | Restore the changed row to Auto and check again. A second split drive may disappear on Auto. Do not initialize or format a returning array member |
| No POST after changing settings | Confirm flashing has ended. Shut down, disconnect AC and wait for the standby LED to go out. Use the onboard CLR_CMOS button per manual §1.2.6, reduce to essential hardware, reconnect power and boot. This resets settings only |
| Cannot enter setup or want to return to stock | Repeat steps 3–6 with the separate **official 4001** USB stick. Flashback works independently of Windows, Proxmox and the BMC web page. Stock setup will no longer show V2.2. Restore storage and boot settings manually |
| Stock Flashback also fails or the board still will not POST | Try a known-good FAT32 drive and check the port, power, CPU and memory. If unsuccessful, stop repeating flashes. Board service or an external programmer may be required |

[Board manual](https://dlcdnets.asus.com/pub/ASUS/mb/Socket2011-R3/X99-WS_IPMI/Manual/E13678_X99-WS_IPMI_UM_V4_WEB.pdf), pp. 1-16, 2-11, 2-13, 3-1 · [ASUS Flashback guide](https://www.asus.com/us/support/faq/1038568/) · [Offline build and checks](BUILD.md)
