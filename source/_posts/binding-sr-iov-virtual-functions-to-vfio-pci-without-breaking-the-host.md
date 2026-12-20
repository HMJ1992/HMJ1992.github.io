---
title: "Binding SR-IOV Virtual Functions to vfio-pci Without Breaking the Host"
date: 2026-12-19 09:29:17
updated: 2026-12-19 09:29:17
tags:
  - cost
categories:
  - Self-Hosted
keywords: "sr-iov, vfio, pci passthrough, kvm, linux kernel, binding sr iov virtual functions to vfio pci without breaking the host"
description: "A virtual function that quietly binds to the host driver is the usual reason PCI passthrough fails, and the fix is three sysfs writes in the right order."
cover: /img/covers/4d173d72.webp
abbrlink: "4d173d72"
---
Linux 7.5 will ship the infrastructure that lets a Rust PCI driver create SR-IOV virtual functions, and the series from Danilo Krummrich is already queued in driver-core-next ahead of a merge window that Phoronix says opens next week. It is a bit over a thousand lines of new code, and it changes nothing about the failure that stops most people on the first attempt: the virtual function gets claimed by a host driver before anyone has a chance to bind it to vfio-pci.

The sysfs interface involved here has been frozen since 2012. sriov_totalvfs and sriov_numvfs arrived that November, sriov_drivers_autoprobe followed in April 2017, and the kernel's own howto still recommends the sysfs route over a [driver module parameter](/posts/ec1b1897/) for anything new. A Rust front end does not get to renegotiate an interface userspace has depended on for fourteen years, so the sequence below is the one you would have written in 2013.

What makes it worth writing down now is that the failure is silent. Nothing errors. You create four VFs, they appear in lspci, you start the guest, and it either sees no device at all or sees one that transmits into the host stack with no queue behind it. Both ends report a healthy device while no packets move.

Three things go wrong, and they go wrong in a fixed order: the count, the bind, and the group. Getting the order wrong costs an afternoon. Getting the group wrong costs a [host reboot](/posts/e23df6d3/).

## What enabling VFs actually creates

A physical function is an ordinary PCIe device carrying an SR-IOV extended capability. Until something writes a non-zero count into sriov_numvfs, the capability is inert and the card behaves like any other NIC or accelerator. Once enabled, each VF gets its own routing identifier, its own configuration space and its own memory windows, so the bus sees a genuinely separate device rather than a software construct layered over the PF.

The count is not free-form. sriov_totalvfs reports the ceiling, and the kernel ABI documentation is explicit that the number can sit below what the silicon advertises, because the PF driver may call pci_sriov_set_totalvfs() at probe time to hold some back. A value above the ceiling is rejected.

| sysfs file under the PF | What it holds | What the kernel enforces |
|---|---|---|
| sriov_totalvfs | Ceiling for this PF, possibly lowered by the driver at probe time | Counts above the value fail |
| sriov_numvfs | Current enabled count | A new non-zero value fails unless the old one is 0 |
| sriov_drivers_autoprobe | 1 by default, meaning new VFs bind immediately | Changes leave already-enabled VFs alone |

That middle row is where hand-written scripts break. The kernel does not resize a pool in place, and the ABI doc gives the exact case of writing 2 when the current value is neither 0 nor 2. You go to zero first, every time.

## The autoprobe default eats the VF before you see it

sriov_drivers_autoprobe starts at 1. The instant the VFs appear, the kernel binds each of them to whatever driver claims that vendor and device ID, which on a NIC is usually the PF's own driver family. By the time your script looks for unbound devices, there are none left, so it either errors out or, worse, passes a VF that is still owned by the host driver.

The tempting fix is to write 0 into the file after the VFs exist. That does nothing. Both the SR-IOV howto and the ABI documentation state the same restriction: the setting only applies to VFs enabled afterwards, and VFs that are already probed are untouched. The supported order is disable, write 0, re-enable.

```bash
PF=0000:41:00.0
cat /sys/bus/pci/devices/$PF/sriov_totalvfs
cat /sys/bus/pci/devices/$PF/sriov_numvfs
echo 0 > /sys/bus/pci/devices/$PF/sriov_numvfs
echo 0 > /sys/bus/pci/devices/$PF/sriov_drivers_autoprobe
echo 4 > /sys/bus/pci/devices/$PF/sriov_numvfs
for vf in /sys/bus/pci/devices/$PF/virtfn*; do
  readlink -f "$vf" | xargs basename
done
```

The virtfn links are the PF's own index of what it created, numbered from zero up to the count minus one, each pointing at the VF's device directory. Reading them beats parsing lspci, and it keeps working when a VF lands on a bus number you did not expect.

## The IOMMU group is the unit you actually own

VFIO does not hand out a device, it hands out a group. A group is the smallest set of devices the IOMMU can isolate from everything else, which is normally a single device and sometimes several. Multifunction cards with backdoors between functions defeat per-device isolation, and so do PCIe-to-PCI bridges without access control services, because traffic from behind the bridge appears to originate at the bridge. On a server NIC this usually resolves cleanly. On a consumer board with a bifurcated slot or a cheap switch it often does not, and the VF ends up sharing a group with a USB controller.

The check is a single listing:

```bash
VF=0000:41:00.2
ls -l /sys/bus/pci/devices/$VF/iommu_group/devices
```

If that directory holds anything beyond the VF and siblings you created on the same PF, then every device in the group has to go to vfio-pci, because the group only becomes usable when each device in it is either bound to a VFIO driver or unbound from any host driver. The kernel calls that a viable group; when it is not viable the container setup fails with VFIO_GROUP_FLAGS_VIABLE clear, which surfaces in libvirt as a vague complaint about the device not being assignable rather than anything that names the group.

Do the listing before writing the domain XML. If the group is contaminated by something the host needs, there are two honest options: move the card to a slot with its own root port, or accept that this VF is not assignable. The third option people reach for, ACS override patches, buys assignability with isolation, and isolation is the entire point of using VFIO instead of UIO.

## Bind one VF with driver_override, not new_id

The VFIO documentation's own example binds by writing a vendor and device ID into vfio-pci's new_id file. It works and it is the wrong tool for a pool, because new_id matches an ID and therefore captures every device with that ID. Create four identical VFs, want only the third in a guest, and new_id takes all four.

driver_override is per device. The ABI doc is clear about the two things it will not do: it does not unbind the device from its current driver, and it does not load the module. So unbind first, make sure vfio-pci is loaded, then set the override and trigger a probe.

```bash
VF=0000:41:00.2
modprobe vfio-pci
echo $VF > /sys/bus/pci/devices/$VF/driver/unbind
echo vfio-pci > /sys/bus/pci/devices/$VF/driver_override
echo $VF > /sys/bus/pci/drivers_probe
lspci -Dk -s $VF
```

The last line should report vfio-pci as the driver in use. If it still reports the NIC driver, the override never took, which usually means the write happened before the module was loaded and no probe followed. Clearing the override is an empty write, and the device returns to normal ID matching.

One detail worth knowing on a two-port card: VFs of port two can share an IOMMU group with port one's PF, depending on how the switch inside the card is wired. That is not a bug and it is not fixable from sysfs, which is why the group listing above comes before any binding work.

## Making it survive a reboot

None of this is persistent. A reboot puts the PF back to zero VFs with autoprobe at 1, because these are runtime values rather than configuration. The cleanest place to rebuild them is a oneshot unit ordered ahead of the hypervisor, so the VFs exist before libvirt starts a domain that references them.

```ini
[Unit]
Description=Create SR-IOV virtual functions for vfio-pci
After=network-pre.target
Before=libvirtd.service

[Service]
Type=oneshot
RemainAfterExit=yes
ExecStart=/usr/local/sbin/sriov-up.sh
ExecStop=/usr/local/sbin/sriov-down.sh

[Install]
WantedBy=multi-user.target
```

The down script should write 0 to sriov_numvfs rather than trusting the reboot to clear things, because a running domain holds its VF open and the count write will fail. That failure is useful: it appears in the journal as an error at shutdown instead of a host that comes back with a PF wedged mid-teardown.

A udev rule keyed on the VF address is the other common approach and the one I would skip. The rule fires when the device is added, which is inside your own creation script, and the ordering between the two is not something the kernel promises. If the rule wins the race it binds the VF to the host driver, which is the exact problem the autoprobe write existed to prevent.

## What the Rust series does and does not change

Krummrich's work brings SR-IOV support into the Rust PCI core and adds sample driver code so the pattern can be copied, which matters if you maintain an out-of-tree driver written in Rust and have been hand-rolling VF creation around a C shim. It is queued in driver-core-next, not merged to mainline as of this writing; Phoronix reports that the 7.5 merge window should open next week, with a stable release around the end of February.

What it does not do is give userspace anything new. The files in the table above are the ones your automation reads, with the same ordering rules, and a Rust PF driver enables VFs through the same core as a C one. Anyone hoping a new kernel would let them skip the disable-write-re-enable dance will be disappointed.

What stays out of scope is everything downstream of the VF existing: queue policy, representors, and the switch configuration that decides whether traffic from a VF is steered by the host or handed straight to the guest. That lives in each vendor driver and its tooling. It is the reason the same sysfs recipe yields a working passthrough NIC on one card and a VF that drops every packet on another, and no amount of kernel-side cleanup will paper over it.

So take the host you were about to configure, run the iommu_group listing on one VF, and look at what else is in that directory. If it is only your VFs, the recipe above will work tonight on any kernel from the last decade. If it is not, change the slot rather than the kernel.

## Sources

- [Rust SR-IOV and VFIO Infrastructure Coming For Linux 7.5](https://www.phoronix.com/news/Linux-7.5-Rust-SR-IOV-VFIO)
- [PCI Express I/O Virtualization Howto](https://docs.kernel.org/PCI/pci-iov-howto.html)
- [VFIO - Virtual Function I/O](https://docs.kernel.org/driver-api/vfio.html)
- [sysfs-bus-pci ABI documentation](https://www.kernel.org/doc/Documentation/ABI/testing/sysfs-bus-pci)
- [libvirt host device management](https://libvirt.org/drvnodedev.html)

## FAQ

**Why does my SR-IOV virtual function get claimed by the host driver before I can bind it to vfio-pci?**

sriov_drivers_autoprobe defaults to 1, so the kernel binds each new VF to whatever driver claims that vendor and device ID as soon as it appears. By the time your script looks for unbound devices, none are left. Writing 0 to the file after the VFs exist does nothing, because the setting only applies to VFs enabled afterwards.

**Can I change sriov_numvfs from one non-zero value to another?**

No. The kernel does not resize a pool in place, and the ABI documentation gives the exact case of writing 2 when the current value is neither 0 nor 2. You must write 0 to sriov_numvfs first, every time. A new non-zero value fails unless the old one is 0.

**Why is my VF not assignable to a guest even though it shows up in lspci?**

VFIO hands out an IOMMU group, not a device, and the group only becomes usable when every device in it is bound to a VFIO driver or unbound from any host driver. If the group holds anything beyond the VF and its siblings, such as a USB controller, the group is not viable. That surfaces in libvirt as a vague complaint about the device not being assignable.

**Should I bind the VF with new_id or driver_override?**

Use driver_override. new_id matches a vendor and device ID and therefore captures every device with that ID, so on a pool of four identical VFs it takes all four. driver_override is per device, but it does not unbind the device from its current driver and does not load the module, so unbind first and make sure vfio-pci is loaded before setting the override and triggering a probe.

**Do the VF settings survive a reboot?**

No. A reboot puts the PF back to zero VFs with autoprobe at 1, because these are runtime values rather than configuration. Rebuild them with a oneshot unit ordered ahead of the hypervisor so the VFs exist before libvirt starts a domain that references them. The down script should write 0 to sriov_numvfs rather than trusting the reboot to clear things.
