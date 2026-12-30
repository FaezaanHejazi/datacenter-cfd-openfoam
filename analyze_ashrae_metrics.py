import os
import numpy as np
import pyvista as pv

# Always run inside the script's own folder (datacenter_cfd)
os.chdir(os.path.dirname(os.path.abspath(__file__)))

# ASHRAE TC 9.9 Recommended & Allowable Server Intake Limits (Celsius)
T_MAX_REC = 27.0
T_MAX_ALLOW = 32.0

CASES = [
    ("case_16C_low_flow",  16.0, 1.2),
    ("case_18C_mid_flow",  18.0, 1.8),
    ("case_20C_high_flow", 20.0, 2.4),
    ("case_22C_high_flow", 22.0, 2.4),
]

def evaluate_case(case_name: str, t_supply_c: float):
    foam_file = os.path.join("runs", case_name, f"{case_name}.foam")
    reader = pv.POpenFOAMReader(foam_file)
    reader.set_active_time_value(reader.time_values[-1])  # Final converged timestep
    mesh = reader.read()

    internal_mesh = mesh["internalMesh"]
    boundaries = mesh["boundary"]

    # Extract surface temperatures (convert Kelvin -> Celsius)
    rack_intake_temps_c = boundaries["rack_intake"].point_data["T"] - 273.15
    crac_return_temp_c = np.mean(boundaries["crac_return"].point_data["T"]) - 273.15
    rack_exhaust_temp_c = np.mean(boundaries["rack_exhaust"].point_data["T"]) - 273.15

    # 1. Rack Cooling Index (RCI_HI): 100% = zero intake points above 27°C
    over_temp = np.sum(np.maximum(0.0, rack_intake_temps_c - T_MAX_REC))
    max_possible_over = len(rack_intake_temps_c) * (T_MAX_ALLOW - T_MAX_REC)
    rci_hi = (1.0 - (over_temp / max_possible_over)) * 100.0

    # 2. Return Temperature Index (RTI): ~100% = balanced airflow
    denom = max(rack_exhaust_temp_c - t_supply_c, 1e-6)
    rti = ((crac_return_temp_c - t_supply_c) / denom) * 100.0

    return {
        "name": case_name,
        "max_intake": float(np.max(rack_intake_temps_c)),
        "mean_intake": float(np.mean(rack_intake_temps_c)),
        "crac_return": float(crac_return_temp_c),
        "rci_hi": float(rci_hi),
        "rti": float(rti),
        "internal_mesh": internal_mesh,
        "boundaries": boundaries,
    }

if __name__ == "__main__":
    os.makedirs("docs", exist_ok=True)
    print(f"{'Case Name':20s} | {'Mean Intake':11s} | {'Max Intake':10s} | {'CRAC Return':11s} | {'RCI_HI':8s} | {'RTI':7s}")
    print("-" * 82)

    results = {}
    for name, t_sup, _ in CASES:
        res = evaluate_case(name, t_sup)
        results[name] = res
        print(
            f"{res['name']:20s} | {res['mean_intake']:9.2f}°C | {res['max_intake']:8.2f}°C | "
            f"{res['crac_return']:9.2f}°C | {res['rci_hi']:6.1f}% | {res['rti']:5.1f}%"
        )

    # Render 3D Cold-Aisle Streamlines for case_20C_high_flow
    target = results["case_20C_high_flow"]
    mesh = target["internal_mesh"]
    bounds = target["boundaries"]

    # Convert internal temperature to Celsius for cleaner colorbar
    mesh.point_data["Temp_C"] = mesh.point_data["T"] - 273.15

    streamlines = mesh.streamlines_from_source(
        bounds["perforated_tile"],
        vectors="U",
        max_length=15.0,
        initial_step_length=0.05,
    )

    pl = pv.Plotter(off_screen=True, window_size=[1200, 700])
    pl.add_mesh(
        streamlines.tube(radius=0.018),
        scalars="Temp_C",
        cmap="coolwarm",
        clim=[16, 32],
        scalar_bar_args={"title": "Air Temperature (°C)"},
    )
    pl.add_mesh(bounds["rack_walls"], color="dimgray", opacity=0.75, label="Server Rack Top")
    pl.add_mesh(bounds["rack_intake"], color="#2E86C1", opacity=0.35, label="Rack Intake")
    pl.add_mesh(bounds["rack_exhaust"], color="#E74C3C", opacity=0.35, label="Rack Exhaust")
    pl.add_axes()
    pl.view_isometric()
    pl.screenshot("docs/datacenter_streamlines.png")
    pl.close()
    print("\nSaved 3D render to docs/datacenter_streamlines.png")
