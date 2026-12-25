---
title: "Enable Windows Sandbox and Map Folders With a wsb Config File"
date: 2026-12-25 09:26:30
updated: 2026-12-25 09:26:30
tags:
  - cost
categories:
  - Self-Hosted
keywords: "windows, virtualization, enable windows sandbox and map folders with a wsb config file"
description: "Windows Sandbox ships with Windows 11 Pro and is rarely enabled; the useful part is a wsb configuration file that turns networking off, maps a read-only folder and runs one logon command."
cover: /img/covers/e4e21e9c.webp
abbrlink: "e4e21e9c"
---
XDA Developers published a piece this week arguing that Windows Sandbox is the most useful thing already on a Windows 11 machine and the one most people never switch on. The feature needs no download on Pro, Enterprise or Education, yet the first launch puts a bare desktop in front of you with networking wide open, no folders shared in, and nothing to test, which is roughly why the checkbox stays empty on so many machines. The part that makes it useful is one XML file with a `.wsb` extension, and it is worth writing once and keeping on the desktop.

Windows Sandbox ships as an [optional feature](/posts/ec1b1897/) named `Containers-DisposableClientVM`. Microsoft's documentation describes it as a disposable virtual machine that runs on the Microsoft hypervisor, launches in a few seconds, and deletes all software, files and state when the window closes. Host-installed applications are not available inside; anything needed there has to be installed in the session, and each launch starts from a clean instance.

Two properties of that model catch people out. Only one sandbox can run at a time, and the default launch is more permissive than it sounds, since networking, clipboard and microphone are all on. The documented defaults are in this table, and every one of them can be changed from the configuration file.

| Setting | Default when launched from Start | Element in the wsb file |
|---|---|---|
| Memory | 4 GB maximum | `<MemoryInMB>` |
| Virtualized GPU | Enabled on non-Arm64 devices | `<vGPU>` |
| Networking | Enabled, attached to the host's Hyper-V default switch | `<Networking>` |
| Clipboard | Shared in both directions | `<ClipboardRedirection>` |
| Audio input | Host microphone shared | `<AudioInput>` |
| Video input | Not shared | `<VideoInput>` |
| Printer redirection | Off | `<PrinterRedirection>` |
| Protected client | Off | `<ProtectedClient>` |

## Check the three prerequisites before hunting for the checkbox

Edition is the first gate: Windows Pro, Enterprise, Education and Pro Education/SE support Windows Sandbox, and the documentation states plainly that Home is not supported. The rest of the list is hardware and firmware: Arm64 on Windows 11 22H2 and later or AMD64, virtualization enabled in firmware, at least 4 GB of RAM with 8 GB recommended, at least two CPU cores with four cores plus hyper-threading recommended, and 1 GB of free disk space. Inside a virtual machine, nested virtualization has to be exposed to the guest.

Three one-line checks in an elevated PowerShell settle whether the machine can host a sandbox:

```powershell
(Get-CimInstance Win32_Processor).VirtualizationFirmwareEnabled
(Get-CimInstance Win32_ComputerSystem).HypervisorPresent
Get-WindowsOptionalFeature -Online -FeatureName Containers-DisposableClientVM | Select-Object FeatureName, State
```

A false from the firmware line means the CPU virtualization extensions are switched off in the firmware setup, and no Windows-side change fixes that. A true there paired with a false from `HypervisorPresent` is the other pattern worth knowing: the CPU is capable but the hypervisor is not starting, so check what the boot entry carries.

```powershell
bcdedit /enum "{current}" | Select-String hypervisor
```

That prints the `hypervisorlaunchtype` value. The sandbox documentation says the feature relies on the hypervisor to run a separate kernel, so a host where the hypervisor never loads is the wrong place to debug the sandbox itself. When the requirements are not met, the Windows Sandbox checkbox in the Turn Windows features on or off dialog appears greyed out rather than reporting an error, which is why the missing firmware toggle is easy to miss.

## Enable the feature and restart once

The optional feature can be turned on with one command, documented on the Install Windows Sandbox page. The elevated PowerShell session is required, and a restart is needed when it finishes:

```powershell
Enable-WindowsOptionalFeature -FeatureName "Containers-DisposableClientVM" -All -Online
```

The `FeatureName` string is the value to reuse in any script or provisioning tooling; the display name in Settings is not what the DISM module expects. After the restart the third check above should report `Enabled`, and Windows Sandbox appears in the Start menu. Two build-specific details are worth noting before relying on the inside. From Windows 11 24H2, inbox store applications such as Calculator, Photos, Notepad and Terminal are not present in the sandbox, so a [test plan](/posts/123e7830/) that starts with opening Notepad needs a replacement. From Windows 11 22H2, data survives restarts initiated from within the sandbox, which matters when the thing being tested is an installer that requires a reboot; that is a change from the older behaviour where every reboot of the sandbox threw the state away.

## Write the wsb file that does the real work

Configuration files have been supported since Windows 10 build 18342 and are XML with the `.wsb` extension. They are launched by double-clicking, or from a command prompt with the filename alone. A working file for exactly the case XDA describes, opening a file that arrived from somewhere unknown, looks like this:

```xml
<Configuration>
  <vGPU>Disable</vGPU>
  <Networking>Disable</Networking>
  <ClipboardRedirection>Disable</ClipboardRedirection>
  <MemoryInMB>4096</MemoryInMB>
  <MappedFolders>
    <MappedFolder>
      <HostFolder>C:\Users\Public\Downloads</HostFolder>
      <SandboxFolder>C:\temp</SandboxFolder>
      <ReadOnly>true</ReadOnly>
    </MappedFolder>
    <MappedFolder>
      <HostFolder>C:\SandboxScripts</HostFolder>
      <SandboxFolder>C:\scripts</SandboxFolder>
      <ReadOnly>true</ReadOnly>
    </MappedFolder>
  </MappedFolders>
  <LogonCommand>
    <Command>powershell.exe -ExecutionPolicy Bypass -File C:\scripts\inspect.ps1</Command>
  </LogonCommand>
</Configuration>
```

Each element maps to the documented behaviour. `HostFolder` is the directory on the host, and it has to exist already, since a missing host folder makes the container fail to start. `SandboxFolder` is the destination inside; it is created if absent, and when it is omitted the folder lands on the container user's desktop. That user is `WDAGUtilityAccount`, which is the account to reference when a script inside the sandbox needs a writable path. `ReadOnly` accepts true or false and defaults to false; with false, edits made during a session to the mapped folder persist after the sandbox is disposed, so a read-only mapping is the right setting for anything downloaded. Folders are mapped before the logon command runs, which is what allows that command to reference a script that lives in the mapped directory. Beginning with Windows 11 23H2, environment variables are allowed in the paths; on earlier builds they are not, so use literal paths there.

## Keep the logon command to a single line

`LogonCommand` takes one `Command` element. The documentation is explicit that simple things such as launching an executable work directly, while anything with multiple steps belongs in a script file that gets mapped in and then executed. The command runs once the sandbox has signed in, under the container user account, which the documentation says should be an administrator account. A small script covers the part most people actually want, which is a list of what landed in the shared folder before anything in it is opened:

```powershell
$out = "C:\Users\WDAGUtilityAccount\Desktop\inventory.csv"
Get-ChildItem C:\temp -Recurse -File |
  Select-Object FullName, Length, LastWriteTime |
  Export-Csv -Path $out -NoTypeInformation
Start-Process explorer.exe -ArgumentList "C:\temp"
```

Because the mapping in the configuration file above is read-only, the script writes its output to the container user's desktop rather than back into `C:\temp`. Nothing written inside the sandbox reaches the host's Downloads folder once the window closes, and that includes a dropped payload anyone might expect to survive.

## The settings that matter for an untrusted file

Disabling networking is the documented way to cut the attack surface, and the same page warns that leaving it enabled can expose untrusted applications to the internal network. Disabling vGPU drops the sandbox back to software rendering through the Windows Advanced Rasterization Platform, which is slower but removes a device path; the documentation also notes that enabling virtualized GPU can increase the sandbox's attack surface. If microphone or webcam access is irrelevant to the task, their documented defaults are worth reversing, since audio input ships enabled and video input ships disabled. The default memory ceiling is 4 GB, raising it is a one-line change, and a value too small to boot is raised to 2048 MB rather than failing.

| Risk | Default launch | With the config above |
|---|---|---|
| Network reach | Host default switch | No network adapter |
| Host folder access | Clipboard only | Read-only folder mapping |
| Files written back | Clipboard paste | None, mapping is read-only |
| GPU device | Virtualized GPU on | Software rendering |

## Where launches still fail

Three failures account for most of the confusion. The checkbox is greyed out when edition or firmware requirements are not met, so the fix lives in firmware setup or in the Windows edition, not in the sandbox. The window closes immediately when a mapped `HostFolder` path does not exist on the host, or when it points at a relative path, which the documentation says is unsupported. A sandbox that starts but looks empty is usually the 24H2 behaviour where inbox store applications are absent, together with the fact that no host software is visible from inside.

Two further limits belong in the plan rather than in the troubleshooting list. Only one instance runs at a time, so two suspicious files mean two sessions, and the window size is not configurable. On Arm64 the vGPU default differs from x64, and the documentation lists video input and printer redirection as disabled by default everywhere, so an expectation that a host printer appears inside is wrong from the start.

## A repeatable first run

Save the configuration above as `Downloads.wsb` next to the Downloads folder rather than inside it, double-click it, and let the logon command drop you in `C:\temp` with the file list already written to the desktop. If the session comes up without a network icon and Explorer shows the mapped folder in read-only mode, the file is wired correctly. The next unfamiliar installer that arrives by mail or chat gets opened by double-clicking that file instead of the executable, which is the whole point XDA was making; the executable never sees the host, and closing the window is the cleanup.

## Sources
- [Windows Sandbox](https://learn.microsoft.com/en-us/windows/security/application-security/application-isolation/windows-sandbox/)
- [Install Windows Sandbox](https://learn.microsoft.com/en-us/windows/security/application-security/application-isolation/windows-sandbox/windows-sandbox-install)
- [Use and configure Windows Sandbox](https://learn.microsoft.com/en-us/windows/security/application-security/application-isolation/windows-sandbox/windows-sandbox-configure-using-wsb-file)
- [Windows Sandbox sample configuration files](https://learn.microsoft.com/en-us/windows/security/application-security/application-isolation/windows-sandbox/windows-sandbox-sample-configuration)
- [Enable-WindowsOptionalFeature](https://learn.microsoft.com/en-us/powershell/module/dism/enable-windowsoptionalfeature)

## FAQ

**Do I need Windows Pro to use Windows Sandbox?**

Yes. Windows Sandbox is supported on Pro, Enterprise, Education, and Pro Education/SE editions. Microsoft's documentation states plainly that Home is not supported. On a supported edition the feature needs no download.

**Why is the Windows Sandbox checkbox greyed out?**

The checkbox appears greyed out when the requirements are not met, rather than reporting an error. Edition, firmware virtualization, RAM, CPU cores, and free disk space are the gates. A false from the firmware virtualization check means the CPU extensions are switched off in firmware setup, and no Windows-side change fixes that.

**Can I share a folder from my host machine into the sandbox?**

Yes, using `MappedFolders` in the `.wsb` file. `HostFolder` is the directory on the host and must already exist, since a missing host folder makes the container fail to start. `SandboxFolder` is the destination inside, created if absent, and `ReadOnly` defaults to false.

**Does anything I create inside the sandbox survive after it closes?**

No. The sandbox deletes all software, files and state when the window closes. With a read-only mapping, nothing written inside reaches the host folder either. Edits to a mapped folder persist only when `ReadOnly` is set to false.

**Can I run more than one sandbox at a time?**

No. Only one sandbox can run at a time. Each launch starts from a clean instance, and host-installed applications are not available inside, so anything needed there has to be installed in the session.
