# Digital Buildings — Heating System Fault Detection

![Python](https://img.shields.io/badge/Python-3.9%2B-blue?logo=python&logoColor=white)
![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)

Rule-based thermal comfort analysis and fault detection on heating operational time-series data from a single-family house in Denmark (Nov 1, 2021 – Feb 28, 2022; 172,800 one-minute observations).

## Background

Operational data from digital buildings—including whole-house heat meter readings, room-level indoor air temperatures, thermostat set points, and radiator valve motor positions—can be used to detect faults in building energy systems. In this dataset, active rooms (**kitchen**, **dining room**, and **living room**) were controlled by a Model Predictive Controller (MPC) that varied radiator set points for demand response. Periodic controller instability and sensor/overheating issues caused thermal discomfort events.

This project:
1. Defines a sustained-duration rule to identify periods of expected thermal discomfort.
2. Implements four vectorized fault detection rules to diagnose underlying causes of comfort violations.
3. Summarizes quantitative fault frequencies, visualizes each condition over calendar dates, and documents the findings in a technical report.

## Repository Structure

```text
Digital-Buildings/
├── data/
│   └── data_synchronized.csv.gz           # Synchronized 1-min heating & sensor data (gzipped)
├── docs/
│   ├── references/                        # Background research articles (PDF)
│   └── report/
│       └── digital-buildings-facility-management.pdf
├── figures/                               # Time-series plots per room and fault type
├── notebooks/
│   └── fault_detection.ipynb              # Interactive exploration & visualization notebook
├── src/
│   ├── __init__.py
│   └── fault_detection.py                 # Vectorized detection rules, stats, plotting & CLI
├── tests/
│   └── test_fault_detection.py            # Unit tests for detection rules
├── .gitignore
├── LICENSE
├── README.md
└── requirements.txt
```

## Getting Started

1. **Install dependencies** (Python 3.9+ recommended):
   ```bash
   pip install -r requirements.txt
   ```
2. **Run the fault detection summary (and optionally regenerate all plots):**
   ```bash
   python -m src.fault_detection
   python -m src.fault_detection --save-figures
   ```
3. **Run unit tests:**
   ```bash
   pytest -v
   ```
4. **Explore interactively in Jupyter:**
   ```bash
   jupyter notebook notebooks/fault_detection.ipynb
   ```

## Detection Rules

| Rule | Condition |
| :--- | :--- |
| **Thermal Discomfort** | Room temperature deviates from the set point by `> ±1.5°C` for `> 15` consecutive minutes |
| **Valve Ineffectiveness** | Radiator valve is open `> 90%` while room temperature remains `> 1.5°C` below set point |
| **Controller Instability** | Thermostat set point changes `> 3` times within a `60`-minute rolling window |
| **Sensor Fault** | Temperature jumps `> 5°C` between readings or flatlines for `> 60` consecutive minutes |
| **Overheating** | Room temperature exceeds set point by `> 1.5°C` while the valve is `< 10%` open |

## Key Findings (120-Day Heating Season)

Summary across 172,800 one-minute observations (Nov 1, 2021 – Feb 28, 2022):

| Room | Thermal Discomfort | Valve Ineffectiveness | Controller Instability | Sensor Fault | Overheating |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Kitchen** | 494.5 h (17.2%, 154 events) | 0.0 h (0.0%, 0 events) | 7.1 h (0.25%, 3 events) | 790.8 h (27.5%, 477 events) | 442.1 h (15.4%, 179 events) |
| **Dining Room** | 944.7 h (32.8%, 48 events) | 0.1 h (0.0%, 3 events) | 7.1 h (0.25%, 3 events) | 1,064.7 h (37.0%, 196 events) | 28.2 h (1.0%, 32 events) |
| **Living Room** | 123.5 h (4.3%, 44 events) | 0.0 h (0.0%, 1 event) | 7.1 h (0.25%, 3 events) | 846.6 h (29.4%, 499 events) | 78.2 h (2.7%, 40 events) |

- **Sensor flatlines/dropouts** are the most widespread anomaly across all rooms (especially extended 0°C dropouts in the dining room, which also drive its high apparent thermal discomfort share).
- **Overheating with closed valves (`< 10%`)** is most prominent in the kitchen (15.4% of the period), consistent with internal heat gains (cooking/appliances) and thermal inertia.
- **Controller instability** occurs synchronously across all three active rooms during 3 brief episodes (7.1 h total).

## Results & Documentation

- **Full Report:** [docs/report/digital-buildings-facility-management.pdf](docs/report/digital-buildings-facility-management.pdf)
- **Generated Plots:** See [`figures/`](figures/) for all 15 date-formatted time-series plots covering the kitchen, dining room, and living room across each detection rule.

Example — Thermal Discomfort in the Living Room:

![Thermal Discomfort — Living Room](figures/thermal_discomfort_living_room.png)

<details>
<summary>View all 15 generated plots (by rule and room)</summary>

#### Thermal Discomfort
- **Kitchen:** ![Thermal Discomfort — Kitchen](figures/thermal_discomfort_kitchen.png)
- **Dining Room:** ![Thermal Discomfort — Dining Room](figures/thermal_discomfort_dining_room.png)
- **Living Room:** ![Thermal Discomfort — Living Room](figures/thermal_discomfort_living_room.png)

#### Valve Ineffectiveness
- **Kitchen:** ![Valve Ineffectiveness — Kitchen](figures/valve_ineffectiveness_kitchen.png)
- **Dining Room:** ![Valve Ineffectiveness — Dining Room](figures/valve_ineffectiveness_dining_room.png)
- **Living Room:** ![Valve Ineffectiveness — Living Room](figures/valve_ineffectiveness_living_room.png)

#### Controller Instability
- **Kitchen:** ![Controller Instability — Kitchen](figures/controller_instability_kitchen.png)
- **Dining Room:** ![Controller Instability — Dining Room](figures/controller_instability_dining_room.png)
- **Living Room:** ![Controller Instability — Living Room](figures/controller_instability_living_room.png)

#### Sensor Faults
- **Kitchen:** ![Sensor Fault — Kitchen](figures/sensor_fault_kitchen.png)
- **Dining Room:** ![Sensor Fault — Dining Room](figures/sensor_fault_dining_room.png)
- **Living Room:** ![Sensor Fault — Living Room](figures/sensor_fault_living_room.png)

#### Overheating
- **Kitchen:** ![Overheating — Kitchen](figures/overheat_kitchen.png)
- **Dining Room:** ![Overheating — Dining Room](figures/overheat_dining_room.png)
- **Living Room:** ![Overheating — Living Room](figures/overheat_living_room.png)

</details>

## License

The code and analysis in this repository are licensed under the [MIT License](LICENSE). The dataset (`data/`) and reference articles (`docs/references/`) remain subject to the copyrights and terms of their respective original authors and publishers.
