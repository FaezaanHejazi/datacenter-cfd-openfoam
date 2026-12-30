import os
import shutil
import subprocess
import numpy as np
import pyvista as pv
import matplotlib.pyplot as plt

# Always run inside the script's own folder (datacenter_cfd)
os.chdir(os.path.dirname(os.path.abspath(__file__)))

def to_wsl_path(win_path: str) -> str:
    abs_p = os.path.abspath(win_path).replace("\\", "/")
    drive = abs_p[0].lower()
    return f"/mnt/{drive}{abs_p[2:]}"

def build_and_run_cac_case():
    case_name = "case_22C_contained"
    case_dir = os.path.join("runs", case_name)
    if os.path.exists(case_dir):
        shutil.rmtree(case_dir)
    shutil.copytree("base_case", case_dir)

    # 1. Write the clean, complete Cold-Aisle Containment blockMeshDict
    cac_blockmesh = """FoamFile
{
    version     2.0;
    format      ascii;
    class       dictionary;
    object      blockMeshDict;
}
scale 1;

vertices
(
    // z = 0.0 (Floor)
    (0.0 0.0 0.0) (1.5 0.0 0.0) (2.5 0.0 0.0) (4.0 0.0 0.0)
    (0.0 2.0 0.0) (1.5 2.0 0.0) (2.5 2.0 0.0) (4.0 2.0 0.0)

    // z = 2.0 (Top of Server Rack)
    (0.0 0.0 2.0) (1.5 0.0 2.0) (2.5 0.0 2.0) (4.0 0.0 2.0)
    (0.0 2.0 2.0) (1.5 2.0 2.0) (2.5 2.0 2.0) (4.0 2.0 2.0)

    // z = 3.0 (Ceiling)
    (0.0 0.0 3.0) (1.5 0.0 3.0) (2.5 0.0 3.0) (4.0 0.0 3.0)
    (0.0 2.0 3.0) (1.5 2.0 3.0) (2.5 2.0 3.0) (4.0 2.0 3.0)
);

blocks
(
    // Lower Cold Aisle (0..1.5, 0..2, 0..2)
    hex (0 1 5 4 8 9 13 12) (15 16 20) simpleGrading (1 1 1)
    // Lower Hot Aisle (2.5..4.0, 0..2, 0..2)
    hex (2 3 7 6 10 11 15 14) (15 16 20) simpleGrading (1 1 1)
    // Upper Left Plenum (0..1.5, 0..2, 2..3)
    hex (8 9 13 12 16 17 21 20) (15 16 10) simpleGrading (1 1 1)
    // Upper Right Plenum (2.5..4.0, 0..2, 2..3)
    hex (10 11 15 14 18 19 23 22) (15 16 10) simpleGrading (1 1 1)
);

edges ();

boundary
(
    perforated_tile
    {
        type patch;
        faces ( (0 4 5 1) );
    }
    crac_return
    {
        type patch;
        faces ( (18 19 23 22) );
    }
    rack_intake
    {
        type patch;
        faces ( (1 5 13 9) );
    }
    rack_exhaust
    {
        type patch;
        faces ( (2 10 14 6) );
    }
    rack_walls
    {
        type wall;
        faces ();
    }
    room_walls
    {
        type wall;
        faces
        (
            (2 6 7 3)       // Hot aisle floor
            (16 17 21 20)   // Ceiling left
            (0 8 12 4)      // Left wall lower
            (8 16 20 12)    // Left wall upper
            (3 7 15 11)     // Right wall lower
            (11 15 23 19)   // Right wall upper
            (9 13 21 17)    // Cold-Aisle Containment Baffle (Left)
            (10 14 22 18)   // Cold-Aisle Containment Baffle (Right)
            (0 1 9 8) (2 3 11 10) (8 9 17 16) (10 11 19 18) // Front walls
            (4 12 13 5) (6 14 15 7) (12 20 21 13) (14 22 23 15) // Back walls
        );
    }
);
"""
    with open(os.path.join(case_dir, "system", "blockMeshDict"), "w", newline="\n") as f:
        f.write(cac_blockmesh.strip() + "\n")

    # 2. Set Supply Temp to 22°C (295.15 K)
    t_path = os.path.join(case_dir, "0", "T")
    with open(t_path, "r") as f:
        t_txt = f.read().replace("{{SUPPLY_TEMP}}", "295.15")
    with open(t_path, "w", newline="\n") as f:
        f.write(t_txt)

    # 3. Overwrite 0/U cleanly (no regex) so perforated_tile is a true pressure inlet
    u_txt = """FoamFile
{
    version     2.0;
    format      ascii;
    class       volVectorField;
    object      U;
}
dimensions      [0 1 -1 0 0 0 0];
internalField   uniform (0 0 0);
boundaryField
{
    perforated_tile
    {
        type            pressureInletOutletVelocity;
        value           uniform (0 0 1.07);
    }
    crac_return
    {
        type            inletOutlet;
        inletValue      uniform (0 0 0);
        value           uniform (0 0 0);
    }
    rack_intake
    {
        type            fixedValue;
        value           uniform (0.8 0 0);
    }
    rack_exhaust
    {
        type            fixedValue;
        value           uniform (0.8 0 0);
    }
    rack_walls
    {
        type            noSlip;
    }
    room_walls
    {
        type            noSlip;
    }
}
"""
    with open(os.path.join(case_dir, "0", "U"), "w", newline="\n") as f:
        f.write(u_txt.strip() + "\n")

    # 4. Overwrite 0/p_rgh cleanly so both regions are anchored at 101325 Pa
    prgh_txt = """FoamFile
{
    version     2.0;
    format      ascii;
    class       volScalarField;
    object      p_rgh;
}
dimensions      [1 -1 -2 0 0 0 0];
internalField   uniform 101325;
boundaryField
{
    perforated_tile { type prghTotalPressure; p0 uniform 101325; value uniform 101325; }
    crac_return     { type prghTotalPressure; p0 uniform 101325; value uniform 101325; }
    rack_intake     { type fixedFluxPressure; value uniform 101325; }
    rack_exhaust    { type fixedFluxPressure; value uniform 101325; }
    rack_walls      { type fixedFluxPressure; value uniform 101325; }
    room_walls      { type fixedFluxPressure; value uniform 101325; }
}
"""
    with open(os.path.join(case_dir, "0", "p_rgh"), "w", newline="\n") as f:
        f.write(prgh_txt.strip() + "\n")

    # Stabilize p_rgh relaxation
    fvsol_path = os.path.join(case_dir, "system", "fvSolution")
    with open(fvsol_path, "r") as f:
        fvsol = f.read()
    fvsol = fvsol.replace("p_rgh 0.3;", "p_rgh 0.1;").replace("p_rgh 0.2;", "p_rgh 0.1;")
    fvsol = fvsol.replace("pRefValue       0;", "pRefValue       101325;")
    with open(fvsol_path, "w", newline="\n") as f:
        f.write(fvsol)

    # 5. Run OpenFOAM in WSL2
    wsl_dir = to_wsl_path(case_dir)
    cmd = (
        "source /usr/lib/openfoam/openfoam2406/etc/bashrc && "
        f"cd '{wsl_dir}' && blockMesh && buoyantSimpleFoam"
    )
    print(f"Running CFD simulation: {case_name} (Cold-Aisle Containment, T=22.0°C, V=1.067 m/s)...")
    res = subprocess.run(["wsl", "bash", "-ic", cmd], capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"OpenFOAM failed:\n{res.stdout[-1200:]}\n{res.stderr[-1200:]}")

    open(os.path.join(case_dir, f"{case_name}.foam"), "w").close()
    print(f"Completed: {case_name}\n")
    return case_name

def extract_metrics(case_name: str, t_supply_c: float, v_tile: float):
    foam_file = os.path.join("runs", case_name, f"{case_name}.foam")
    reader = pv.POpenFOAMReader(foam_file)
    reader.set_active_time_value(reader.time_values[-1])
    mesh = reader.read()
    bounds = mesh["boundary"]

    intake_c = bounds["rack_intake"].point_data["T"] - 273.15
    return_c = float(np.mean(bounds["crac_return"].point_data["T"]) - 273.15)
    exhaust_c = float(np.mean(bounds["rack_exhaust"].point_data["T"]) - 273.15)

    over_temp = np.sum(np.maximum(0.0, intake_c - 27.0))
    rci_hi = (1.0 - over_temp / (len(intake_c) * 5.0)) * 100.0
    rti = ((return_c - t_supply_c) / max(exhaust_c - t_supply_c, 1e-6)) * 100.0
    fan_power_rel = (v_tile / 1.2) ** 3

    return {
        "max_intake": float(np.max(intake_c)),
        "return_c": return_c,
        "rci_hi": float(rci_hi),
        "rti": float(rti),
        "fan_power_rel": fan_power_rel,
    }

if __name__ == "__main__":
    os.makedirs("docs", exist_ok=True)
    cac_name = build_and_run_cac_case()

    scenarios = [
        ("Open Aisle\n(16°C, 1.2 m/s)", "case_16C_low_flow", 16.0, 1.2),
        ("Open Aisle\n(20°C, 2.4 m/s)", "case_20C_high_flow", 20.0, 2.4),
        ("Open Aisle\n(22°C, 2.4 m/s)", "case_22C_high_flow", 22.0, 2.4),
        ("Cold-Aisle Contained\n(22°C, 1.07 m/s)", cac_name, 22.0, 1.066667),
    ]

    labels, rtis, returns, fan_powers = [], [], [], []
    print(f"{'Configuration':38s} | {'Max Intake':10s} | {'CRAC Return':11s} | {'RCI_HI':7s} | {'RTI':7s} | {'Rel. Fan Power':14s}")
    print("-" * 100)

    for label, cname, t_sup, vel in scenarios:
        m = extract_metrics(cname, t_sup, vel)
        clean_lbl = label.replace("\n", " ")
        print(f"{clean_lbl:38s} | {m['max_intake']:8.2f}°C | {m['return_c']:9.2f}°C | {m['rci_hi']:5.1f}% | {m['rti']:5.1f}% | {m['fan_power_rel']:12.2f}x")
        labels.append(label)
        rtis.append(m["rti"])
        returns.append(m["return_c"])
        fan_powers.append(m["fan_power_rel"])

    plt.style.use("seaborn-v0_8-whitegrid")
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5.2), dpi=300)
    colors = ["#5DADE2", "#3498DB", "#2874A6", "#27AE60"]

    bars1 = ax1.bar(labels, rtis, color=colors, width=0.55)
    ax1.axhline(100.0, color="#E74C3C", linestyle="--", linewidth=1.5, label="Ideal Target (RTI = 100%)")
    ax1.set_title("Air Management Efficiency: Return Temperature Index (RTI)", fontsize=11, fontweight="bold")
    ax1.set_ylabel("RTI (%) — Closer to 100% = Less Cold-Air Bypass")
    ax1.set_ylim(0, 118)
    ax1.legend()
    for bar, val in zip(bars1, rtis):
        ax1.text(bar.get_x() + bar.get_width()/2, val + 2.5, f"{val:.1f}%", ha="center", fontweight="bold", fontsize=9.5)

    bars2 = ax2.bar(labels, fan_powers, color=colors, width=0.55)
    ax2.set_title("Relative CRAC Fan Power Consumption (Affinity Law ∝ V³)", fontsize=11, fontweight="bold")
    ax2.set_ylabel("Normalized Fan Power (Baseline 16°C = 1.0x)")
    ax2.set_ylim(0, max(fan_powers) * 1.18)
    for bar, val in zip(bars2, fan_powers):
        ax2.text(bar.get_x() + bar.get_width()/2, val + 0.25, f"{val:.2f}x", ha="center", fontweight="bold", fontsize=9.5)

    plt.tight_layout()
    plt.savefig("docs/open_vs_contained_comparison.png")
    print("\nSaved comparison chart to docs/open_vs_contained_comparison.png")
