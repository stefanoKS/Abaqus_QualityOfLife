"""Section elevations are checked in project millimetres after unit conversion."""

TOLERANCE_MM = 1e-8
IMPORT_TOLERANCE_MM = 0.01


class OffPlaneCurve(ValueError):
    def __init__(self, kind, handle, layer, z):
        self.detail = dict(kind=kind, handle=handle, layer=layer, z_mm=z, tolerance_mm=IMPORT_TOLERANCE_MM)
        super().__init__(
            f"{kind} {handle} on layer {layer} has a point at Z = {z} mm. "
            f"Section points must lie within {IMPORT_TOLERANCE_MM:g} mm of the XY plane. "
            "In a CAD copy, flatten the section curves to world XY (Z = 0), then import it again."
        )


def project_point(xyz, unit, kind, handle, layer):
    x, y, raw_z = xyz
    label = f"{kind} {handle}"
    # Compare before rounding coordinates for storage, especially for metre drawings.
    z = unit.millimetres(raw_z, label)
    if abs(z) > IMPORT_TOLERANCE_MM:
        raise OffPlaneCurve(kind, handle, layer, z)
    return unit.apply(x, label), unit.apply(y, label), 0.0
