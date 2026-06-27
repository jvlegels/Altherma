# Altherma Local Monitor

A local-only, read-only monitoring app for Daikin Altherma 3 heat pumps. It is designed for fault diagnosis and general monitoring when the official Daikin Wi-Fi/LAN module is not installed, while still leaving extension points for that adapter if it is added later.

The current implementation includes a working FastAPI backend, SQLite storage, Server-Sent Events for live updates, a simple responsive dashboard, CSV export, tests, Docker files, and a simulator source so you can run the project before connecting hardware.

## What this project does and does not do

**It does:**

- Poll a configurable data source and store measurements in SQLite.
- Display current values, connection health, alerts, and simple historical graphs.
- Export measurement history as CSV.
- Log raw serial frames/messages for debugging.
- Provide read-only extension points for X10A serial, P1/P2 experiments, LAN adapter HTTP probing, and simulator data.
- Keep running when some values are unknown, missing, or temporarily unavailable.

**It does not yet:**

- Guarantee complete decoding of Daikin proprietary frames for every Altherma 3 model.
- Send control/write commands to the heat pump. Control is intentionally disabled by default and should remain separated from monitoring.
- Make electrical work safe. You must verify your exact indoor-unit model, service manual, and connector pinout before connecting anything.

## Required hardware

### Preferred first build: ESP32 bridge connected to X10A serial

The recommended path is to start with an **ESP32 connected to the indoor unit's X10A service/communication serial header**, using the ESP32 only as a low-voltage bridge that forwards decoded or raw read-only messages over USB serial, Wi-Fi, MQTT, or HTTP. This follows the general approach used by ESPAltherma and ESPHome Altherma projects and avoids putting a Raspberry Pi inside or near the heat-pump electronics.

**Shopping list:**

- ESP32 development board with USB power/data.
- Model-appropriate connector/cable for the Daikin indoor-unit X10A header.
- Verified level shifting or opto-isolation hardware appropriate for the signal voltage on your unit.
- Dupont/JST leads or a crimped harness that cannot short adjacent pins.
- USB power supply for the ESP32, or a safe isolated low-voltage supply.
- Optional enclosure, strain relief, labels, and a multimeter.

**Wiring principles:**

1. Obtain the service manual for your exact Daikin indoor-unit model.
2. Identify X10A pin numbering, signal names, voltage levels, ground/reference, and whether the port is UART-like or uses another signaling arrangement.
3. Confirm levels with a meter or scope before attaching an ESP32 GPIO. ESP32 GPIO is **not 5 V tolerant**.
4. Use opto-isolation or a proven level shifter when there is any doubt about grounds, voltage levels, or transients.
5. Start read-only. Connect receive lines first where feasible; do not transmit commands until the protocol and electrical interface are understood.
6. Mechanically secure the wiring so vibration cannot loosen or short it.

### Option comparison

| Option | Pros | Cons | Best use |
| --- | --- | --- | --- |
| ESP32 + X10A serial | Inexpensive, close to proven community projects, can bridge data to this app, keeps the main server away from the heat-pump PCB | Requires exact pinout and level verification; protocol mappings vary by model/firmware | Preferred first build for local diagnostics without official adapter |
| Raspberry Pi + USB/serial interface | Simple Linux host for this app; direct USB serial support; easy SQLite storage | Pi and USB adapter must be electrically protected; more hardware near the unit; level shifting still required | Bench testing or installations where a Pi is already safely mounted nearby |
| Official Daikin LAN adapter BRP069A61/BRP069A62 | Vendor hardware, network based, less custom wiring | Not installed in this scenario; exposed values may be limited versus service bus; adapter API differs by firmware/integration | Future upgrade path if installed later |

### X10A, P1/P2, and voltage warnings

- **Do not assume connector names imply safe voltage.** X10A and P1/P2 availability, pinout, voltage, and protocol can vary by indoor-unit model and region.
- **P1/P2 is commonly a controller bus**, not a plain 3.3 V UART. Use hardware and decoding approaches designed for that bus, such as the P1P2MQTT project, rather than connecting it directly to GPIO.
- Never connect ESP32/Raspberry Pi pins directly to an unknown heat-pump connector.
- Use proper level shifting, opto-isolation, fusing where appropriate, and strain relief.
- If the indoor unit cover must be opened near mains-voltage wiring, treat this as electrical work. If you are not qualified and legally allowed to do that work, hire a professional.
- **You must verify the exact Daikin model and connector pinout before connecting anything.** This README is a project guide, not a service manual.

## Software architecture

```text
FastAPI app
├── data sources
│   ├── simulator          working today, no hardware needed
│   ├── x10a_serial        read-only serial line reader + parser extension point
│   ├── p1p2               placeholder using the serial source interface
│   └── lan_adapter        read-only HTTP probing extension point
├── parsers
│   └── x10a.py            key/value parser plus starter sensor mapping
├── SQLite storage         historical measurements
├── Server-Sent Events     live dashboard updates
├── CSV export             /api/export.csv
└── responsive web UI      current values, status, graph
```

The parser currently supports safe text frames such as:

```text
LWT=34.2;RWT=30.1;OUTDOOR=7.5;FLOW=13.4;PUMP=on;COMPRESSOR=running;MODE=heating;POWER=1050;ERROR=
```

Real hardware bridges can either emit this simple format or add a model-specific binary decoder under `app/altherma_monitor/parsers/`.

## Recommended first build path

1. Run the app with the simulator and confirm the dashboard works.
2. Build or flash an ESP32 bridge based on community knowledge for your exact Altherma model.
3. Make the bridge emit raw logs and, ideally, text key/value frames over USB serial.
4. Configure this app with `ALTHERMA_SOURCE=x10a_serial` and the correct `/dev/ttyUSB*` device.
5. Add parser mappings gradually as you verify sensors against the heat pump display/service menu.

## Installation

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e '.[test]'
cp .env.example .env
python -m altherma_monitor
```

Open <http://127.0.0.1:8000>.

## Configuration examples

`.env` is loaded automatically:

```env
ALTHERMA_SOURCE=simulator
ALTHERMA_SQLITE_PATH=data/altherma.sqlite3
ALTHERMA_POLL_INTERVAL_SECONDS=5
ALTHERMA_RAW_LOG_PATH=data/raw_frames.log
ALTHERMA_SERIAL_PORT=/dev/ttyUSB0
ALTHERMA_SERIAL_BAUDRATE=9600
ALTHERMA_BIND_HOST=127.0.0.1
ALTHERMA_BIND_PORT=8000
ALTHERMA_ENABLE_CONTROL_COMMANDS=false
```

A YAML example is provided in `config.example.yaml` for documentation and future tooling.

## Run on a Raspberry Pi

```bash
sudo apt update
sudo apt install -y python3-venv python3-pip git
cd /opt
git clone <this-repository-url> altherma-monitor
cd altherma-monitor
python3 -m venv .venv
source .venv/bin/activate
pip install -e '.[test]'
cp .env.example .env
python -m altherma_monitor
```

For a USB serial adapter or ESP32 bridge, set:

```env
ALTHERMA_SOURCE=x10a_serial
ALTHERMA_SERIAL_PORT=/dev/ttyUSB0
ALTHERMA_SERIAL_BAUDRATE=9600
```

You may need to add the service user to the `dialout` group on Raspberry Pi OS:

```bash
sudo usermod -aG dialout $USER
```

Log out and back in after changing groups.

## Run with an ESP32 bridge

1. Wire the ESP32 to the verified X10A interface using appropriate level shifting or opto-isolation.
2. Program the ESP32 to output one text frame per line over USB serial, for example:

   ```text
   LWT=34.2;RWT=30.0;OUTDOOR=8.1;FLOW=14.0;PUMP=on;COMPRESSOR=running;MODE=heating;ERROR=
   ```

3. Connect the ESP32 USB cable to the host running this app.
4. Configure `.env`:

   ```env
   ALTHERMA_SOURCE=x10a_serial
   ALTHERMA_SERIAL_PORT=/dev/ttyUSB0
   ALTHERMA_SERIAL_BAUDRATE=9600
   ```

5. Start the app and inspect `data/raw_frames.log` if values do not parse.

## Test without hardware using the simulator

The default source is the simulator:

```bash
python -m altherma_monitor
```

The simulator produces changing leaving-water temperature, return-water temperature, outdoor temperature, flow, pump state, compressor state, power, energy, mode, and empty error-code values.

## Docker

```bash
docker compose up --build
```

Open <http://127.0.0.1:8000>. For USB serial hardware on Linux, uncomment the `devices` section in `docker-compose.yml` and set the correct host device.

## API endpoints

- `GET /` dashboard.
- `GET /api/readings/current` latest value per sensor.
- `GET /api/readings/history?key=lwt&limit=1000` historical rows.
- `GET /api/export.csv?key=lwt` CSV export.
- `GET /api/status` source health, alert list, sensor count, read-only flag.
- `GET /api/events` Server-Sent Events live stream.

## Troubleshooting

### No serial data appears

- Confirm the OS sees the adapter: `dmesg`, `python -m serial.tools.list_ports`.
- Confirm the user can read the device, often by joining the `dialout` group.
- Confirm baud rate and line endings match the bridge firmware.
- Inspect `data/raw_frames.log`.

### Values are unknown or missing

- Unknown values are expected while mappings are being developed.
- Add aliases or decoders in `app/altherma_monitor/parsers/x10a.py`.
- Compare with the heat-pump display/service menu before trusting a new mapping.

### The app starts but dashboard is empty

- Wait one poll interval.
- Check `/api/status` for the source error.
- Confirm SQLite path is writable.

### Docker cannot access `/dev/ttyUSB0`

- Ensure the device exists on the host.
- Uncomment the `devices` section in `docker-compose.yml`.
- On some systems, stop ModemManager from grabbing serial devices.

## Safety disclaimer

Heat pumps contain mains voltage and high-energy circuits. Opening panels or attaching hardware can damage equipment, create fire or shock hazards, void warranties, or violate local electrical codes. This project is provided for educational and diagnostic software development. Verify your exact model, connector pinout, voltage levels, isolation needs, and legal requirements before connecting anything. If in doubt, use a qualified professional.

## References and related projects

Study these projects and adapter families before building hardware or decoding frames:

- ESPAltherma: ESP-based Daikin Altherma monitoring via service connector concepts.
- P1P2MQTT: Daikin P1/P2 bus research and MQTT bridging.
- python-daikin-altherma: Python ecosystem work around Daikin Altherma integrations.
- ESPHome Altherma components and examples.
- Daikin BRP069A61 and BRP069A62 LAN adapter integrations.

These references are intentionally listed as starting points. Always verify applicability to your exact Altherma 3 indoor unit and firmware.
