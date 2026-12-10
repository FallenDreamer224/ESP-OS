"""Owner policy: keep the laptop on its ordinary Internet connection."""
class NetworkPolicyBlocked(RuntimeError):
    pass

def block_laptop_wifi_changes():
    raise NetworkPolicyBlocked(
        "BLOCKED by owner instruction: do not change the laptop Wi-Fi, "
        "connect it to the ESP32 AP, or add/remove WLAN profiles. "
        "Use USB for the laptop and the owner phone for ESP32 Wi-Fi tests. "
        "No network change was attempted."
    )
