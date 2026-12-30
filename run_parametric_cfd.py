import os
import shutil
import subprocess

# Parametric design matrix: (Case Name, Supply Temp [K], Tile Velocity [m/s])
DESIGN_CASES = [
    ("case_16C_low_flow",  289.15, 1.2),
    ("case_18C_mid_flow",  291.15, 1.8),
    ("case_20C_high_flow", 293.15, 2.4),
    ("case_22C_high_flow", 295.15, 2.4),
]

def to_wsl_path(win_path: str) -> str:
    abs_p = os.path.abspath(win_path).replace("\\", "/")
    drive = abs_p[0].lower()
    return f"/mnt/{drive}{abs_p[2:]}"

def run_case(case_name: str, t_supply: float, v_tile: float):
    case_dir = os.path.join("runs", case_name)
    if os.path.exists(case_dir):
        shutil.rmtree(case_dir)
    shutil.copytree("base_case", case_dir)

    # 1. Inject Supply Air Temperature into 0/T
    t_file = os.path.join(case_dir, "0", "T")
    with open(t_file, "r") as f:
        content = f.read().replace("{{SUPPLY_TEMP}}", f"{t_supply:.2f}")
    with open(t_file, "w") as f:
        f.write(content)

    # 2. Inject Perforated Tile Inlet Velocity into 0/U
    u_file = os.path.join(case_dir, "0", "U")
    with open(u_file, "r") as f:
        content = f.read().replace("{{TILE_VEL}}", f"{v_tile:.2f}")
    with open(u_file, "w") as f:
        f.write(content)

    # 3. Source OpenFOAM 2406 with interactive flag (-i) so bashrc sets all paths & LD_LIBRARY_PATH
    wsl_dir = to_wsl_path(case_dir)
    cmd = (
        "source /usr/lib/openfoam/openfoam2406/etc/bashrc && "
        f"cd '{wsl_dir}' && blockMesh && buoyantSimpleFoam"
    )
    print(f"Running CFD simulation: {case_name} (T={t_supply-273.15:.1f}°C, V={v_tile} m/s)...")
    res = subprocess.run(["wsl", "bash", "-ic", cmd], capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(
            f"OpenFOAM failed:\n--- STDOUT ---\n{res.stdout[-1500:]}\n--- STDERR ---\n{res.stderr[-1500:]}"
        )

    # 4. Create dummy .foam marker file for PyVista / ParaView
    open(os.path.join(case_dir, f"{case_name}.foam"), "w").close()
    print(f"Completed: {case_name}\n")

if __name__ == "__main__":
    os.makedirs("runs", exist_ok=True)
    for name, temp_k, vel in DESIGN_CASES:
        run_case(name, temp_k, vel)