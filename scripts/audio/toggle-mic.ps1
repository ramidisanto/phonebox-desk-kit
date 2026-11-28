# Toggles mute on the default Windows microphone and pushes the new state to the PhoneBox panel
# (key mic.muted: 1 = muted, 0 = live; the "On air" strip on the deck lights up while it is 1).
#   toggle-mic.ps1           toggle
#   toggle-mic.ps1 -Status   only print the current state (no change, nothing sent)
param([switch]$Status)

$ErrorActionPreference = "Stop"
$PushUrl = "http://127.0.0.1:8765/api/push/mic.muted"

Add-Type -TypeDefinition @"
using System;
using System.Runtime.InteropServices;

[ComImport, Guid("5CDF2C82-841E-4546-9722-0CF74078229A"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
interface IAudioEndpointVolume {
    int RegisterControlChangeNotify(IntPtr notify);
    int UnregisterControlChangeNotify(IntPtr notify);
    int GetChannelCount(out uint count);
    int SetMasterVolumeLevel(float levelDb, ref Guid context);
    int SetMasterVolumeLevelScalar(float level, ref Guid context);
    int GetMasterVolumeLevel(out float levelDb);
    int GetMasterVolumeLevelScalar(out float level);
    int SetChannelVolumeLevel(uint channel, float levelDb, ref Guid context);
    int SetChannelVolumeLevelScalar(uint channel, float level, ref Guid context);
    int GetChannelVolumeLevel(uint channel, out float levelDb);
    int GetChannelVolumeLevelScalar(uint channel, out float level);
    int SetMute([MarshalAs(UnmanagedType.Bool)] bool mute, ref Guid context);
    int GetMute([MarshalAs(UnmanagedType.Bool)] out bool mute);
}

[ComImport, Guid("D666063F-1587-4E43-81F1-B948E807363F"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
interface IMMDevice {
    int Activate(ref Guid iid, int clsCtx, IntPtr activationParams, [MarshalAs(UnmanagedType.IUnknown)] out object endpoint);
    int OpenPropertyStore(int access, out IntPtr properties);
    int GetId([MarshalAs(UnmanagedType.LPWStr)] out string id);
}

[ComImport, Guid("A95664D2-9614-4F35-A746-DE8DB63617E6"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
interface IMMDeviceEnumerator {
    int EnumAudioEndpoints(int dataFlow, int stateMask, out IntPtr devices);
    int GetDefaultAudioEndpoint(int dataFlow, int role, out IMMDevice endpoint);
}

[ComImport, Guid("BCDE0395-E52F-467C-8E3D-C4579291692E")]
class MMDeviceEnumerator { }

public static class DefaultMic {
    const int Capture = 1;   // eCapture
    const int Console = 0;   // eConsole: the "Default device" in Windows sound settings
    const int ClsCtxAll = 23;

    static IMMDevice Device() {
        var enumerator = (IMMDeviceEnumerator)new MMDeviceEnumerator();
        IMMDevice device;
        Marshal.ThrowExceptionForHR(enumerator.GetDefaultAudioEndpoint(Capture, Console, out device));
        return device;
    }

    public static string Id() {
        string id;
        Marshal.ThrowExceptionForHR(Device().GetId(out id));
        return id;
    }

    static IAudioEndpointVolume Endpoint() {
        IMMDevice device = Device();
        Guid iid = typeof(IAudioEndpointVolume).GUID;
        object endpoint;
        Marshal.ThrowExceptionForHR(device.Activate(ref iid, ClsCtxAll, IntPtr.Zero, out endpoint));
        return (IAudioEndpointVolume)endpoint;
    }

    public static bool IsMuted() {
        bool muted;
        Marshal.ThrowExceptionForHR(Endpoint().GetMute(out muted));
        return muted;
    }

    public static bool Toggle() {
        IAudioEndpointVolume endpoint = Endpoint();
        bool muted;
        Marshal.ThrowExceptionForHR(endpoint.GetMute(out muted));
        Guid context = Guid.Empty;
        Marshal.ThrowExceptionForHR(endpoint.SetMute(!muted, ref context));
        return !muted;
    }
}
"@

function Send-MicState([bool]$Muted, [string]$Name) {
    $body = @{ value = [int]$Muted; sub = $Name } | ConvertTo-Json
    try {
        Invoke-RestMethod -Method Post -Uri $PushUrl -ContentType "application/json; charset=utf-8" `
            -Body ([System.Text.Encoding]::UTF8.GetBytes($body)) -TimeoutSec 5 | Out-Null
    } catch {
        Write-Warning "could not reach the panel: $($_.Exception.Message)"
    }
}

function Get-MicName {
    # Endpoint id looks like {0.0.1.00000000}.{guid}; its friendly name lives in the MMDevices registry key.
    $guid = ([DefaultMic]::Id() -split "\.")[-1]
    $props = Get-ItemProperty "HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\MMDevices\Audio\Capture\$guid\Properties" -ErrorAction SilentlyContinue
    $device = $props.'{b3f8fa53-0004-438e-9003-51a46e139bfc},6'
    if ($device) { $device } else { "micrófono predeterminado" }
}

try {
    $name = Get-MicName
    if ($Status) {
        if ([DefaultMic]::IsMuted()) { "muted: $name" } else { "unmuted: $name" }
        exit 0
    }
    $nowMuted = [DefaultMic]::Toggle()
    Send-MicState $nowMuted $name
    if ($nowMuted) { "muted: $name" } else { "unmuted: $name" }
} catch {
    Write-Error $_
    exit 1
}
