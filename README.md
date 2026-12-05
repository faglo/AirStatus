# AirStatus

Check the battery of your AirPods and their case from the Windows system tray.
The tray icon shows the lower charge of the available earbuds. Right-click it
to see the individual readings or quit.

![Low battery](icons/low.png) ![Medium battery](icons/middle.png) ![Full battery](icons/full.png)

## Run on Windows

AirStatus requires a Bluetooth Low Energy adapter with Bluetooth enabled.
If a scan shows no readings, open the AirPods case close to the PC and wait for
the next refresh. Readings are reported in 10% steps as broadcast by the earbuds.

Check [Releases](https://github.com/faglo/AirStatus/releases) for published builds.
The [Windows build workflow](https://github.com/faglo/AirStatus/actions/workflows/windows.yml)
produces an `AirStatus-Windows-x64` artifact containing `AirStatus.exe`.

### Run from source

With Python 3.12 installed, open PowerShell in the cloned repository:

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe main.py
```

Adjust `UPDATE_DURATION` or `LOW_LEVEL` in `main.py` to change the refresh interval
or low-battery threshold. Custom icons can replace the matching files in `icons/`.

### Development

Run the unit tests with `.venv\Scripts\python.exe -m unittest -v`. The tests
use synthetic Bluetooth advertisements and run without connected AirPods.

## Credits

- Original scanning code adapted from [Airpods-Windows-Service](https://github.com/ohanedan/Airpods-Windows-Service).
- Battery icons by [Icons8](https://icons8.com/icon/set/battery/windows).
