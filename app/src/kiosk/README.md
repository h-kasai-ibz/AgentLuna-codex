# Android Kiosk Notes

The app uses `expo-keep-awake` immediately. Full kiosk mode requires provisioning
the app as device owner and allowing Lock Task mode:

```bash
adb shell dpm set-device-owner app.luna.companion/.DeviceAdminReceiver
adb shell am start -n app.luna.companion/.MainActivity
```

Expo does not provide the DeviceAdminReceiver in this scaffold. Add a small
native module during the real-device hardening pass if strict kiosk enforcement
is required.
