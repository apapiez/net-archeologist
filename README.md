# Network Archaeologist

Evidence-driven network discovery, topology reconstruction, diagnostics and documentation for inherited or poorly documented networks.

## Goal
Turn local configuration, ARP, Nmap and managed-switch observations into an explainable inventory and network graph. Distinguish observed forwarding paths from physically verified links. Work offline and never change infrastructure by default.

## Run the workbench

The v0.1.0 development shell runs with Python 3.12 or newer and targets Windows and macOS. The workbench opens with synthetic examples. In Discovery, select **Read local interfaces** to show adapters, OS-reported state, IPv4 and IPv6 addresses, and prefixes for this computer. The read uses local OS configuration and keeps results in memory. Open the **Routes** tab in Discovery and select **Read local routes** to inspect IPv4 and IPv6 routes, default gateways, and OS-reported metrics. Select **Run demo** to replay sample progress or **Cancel** to stop it.

On macOS, create and activate a virtual environment from the repository root.

```sh
python3.12 -m venv .venv
source .venv/bin/activate
```

On Windows, create and activate a virtual environment from the repository root in PowerShell.

```powershell
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
```

Install and launch from the active environment.

```sh
python -m pip install -e .
python -m net_archeologist
```

The editable install also provides the `net-archeologist` command.

## Development

```sh
python -m pip install --upgrade "pip>=25.1"
python -m pip install --group dev -e .
python -m ruff check .
python -m ruff format --check .
python -m pytest
```

The smoke tests select Qt's offscreen platform automatically. CI runs these checks on macOS and Windows.

Read [AGENTS.md](AGENTS.md), [architecture](docs/architecture.md), [data model](docs/data-model.md), and [roadmap](docs/roadmap.md). Use synthetic fixtures only.

No licence selected yet; public visibility does not itself grant an open-source licence.
