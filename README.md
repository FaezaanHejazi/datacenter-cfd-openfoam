# Data Center CFD — OpenFOAM + PyVista

Automated parametric CFD pipeline evaluating ASHRAE TC 9.9 thermal indices (`RCI_HI`, `RTI`) and Cold-Aisle Containment (CAC) performance using OpenFOAM (`buoyantSimpleFoam`) and PyVista.

## 3D Airflow Streamlines
![Data Center Streamlines](docs/datacenter_streamlines.png)

## Open Aisle vs. Cold-Aisle Containment
![Containment Comparison](docs/open_vs_contained_comparison.png)

## Usage
```bash
python setup_base_case.py
python run_parametric_cfd.py
python analyze_ashrae_metrics.py
python compare_containment.py
