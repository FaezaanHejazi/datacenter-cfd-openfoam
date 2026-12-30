import os

BASE = "base_case"
for sub in ["0", "constant", "system"]:
    os.makedirs(os.path.join(BASE, sub), exist_ok=True)

files = {}

# 1. system/blockMeshDict - 3D Data Center Cold/Hot Aisle with Server Rack Cavity
# Domain: X in [0, 4.0]m, Y in [0, 2.0]m, Z in [0, 3.0]m
# Server rack obstacle occupies X in [1.5, 2.5], Z in [0, 2.0] (leaving 1.0m ceiling gap for recirculation!)
files["system/blockMeshDict"] = """FoamFile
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
    // Upper Center Above Rack (1.5..2.5, 0..2, 2..3)
    hex (9 10 14 13 17 18 22 21) (10 16 10) simpleGrading (1 1 1)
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
        faces ( (9 13 14 10) );
    }
    room_walls
    {
        type wall;
        faces
        (
            (2 6 7 3)       // Hot aisle floor
            (16 17 21 20)   // Ceiling left
            (17 18 22 21)   // Ceiling center
            (0 8 12 4)      // Left wall lower
            (8 16 20 12)    // Left wall upper
            (3 7 15 11)     // Right wall lower
            (11 15 23 19)   // Right wall upper
            (0 1 9 8) (2 3 11 10) (8 9 17 16) (9 10 18 17) (10 11 19 18) // Front wall
            (4 12 13 5) (6 14 15 7) (12 20 21 13) (13 21 22 14) (14 22 23 15) // Back wall
        );
    }
);
"""

# 2. system/controlDict
files["system/controlDict"] = """FoamFile
{
    version     2.0;
    format      ascii;
    class       dictionary;
    object      controlDict;
}
application     buoyantSimpleFoam;
startFrom       startTime;
startTime       0;
stopAt          endTime;
endTime         400;
deltaT          1;
writeControl    timeStep;
writeInterval   400;
purgeWrite      1;
writeFormat     ascii;
writePrecision  6;
writeCompression off;
timeFormat      general;
timePrecision   6;
runTimeModifiable true;
"""

# 3. system/fvSchemes
files["system/fvSchemes"] = """FoamFile
{
    version     2.0;
    format      ascii;
    class       dictionary;
    object      fvSchemes;
}
ddtSchemes { default steadyState; }
gradSchemes { default Gauss linear; }
divSchemes
{
    default         none;
    div(phi,U)      bounded Gauss upwind;
    div(phi,h)      bounded Gauss upwind;
    div(phi,K)      bounded Gauss upwind;
    div(phi,k)      bounded Gauss upwind;
    div(phi,epsilon) bounded Gauss upwind;
    div(((rho*nuEff)*dev2(T(grad(U))))) Gauss linear;
}
laplacianSchemes { default Gauss linear orthogonal; }
interpolationSchemes { default linear; }
snGradSchemes { default orthogonal; }
"""

# 4. system/fvSolution
files["system/fvSolution"] = """FoamFile
{
    version     2.0;
    format      ascii;
    class       dictionary;
    object      fvSolution;
}
solvers
{
    p_rgh
    {
        solver          GAMG;
        tolerance       1e-7;
        relTol          0.01;
        smoother        GaussSeidel;
    }
    "(U|h|k|epsilon)"
    {
        solver          PBiCGStab;
        preconditioner  DILU;
        tolerance       1e-7;
        relTol          0.1;
    }
}
SIMPLE
{
    nNonOrthogonalCorrectors 0;
    pRefCell        0;
    pRefValue       0;
    residualControl
    {
        p_rgh           1e-4;
        U               1e-4;
        h               1e-4;
    }
}
relaxationFactors
{
    fields { p_rgh 0.3; rho 1.0; }
    equations { U 0.5; h 0.5; k 0.5; epsilon 0.5; }
}
"""

# 5. constant/g
files["constant/g"] = """FoamFile
{
    version     2.0;
    format      ascii;
    class       uniformDimensionedVectorField;
    object      g;
}
dimensions      [0 1 -2 0 0 0 0];
value           (0 0 -9.81);
"""

# 6. constant/thermophysicalProperties
files["constant/thermophysicalProperties"] = """FoamFile
{
    version     2.0;
    format      ascii;
    class       dictionary;
    object      thermophysicalProperties;
}
thermoType
{
    type            heRhoThermo;
    mixture         pureMixture;
    transport       const;
    thermo          hConst;
    equationOfState perfectGas;
    specie          specie;
    energy          sensibleEnthalpy;
}
mixture
{
    specie { molWeight 28.96; }
    thermodynamics { Cp 1005; Hf 0; }
    transport { mu 1.85e-5; Pr 0.71; }
}
"""

# 7. constant/turbulenceProperties
files["constant/turbulenceProperties"] = """FoamFile
{
    version     2.0;
    format      ascii;
    class       dictionary;
    object      turbulenceProperties;
}
simulationType  RAS;
RAS
{
    RASModel        kEpsilon;
    turbulence      on;
    printCoeffs     on;
}
"""

# 8. 0/T (Supply temperature + Server Rack +12K heat rise across rack)
files["0/T"] = """FoamFile
{
    version     2.0;
    format      ascii;
    class       volScalarField;
    object      T;
}
dimensions      [0 0 0 1 0 0 0];
internalField   uniform {{SUPPLY_TEMP}};

boundaryField
{
    perforated_tile
    {
        type            fixedValue;
        value           uniform {{SUPPLY_TEMP}};
    }
    crac_return
    {
        type            zeroGradient;
    }
    rack_intake
    {
        type            zeroGradient;
    }
    rack_exhaust
    {
        type            fixedValue;
        value           uniform 305.15; // 32°C hot server exhaust
    }
    rack_walls
    {
        type            zeroGradient;
    }
    room_walls
    {
        type            zeroGradient;
    }
}
"""

# 9. 0/U (Perforated floor supply + Server rack fan airflow through rack)
files["0/U"] = """FoamFile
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
        type            fixedValue;
        value           uniform (0 0 {{TILE_VEL}});
    }
    crac_return
    {
        type            pressureInletOutletVelocity;
        value           uniform (0 0 0);
    }
    rack_intake
    {
        type            fixedValue;
        value           uniform (0.8 0 0); // Server fans drawing 0.8 m/s into rack
    }
    rack_exhaust
    {
        type            fixedValue;
        value           uniform (0.8 0 0); // Server fans exhausting 0.8 m/s out of rack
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

# 10. 0/p_rgh, 0/p, 0/k, 0/epsilon
files["0/p_rgh"] = """FoamFile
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
    perforated_tile { type fixedFluxPressure; value uniform 101325; }
    crac_return     { type prghTotalPressure; p0 uniform 101325; }
    rack_intake     { type fixedFluxPressure; value uniform 101325; }
    rack_exhaust    { type fixedFluxPressure; value uniform 101325; }
    rack_walls      { type fixedFluxPressure; value uniform 101325; }
    room_walls      { type fixedFluxPressure; value uniform 101325; }
}
"""

files["0/p"] = """FoamFile
{
    version     2.0;
    format      ascii;
    class       volScalarField;
    object      p;
}
dimensions      [1 -1 -2 0 0 0 0];
internalField   uniform 101325;
boundaryField
{
    ".*" { type calculated; value uniform 101325; }
}
"""

files["0/k"] = """FoamFile
{
    version     2.0;
    format      ascii;
    class       volScalarField;
    object      k;
}
dimensions      [0 2 -2 0 0 0 0];
internalField   uniform 0.01;
boundaryField
{
    perforated_tile { type fixedValue; value uniform 0.01; }
    crac_return     { type inletOutlet; inletValue uniform 0.01; value uniform 0.01; }
    rack_intake     { type fixedValue; value uniform 0.01; }
    rack_exhaust    { type fixedValue; value uniform 0.02; }
    rack_walls      { type kqRWallFunction; value uniform 0.01; }
    room_walls      { type kqRWallFunction; value uniform 0.01; }
}
"""

files["0/epsilon"] = """FoamFile
{
    version     2.0;
    format      ascii;
    class       volScalarField;
    object      epsilon;
}
dimensions      [0 2 -3 0 0 0 0];
internalField   uniform 0.01;
boundaryField
{
    perforated_tile { type fixedValue; value uniform 0.01; }
    crac_return     { type inletOutlet; inletValue uniform 0.01; value uniform 0.01; }
    rack_intake     { type fixedValue; value uniform 0.01; }
    rack_exhaust    { type fixedValue; value uniform 0.02; }
    rack_walls      { type epsilonWallFunction; value uniform 0.01; }
    room_walls      { type epsilonWallFunction; value uniform 0.01; }
}
"""

for rel_path, content in files.items():
    with open(os.path.join(BASE, rel_path), "w", newline="\n") as f:
        f.write(content.strip() + "\n")
# Run this once or add to setup_base_case.py
import os

files = {
    "base_case/0/alphat": """FoamFile
{
    version     2.0;
    format      ascii;
    class       volScalarField;
    object      alphat;
}
dimensions      [1 -1 -1 0 0 0 0];
internalField   uniform 0;
boundaryField
{
    perforated_tile { type calculated; value uniform 0; }
    crac_return     { type calculated; value uniform 0; }
    rack_intake     { type calculated; value uniform 0; }
    rack_exhaust    { type calculated; value uniform 0; }
    rack_walls      { type compressible::alphatWallFunction; Prt 0.85; value uniform 0; }
    room_walls      { type compressible::alphatWallFunction; Prt 0.85; value uniform 0; }
}
""",
    "base_case/0/nut": """FoamFile
{
    version     2.0;
    format      ascii;
    class       volScalarField;
    object      nut;
}
dimensions      [0 2 -1 0 0 0 0];
internalField   uniform 0;
boundaryField
{
    perforated_tile { type calculated; value uniform 0; }
    crac_return     { type calculated; value uniform 0; }
    rack_intake     { type calculated; value uniform 0; }
    rack_exhaust    { type calculated; value uniform 0; }
    rack_walls      { type nutkWallFunction; value uniform 0; }
    room_walls      { type nutkWallFunction; value uniform 0; }
}
"""
}

for path, content in files.items():
    with open(path, "w", newline="\n") as f:
        f.write(content.strip() + "\n")
print("Added 0/alphat and 0/nut to base_case!")
print("Successfully generated complete OpenFOAM base_case/ template!")