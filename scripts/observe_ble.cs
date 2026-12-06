using System;
using Windows.Devices.Bluetooth.Advertisement;

// A managed delegate is required: Windows PowerShell cannot subscribe directly
// to WinRT events, and callbacks cannot run PowerShell on a native event thread.
public static class ESPBLEObserver {
    private static BluetoothLEAdvertisementWatcher watcher;
    public static volatile string Result;
    public static void Start() {
        Result = null;
        watcher = new BluetoothLEAdvertisementWatcher();
        watcher.ScanningMode = BluetoothLEScanningMode.Passive;
        watcher.Received += OnReceived;
        watcher.Start();
    }
    private static void OnReceived(BluetoothLEAdvertisementWatcher sender, BluetoothLEAdvertisementReceivedEventArgs args) {
        if (args.Advertisement.LocalName == "ESP-OS-Diag") {
            Result = "{\"status\":\"passed\",\"name\":\"external_ble_reception\",\"local_name\":\"ESP-OS-Diag\",\"address\":" + args.BluetoothAddress + ",\"rssi\":" + args.RawSignalStrengthInDBm + "}";
        }
    }
    public static bool Aborted() { return watcher != null && watcher.Status == BluetoothLEAdvertisementWatcherStatus.Aborted; }
    public static void Stop() { if (watcher != null) watcher.Stop(); }
}
