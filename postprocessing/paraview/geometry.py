# External imports
import os
import argparse
import glob
import warnings

# Paraview imports
import paraview.simple as paraview

# Internal Imports
import postprocessing.paraview.utils as pv_utils


def extract_geometry_cmd():
    """
    Wrapper around the extract_geometry() function to call it from
    the command line with arguments.
    """
    # Parse arguments
    parser = extract_geometry_parser()

    # Call function
    extract_geometry(**vars(parser.parse_args()))


def extract_geometry_parser():
    """
    Parser for options for the extract_geometry() function to call it from the
    command line with arguments.

    Returns
    -------
    parser
        Parser with specified arguments.
    """
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument(
        "-i",
        "--input_file",
        help="Path to input file.",
        type=str,
        default="",
    )
    parser.add_argument(
        "-o",
        "--output_directory",
        help="Path to output directory. Default is ./",
        type=str,
        default="./",
    )
    parser.add_argument(
        "-p",
        "--patches",
        help="Patches to include in the geometry file. Default is group/wall.",
        type=str,
        nargs="+",
        default="group/wall",
    )
    parser.add_argument(
        "-ow",
        "--overwrite",
        help="Flag to overwrite existing temporary geometry and geometry files. Can be given alone (--overwrite) "
        "or with a value (--overwrite True or --overwrite False). Default is False.",
        type=pv_utils.str_to_bool,
        nargs="?",
        const=True,
        default=False,
    )
    return parser


def extract_geometry(input_file=None, output_directory="./", patches="group/wall", overwrite=False):
    """
    Function to extract a geometry from an OpenFOAM mesh and write it as an
    STL.

    Parameters
    ----------
    input_file : str
        Path to file to load with Paraview.
    output_directory : str
        Path to directory where the geometry files will be written. Default is
        "./".
    patches : str or list
        Patch name(s) to include in the geometry. Default is "group/wall".
    overwrite : bool
        Flag to overwrite existing temporary geometry and geometry files.
        Strings such as "True" and "False" are also accepted. Default is False.
    """
    overwrite = pv_utils.str_to_bool(overwrite)

    if input_file is None:
        raise ValueError("Input file not set.")

    temp_pattern = os.path.join(glob.escape(output_directory), "Temp*.stl")
    temp_file_exists = bool(glob.glob(temp_pattern))
    geometry_file = os.path.join(output_directory, "Geometry.stl")

    # Check if files exist
    if temp_file_exists and not overwrite:
        raise RuntimeError(
            "Temporary geometry files exist, remove all Temp<#>.stl files or run with overwrite set to True."
        )
    elif temp_file_exists:
        warnings.warn("Overwriting existing temporary geometry files.", UserWarning, stacklevel=2)

    if os.path.exists(geometry_file) and not overwrite:
        raise RuntimeError("Geometry file exists, remove the Geometry.stl file or run with overwrite=True.")
    elif os.path.exists(geometry_file):
        warnings.warn("Overwriting existing geometry file.", UserWarning, stacklevel=2)

    # Import case
    paraviewfoam = paraview.OpenFOAMReader(registrationName="paraview.foam", FileName=os.path.abspath(input_file))
    paraviewfoam.MeshRegions = patches

    # Save walls to STLs
    paraview.SaveData(os.path.join(output_directory, "Temp.stl"), proxy=paraviewfoam, FieldDataArrays=["CasePath"])

    # Close OpenFOAM case
    paraview.Delete(paraviewfoam)
    del paraviewfoam

    # Import STL files
    temp_files = glob.glob(temp_pattern)
    temp_STL = []
    for temp_file in temp_files:
        temp_STL.append(paraview.STLReader(registrationName=temp_file, FileNames=[temp_file]))

    # Append geometry
    appendGeometry1 = paraview.AppendGeometry(registrationName="AppendGeometry1", Input=temp_STL)

    # Save STL
    paraview.SaveData(geometry_file, proxy=appendGeometry1)

    # Destroy geometry
    paraview.Delete(appendGeometry1)
    del appendGeometry1

    # Destroy STLs
    for i in range(len(temp_STL)):
        paraview.Delete(temp_STL[0])
        del temp_STL[0]

    # Delete temporary files
    for temp_file in temp_files:
        os.remove(temp_file)
