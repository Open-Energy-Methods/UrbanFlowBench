"""Generate a neutral, empty-domain pilot for OpenCFD v1912. SI units."""
import argparse
from dataclasses import dataclass
import math
from pathlib import Path

from audit import WIDTH, DEPTH, HEIGHT, load


@dataclass(frozen=True)
class Block:
    width: float = WIDTH
    depth: float = DEPTH
    height: float = HEIGHT

    def bounds(self, up=5, down=10, lateral=5, above=5):
        h = self.height
        if not all(math.isfinite(x) and x > 0 for x in
                   (self.width, self.depth, h, up, down, lateral, above)):
            raise ValueError("Invalid geometry")
        if min(up, lateral, above) < 5 or down < 10:
            raise ValueError("Insufficient clearance in building heights")
        x, y = self.depth / 2, self.width / 2
        blockage = self.width*h / ((2*y + 2*lateral*h) * ((above+1)*h))
        if blockage >= .03:
            raise ValueError("Frontal blockage at least 3 percent")
        return {"x": [-x-up*h, x+down*h], "y": [-y-lateral*h, y+lateral*h],
                "z": [0., (above+1)*h], "blockage": blockage}

    def stl(self):
        self.bounds()
        a, b, h = self.depth/2, self.width/2, self.height
        vertices = [(x,y,z) for z in (0,h) for x,y in
                    [(-a,-b),(a,-b),(a,b),(-a,b)]]
        faces = [((0,0,-1), (0,3,2,1)), ((0,0,1), (4,5,6,7)),
                 ((0,-1,0), (0,1,5,4)), ((1,0,0), (1,2,6,5)),
                 ((0,1,0), (2,3,7,6)), ((-1,0,0), (3,0,4,7))]
        lines = ["solid block"]
        for normal, (i,j,k,l) in faces:
            for tri in [(i,j,k),(i,k,l)]:
                lines += ["facet normal %d %d %d" % normal, "  outer loop"]
                lines += ["    vertex %.12g %.12g %.12g" % vertices[t] for t in tri]
                lines += ["  endloop","endfacet"]
        return "\n".join(lines + ["endsolid block",""])


Z0, KAPPA, CMU = .0001, .41, .09
NX, NZ, STEPS = 124, 240, 400


def profile(z, u_ref, z0=Z0):
    """Return U, k, epsilon for a neutral, equilibrium log-law inlet."""
    if not all(math.isfinite(t) and t > 0 for t in (z, z0, u_ref)):
        raise ValueError("Positive height, roughness and speed required")
    us = KAPPA*u_ref / math.log1p(HEIGHT/z0)
    return (us/KAPPA * math.log1p(z/z0), us**2/math.sqrt(CMU), us**3/(KAPPA*(z+z0)))


def reference():
    af, _ = load()
    return dict(r[:2] for r in af)[HEIGHT]


def generate(case, steps=STEPS, refined=False, *, volume=None, inlet_x=None):
    nz = 245 if refined else NZ
    grading = "((0.020 9 1) (0.020 6 1.6) (0.920 230 1))" if refined else "1"

    case.mkdir(parents=True, exist_ok=False)
    for folder in ("0", "system", "constant"):
        (case/folder).mkdir()

    def write(path, body, kind="dictionary"):
        title = Path(path).name
        header = f"FoamFile\n{{ version 2.0; format ascii; class {kind}; object {title}; }}\n"
        (case/path).write_text(header + body.strip() + "\n")

    bounds = Block().bounds()
    a, b = bounds["x"]
    if inlet_x is not None:
        a = inlet_x
    h = bounds["z"][1]
    nx, ny, y0, y1, sides = NX, 1, 0, .01, "empty"
    if volume is not None:
        nx, ny, nz, grading = volume
        y0, y1 = bounds["y"]
        sides = "symmetry"
    write("system/blockMeshDict", f"""
scale 1;
vertices
(
    ({a} {y0} 0) ({b} {y0} 0) ({b} {y1} 0) ({a} {y1} 0)
    ({a} {y0} {h}) ({b} {y0} {h}) ({b} {y1} {h}) ({a} {y1} {h})
);
blocks (hex (0 1 2 3 4 5 6 7) ({nx} {ny} {nz}) simpleGrading (1 1 {grading}));
edges ();
boundary
(
    inlet {{ type patch; faces ((0 4 7 3)); }}
    outlet {{ type patch; faces ((1 2 6 5)); }}
    ground {{ type wall; faces ((0 3 2 1)); }}
    top {{ type symmetryPlane; faces ((4 5 6 7)); }}
    sides {{ type {sides}; faces ((0 1 5 4) (3 7 6 2)); }}
);
mergePatchPairs ();
""")
    write("system/controlDict", f"""
application simpleFoam;
startFrom startTime;
startTime 0;
stopAt endTime;
endTime {steps};
deltaT 1;
writeControl timeStep;
writeInterval {STEPS//2};
writeFormat ascii;
writePrecision 12;
runTimeModifiable false;
""")
    write("system/fvSchemes", """
ddtSchemes { default steadyState; }
gradSchemes { default Gauss linear; }
divSchemes
{
    default none;
    div(phi,U) bounded Gauss linearUpwind grad(U);
    div(phi,k) bounded Gauss limitedLinear 1;
    div(phi,epsilon) bounded Gauss limitedLinear 1;
    div((nuEff*dev2(T(grad(U))))) Gauss linear;
}
laplacianSchemes { default Gauss linear corrected; }
interpolationSchemes { default linear; }
snGradSchemes { default corrected; }
wallDist { method meshWave; }
""")
    write("system/fvSolution", """
solvers
{
    p { solver GAMG; tolerance 1e-9; relTol 0.1; smoother GaussSeidel; }
    "(U|k|epsilon)" { solver smoothSolver; smoother symGaussSeidel; tolerance 1e-9; relTol 0.1; }
}
SIMPLE { nNonOrthogonalCorrectors 0; }
relaxationFactors { fields { p 0.3; } equations { U 0.7; k 0.7; epsilon 0.7; } }
""")
    write("constant/transportProperties", "transportModel Newtonian;\nnu 1.5e-5;")
    write("constant/turbulenceProperties", """
simulationType RAS;
RAS { RASModel kEpsilon; turbulence on; printCoeffs on; }
""")
    u = reference()
    _, k, eps = profile(HEIGHT, u)
    common = f"""Uref {u}; Zref {HEIGHT}; zDir (0 0 1); flowDir (1 0 0);
        z0 uniform {Z0}; zGround uniform 0; kappa {KAPPA}; Cmu {CMU};"""
    fields = {
        "U": ("1 -1", f"({u} 0 0)", "Velocity", "noSlip;"),
        "k": ("2 -2", k, "K", "kqRWallFunction; value uniform 0;"),
        "epsilon": ("2 -3", eps, "Epsilon", "epsilonWallFunction; value $internalField;"),
        "nut": ("2 -1", 0, None, f"nutkAtmRoughWallFunction; z0 uniform {Z0}; value uniform 0;"),
        "p": ("2 -2", 0, None, "zeroGradient;"),
    }
    for name, (dim, initial, bc, wall) in fields.items():
        inlet = f"atmBoundaryLayerInlet{bc}; {common}" if bc else "zeroGradient;"
        outlet = "fixedValue; value uniform 0;" if name == "p" else "zeroGradient;"
        if name == "nut":
            inlet = outlet = "calculated; value uniform 0;"
        write("0/"+name, f"""
dimensions [0 {dim} 0 0 0 0];
internalField uniform {initial};
boundaryField
{{
    inlet {{ type {inlet} }}
    outlet {{ type {outlet} }}
    ground {{ type {wall} }}
    sides {{ type {sides}; }}
    top {{ type symmetryPlane; }}
}}
""", "volVectorField" if name == "U" else "volScalarField")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", type=Path)
    parser.add_argument("--extended", action="store_true", help="2400 iterations, same mesh and inlet")
    parser.add_argument("--refined", action="store_true", help="refine the lowest 40 mm")
    args = parser.parse_args()
    path = args.case
    generate(path, 2400 if args.extended else STEPS, args.refined)
    print(f"Generated pilot dictionaries in {path}")
