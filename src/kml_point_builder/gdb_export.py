"""Populate a copy of the user's File Geodatabase using ArcGIS Pro."""
import sys
from pathlib import Path

import arcpy


def main():
    template, output, gpkg = map(Path, sys.argv[1:4])
    arcpy.management.Copy(str(template), str(output))
    target = str(output / "Dataset" / "Land_Boundary")
    fields = {field.name.lower(): field for field in arcpy.ListFields(target)}
    if "parcel_id" not in fields:
        arcpy.management.AddField(target, "Parcel_ID", "TEXT", field_length=255)
    elif fields["parcel_id"].type != "String" or fields["parcel_id"].length < 255:
        raise ValueError("Existing Parcel_ID must be a text field of at least 255 characters.")
    if int(arcpy.management.GetCount(target)[0]) != 0:
        raise ValueError("Template Land_Boundary must be empty.")
    source = str(gpkg / "parcels")
    ids = []
    with arcpy.da.Editor(str(output)):
        with arcpy.da.SearchCursor(source, ["SHAPE@", "parcel_id"]) as rows:
            with arcpy.da.InsertCursor(target, ["SHAPE@", "Parcel_ID"]) as insert:
                for geometry, parcel_id in rows:
                    if geometry is None or not parcel_id or len(parcel_id) > 255:
                        raise ValueError("A parcel has invalid geometry or an invalid Parcel_ID.")
                    insert.insertRow((geometry, parcel_id))
                    ids.append(parcel_id)
    with arcpy.da.SearchCursor(target, ["Parcel_ID"]) as rows:
        actual = [row[0] for row in rows]
    if sorted(ids) != sorted(actual):
        raise RuntimeError("The output parcel IDs or count do not match the input.")
    print(f"Exported {len(ids)} parcels")


if __name__ == "__main__":
    main()
