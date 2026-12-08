# Digital Buildings — Heating System Fault Detection

Rule-based thermal comfort analysis and fault detection on heating operational time-series data from a single-family house in Denmark.

## Background

Operational data from digital buildings—including whole-house heat meter readings, room-level indoor air temperatures, thermostat set points, and radiator valve motor positions—can be used to detect faults in building energy systems. In this dataset, active rooms (**kitchen**, **dining room**, and **living room**) were controlled by a Model Predictive Controller (MPC) that varied radiator set points for demand response. Periodic controller instability caused thermal discomfort events.

This project:
1. Defines a rule to identify periods of expected thermal discomfort.
2. Implements four fault detection rules to diagnose underlying causes of comfort violations.
3. Visualizes each detected condition across all active rooms and documents the findings in a technical report.

## Repository Structure

```text
Digital-Buildings/
├── data/
│   └── data_synchronized.csv              # Synchronized heating & room sensor time series
├── docs/
│   ├── references/                        # Background research articles (PDF)
│   └── report/
│       └── digital-buildings-facility-management.pdf
├── figures/                               # Time-series plots per room and fault type
├── notebooks/
│   └── fault_detection.ipynb              # Thermal comfort & fault detection analysis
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
2. **Launch Jupyter and open the notebook**:
   ```bash
   jupyter notebook notebooks/fault_detection.ipynb
   ```

## Detection Rules

| Rule | Condition |
| :--- | :--- |
| **Thermal Discomfort** | Room temperature deviates from the set point by more than `±1.5°C` |
| **Valve Ineffectiveness** | Radiator valve is open `> 90%` while room temperature remains `> 1.5°C` below set point |
| **Controller Instability** | Thermostat set point changes more than `3` times within a `60`-minute rolling window |
| **Sensor Fault** | Temperature jumps by `> 5°C` between readings or flatlines for more than `60` minutes |
| **Overheating** | Room temperature exceeds set point by `> 1.5°C` while the valve is `< 10%` open |

## Results & Documentation

- **Full Report:** [docs/report/digital-buildings-facility-management.pdf](docs/report/digital-buildings-facility-management.pdf)
- **Generated Plots:** See [`figures/`](figures/) for all 15 time-series plots covering the kitchen, dining room, and living room across each detection rule.

Example — Thermal Discomfort in the Living Room:

![Thermal Discomfort — Living Room](figures/thermal_discomfort_living_room.png)

## License

The code and analysis in this repository are licensed under the [MIT License](LICENSE). The dataset (`data/`) and reference articles (`docs/references/`) remain subject to the copyrights and terms of their respective original authors and publishers.
